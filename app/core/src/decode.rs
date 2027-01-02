//! SCRIBE stream decoder. The JSON shape matches `app/tools/export_assets.py`.


use crate::{fuel, hdr02, v02_tables, v02_tables_ext};
use crate::read::{crc16, hex_encode, R, ReadError};
use crate::stx;
use serde_json::{json, Map, Number, Value};
use std::io::Read;

pub const CORE_VERSION: u8 = 1;
const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";
const TIME_EPOCH: i64 = 1_735_689_600;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Policy {
    Reject,
    BestEffort,
}

pub struct Doc {
    pub value: Value,
    /// True when every carried chunk was parsed without loss. Not a delivery guarantee.
    pub(crate) complete_parse: bool,
    pub(crate) mixed_signature: bool,
    // Outer framing is intact. Individually bounded, skippable bytes may be opaque.
    editor_framed: bool,
}

#[derive(Debug)]
pub enum DecErr {
    Reject(String),
    Damaged(String),
}

impl std::fmt::Display for DecErr {
    fn fmt(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
        match self {
            DecErr::Reject(s) | DecErr::Damaged(s) => write!(f, "{s}"),
        }
    }
}

fn jn(i: i64) -> Value {
    Value::Number(Number::from(i))
}
fn nu(u: u64) -> Value {
    jn(i64::try_from(u).unwrap_or(i64::MAX))
}
fn hexv(b: &[u8]) -> Result<Value, ReadError> {
    if !fuel::charge(b.len().saturating_mul(2)) {
        return Err(ReadError(fuel::EXHAUSTED.into()));
    }
    Ok(json!({ "$hex": hex_encode(b) }))
}
fn pt(x: i64, y: i64) -> Value {
    json!([x, y])
}

#[derive(Clone, Copy, Default, PartialEq, Eq)]
pub(crate) struct Pen {
    pub x: i64,
    pub y: i64,
    pub shift: u32,
}

impl Pen {
    pub(crate) fn new() -> Self {
        Self { x: 0, y: 0, shift: 0 }
    }
}

#[derive(Clone, Copy)]
enum Pref {
    Cur,
    At(usize),
}

struct Layout {
    steps: &'static [(Pref, usize)],
    npts: usize,
    end: usize,
}

const L_PT: Layout = Layout { steps: &[(Pref::Cur, 0)], npts: 1, end: 0 };
const L_C3: Layout = Layout { steps: &[(Pref::Cur, 0), (Pref::Cur, 2), (Pref::At(2), 1)], npts: 3, end: 2 };
const L_Q2: Layout = Layout { steps: &[(Pref::Cur, 0), (Pref::At(0), 1)], npts: 2, end: 1 };
const L_S2: Layout = Layout { steps: &[(Pref::Cur, 1), (Pref::At(1), 0)], npts: 2, end: 1 };

pub(crate) fn tstr(r: &mut R) -> Result<String, ReadError> {
    let h = r.u()?;
    let n = usize::try_from(h >> 1).map_err(|_| ReadError("length or count does not fit".into()))?;
    let d = r.raw(n)?;
    if h & 1 == 1 {
        stx::decode(d)
    } else {
        received_utf8(d)
    }
}

fn received_utf8(data: &[u8]) -> Result<String, ReadError> {
    if !fuel::charge(data.len().saturating_mul(2)) {
        return Err(ReadError(fuel::EXHAUSTED.into()));
    }
    std::str::from_utf8(data).map(str::to_owned).map_err(|e| ReadError(format!("utf-8: {e}")))
}

fn op(name: &str, args: Vec<Value>) -> Value {
    let mut a = Vec::with_capacity(crate::read::cap(args.len().saturating_add(1)));
    a.push(Value::String(name.into()));
    a.extend(args);
    Value::Array(a)
}

const ARITH_ERR: &str = "decoded arithmetic is outside supported bounds";
const UNKNOWN_OPCODE: &str = "unknown opcode";
const SCHEM_ERR: &str = "invalid schematic body";
const TABLE_SHAPE_ERR: &str = "table rows require at least one column";
const TABLE_ERR: &str = "table work exceeds the per-stream limit";
// Implementation guard, not a normative value; the ADR 0033 target remains TBD.
pub(crate) const MAX_TABLE_WORK: usize = 1 << 20;

fn op_error(e: ReadError, v02: bool) -> DecErr {
    if v02 && (e.0.starts_with(UNKNOWN_OPCODE) || e.0.contains("without aliasing another symbol")) { DecErr::Reject(e.0) } else { DecErr::Damaged(e.0) }
}

fn unsigned_i64(v: u64) -> Result<i64, ReadError> {
    i64::try_from(v).map_err(|_| ReadError(ARITH_ERR.into()))
}

fn add_i64(a: i64, b: i64) -> Result<i64, ReadError> {
    a.checked_add(b).ok_or_else(|| ReadError(ARITH_ERR.into()))
}

fn scale_i64(v: i64, scale: i64) -> Result<i64, ReadError> {
    v.checked_mul(scale).ok_or_else(|| ReadError(ARITH_ERR.into()))
}

// Timeline metadata must remain exactly representable by JavaScript Number.
pub(crate) fn timeline_ms(ticks: u64) -> Option<u64> {
    const MAX_SAFE_INTEGER: u64 = (1u64 << 53) - 1;
    ticks.checked_mul(10).filter(|ms| *ms <= MAX_SAFE_INTEGER)
}

fn coordinate_scale(shift: u32) -> Result<i64, ReadError> {
    1i64.checked_shl(shift).filter(|&v| v > 0)
        .ok_or_else(|| ReadError(ARITH_ERR.into()))
}

fn charge_table_work(left: &mut usize, cols: usize, rows: usize) -> Result<(), ReadError> {
    if rows != 0 && cols == 0 {
        return Err(ReadError(TABLE_SHAPE_ERR.into()));
    }
    // Cells, widths and row records each cost work.
    let work = cols.checked_mul(rows)
        .and_then(|cells| cells.checked_add(cols))
        .and_then(|items| items.checked_add(rows))
        .ok_or_else(|| ReadError(TABLE_ERR.into()))?;
    if !fuel::charge(work) { return Err(ReadError(fuel::EXHAUSTED.into())); }
    *left = left.checked_sub(work).ok_or_else(|| ReadError(TABLE_ERR.into()))?;
    Ok(())
}

fn local_payload_error(err: &ReadError) -> bool {
    err.0.starts_with(NEST_ERR) || err.0 == TABLE_ERR || err.0 == TABLE_SHAPE_ERR || err.0 == ARITH_ERR || err.0 == stx::ARITH_ERR || err.0 == stx::OUTPUT_ERR || err.0.starts_with(SCHEM_ERR) || err.0 == fuel::EXHAUSTED
}

fn required_index<T>(items: &[T], index: usize) -> Result<&T, ReadError> {
    items.get(index).ok_or_else(|| ReadError("missing decoded operand".into()))
}

fn required_index_mut<T>(items: &mut [T], index: usize) -> Result<&mut T, ReadError> {
    items.get_mut(index).ok_or_else(|| ReadError("missing decoded operand".into()))
}

fn points_value(points: Vec<Vec<i64>>, dims: usize) -> Result<Value, ReadError> {
    points.into_iter().map(|p| match (dims, p.as_slice()) {
        (1, [x]) => Ok(jn(*x)),
        (2, [x, y]) => Ok(json!([x, y])),
        (3, [x, y, z]) => Ok(json!([x, y, z])),
        _ => Err(ReadError("invalid decoded coordinate dimension".into())),
    }).collect::<Result<Vec<_>, _>>().map(Value::Array)
}

fn dec_chain(r: &mut R, pen: &mut Pen, lay: Layout) -> Result<Vec<Vec<(i64, i64)>>, ReadError> {
    let hdr = r.u()?;
    let n = usize::try_from(hdr >> 1).map_err(|_| ReadError("length or count does not fit".into()))?;
    let nib = hdr & 1 == 1;
    let q = coordinate_scale(pen.shift)?;
    let mut nxt = |r: &mut R| -> Result<(i64, i64), ReadError> {
        if nib {
            let b = r.u8()? as i64;
            let conv = |x: i64| if x > 7 { x.saturating_sub(16) } else { x };
            Ok((conv(b >> 4), conv(b & 0xf)))
        } else {
            Ok((r.s()?, r.s()?))
        }
    };
    let mut out = Vec::new();
    let mut cur = (pen.x, pen.y);
    for _ in 0..n {
        if !fuel::charge(lay.npts.saturating_mul(3)) {
            return Err(ReadError(fuel::EXHAUSTED.into()));
        }
        let mut recon = vec![(0i64, 0i64); lay.npts];
        let mut got = vec![false; lay.npts];
        for &(pref, idx) in lay.steps {
            let rf = match pref {
                Pref::Cur => cur,
                Pref::At(i) => *required_index(&recon, i)?,
            };
            let (dx, dy) = nxt(r)?;
            *required_index_mut(&mut recon, idx)? = (add_i64(rf.0, scale_i64(dx, q)?)?, add_i64(rf.1, scale_i64(dy, q)?)?);
            *required_index_mut(&mut got, idx)? = true;
        }
        if got.iter().any(|g| !g) {
            return Err(ReadError("incomplete curve group".into()));
        }
        cur = *required_index(&recon, lay.end)?;
        out.push(recon);
    }
    pen.x = cur.0;
    pen.y = cur.1;
    Ok(out)
}

fn groups_to_pts(g: &[Vec<(i64, i64)>]) -> Value {
    Value::Array(g.iter().map(|grp| Value::Array(grp.iter().map(|&(x, y)| pt(x, y)).collect())).collect())
}

fn single_dec(r: &mut R, pen: &mut Pen, lay: Layout) -> Result<Value, ReadError> {
    let mut cur = (pen.x, pen.y);
    let mut recon = vec![(0i64, 0i64); lay.npts];
    for &(pref, idx) in lay.steps {
        let rf = match pref {
            Pref::Cur => cur,
            Pref::At(i) => *required_index(&recon, i)?,
        };
        *required_index_mut(&mut recon, idx)? = (add_i64(rf.0, r.s()?)?, add_i64(rf.1, r.s()?)?);
        // references to earlier points use recon; "cur" stays the original pen
        // until we only update cur when pref is Cur? Python keeps `cur` as the
        // starting pen for ref_key == "cur", and recon for numeric refs. It does
        // NOT move `cur` inside the group. Good: I don't update `cur`.
        let _ = rf;
    }
    let &(x, y) = required_index(&recon, lay.end)?;
    pen.x = x;
    pen.y = y;
    Ok(Value::Array(recon.iter().map(|&(x, y)| pt(x, y)).collect()))
}

fn dec_deltas(r: &mut R) -> Result<Vec<i64>, ReadError> {
    let h = r.u()?;
    let n = usize::try_from(h >> 1).map_err(|_| ReadError("length or count does not fit".into()))?;
    let nib = h & 1 == 1;
    if !nib {
        let mut o = Vec::new();
        for _ in 0..n {
            o.push(r.s()?);
        }
        return Ok(o);
    }
    let mut out = Vec::new();
    while out.len() < n {
        let b = r.u8()?;
        for x in [b >> 4, b & 0xf] {
            let x = x as i64;
            out.push(if x > 7 { x.saturating_sub(16) } else { x });
        }
    }
    out.truncate(n);
    Ok(out)
}

fn deltas_to_pts(vals: &[i64], dim: usize, q: i64) -> Result<Vec<Vec<i64>>, ReadError> {
    if dim == 0 {
        return Err(ReadError("zero coordinate dimensions".into()));
    }
    if !fuel::charge(vals.len().saturating_mul(3)) {
        return Err(ReadError(fuel::EXHAUSTED.into()));
    }
    let mut prev = vec![0i64; dim];
    let mut out = Vec::new();
    for group in vals.chunks_exact(dim) {
        for (coord, &delta) in prev.iter_mut().zip(group) {
            *coord = add_i64(*coord, scale_i64(delta, q)?)?;
        }
        out.push(prev.clone());
    }
    Ok(out)
}

fn dec_field(r: &mut R, f: &str) -> Result<Value, ReadError> {
    match f {
        "h4" => hexv(r.raw(4)?),
        "bytes" => {
            let n = r.size()?;
            hexv(r.raw(n)?)
        }
        "kv" => {
            let n = r.size()?;
            let mut out = Vec::new();
            for _ in 0..n {
                let k = r.u()?;
                let v = if k & 1 == 1 {
                    Value::String(tstr(r)?)
                } else {
                    jn(r.s()?)
                };
                out.push(json!([nu(k), v]));
            }
            Ok(Value::Array(out))
        }
        "rows" => {
            let n = r.size()?;
            let mut out = Vec::new();
            for _ in 0..n {
                out.push(dec_field(r, "kv")?);
            }
            Ok(Value::Array(out))
        }
        "slist" => {
            let vals = dec_deltas(r)?;
            points_value(deltas_to_pts(&vals, 1, 1)?, 1)
        }
        "SER" => {
            let n = r.size()?;
            let mut out = Vec::new();
            for _ in 0..n {
                let name = tstr(r)?;
                out.push(json!([name, dec_field(r, "slist")?]));
            }
            Ok(Value::Array(out))
        }
        "PL" => {
            if r.p >= r.end {
                return Err(ReadError("short PL".into()));
            }
            if r.b.get(r.p) == Some(&0) {
                r.u8()?;
                return Ok(json!([]));
            }
            let mut pen = Pen::new();
            let g = dec_chain(r, &mut pen, L_PT)?;
            g.iter().map(|grp| required_index(grp, 0).map(|&(x, y)| pt(x, y))).collect::<Result<Vec<_>, _>>().map(Value::Array)
        }
        "P3L" => {
            let n = r.u()?;
            if n == 0 {
                return Ok(json!([]));
            }
            let vals = dec_deltas(r)?;
            points_value(deltas_to_pts(&vals, 3, 1)?, 3)
        }
        "P3LL" => {
            let n = r.size()?;
            let mut out = Vec::new();
            for _ in 0..n {
                out.push(dec_field(r, "P3L")?);
            }
            Ok(Value::Array(out))
        }
        "FL" => {
            let n = r.size()?;
            let mut prev = 0i64;
            let mut out = Vec::new();
            for _ in 0..n {
                let k = r.size()?;
                let mut face = Vec::new();
                for _ in 0..k {
                    prev = add_i64(prev, r.s()?)?;
                    face.push(jn(prev));
                }
                out.push(Value::Array(face));
            }
            Ok(Value::Array(out))
        }
        "GL" => {
            let q = r.u8()?;
            let vals = dec_deltas(r)?;
            let scale = coordinate_scale(u32::from(q))?;
            let pts = deltas_to_pts(&vals, 2, scale)?;
            Ok(json!([
                q,
                points_value(pts, 2)?
            ]))
        }
        _ => Err(ReadError(format!("bad field {f}"))),
    }
}

#[derive(Default)]
pub(crate) struct SkippedOps {
    wire_ops: usize,
    style_rows: u64,
    style_notices: std::collections::BTreeSet<String>,
    count: usize,
    sample: Vec<u8>,
}

impl SkippedOps {
    fn push(&mut self, opcode: u8) {
        self.count = self.count.saturating_add(1);
        if self.sample.len() < 12 {
            self.sample.push(opcode);
        }
    }
}

fn field_one(r: &mut R, pen: &mut Pen, f: &str, version: u8, skipped: &mut SkippedOps, table_work: &mut usize) -> Result<Value, ReadError> {
    match f {
        "u" => Ok(nu(r.u()?)),
        "s" => Ok(jn(r.s()?)),
        "b" => Ok(jn(r.u8()? as i64)),
        "str" => Ok(Value::String(tstr(r)?)),
        "P" => {
            let x = add_i64(pen.x, r.s()?)?;
            let y = add_i64(pen.y, r.s()?)?;
            pen.x = x;
            pen.y = y;
            Ok(pt(x, y))
        }
        "C3" => single_dec(r, pen, L_C3),
        "Q2" => single_dec(r, pen, L_Q2),
        "S2" => single_dec(r, pen, L_S2),
        "L" => {
            let g = dec_chain(r, pen, L_PT)?;
            g.iter().map(|grp| required_index(grp, 0).map(|&(x, y)| pt(x, y))).collect::<Result<Vec<_>, _>>().map(Value::Array)
        }
        "LC3" => Ok(groups_to_pts(&dec_chain(r, pen, L_C3)?)),
        "LQ2" => Ok(groups_to_pts(&dec_chain(r, pen, L_Q2)?)),
        "LS2" => Ok(groups_to_pts(&dec_chain(r, pen, L_S2)?)),
        "ulist" => {
            let n = r.size()?;
            let mut o = Vec::new();
            for _ in 0..n {
                o.push(nu(r.u()?));
            }
            Ok(Value::Array(o))
        }
        "stops" => {
            let n = r.size()?;
            let mut o = Vec::new();
            for _ in 0..n {
                o.push(json!([r.u8()?, nu(r.u()?)]));
            }
            Ok(Value::Array(o))
        }
        "TBL" => {
            let flags = r.u8()? as i64;
            let ncols = usize::try_from(r.u()?).map_err(|_| ReadError(TABLE_ERR.into()))?;
            let nrows = usize::try_from(r.u()?).map_err(|_| ReadError(TABLE_ERR.into()))?;
            let rowh = nu(r.u()?);
            charge_table_work(table_work, ncols, nrows)?;
            let mut colw = Vec::new();
            for _ in 0..ncols {
                colw.push(nu(r.u()?));
            }
            let mut cells = Vec::new();
            for _ in 0..nrows {
                let mut row = Vec::new();
                for _ in 0..ncols {
                    let h = r.u()?;
                    if h & 1 == 1 {
                        row.push(json!(["F", nu(h >> 1)]));
                    } else {
                        let raw = r.raw(usize::try_from(h >> 1).map_err(|_| ReadError("length or count does not fit".into()))?)?;
                        let s = received_utf8(raw)?;
                        row.push(Value::String(s));
                    }
                }
                cells.push(Value::Array(row));
            }
            Ok(json!([flags, colw, rowh, cells]))
        }
        "ops" => {
            let n = r.size()?;
            let body = r.raw(n)?;
            let nested = decode_ops(&mut R::new(body), body.len(), version, skipped, table_work)?;
            Ok(Value::Array(nested))
        }
        "NOTES" => {
            let n = r.size()?;
            let mut pv: i64 = 100;
            let mut ns = Vec::new();
            for _ in 0..n {
                let dt = nu(r.u()?);
                let nb = r.u8()?;
                if nb & 0x80 != 0 {
                    pv = r.u8()? as i64;
                }
                ns.push(json!([dt, nb & 0x7f, pv, nu(r.u()?)]));
            }
            Ok(Value::Array(ns))
        }
        "keys" => {
            let n = r.size()?;
            let mut pt = 0i64;
            let mut pv = 0i64;
            let mut ks = Vec::new();
            for _ in 0..n {
                pt = add_i64(pt, unsigned_i64(r.u()?)?)?;
                pv = add_i64(pv, r.s()?)?;
                ks.push(json!([pt, pv]));
            }
            Ok(Value::Array(ks))
        }
        _ => dec_field(r, f),
    }
}

pub(crate) fn known_code(code: u8) -> Option<(&'static str, &'static [&'static str])> {
    Some(match code {
        0x00 => ("NOP", &[]),
        0x01 => ("END", &[]),
        0x03 => ("REQLIB", &["u", "u", "h4"]),
        0x04 => ("LAYER", &["b", "b", "str"]),
        0x0E => ("XOP", &["u", "bytes"]),
        0x0F => ("XOPM", &["u", "bytes"]),
        0x10 => ("FILL", &["u"]),
        0x11 => ("STROKE", &["u"]),
        0x12 => ("WIDTH", &["u"]),
        0x13 => ("FONT", &["u"]),
        0x14 => ("TSIZE", &["u"]),
        0x15 => ("TALIGN", &["b"]),
        0x16 => ("TCOLOR", &["u"]),
        0x17 => ("CAPJOIN", &["b"]),
        0x18 => ("DASH", &["ulist"]),
        0x19 => ("SHIFT", &["u"]),
        0x1A => ("ALPHA", &["b"]),
        0x1B => ("MARKERS", &["b", "b", "u"]),
        0x1C => ("DASHOFF", &["u"]),
        0x20 => ("COLOR", &["u", "b", "b", "b"]),
        0x21 => ("COLORA", &["u", "b", "b", "b", "b"]),
        0x22 => ("LINGRAD", &["u", "s", "s", "s", "s", "stops"]),
        0x23 => ("RADGRAD", &["u", "s", "s", "u", "stops"]),
        0x24 => ("HATCH", &["u", "b", "u", "u", "u", "u"]),
        0x25 => ("PATTERN", &["u", "u", "u", "ops"]),
        0x30 => ("MOVE", &["P"]),
        0x31 => ("LINE", &["P"]),
        0x32 => ("POLYLINE", &["L"]),
        0x33 => ("POLYGON", &["L"]),
        0x34 => ("RECT", &["P", "u", "u"]),
        0x35 => ("RRECT", &["P", "u", "u", "u"]),
        0x36 => ("CIRCLE", &["P", "u"]),
        0x37 => ("ELLIPSE", &["P", "u", "u"]),
        0x38 => ("ARC", &["P", "u", "s", "s"]),
        0x39 => ("PIE", &["P", "u", "s", "s"]),
        0x3A => ("CLIP", &["b"]),
        0x3B => ("CLIPRECT", &["P", "u", "u"]),
        0x40 => ("P_MOVE", &["P"]),
        0x41 => ("P_LINE", &["P"]),
        0x42 => ("P_LINES", &["L"]),
        0x43 => ("P_CUBIC", &["C3"]),
        0x44 => ("P_CUBICS", &["LC3"]),
        0x45 => ("P_SCUBIC", &["S2"]),
        0x46 => ("P_SCUBICS", &["LS2"]),
        0x47 => ("P_QUAD", &["Q2"]),
        0x48 => ("P_QUADS", &["LQ2"]),
        0x49 => ("P_TQUAD", &["P"]),
        0x4A => ("P_TQUADS", &["L"]),
        0x4B => ("P_CATMULL", &["L"]),
        0x4C => ("P_CATMULL_CL", &["L"]),
        0x4D => ("P_BSPLINE", &["L"]),
        0x4E => ("P_BSPLINE_CL", &["L"]),
        0x4F => ("P_CLOSE", &[]),
        0x50 => ("P_END", &["b"]),
        0x60 => ("TEXT", &["P", "str"]),
        0x61 => ("FIELD", &["P", "u"]),
        0x62 => ("TABLE", &["P", "TBL"]),
        0x63 => ("TEXTPATH", &["b", "s", "str"]),
        0x64 => ("QR", &["P", "u", "b", "str"]),
        0x65 => ("CHART", &["P", "u", "u", "u", "b"]),
        0x66 => ("MAPVIEW", &["P", "u", "u", "s", "s", "s", "s", "b", "b"]),
        0x67 => ("GEOPATH", &["b", "GL"]),
        0x68 => ("GEOMARK", &["s", "s", "u", "str"]),
        0x69 => ("GROUNDTRACK", &["u", "u", "u", "u"]),
        0x6A => ("SCHEM", &["!"]),
        0x70 => ("PUSH", &[]),
        0x71 => ("POP", &[]),
        0x72 => ("TRANSLATE", &["s", "s"]),
        0x73 => ("SCALE", &["s", "s"]),
        0x74 => ("ROTATE", &["s"]),
        0x75 => ("MATRIX", &["s", "s", "s", "s", "s", "s"]),
        0x78 => ("SYMDEF", &["u", "ops"]),
        0x79 => ("USE", &["u", "P", "u"]),
        0x7A => ("REPEAT", &["u", "s", "s", "s", "ops"]),
        0x80 => ("OBJ", &["u", "P"]),
        0x81 => ("OBJ_END", &[]),
        0x82 => ("TIMELINE", &["u", "b", "b"]),
        0x83 => ("TRACK", &["u", "b", "b", "keys"]),
        0x84 => ("MORPH", &["!"]),
        0x85 => ("PMORPH", &["!"]),
        0x90 => ("TEMPO", &["u"]),
        0x91 => ("TPQ", &["u"]),
        0x92 => ("PROGRAM", &["b", "u"]),
        0x93 => ("NOTES", &["b", "NOTES"]),
        0x94 => ("CW", &["u", "u", "u", "b", "str"]),
        0x95 => ("TONE", &["u", "u", "u", "b", "b"]),
        0x96 => ("CHIRP", &["u", "u", "u", "u", "b"]),
        0x97 => ("WAIT", &["u"]),
        0x98 => ("START", &["u"]),
        0x99 => ("START_KEY", &["u", "b", "u"]),
        0x9A => ("VOLUME", &["b"]),
        0x9B => ("PATDEF", &["u", "b", "NOTES"]),
        0x9C => ("PLAY", &["u", "u", "u", "u"]),
        0xA0 => ("META", &["kv"]),
        0xA1 => ("GEO", &["u", "s", "s", "kv"]),
        0xA2 => ("GRID", &["u", "b"]),
        0xA3 => ("APRS", &["s", "s", "b", "b", "kv"]),
        0xA4 => ("VCARD", &["kv"]),
        0xA5 => ("QSO", &["kv"]),
        0xA6 => ("SCHED", &["u", "u", "rows"]),
        0xA7 => ("DATASET", &["u", "kv", "SER"]),
        0xA8 => ("ORBIT", &["u", "u", "u", "u", "u", "u", "u", "u", "u", "u", "s", "s", "s", "s", "s", "u", "str", "str"]),
        0xA9 => ("HASH", &["b", "u", "bytes"]),
        0xAA => ("SIG", &["b", "str", "bytes", "bytes"]),
        0xAB => ("WPT", &["!"]),
        0xAC => ("ROUTE", &["!"]),
        0xAD => ("GTRACK", &["!"]),
        0xAE => ("AREA", &["!"]),
        0xB0 => ("MOPT", &["!"]),
        0xB1 => ("MWPT", &["!"]),
        0xB2 => ("MROUTE", &["!"]),
        0xB3 => ("MTRACK", &["!"]),
        0xB4 => ("MAREA", &["!"]),
        0xB5 => ("MRINGS", &["!"]),
        0xB6 => ("MLINE", &["!"]),
        0xB7 => ("MRAY", &["!"]),
        0xB8 => ("MGRID", &["!"]),
        0xB9 => ("MSCALE", &["!"]),
        0xBA => ("MNORTH", &["!"]),
        0xBB => ("MLEGEND", &["!"]),
        0xBC => ("MCOORD", &["!"]),
        0xBD => ("MTEXT", &["!"]),
        0xBE => ("MDECL", &["!"]),
        0xBF => ("MLAYER", &["!"]),
        0xC0 => ("M3_LATHE", &["u", "u", "b", "u", "PL"]),
        0xC1 => ("M3_EXTRUDE", &["u", "u", "b", "u", "PL"]),
        0xC2 => ("M3_MESH", &["u", "u", "P3L", "FL"]),
        0xC3 => ("M3_WIRE", &["u", "u", "u", "P3LL"]),
        0xC4 => ("M3_PLACE", &["u", "u", "s", "s", "s", "s", "s", "s", "u", "u", "u"]),
        0xC5 => ("M3_REPEAT", &["u", "u", "u", "s", "s", "s", "s", "s", "s", "u"]),
        0xC6 => ("M3_CAMERA", &["s", "s", "u", "b"]),
        0xC7 => ("M3_LIGHT", &["s", "s", "b"]),
        0xC8 => ("M3_DRAW", &["u", "P", "u", "b"]),
        0xD0 => ("LINK", &["P", "u", "u", "b", "str"]),
        0xD1 => ("IMAGE", &["P", "u", "u", "b", "bytes"]),
        c if (0xF0..=0xFF).contains(&c) => return Some((priv_name(c), &["bytes"])),
        _ => return None,
    })
}

fn priv_name(c: u8) -> &'static str {
    match c {
        0xF0 => "PRIV_F0",
        0xF1 => "PRIV_F1",
        0xF2 => "PRIV_F2",
        0xF3 => "PRIV_F3",
        0xF4 => "PRIV_F4",
        0xF5 => "PRIV_F5",
        0xF6 => "PRIV_F6",
        0xF7 => "PRIV_F7",
        0xF8 => "PRIV_F8",
        0xF9 => "PRIV_F9",
        0xFA => "PRIV_FA",
        0xFB => "PRIV_FB",
        0xFC => "PRIV_FC",
        0xFD => "PRIV_FD",
        0xFE => "PRIV_FE",
        0xFF => "PRIV_FF",
        _ => "PRIV_XX",
    }
}

fn is_op_name(s: &str) -> bool {
    // used only to recognise nested op lists; every real op name is in the table
    matches!(
        s,
        "NOP" | "END" | "REQLIB" | "LAYER" | "XOP" | "XOPM" | "FILL" | "STROKE" | "WIDTH" | "FONT"
            | "TSIZE" | "TALIGN" | "TCOLOR" | "CAPJOIN" | "DASH" | "SHIFT" | "ALPHA" | "MARKERS"
            | "SSTYLE" | "LSTYLE" | "DASHOFF" | "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "CONIC" | "PFX" | "HATCH" | "PATTERN" | "TEXTURE" | "MOVE"
            | "LINE" | "POLYLINE" | "POLYGON" | "RECT" | "RRECT" | "CIRCLE" | "ELLIPSE" | "ARC"
            | "PIE" | "CLIP" | "CLIPRECT" | "P_MOVE" | "P_LINE" | "P_LINES" | "P_CUBIC" | "P_CUBICS"
            | "P_SCUBIC" | "P_SCUBICS" | "P_QUAD" | "P_QUADS" | "P_TQUAD" | "P_TQUADS" | "P_CATMULL"
            | "P_CATMULL_CL" | "P_BSPLINE" | "P_BSPLINE_CL" | "P_CLOSE" | "P_END" | "TEXT" | "FIELD"
            | "TABLE" | "TEXTPATH" | "QR" | "CHART" | "MAPVIEW" | "GEOPATH" | "GEOMARK" | "GROUNDTRACK"
            | "SCHEM" | "PUSH" | "POP" | "TRANSLATE" | "SCALE" | "ROTATE" | "MATRIX" | "SYMDEF" | "USE"
            | "REPEAT" | "OBJ" | "OBJ_END" | "TIMELINE" | "TRACK" | "MORPH" | "PMORPH" | "TEMPO" | "TPQ" | "PROGRAM"
            | "NOTES" | "CW" | "TONE" | "CHIRP" | "WAIT" | "START" | "START_KEY" | "VOLUME" | "PATDEF"
            | "PLAY" | "META" | "GEO" | "GRID" | "APRS" | "VCARD" | "QSO" | "SCHED" | "DATASET"
            | "ORBIT" | "HASH" | "SIG" | "WPT" | "ROUTE" | "GTRACK" | "AREA" | "MOPT" | "MWPT"
            | "MROUTE" | "MTRACK" | "MAREA" | "MRINGS" | "MLINE" | "MRAY" | "MGRID" | "MSCALE"
            | "MNORTH" | "MLEGEND" | "MCOORD" | "MTEXT" | "MDECL" | "MLAYER" | "M3_LATHE"
            | "M3_EXTRUDE" | "M3_MESH" | "M3_WIRE" | "M3_PLACE" | "M3_REPEAT" | "M3_CAMERA"
            | "M3_LIGHT" | "M3_DRAW" | "LINK" | "IMAGE"
    ) || s.starts_with("PRIV_")
}

fn rprec(r: &mut R) -> Result<Value, ReadError> {
    let b = r.u8()?;
    let datum = if b & 64 != 0 { r.u()? } else { 0 };
    Ok(json!({ "$prec": [b & 3, (b >> 2) & 3, (b >> 4) & 3, datum] }))
}

fn utm(v: i64, tl: u32) -> Result<i64, ReadError> {
    let scale = 10i64.checked_pow(tl).ok_or_else(|| ReadError(ARITH_ERR.into()))?;
    add_i64(v, scale_i64(TIME_EPOCH, scale)?)
}

fn simple(r: &mut R, spec: &[&str]) -> Result<Vec<Value>, ReadError> {
    let mut out = Vec::with_capacity(crate::read::cap(spec.len()));
    for k in spec {
        out.push(match *k {
            "u" => nu(r.u()?),
            "s" => jn(r.s()?),
            "b" => jn(r.u8()? as i64),
            "str" => Value::String(tstr(r)?),
            _ => return Err(ReadError("simple".into())),
        });
    }
    Ok(out)
}

fn simple_p(r: &mut R, spec: &[&str], flag_idx: usize) -> Result<Vec<Value>, ReadError> {
    let mut out = Vec::with_capacity(crate::read::cap(spec.len().saturating_add(1)));
    let mut pr = None;
    for (i, k) in spec.iter().enumerate() {
        let mut v = match *k {
            "u" => {
                out.push(nu(r.u()?));
                continue;
            }
            "s" => r.s()?,
            "b" => r.u8()? as i64,
            "str" => {
                out.push(Value::String(tstr(r)?));
                continue;
            }
            _ => return Err(ReadError("simple_p".into())),
        };
        if i == flag_idx && v & 128 != 0 {
            v &= 127;
            pr = Some(rprec(r)?);
        }
        out.push(jn(v));
    }
    if let Some(p) = pr {
        out.push(p);
    }
    Ok(out)
}

fn dec_wpt(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let wid = nu(r.u()?);
    let fl = r.u8()?;
    let pr = if fl & 128 != 0 { Some(rprec(r)?) } else { None };
    let tl = pr.as_ref().and_then(|p| p.get("$prec")?.get(2)?.as_u64()).unwrap_or(0);
    let tl = u32::try_from(tl).map_err(|_| ReadError("time precision does not fit".into()))?;
    let lat = jn(r.s()?);
    let lon = jn(r.s()?);
    let ele = if fl & 1 != 0 { jn(r.s()?) } else { Value::Null };
    let tm = if fl & 2 != 0 { jn(utm(r.s()?, tl)?) } else { Value::Null };
    let sym = nu(r.u()?);
    let name = Value::String(tstr(r)?);
    let cmt = if fl & 4 != 0 { Value::String(tstr(r)?) } else { Value::String(String::new()) };
    let mut o = vec![wid, lat, lon, ele, tm, sym, name, cmt];
    if let Some(p) = pr {
        o.push(p);
    }
    Ok(o)
}

fn dec_route(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let rid = nu(r.u()?);
    let name = Value::String(tstr(r)?);
    let mut flags = r.u8()?;
    let pr = if flags & 128 != 0 { Some(rprec(r)?) } else { None };
    flags &= 127;
    let n = r.size()?;
    let mut pla = 0i64;
    let mut plo = 0i64;
    let mut items = Vec::new();
    for _ in 0..n {
        let v = r.u()?;
        if v & 1 == 1 {
            items.push(json!(["w", nu(v >> 1)]));
        } else {
            pla = add_i64(pla, r.s()?)?;
            plo = add_i64(plo, r.s()?)?;
            items.push(json!(["p", pla, plo]));
        }
    }
    let mut o = vec![rid, name, jn(flags as i64), Value::Array(items)];
    if let Some(p) = pr {
        o.push(p);
    }
    Ok(o)
}

fn dec_series(r: &mut R, n: usize) -> Result<Vec<i64>, ReadError> {
    let mut out = Vec::new();
    while out.len() < n {
        out.extend(dec_deltas(r)?);
    }
    out.truncate(n);
    Ok(out)
}

fn dec_track(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let tid = nu(r.u()?);
    let name = Value::String(tstr(r)?);
    let fl = r.u8()?;
    let pr = if fl & 128 != 0 { Some(rprec(r)?) } else { None };
    let tl = pr.as_ref().and_then(|p| p.get("$prec")?.get(2)?.as_u64()).unwrap_or(0);
    let tl = u32::try_from(tl).map_err(|_| ReadError("time precision does not fit".into()))?;
    let has_e = fl & 1 != 0;
    let has_t = fl & 2 != 0;
    let regular = fl & 4 != 0;
    let dt0 = if regular { unsigned_i64(r.u()?)? } else { 0 };
    let ns = r.size()?;
    let mut segs = Vec::new();
    for _ in 0..ns {
        let n = r.size()?;
        if n == 0 {
            segs.push(json!([]));
            continue;
        }
        let mut la = r.s()?;
        let mut lo = r.s()?;
        let mut ele = if has_e { Some(r.s()?) } else { None };
        let mut tm = if has_t { Some(utm(r.s()?, tl)?) } else { None };
        let dla = dec_series(r, n.saturating_sub(1))?;
        let dlo = dec_series(r, n.saturating_sub(1))?;
        let dele = if has_e { Some(dec_series(r, n.saturating_sub(1))?) } else { None };
        let dtm = if has_t && !regular {
            Some(dec_series(r, n.saturating_sub(1))?)
        } else {
            None
        };
        let mut sg = Vec::new();
        sg.push(json!([
            la,
            lo,
            ele.map(jn).unwrap_or(Value::Null),
            tm.map(jn).unwrap_or(Value::Null)
        ]));
        for i in 0..n.saturating_sub(1) {
            la = add_i64(la, *required_index(&dla, i)?)?;
            lo = add_i64(lo, *required_index(&dlo, i)?)?;
            if let Some(ref d) = dele {
                ele = Some(add_i64(ele.unwrap_or(0), *required_index(d, i)?)?);
            }
            if let Some(ref d) = dtm {
                tm = Some(add_i64(tm.unwrap_or(0), *required_index(d, i)?)?);
            } else if has_t {
                tm = Some(add_i64(tm.unwrap_or(0), dt0)?);
            }
            sg.push(json!([
                la,
                lo,
                ele.map(jn).unwrap_or(Value::Null),
                tm.map(jn).unwrap_or(Value::Null)
            ]));
        }
        segs.push(Value::Array(sg));
    }
    let mut o = vec![tid, name, jn((fl & 3) as i64), Value::Array(segs)];
    if let Some(p) = pr {
        o.push(p);
    }
    Ok(o)
}

fn dec_area(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let aid = nu(r.u()?);
    let name = Value::String(tstr(r)?);
    let mut flags = r.u8()?;
    let pr = if flags & 128 != 0 { Some(rprec(r)?) } else { None };
    flags &= 127;
    let nr = r.size()?;
    let mut rings = Vec::new();
    for _ in 0..nr {
        let npts = r.size()?;
        if npts == 0 {
            rings.push(json!([]));
            continue;
        }
        let mut la = r.s()?;
        let mut lo = r.s()?;
        let dla = dec_series(r, npts.saturating_sub(1))?;
        let dlo = dec_series(r, npts.saturating_sub(1))?;
        let mut ring = vec![json!([la, lo])];
        for i in 0..npts.saturating_sub(1) {
            la = add_i64(la, *required_index(&dla, i)?)?;
            lo = add_i64(lo, *required_index(&dlo, i)?)?;
            ring.push(json!([la, lo]));
        }
        rings.push(Value::Array(ring));
    }
    let mut o = vec![aid, name, jn(flags as i64), Value::Array(rings)];
    if let Some(p) = pr {
        o.push(p);
    }
    Ok(o)
}

fn dec_mopt(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let flags = r.u8()?;
    let units = jn(r.u8()? as i64);
    let fmt = jn(r.u8()? as i64);
    if flags & 128 == 0 {
        return Ok(vec![jn(flags as i64), units, fmt]);
    }
    let ext = r.u8()?;
    let date = if ext & 4 != 0 { nu(r.u()?) } else { Value::Null };
    let datum = if ext & 8 != 0 { nu(r.u()?) } else { jn(0) };
    Ok(vec![jn((flags & 127) as i64), units, fmt, jn((ext & 3) as i64), date, datum])
}

fn dec_mdecl(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let corner = jn(r.u8()? as i64);
    let size = nu(r.u()?);
    let fl = r.u8()?;
    let mut o = vec![corner, size, jn(fl as i64)];
    if fl & 2 != 0 {
        o.push(nu(r.u()?));
    }
    Ok(o)
}

fn dec_mlayer(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let layer = jn(r.u8()? as i64);
    let fl = r.u8()?;
    let param = nu(r.u()?);
    let mut o = vec![layer, jn(fl as i64), param];
    if fl & 1 != 0 {
        o.push(json!([r.s()?, r.s()?, r.s()?, r.s()?]));
    }
    Ok(o)
}

fn dec_legend(r: &mut R) -> Result<Vec<Value>, ReadError> {
    let corner = jn(r.u8()? as i64);
    let nent = r.size()?;
    let mut entries = Vec::new();
    for _ in 0..nent {
        entries.push(json!([r.u8()?, nu(r.u()?), tstr(r)?]));
    }
    Ok(vec![corner, Value::Array(entries)])
}

pub(crate) fn dec_codec(name: &str, r: &mut R, table_work: &mut usize) -> Result<Vec<Value>, ReadError> {
    Ok(match name {
        "PFX" => {
            let slot = r.u()?;
            let flags = r.u8()?;
            if flags > 31 { return Err(ReadError("reserved PFX flags".into())); }
            let mut args = vec![json!(slot), json!(flags)];
            for bit in [1, 1, 2, 4, 8] {
                if flags & bit != 0 {
                    args.push(if bit < 4 { json!(r.s()?) } else { json!(r.u()?) });
                }
            }
            args
        }
        "LSTYLE" => crate::lstyle::decode_selection(r)?,
        "TEXTURE" => crate::texture::wire::decode(r)?,
        "SCHEM" => {
            let rest = r.raw(r.end.saturating_sub(r.p))?;
            crate::schem::validate(rest, table_work).map_err(|e| ReadError(format!("{SCHEM_ERR}: {}", e.0)))?;
            vec![hexv(rest)?]
        }
        "WPT" => dec_wpt(r)?,
        "ROUTE" => dec_route(r)?,
        "GTRACK" => dec_track(r)?,
        "AREA" => dec_area(r)?,
        "MOPT" => dec_mopt(r)?,
        "MWPT" => simple(r, &["u", "b", "u"])?,
        "MROUTE" => simple(r, &["u", "b"])?,
        "MTRACK" => simple(r, &["u", "b"])?,
        "MAREA" => simple(r, &["u", "b", "u", "u"])?,
        "MRINGS" => simple_p(r, &["s", "s", "u", "u", "b", "b"], 5)?,
        "MLINE" => simple_p(r, &["s", "s", "s", "s", "b", "str"], 4)?,
        "MRAY" => simple_p(r, &["s", "s", "u", "u", "b", "b", "str"], 5)?,
        "MGRID" => simple(r, &["b", "u", "b"])?,
        "MSCALE" => simple(r, &["b", "b"])?,
        "MNORTH" => simple(r, &["b", "u"])?,
        "MLEGEND" => dec_legend(r)?,
        "MCOORD" => simple_p(r, &["s", "s", "b", "b", "str"], 3)?,
        "MTEXT" => simple_p(r, &["s", "s", "b", "str"], 2)?,
        "MDECL" => dec_mdecl(r)?,
        "MLAYER" => dec_mlayer(r)?,
        "MORPH" => {
            let oid = nu(r.u()?);
            let kind = jn(r.u8()? as i64);
            let n = r.size()?;
            if n > 16 { return Err(ReadError("morph target count exceeds the limit".into())); }
            let mut targets = Vec::new();
            for _ in 0..n {
                let count = r.size()?;
                if count > 8192 { return Err(ReadError("morph point count exceeds the limit".into())); }
                let mut flat = Vec::new();
                for _ in 0..count { flat.push(jn(r.s()?)); }
                targets.push(Value::Array(flat));
            }
            vec![oid, kind, Value::Array(targets)]
        }
        "PMORPH" => {
            let oid = nu(r.u()?);
            let channel = jn((r.u8()? & 1) as i64);
            let n = r.size()?;
            if n > 16 { return Err(ReadError("paint morph target count exceeds the limit".into())); }
            let mut paints = Vec::new();
            for _ in 0..n { paints.push(nu(r.u()?)); }
            vec![oid, channel, Value::Array(paints)]
        }
        _ => return Err(ReadError(format!("no codec {name}"))),
    })
}

pub(crate) fn schematic_body(bytes: &[u8], table_work: &mut usize) -> Result<Vec<Value>, ReadError> {
    decode_ops(&mut R::new(bytes), bytes.len(), CORE_VERSION, &mut SkippedOps::default(), table_work)
}

fn decode_ops(r: &mut R, end: usize, version: u8, skipped: &mut SkippedOps, table_work: &mut usize) -> Result<Vec<Value>, ReadError> {
    read_ops(r, end, version, skipped, table_work, None)
}

pub(crate) fn read_ops(
    r: &mut R, end: usize, version: u8, skipped: &mut SkippedOps, table_work: &mut usize,
    count: Option<usize>,
) -> Result<Vec<Value>, ReadError> {
    // SPEC 21: bounded nesting, so a hostile chunk cannot overflow the stack.
    let depth = NEST.with(|d| d.get());
    if depth >= MAX_NEST_DEPTH {
        return Err(ReadError(format!("{NEST_ERR} {MAX_NEST_DEPTH} levels")));
    }
    NEST.with(|d| d.set(depth.saturating_add(1)));
    let _guard = NestGuard;
    let mut pen = Pen::new();
    let mut ops = Vec::new();
    let mut reader = OpReader { version, page: 0, skipped, table_work, header_palette: count.is_some() };
    // Every wire op consumes at least one byte, including a skipped codec.
    for _ in 0..count.unwrap_or(end.saturating_sub(r.p)) {
        if r.p >= end {
            if count.is_some() { return Err(ReadError("read past end".into())); }
            break;
        }
        reader.skipped.wire_ops = reader.skipped.wire_ops.saturating_add(1);
        reader.step(r, end, &mut pen, |op| ops.push(op))?;
    }
    Ok(ops)
}

type OpFields = &'static [&'static str];

// These grammar-2 records have no alpha equivalent in the generated crosswalk.
const NATIVE_OPS: &[(u8, &str, OpFields)] = &[
    (crate::texture::OPCODE, "TEXTURE", &["!"]),
    (0x27, "CONIC", &["u", "s", "s", "s", "stops"]),
    (0xda, "PFX", &["!"]),
    (crate::lstyle::ROW, "SSTYLE", &["!"]),
    (crate::lstyle::SELECT, "LSTYLE", &["!"]),
];

pub(crate) fn native_code_of(name: &str) -> Option<(u8, OpFields)> {
    NATIVE_OPS.iter().find(|(_, n, _)| *n == name).map(|&(code, _, fields)| (code, fields))
}

pub(crate) fn code_of(name: &str) -> Option<(u8, OpFields)> {
    use std::{collections::HashMap, sync::LazyLock};
    static BY_NAME: LazyLock<HashMap<&str, (u8, OpFields)>> = LazyLock::new(|| {
        (0..=u8::MAX).filter_map(|code| {
            known_code(code).map(|(name, fields)| (name, (code, fields)))
        }).collect()
    });
    BY_NAME.get(name).copied()
}

struct OpReader<'a> {
    header_palette: bool,
    version: u8,
    page: u64,
    skipped: &'a mut SkippedOps,
    table_work: &'a mut usize,
}

impl OpReader<'_> {
    fn step(&mut self, r: &mut R, end: usize, pen: &mut Pen, mut emit: impl FnMut(Value)) -> Result<(), ReadError> {
        let code = r.u8()?;
        let v02 = self.version == hdr02::GRAMMAR;
        let schema = if v02 {
            if code == v02_tables_ext::CLASS {
                self.page = r.u()?;
                return Ok(());
            }
            if let Some((_, names)) = code.checked_sub(0xe0).and_then(|i| v02_tables::FUSED.get(usize::from(i))) {
                // u8() charged the first opcode. Charge the rest as in the plain spelling.
                if !fuel::charge(names.len().saturating_sub(1)) {
                    return Err(ReadError(fuel::EXHAUSTED.into()));
                }
                for &name in *names {
                    let (_, fields) = code_of(name).ok_or_else(|| ReadError("unknown fused base op".into()))?;
                    emit(self.fields(r, pen, name, fields, self.page)?);
                }
                return Ok(());
            }
            let base = if code == v02_tables_ext::USEG { v02_tables_ext::USE } else { code };
            NATIVE_OPS.iter().find(|(c, _, _)| *c == code).map(|&(_, name, fields)| (name, fields))
                .or_else(|| v02_tables::ALPHA_OF_V02.get(usize::from(base)).and_then(|&c| u8::try_from(c).ok()).and_then(known_code))
        } else {
            known_code(code)
        };
        let Some((name, fields)) = schema else {
            let skippable = if v02 {
                (v02_tables::SKIPPABLE_LO..=v02_tables::SKIPPABLE_HI).contains(&code)
            } else {
                self.version > CORE_VERSION
            };
            if skippable {
                match r.size() {
                    Ok(nn) if nn <= end.saturating_sub(r.p) => { r.raw(nn)?; }
                    _ if self.header_palette => return Err(ReadError("invalid palette op length".into())),
                    _ => r.p = end,
                }
                self.skipped.push(code);
                return Ok(());
            }
            return Err(ReadError(format!("{UNKNOWN_OPCODE} 0x{code:02x} at {} (reserved; stream invalid)", r.p.saturating_sub(1))));
        };
        if fields == ["!"] {
            let nlen = r.size()?;
            if nlen > end.saturating_sub(r.p) {
                return Err(ReadError("op length overruns its chunk".into()));
            }
            let body = r.raw(nlen)?;
            let args = if name == "SSTYLE" {
                use crate::lstyle::{self, RowError};
                if self.skipped.style_rows >= lstyle::MAX_ROWS {
                    self.skipped.style_notices.insert(lstyle::ROW_LIMIT.into());
                    return Ok(());
                }
                self.skipped.style_rows = self.skipped.style_rows.saturating_add(1);
                match lstyle::decode_row(&mut R::new(body)) {
                    Ok(args) => Ok(args),
                    Err(RowError::Invalid(e)) => Err(e),
                    Err(RowError::Limit(notice)) => {
                        self.skipped.style_notices.insert(notice);
                        return Ok(());
                    }
                }
            } else if v02 && name == "SCHEM" {
                let alpha = crate::schem::decode_v2(body, self.table_work)
                    .map_err(|e| ReadError(format!("{SCHEM_ERR}: {e}")))?;
                Ok(vec![hexv(&alpha)?])
            } else {
                dec_codec(name, &mut R::new(body), self.table_work)
            };
            match args {
                Ok(args) => emit(op(name, args)),
                Err(e) if local_payload_error(&e) => return Err(e),
                Err(_) => self.skipped.push(code),
            }
        } else {
            let page = if v02 && code == v02_tables_ext::USEG { 0 } else { self.page };
            emit(self.fields(r, pen, name, fields, page)?);
        }
        Ok(())
    }

    fn fields(&mut self, r: &mut R, pen: &mut Pen, name: &str, fields: OpFields, page: u64) -> Result<Value, ReadError> {
        let mut args = Vec::with_capacity(crate::read::cap(fields.len()));
        for (index, f) in fields.iter().enumerate() {
            let arg = if self.version == hdr02::GRAMMAR && name == "USE" && index == 0 {
                let operand = r.u()?;
                let global = page.checked_mul(128).and_then(|base| base.checked_add(operand))
                    .ok_or_else(|| ReadError(ARITH_ERR.into()))?;
                if v02_tables_ext::unknown_wire_use_aliases(global) {
                    return Err(ReadError(format!("USE id {global} cannot be represented in the alpha IR without aliasing another symbol")));
                }
                Value::from(v02_tables_ext::alpha_use_id(global))
            } else {
                field_one(r, pen, f, self.version, self.skipped, self.table_work)?
            };
            args.push(arg);
        }
        if self.version == hdr02::GRAMMAR && name == "HATCH" && matches!(args.get(1).and_then(Value::as_u64), Some(7 | 8)) {
            args.push(json!(r.s()?));
        }
        if name == "TIMELINE"
            && args.first().and_then(Value::as_u64).and_then(timeline_ms).is_none()
        {
            return Err(ReadError(ARITH_ERR.into()));
        }
        if name == "SHIFT" {
            if let Some(s) = args.first().and_then(|v| v.as_u64()) {
                pen.shift = u32::try_from(s).map_err(|_| ReadError(ARITH_ERR.into()))?;
            }
        }
        Ok(op(name, args))
    }
}

/// Re-read a single operation under the new coordinate context before reusing its exact spelling.
pub(crate) struct EditorReader { skipped: SkippedOps, table: usize }
impl EditorReader {
    pub fn new() -> Self { Self { skipped: SkippedOps::default(), table: MAX_TABLE_WORK } }
    pub fn next(&mut self, r: &mut R, pen: &mut Pen) -> Result<Option<Value>, String> {
        let mut value = None;
        OpReader { header_palette: false, version: CORE_VERSION, page: 0, skipped: &mut self.skipped, table_work: &mut self.table }
            .step(r, r.end, pen, |op| value = Some(op)).map_err(|e| e.0)?;
        Ok(value)
    }
}

fn parse_payload(t: &str, p: &[u8], pass_zero: bool, version: u8, skipped: &mut SkippedOps, table_work: &mut usize) -> Result<Value, ReadError> {
    let mut r = R::new(p);
    let mut m = Map::new();
    m.insert("type".into(), Value::String(t.into()));
    let ops = match t {
        "H" => {
            let w = r.u()?;
            let h = r.u()?;
            let bg = r.u()?;
            m.insert("w".into(), nu(w));
            m.insert("h".into(), nu(h));
            m.insert("bg".into(), nu(bg));
            decode_ops(&mut r, p.len(), version, skipped, table_work)?
        }
        "D" => {
            m.insert("pass".into(), jn(if pass_zero { 0 } else { i64::from(r.u8()?) }));
            decode_ops(&mut r, p.len(), version, skipped, table_work)?
        }
        "T" => {
            // Bind fills to the received logical payload, before decoding can
            // normalize opcodes or accepted non-minimal integer encodings.
            if !fuel::charge(p.len()) { return Err(ReadError(fuel::EXHAUSTED.into())); }
            m.insert("tcrc".into(), nu(u64::from(crc16(p))));
            let tid = r.u()?;
            let w = r.u()?;
            let h = r.u()?;
            let bg = r.u()?;
            m.insert("tid".into(), nu(tid));
            m.insert("w".into(), nu(w));
            m.insert("h".into(), nu(h));
            m.insert("bg".into(), nu(bg));
            decode_ops(&mut r, p.len(), version, skipped, table_work)?
        }
        "S" | "A" | "u" | "r" => decode_ops(&mut r, p.len(), version, skipped, table_work)?,
        "G" => {
            m.insert("page".into(), nu(r.u()?));
            m.insert("title".into(), Value::String(tstr(&mut r)?));
            vec![]
        }
        "X" | "x" => {
            m.insert("ext_id".into(), nu(r.u()?));
            m.insert("data".into(), hexv(p.get(r.p..).ok_or_else(|| ReadError("invalid chunk payload".into()))?)?);
            vec![]
        }
        "F" => {
            m.insert("tid".into(), nu(r.u()?));
            let crc: [u8; 2] = r.raw(2)?.try_into().map_err(|_| ReadError("short checksum".into()))?;
            m.insert("tcrc".into(), jn(u16::from_be_bytes(crc) as i64));
            let n = r.size()?;
            let mut vals = Vec::new();
            for _ in 0..n {
                vals.push(Value::String(tstr(&mut r)?));
            }
            m.insert("values".into(), Value::Array(vals));
            vec![]
        }
        _ => {
            m.insert("ext_id".into(), jn(0));
            m.insert("data".into(), hexv(p)?);
            vec![]
        }
    };
    m.insert("ops".into(), Value::Array(ops));
    m.insert("cmode".into(), jn(0));
    Ok(Value::Object(m))
}

fn chunk_types(t: &str) -> bool {
    matches!(t, "H" | "D" | "S" | "T" | "F" | "A" | "G" | "X" | "u" | "r" | "x")
}

fn critical(t: &str) -> bool {
    t.chars().next().map(|c| c.is_ascii_uppercase()).unwrap_or(false)
}

const LIB_HASH2: &[(u64, &str, u64, &str)] = &[
    (1, "hershey-fonts", 1, "933d"),
    (2, "symbols", 1, "e9bc"),
    (3, "palette", 1, "93a2"),
    (4, "zstd-dict", 1, "3cdd"),
    (5, "schematic", 1, "8fc6"),
    (6, "stx", 1, "201c"),
    (7, "gm-synth", 1, "a4a0"),
    (8, "ne110-land", 1, "5654"),
    (9, "schematic-std", 1, "6745"),
    (10, "map-symbols", 1, "e76b"),
];

fn lib_info(id: u64) -> Option<(&'static str, u64, &'static str)> {
    if id == 17 { return Some(("line-art", 1, crate::lstyle::recipe::HASH.get(..4)?)); }
    LIB_HASH2.iter().find(|e| e.0 == id).map(|e| (e.1, e.2, e.3))
}

fn mismatch(id: u64, required: u64, local: Option<u64>) -> String {
    let name = lib_info(id).map(|i| i.0).unwrap_or("library");
    let name = if lib_info(id).is_some() { name } else { "library" };
    let label = if lib_info(id).is_none() { format!("library {id}") } else { name.to_string() };
    let have = match local {
        None => "not installed".to_string(),
        Some(v) => format!("v{v} installed"),
    };
    format!("Library mismatch: {label} v{required} required, {have}. Upgrade recommended.")
}

fn check_libs(libset: u64, libs: &Value) -> Vec<String> {
    let mut out = Vec::new();
    if libset == 0 {
        let arr = libs.as_array().map(Vec::as_slice).unwrap_or_default();
        for ent in arr {
            let Some([id, ver, hash]) = ent.as_array().map(Vec::as_slice) else { continue };
            let id = id.as_u64().unwrap_or(0);
            let ver = ver.as_u64().unwrap_or(0);
            let h = hash.get("$hex").and_then(Value::as_str).unwrap_or("");
            match lib_info(id) {
                None => out.push(mismatch(id, ver, None)),
                Some((name, local, hash2)) => {
                    if local == ver && hash2 == h {
                        continue;
                    }
                    if local == ver {
                        out.push(format!(
                            "Library mismatch: {name} v{ver} (sender hash differs from local v{local}). Upgrade recommended."
                        ));
                    } else {
                        out.push(mismatch(id, ver, Some(local)));
                    }
                }
            }
        }
    } else if libset != 1 {
        out.push(format!(
            "Library mismatch: library set {libset} required, set 1 installed. Upgrade recommended. Using local libraries."
        ));
    }
    out
}

fn find_xopm(ops: &Value) -> Option<u64> { find_xopm_in(ops.as_array()?) }

fn find_xopm_in(arr: &[Value]) -> Option<u64> {
    for opv in arr {
        let Some(a) = opv.as_array() else { continue };
        let Some(name) = a.first().and_then(|v| v.as_str()) else { continue };
        if name == "XOPM" {
            return a.get(1).and_then(|v| v.as_u64()).or(Some(0));
        }
        for arg in a.iter().skip(1) {
            if let Some(list) = arg.as_array() {
                if let Some(first) = list.first().and_then(|x| x.as_array()) {
                    if first.first().and_then(|s| s.as_str()).map(is_op_name).unwrap_or(false) {
                        if let Some(x) = find_xopm(arg) {
                            return Some(x);
                        }
                    }
                }
            }
        }
    }
    None
}

pub(crate) const DICT_V1: &[u8] = include_bytes!("../../../scribe/dict/scribe_std_4k.zdict");

// SPEC 21 resource limits (docs/adr/0009). The Python reference (scribe/scribe/format.py) uses the
// same constants, and every one is exercised by a vector in conformance/invalid/.
/// Chunks read from one stream; the rest is ignored with a notice.
pub(crate) const MAX_CHUNKS: usize = 16384;
/// One chunk inflates to at most min(1 MiB, max(64 KiB, 64 x its compressed size)).
const CHUNK_INFLATE_MAX: usize = 1 << 20;
const CHUNK_INFLATE_RATIO: usize = 64;
const CHUNK_INFLATE_FLOOR: usize = 64 * 1024;
/// All chunks of one stream together inflate to at most max(1 MiB, 64 x the stream length).
const STREAM_INFLATE_RATIO: usize = 64;
const STREAM_INFLATE_FLOOR: usize = 1 << 20;
/// Nested op bodies (SYMDEF, REPEAT, PATTERN, ...) inside one chunk.
pub const MAX_NEST_DEPTH: u32 = 32;
const NEST_ERR: &str = "op bodies nest deeper than";

thread_local! {
    static NEST: std::cell::Cell<u32> = const { std::cell::Cell::new(0) };
}

struct NestGuard;
impl Drop for NestGuard {
    fn drop(&mut self) {
        NEST.with(|d| d.set(d.get().saturating_sub(1)));
    }
}

fn chunk_inflate_cap(compressed_len: usize) -> usize {
    compressed_len.saturating_mul(CHUNK_INFLATE_RATIO).clamp(CHUNK_INFLATE_FLOOR, CHUNK_INFLATE_MAX)
}

pub(crate) fn stream_inflate_budget(stream_len: usize) -> usize {
    stream_len.saturating_mul(STREAM_INFLATE_RATIO).max(STREAM_INFLATE_FLOOR)
}

pub(crate) fn zstd_decode(data: &[u8], dict: Option<&[u8]>, budget: usize) -> Result<Vec<u8>, String> {
    // Spend the maximum attempted work before entering the library. In
    // particular a malformed frame cannot refund decompression work.
    let limit = chunk_inflate_cap(data.len());
    let stream_limited = budget < limit;
    let cap = budget.min(limit);
    let read_cap = cap.saturating_add(1);
    if !fuel::charge(data.len().saturating_add(read_cap)) {
        return Err(fuel::EXHAUSTED.into());
    }
    // Do not initialize an inflater with an unbounded frame window. Known
    // content lengths must also fit before the decoder does any block work.
    let (header, _) = ruzstd::frame::read_frame_header(data).map_err(|e| format!("{e:?}"))?;
    let cap64 = u64::try_from(cap).map_err(|_| "inflate cap does not fit".to_string())?;
    let window = header.header.window_size().map_err(|e| format!("{e:?}"))?;
    if window > 1_048_576 || header.header.frame_content_size() > cap64 {
        return Err("zstd expands past the receive limit (declared window or content size)".into());
    }
    let mut frame = ruzstd::FrameDecoder::new();
    if let Some(d) = dict {
        let dictionary = ruzstd::decoding::dictionary::Dictionary::decode_dict(d)
            .map_err(|e| format!("{e:?}"))?;
        frame.add_dict(dictionary).map_err(|e| format!("{e:?}"))?;
    }
    let mut dec = ruzstd::StreamingDecoder::new_with_decoder(std::io::Cursor::new(data), frame)
        .map_err(|e| format!("{e:?}"))?;
    let mut out = Vec::new();
    let read_cap = u64::try_from(read_cap).map_err(|_| fuel::EXHAUSTED.to_string())?;
    (&mut dec).take(read_cap).read_to_end(&mut out).map_err(|e| e.to_string())?;
    if out.len() > cap {
        if stream_limited {
            return Err(format!("the stream's decompression budget has {} KiB left and this chunk needs more", cap / 1024));
        }
        return Err(format!("it expands past the {} KiB limit for a chunk", cap / 1024));
    }
    if dec.get_ref().position() != data.len() as u64 {
        return Err("trailing bytes after zstd frame".into());
    }
    Ok(out)
}

struct Caps {
    name: &'static str,
    bit: u64,
    must: bool,
}

const CAPS: &[Caps] = &[
    Caps { name: "text", bit: 1, must: true },
    Caps { name: "template", bit: 2, must: true },
    Caps { name: "anim", bit: 4, must: true },
    Caps { name: "audio", bit: 8, must: false },
    Caps { name: "3d", bit: 16, must: true },
    Caps { name: "records", bit: 32, must: false },
    Caps { name: "geo", bit: 64, must: true },
    Caps { name: "raster", bit: 128, must: true },
    Caps { name: "interactive", bit: 256, must: false },
    Caps { name: "pages", bit: 512, must: true },
    Caps { name: "crypto", bit: 1024, must: false },
    Caps { name: "ext", bit: 2048, must: true },
    Caps { name: "schematic", bit: 4096, must: false },
    Caps { name: "dimensions", bit: 8192, must: false },
    Caps { name: "refs", bit: 16384, must: false },
];

/// Bits 0..14 are assigned. Bits 14..29 are ignorable by position (SPEC 3.1.1), so a
/// future advisory bit is not an "unknown capability" notice.
const ALL_CAPS: u64 = (1 << 15) - 1;
const IGNORABLE_CLASS: u64 = ((1 << 30) - 1) & !((1 << 14) - 1);

pub fn decode(data: &[u8], policy: Policy) -> Result<Doc, DecErr> {
    decode_with_options(data, policy, false)
}

/// Decode with an explicit migration policy. Ordinary callers still accept alpha.
pub fn decode_with_options(data: &[u8], policy: Policy, reject_alpha: bool) -> Result<Doc, DecErr> {
    if data.len() > fuel::MAX_INPUT_BYTES {
        return Err(DecErr::Damaged("input exceeds the SCRIBE receive limit".into()));
    }
    let _fuel = fuel::Scope::enter();
    let (form, body) = if data.first() == Some(&0x89) {
        let Some(stream) = data.strip_prefix(FILE_MAGIC) else {
            return Err(DecErr::Damaged(
                "damaged SCRIBE file magic (line endings or the high bit changed in transfer; send it as binary)".into(),
            ));
        };
        ("file", stream)
    } else {
        ("stream", data)
    };
    let mut r = R::new(body);
    let byte = r.u8().map_err(|e| DecErr::Damaged(e.0))?;
    let v02 = hdr02::is_v02(byte);
    if reject_alpha && byte == 1 { return Err(DecErr::Reject("old format (0.1)".into())); }
    // Keep the legacy version checks separate from the opcode grammar.
    let version = if v02 { CORE_VERSION } else { byte };
    let mut warn = Vec::new();
    let mut effective = policy;
    if version > CORE_VERSION {
        warn.push(format!(
            "Core version {version} (this decoder: {CORE_VERSION}). Some content may be missing. Upgrade recommended."
        ));
        effective = Policy::BestEffort;
    } else if version < CORE_VERSION {
        warn.push(format!("Core version {version} (this decoder: {CORE_VERSION})."));
    }
    let mut skipped_ops = SkippedOps::default();
    let mut table_work = MAX_TABLE_WORK;
    let mut libs = Vec::new();
    let header = hdr02::read_header(&mut r, byte, |id, ver, h| {
        if !fuel::charge(64) { return Err(ReadError(fuel::EXHAUSTED.into())); }
        libs.push(json!([id, ver, {"$hex":hex_encode(h)}]));
        Ok(())
    }, &mut skipped_ops, &mut table_work).map_err(|e| op_error(e, v02))?;
    let (caps, libset) = (header.caps, header.libset);
    let msg = if header.crc_error.is_some() { None } else if let Some(entries) = header.entries {
        let mut notices = Vec::new();
        let msg = hdr02::decode_message(entries, &mut notices).ok();
        if msg.is_some() { warn.extend(notices); }
        msg
    } else { None };
    if fuel::denied() { return Err(DecErr::Damaged(fuel::EXHAUSTED.into())); }
    let header_error = header.crc_error.or_else(|| {
        (header.entries.is_some() && msg.is_none()).then_some(hdr02::DAMAGED)
    });
    if let Some(error) = header_error { warn.push(error.into()); }
    let libs_v = Value::Array(libs);
    let missing = caps & !ALL_CAPS; // unknown bits handled below; known-but-we-support-all so missing known = 0
    let known_missing = caps & ALL_CAPS & !ALL_CAPS;
    let _ = known_missing;
    for c in CAPS {
        if caps & c.bit != 0 && false {
            // this decoder implements every v1 capability
            if c.must && effective == Policy::Reject {
                return Err(DecErr::Reject(format!("needs capability '{}'", c.name)));
            }
            warn.push(format!(
                "This receiver does not support {} content: it is skipped or drawn as a placeholder. Upgrade recommended.",
                c.name
            ));
        }
    }
    let unknown = caps & !ALL_CAPS & !IGNORABLE_CLASS;
    let _ = missing;
    if unknown != 0 {
        let msg = format!("unknown capability bits 0x{unknown:x}");
        if effective == Policy::Reject {
            return Err(DecErr::Reject(msg));
        }
        warn.push(msg);
    }
    let optional = caps & !ALL_CAPS & IGNORABLE_CLASS;
    if optional != 0 {
        warn.push(format!(
            "This message uses optional capability bits 0x{optional:x} that this receiver does not know: that content is skipped. Upgrade recommended."
        ));
    }
    warn.extend(check_libs(libset, &libs_v));
    if effective == Policy::Reject {
        if let Some(xm) = header.canvas.as_ref().and_then(|c| find_xopm(&c["ops"])) {
            return Err(DecErr::Reject(format!("unknown must-understand extension op {xm}")));
        }
    }
    let mut undec = Vec::new();
    let mut chunks = Vec::new();
    let mut seen = 0usize;
    let op_version = if v02 { hdr02::GRAMMAR } else { version };
    let mut complete_parse = version == CORE_VERSION && header_error.is_none();
    // Grammar 2 receipts are admitted too: the editor rewrites them by re-encoding the
    // whole document (document-session.mjs) instead of splicing alpha frames.
    let mut mixed_signature = false;
    let mut editor_framed = complete_parse;
    let mut inflate_left = stream_inflate_budget(body.len());
    while r.more() {
        if !fuel::charge(1) {
            warn.push(fuel::EXHAUSTED.into());
            break;
        }
        seen = seen.saturating_add(1);
        if seen > MAX_CHUNKS {
            warn.push(format!("The stream has more than {MAX_CHUNKS} chunks; the rest is ignored."));
            break;
        }
        let start = r.p;
        let step = (|| -> Result<Option<Value>, DecErr> {
            let typ_b = r.u8().map_err(|e| DecErr::Damaged(e.0))?;
            let compressed = typ_b & 0x80 != 0;
            let t = (typ_b & 0x7f) as char;
            let pass_zero = v02 && t == 'D';
            let later_pass = v02 && t == 'L';
            let t = if later_pass { "D".into() } else { t.to_string() };
            let nlen = r.size().map_err(|e| DecErr::Damaged(e.0))?;
            let mut payload = std::borrow::Cow::Borrowed(r.raw(nlen).map_err(|e| DecErr::Damaged(e.0))?);
            if !header.nocrc {
                let covered = body.get(start..r.p)
                    .ok_or_else(|| DecErr::Damaged("invalid frame boundary".into()))?;
                let crc_b = r.raw(2).map_err(|e| DecErr::Damaged(e.0))?;
                if !fuel::charge(covered.len()) {
                    return Err(DecErr::Damaged(fuel::EXHAUSTED.into()));
                }
                if crc_b != crc16(covered).to_be_bytes() { return Ok(None); }
            }
            let mut cmode = 0u64;
            let mut dver = 0u64;
            if compressed {
                let mut pr = R::new(&payload);
                cmode = pr.u().map_err(|e| DecErr::Damaged(e.0))?;
                if cmode == 2 {
                    dver = pr.u().map_err(|e| DecErr::Damaged(e.0))?;
                }
                let frame = payload.get(pr.p..).ok_or_else(|| DecErr::Damaged("invalid compressed body".into()))?;
                match cmode {
                    1 => match zstd_decode(frame, None, inflate_left) {
                        Ok(p) => {
                            inflate_left = inflate_left.checked_sub(p.len())
                                .ok_or_else(|| DecErr::Damaged("inflate budget exceeded".into()))?;
                            payload = std::borrow::Cow::Owned(p)
                        }
                        Err(_) if fuel::denied() => return Err(DecErr::Damaged(fuel::EXHAUSTED.into())),
                        Err(e) => {
                            let reason = format!("Chunk '{t}' could not be decompressed (cmode {cmode}): {e}");
                            undec.push(json!([t, reason.clone()]));
                            warn.push(reason);
                            return Ok(None);
                        }
                    },
                    2 => {
                        if dver != 1 {
                            let have = Some(1u64);
                            let reason = format!(
                                "{} Chunk '{t}' is undecodable without that dictionary.",
                                mismatch(4, dver, have)
                            );
                            undec.push(json!([t, reason.clone()]));
                            warn.push(reason);
                            return Ok(None);
                        }
                        match zstd_decode(frame, Some(DICT_V1), inflate_left) {
                            Ok(p) => {
                                inflate_left = inflate_left.checked_sub(p.len())
                                .ok_or_else(|| DecErr::Damaged("inflate budget exceeded".into()))?;
                                payload = std::borrow::Cow::Owned(p)
                            }
                            Err(_) if fuel::denied() => return Err(DecErr::Damaged(fuel::EXHAUSTED.into())),
                            Err(e) => {
                                let reason = format!("Chunk '{t}' could not be decompressed (cmode {cmode}): {e}");
                                undec.push(json!([t, reason.clone()]));
                                warn.push(reason);
                                return Ok(None);
                            }
                        }
                    }
                    _ => {
                        let reason = format!("Chunk '{t}' could not be decompressed (cmode {cmode}): unknown cmode {cmode}");
                        undec.push(json!([t, reason.clone()]));
                        warn.push(reason);
                        return Ok(None);
                    }
                }
            }
            if (v02 && t == "H") || (later_pass && payload.first().copied().unwrap_or(0) == 0) {
                return Err(DecErr::Reject("invalid grammar-2 chunk".into()));
            }
            if !chunk_types(&t) && critical(&t) && effective == Policy::Reject {
                return Err(DecErr::Reject(format!("unknown must-understand chunk type '{t}'")));
            }
            let wire_ops_before = skipped_ops.wire_ops;
            let parsed = parse_payload(&t, &payload, pass_zero, op_version, &mut skipped_ops, &mut table_work);
            // A denied debit ends the stream even inside a skippable field.
            // Successfully spending the last unit still commits this chunk.
            if fuel::denied() {
                return Err(DecErr::Damaged(fuel::EXHAUSTED.into()));
            }
            let mut c = match parsed {
                Ok(c) => c,
                // SPEC 21: the chunk is framed correctly, so only it is lost (as in the Python reference)
                Err(e) if local_payload_error(&e) => {
                    let reason = format!("Chunk '{t}' could not be decoded: {}", e.0);
                    undec.push(json!([t, reason.clone()]));
                    warn.push(reason);
                    return Ok(None);
                }
                Err(e) => return Err(op_error(e, v02)),
            };
            if effective == Policy::Reject {
                if let Some(xm) = c.get("ops").and_then(find_xopm) {
                    return Err(DecErr::Reject(format!("unknown must-understand extension op {xm}")));
                }
                if t == "X" {
                    let id = c.get("ext_id").and_then(Value::as_u64).unwrap_or(0);
                    return Err(DecErr::Reject(format!("unknown must-understand extension chunk {id}")));
                }
            }
            if let Some(ops) = c.get("ops").and_then(Value::as_array).filter(|_| t == "r") {
                let signatures = ops.iter().filter(|op| op[0] == "SIG").count();
                if signatures != 0 {
                    // CLASS and skipped operations also occupy unsigned wire bytes.
                    mixed_signature = skipped_ops.wire_ops.saturating_sub(wire_ops_before) != signatures;
                }
            }
            if let Some(obj) = c.as_object_mut() {
                obj.insert("cmode".into(), nu(cmode));
                if dver != 0 {
                    obj.insert("dict_version".into(), nu(dver));
                }
            }
            Ok(Some(c))
        })();
        match step {
            Err(DecErr::Reject(s)) => return Err(DecErr::Reject(s)),
            Err(DecErr::Damaged(s)) if s == fuel::EXHAUSTED => {
                warn.push(s);
                editor_framed = false;
                complete_parse = false;
                break;
            }
            Err(_) => { editor_framed = false; complete_parse = false; break; }
            Ok(Some(c)) => chunks.push(c),
            Ok(None) => complete_parse = false,
        }
    }
    editor_framed &= !r.more() && undec.is_empty();
    // A grammar-2 edit re-encodes the whole document, which would drop skipped unknown ops.
    if v02 && (skipped_ops.count != 0 || !skipped_ops.style_notices.is_empty()) {
        editor_framed = false;
    }
    complete_parse &= !r.more() && unknown == 0 && optional == 0 && skipped_ops.count == 0 && skipped_ops.style_notices.is_empty();
    warn.extend(skipped_ops.style_notices);
    if skipped_ops.count != 0 {
        let mut codes = skipped_ops.sample.iter().map(|c| format!("0x{c:02x}")).collect::<Vec<_>>().join(", ");
        let extra = skipped_ops.count.saturating_sub(skipped_ops.sample.len());
        if extra != 0 {
            codes.push_str(&format!(", and {extra} more"));
        }
        warn.push(format!("Skipped {} unknown op(s) ({codes}) from a newer core version.", skipped_ops.count));
    }
    let mut value = json!({
        "form": form,
        "version": if v02 { hdr02::GRAMMAR } else { version },
        "caps": caps,
        "libset": libset,
        "libs": libs_v,
        "warnings": warn,
        "undecodable": undec,
        "reject": Value::Null,
        "chunks": chunks,
    });
    if let Some(fields) = value.as_object_mut().filter(|_| v02) {
        fields.insert("grammar".into(), json!(hdr02::GRAMMAR));
        fields.insert("nocrc".into(), json!(header.nocrc));
        fields.insert("lite".into(), json!(byte & hdr02::LITE != 0));
        if let Some(canvas) = header.canvas {
            fields.insert("canvas".into(), canvas);
        }
        if let Some(msg) = msg { fields.insert("msg".into(), msg); }
    }
    Ok(Doc { value, complete_parse, editor_framed, mixed_signature })
}

/// What `decode(..., policy="reject")` would raise, or null. Best-effort doc is separate.
pub fn reject_reason(data: &[u8]) -> Option<String> {
    match decode(data, Policy::Reject) {
        Err(DecErr::Reject(s)) => Some(s),
        _ => None,
    }
}

#[cfg(test)]
mod arithmetic_tests {
    use super::*;

    #[test]
    fn normal_text_and_opaque_metadata_are_admitted_before_materialization() {
        let _scope = fuel::Scope::enter();
        assert_eq!(received_utf8(b"Sample").unwrap(), "Sample");
        assert_eq!(hexv(&[3, 7]).unwrap()["$hex"], "0307");
        assert!(fuel::charge(fuel::remaining().saturating_sub(2)));
        assert_eq!(hexv(&[3, 7]).unwrap_err().0, fuel::EXHAUSTED);
    }

    #[test]
    fn shared_signed_arithmetic_boundaries() {
        let vectors = include_str!("../../../conformance/security/decode-arithmetic.tsv");
        for row in vectors.lines().filter(|line| !line.starts_with('#')) {
            let [op, a, b, expected]: [&str; 4] = row.split('\t').collect::<Vec<_>>().try_into().unwrap();
            let a = a.parse::<i64>().unwrap();
            let b = b.parse::<i64>().unwrap();
            let actual = match op {
                "add" => add_i64(a, b),
                "scale" => scale_i64(a, b),
                _ => panic!("unrecognized test operation"),
            };
            if expected == "out-of-range" {
                assert_eq!(actual.unwrap_err().0, ARITH_ERR);
            } else {
                assert_eq!(actual.unwrap(), expected.parse::<i64>().unwrap());
            }
        }
    }

    #[test]
    fn table_budget_counts_rows_columns_cells_and_does_not_reset() {
        let mut left = 13;
        charge_table_work(&mut left, 2, 3).unwrap();
        assert_eq!(left, 2);
        assert_eq!(charge_table_work(&mut left, 0, 2).unwrap_err().0, TABLE_SHAPE_ERR);
        assert_eq!(left, 2);
        charge_table_work(&mut left, 2, 0).unwrap();
        assert_eq!(left, 0);
        assert_eq!(charge_table_work(&mut left, usize::MAX, 2).unwrap_err().0, TABLE_ERR);
        assert_eq!(charge_table_work(&mut left, 1, 1).unwrap_err().0, TABLE_ERR);
        assert_eq!(left, 0);
    }
}


/// A complete transfer can have an identity while a reader lacks a chunk codec.
pub fn editable_receipt(bytes: &[u8]) -> bool {
    decode(bytes,Policy::Reject).is_ok_and(|d|d.editor_framed && d.value.get("reject").is_some_and(Value::is_null))
        && crate::refs::inspection_json(bytes,true).get("id4").is_some_and(Value::is_string)
}
