#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! SCRIBE encoder. Field layout follows `scribe/scribe/format.py` so a decoded
//! document re-encodes to the same bytes as the Python reference.

use crate::decode::{code_of, native_code_of, EditorReader, Pen};
use crate::read::{crc16, R};
use crate::{hdr02, stx, v02_tables, v02_tables_ext};
use serde_json::{json, Value};

const REQUIRES_GRAMMAR_2: &str = "opcode requires grammar 2";
const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";

/// Bound JSON traversals and copies, including native callers which already
/// hold a parsed value. Check depth before descending, without cloning.
#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn admit_author_value(value: &Value) -> Result<(), String> {
    fn visit(value: &Value, depth: usize) -> bool {
        if !crate::fuel::charge(1) { return false; }
        match value {
            Value::String(text) => crate::fuel::charge(text.len()),
            Value::Array(items) => depth.checked_sub(1)
                .is_some_and(|d| items.iter().all(|item| visit(item, d))),
            Value::Object(items) => depth.checked_sub(1)
                .is_some_and(|d| items.iter().all(|(key, item)| crate::fuel::charge(key.len()) && visit(item, d))),
            _ => true,
        }
    }
    if visit(value, 128) { Ok(()) } else { Err("authoring value exceeds work or nesting limit".into()) }
}

/// Parse local authoring JSON inside its own budget. The sum of the UTF-8
/// input lengths is admitted before parsing any argument. Parsed value walks
/// and nested operations share the same authoring ledger for this call.
pub fn with_authoring_json<const N: usize, T>(
    inputs: [&str; N],
    use_values: impl FnOnce([serde_json::Value; N]) -> Result<T, String>,
) -> Result<T, String> {
    with_authoring_json_at_limit(inputs, crate::fuel::MAX_INPUT_BYTES, use_values)
}

fn with_authoring_json_at_limit<const N: usize, T>(
    inputs: [&str; N],
    limit: usize,
    use_values: impl FnOnce([serde_json::Value; N]) -> Result<T, String>,
) -> Result<T, String> {
    let total = inputs.iter().try_fold(0usize, |sum, text| sum.checked_add(text.len()));
    let Some(total) = total.filter(|&n| n <= limit) else {
        return Err("authoring JSON exceeds SCRIBE input limit".into());
    };
    let _scope = crate::fuel::AuthorScope::enter();
    if !crate::fuel::charge(total) {
        return Err(crate::fuel::AUTHOR_EXHAUSTED.into());
    }
    let mut values = Vec::new();
    for text in inputs {
        let value = serde_json::from_str(text).map_err(|err| err.to_string())?;
        admit_author_value(&value)?;
        values.push(value);
    }
    let values = values.try_into().map_err(|_| "authoring argument count mismatch")?;
    use_values(values)
}

/// Optional shorter spellings for grammar 2. Both are enabled by default.
#[derive(Clone, Copy, Debug)]
pub struct EncoderOptions {
    pub fusion: bool,
    pub classes: bool,
}

impl Default for EncoderOptions {
    fn default() -> Self { Self { fusion: true, classes: true } }
}

pub(crate) struct W {
    pub(crate) b: Vec<u8>,
    metered: bool,
    options: Option<EncoderOptions>,
}

impl W {
    pub(crate) fn new() -> Self {
        Self { b: Vec::new(), metered: crate::fuel::authoring(), options: None }
    }
    fn metered() -> Self { Self::for_ops(None) }
    fn for_ops(options: Option<EncoderOptions>) -> Self { Self { b: Vec::new(), metered: true, options } }
    fn charge(&self, units: usize) -> bool { !self.metered || crate::fuel::charge(units) }
    fn admit_write(&self, bytes: usize) -> bool {
        if self.metered && self.b.len().saturating_add(bytes) > crate::fuel::MAX_INPUT_BYTES {
            // Latch failure for callers that use W's infallible write helpers.
            let _ = crate::fuel::charge(usize::MAX);
            return false;
        }
        self.charge(bytes)
    }
    pub(crate) fn u8(&mut self, v: u8) {
        if self.admit_write(1) { self.b.push(v); }
    }
    pub(crate) fn u(&mut self, mut v: u64) {
        loop {
            let x = u8::try_from(v & 0x7f).expect("masked seven-bit varint payload");
            v >>= 7;
            if v != 0 {
                self.u8(x | 0x80);
            } else {
                self.u8(x);
                return;
            }
        }
    }
    pub(crate) fn s(&mut self, v: i64) {
        self.u(zz(v));
    }
    pub(crate) fn raw(&mut self, d: &[u8]) {
        if self.admit_write(d.len()) { self.b.extend_from_slice(d); }
    }
    pub(crate) fn tstr(&mut self, t: &str) {
        // STX scans the alphabet/contexts and stages bits before emitting output.
        if !self.charge(t.len().saturating_mul(16)) { return; }
        let d = t.as_bytes();
        if !t.is_empty() {
            if let Some(z) = stx::encode(t) {
                if z.len() < d.len() {
                    self.u(((z.len() as u64) << 1) | 1);
                    self.raw(&z);
                    return;
                }
            }
        }
        self.u((d.len() as u64) << 1);
        self.raw(d);
    }
}

pub(crate) fn zz(v: i64) -> u64 {
    // ZigZag produces an unsigned bit pattern, not a signed magnitude.
    u64::from_ne_bytes(((v << 1) ^ (v >> 63)).to_ne_bytes())
}

pub(crate) fn pack_delta_nibbles(a: i64, b: i64) -> u8 {
    let nibble = |v| u8::try_from(v & 0xf).expect("masked four-bit delta");
    nibble(a) << 4 | nibble(b)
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

pub(crate) fn i_of(v: &Value) -> Result<i64, String> {
    if let Some(n) = v.as_i64() {
        Ok(n)
    } else if let Some(n) = v.as_u64() {
        i64::try_from(n).map_err(|_| format!("signed integer out of range: {v}"))
    } else if let Some(n) = v.as_f64().filter(|n| (-9223372036854775808.0..9223372036854775808.0).contains(n)) {
        // An authored JSON float within the signed domain is quantized as before.
        Ok(crate::casts::f64_i64(n))
    } else {
        Err(format!("expected signed integer, got {v}"))
    }
}

pub(crate) fn u_of(v: &Value) -> Result<u64, String> {
    if let Some(n) = v.as_u64() {
        Ok(n)
    } else if v.is_f64() {
        v.as_f64()
            .filter(|n| (0.0..18446744073709551616.0).contains(n))
            .map(crate::casts::f64_u64)
            .ok_or_else(|| format!("unsigned integer out of range: {v}"))
    } else {
        Err(format!("expected unsigned integer, got {v}"))
    }
}

pub(crate) fn byte_of(v: &Value) -> Result<u8, String> {
    u8::try_from(u_of(v)?).map_err(|_| format!("byte out of range: {v}"))
}

fn unsigned(n: i64) -> Result<u64, String> {
    u64::try_from(n).map_err(|_| format!("cannot encode negative unsigned field: {n}"))
}

fn delta(a: i64, b: i64) -> Result<i64, String> {
    a.checked_sub(b).ok_or_else(|| "encoded delta does not fit".into())
}

fn quantize(value: i64, quantum: i64) -> Result<i64, String> {
    if value.checked_rem(quantum) != Some(0) {
        return Err(format!("point not on quantum {quantum}"));
    }
    value.checked_div(quantum).ok_or_else(|| "invalid coordinate quantum".into())
}

fn relative_time(value: i64, precision: u8) -> Result<i64, String> {
    let epoch = 10i64.checked_pow(u32::from(precision))
        .and_then(|scale| TIME_EPOCH.checked_mul(scale)).ok_or("timestamp epoch out of range")?;
    delta(value, epoch)
}

fn xy(v: &Value) -> Result<(i64, i64), String> {
    let a = v.as_array().ok_or("point")?;
    Ok((i_of(a.get(0).ok_or("missing encoding operand")?)?, i_of(a.get(1).ok_or("missing encoding operand")?)?))
}

fn hex_bytes(v: &Value) -> Result<Vec<u8>, String> {
    let s = v.get("$hex").and_then(|h| h.as_str()).ok_or("expected $hex")?;
    parse_hex(s)
}

pub(crate) fn parse_hex(s: &str) -> Result<Vec<u8>, String> {
    if !crate::fuel::charge(s.len()) { return Err(encoder_work_error()); }
    if s.len() % 2 != 0 {
        return Err("odd hex".into());
    }
    s.as_bytes().chunks_exact(2).map(|pair| {
        let digits = std::str::from_utf8(pair).map_err(|e| e.to_string())?;
        u8::from_str_radix(digits, 16).map_err(|e| e.to_string())
    }).collect()
}

fn nib_ok(vals: &[i64]) -> bool {
    vals.iter().all(|d| (-8..8).contains(d))
}

fn enc_deltas(w: &mut W, vals: &[i64]) {
    let nib = nib_ok(vals);
    w.u(((vals.len() as u64) << 1) | u64::from(nib));
    if nib {
        let mut v = vals.to_vec();
        if v.len() % 2 != 0 {
            v.push(0);
        }
        for pair in v.chunks_exact(2) {
            if let [a, b] = pair { w.u8(pack_delta_nibbles(*a, *b)); }
        }
    } else {
        for d in vals {
            w.s(*d);
        }
    }
}

fn pts_to_deltas(pts: &[(i64, i64)], q: i64) -> Result<Vec<i64>, String> {
    let mut prev = (0i64, 0i64);
    let mut out = Vec::new();
    for &(x, y) in pts {
        out.push(quantize(delta(x, prev.0)?, q)?);
        out.push(quantize(delta(y, prev.1)?, q)?);
        prev = (x, y);
    }
    Ok(out)
}

fn pts1_to_deltas(pts: &[i64], q: i64) -> Result<Vec<i64>, String> {
    let mut prev = 0i64;
    let mut out = Vec::new();
    for &x in pts {
        out.push(quantize(delta(x, prev)?, q)?);
        prev = x;
    }
    Ok(out)
}

fn enc_chain(w: &mut W, pen: &mut Pen, groups: &[Vec<(i64, i64)>], lay: Layout) -> Result<(), String> {
    let q = 1i64.checked_shl(pen.shift).filter(|q| *q > 0).ok_or("coordinate shift out of range")?;
    let mut deltas = Vec::new();
    let mut cur = (pen.x, pen.y);
    for g in groups {
        if g.len() < lay.npts {
            return Err("short curve group".into());
        }
        for &(pref, idx) in lay.steps {
            let rf = match pref {
                Pref::Cur => cur,
                Pref::At(i) => *g.get(i).ok_or("missing curve reference")?,
            };
            let (x, y) = *g.get(idx).ok_or("missing curve point")?;
            deltas.push(quantize(delta(x, rf.0)?, q)?);
            deltas.push(quantize(delta(y, rf.1)?, q)?);
        }
        cur = *g.get(lay.end).ok_or("missing curve end")?;
    }
    let nib = nib_ok(&deltas);
    w.u(((groups.len() as u64) << 1) | u64::from(nib));
    if nib {
        let mut v = deltas;
        if v.len() % 2 != 0 {
            v.push(0);
        }
        for pair in v.chunks_exact(2) {
            if let [a, b] = pair { w.u8(pack_delta_nibbles(*a, *b)); }
        }
    } else {
        for d in deltas {
            w.s(d);
        }
    }
    pen.x = cur.0;
    pen.y = cur.1;
    Ok(())
}

fn groups_of(v: &Value) -> Result<Vec<Vec<(i64, i64)>>, String> {
    let a = v.as_array().ok_or("groups")?;
    a.iter()
        .map(|g| {
            let g = g.as_array().ok_or("group")?;
            g.iter().map(xy).collect()
        })
        .collect()
}

fn points_of(v: &Value) -> Result<Vec<(i64, i64)>, String> {
    let a = v.as_array().ok_or("points")?;
    a.iter().map(xy).collect()
}

fn single(w: &mut W, pen: &mut Pen, pts: &[(i64, i64)], lay: Layout) -> Result<(), String> {
    let cur = (pen.x, pen.y);
    for &(pref, idx) in lay.steps {
        let rf = match pref {
            Pref::Cur => cur,
            Pref::At(i) => *pts.get(i).ok_or("missing curve reference")?,
        };
        let (x, y) = *pts.get(idx).ok_or("missing curve point")?;
        w.s(delta(x, rf.0)?);
        w.s(delta(y, rf.1)?);
    }
    let (x, y) = *pts.get(lay.end).ok_or("missing curve end")?;
    pen.x = x;
    pen.y = y;
    Ok(())
}

fn enc_field(w: &mut W, f: &str, a: &Value) -> Result<(), String> {
    match f {
        "h4" => {
            let b = hex_bytes(a)?;
            if b.len() != 4 {
                return Err("h4".into());
            }
            w.raw(&b);
        }
        "bytes" => {
            let b = hex_bytes(a)?;
            w.u(b.len() as u64);
            w.raw(&b);
        }
        "kv" => {
            let rows = a.as_array().ok_or("kv")?;
            w.u(rows.len() as u64);
            for row in rows {
                let row = row.as_array().ok_or("kv row")?;
                let k = u_of(row.get(0).ok_or("missing encoding operand")?)?;
                w.u(k);
                if k & 1 == 1 {
                    w.tstr(row.get(1).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
                } else {
                    w.s(i_of(row.get(1).ok_or("missing encoding operand")?)?);
                }
            }
        }
        "rows" => {
            let rows = a.as_array().ok_or("rows")?;
            w.u(rows.len() as u64);
            for row in rows {
                enc_field(w, "kv", row)?;
            }
        }
        "slist" => {
            let a = a.as_array().ok_or("slist")?;
            let pts: Result<Vec<i64>, _> = a.iter().map(i_of).collect();
            enc_deltas(w, &pts1_to_deltas(&pts?, 1)?);
        }
        "SER" => {
            let a = a.as_array().ok_or("SER")?;
            w.u(a.len() as u64);
            for row in a {
                let row = row.as_array().ok_or("ser")?;
                w.tstr(row.get(0).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
                enc_field(w, "slist", row.get(1).ok_or("missing encoding operand")?)?;
            }
        }
        "PL" => {
            let pts = points_of(a)?;
            if pts.is_empty() {
                w.u(0);
            } else {
                let groups: Vec<Vec<(i64, i64)>> = pts.into_iter().map(|p| vec![p]).collect();
                enc_chain(w, &mut Pen { x: 0, y: 0, shift: 0 }, &groups, L_PT)?;
            }
        }
        "P3L" => {
            let a = a.as_array().ok_or("P3L")?;
            w.u(a.len() as u64);
            if !a.is_empty() {
                let mut prev = [0i64; 3];
                let mut deltas = Vec::new();
                for p in a {
                    let p = p.as_array().ok_or("p3")?;
                    let [x, y, z] = p.get(..3).ok_or("short 3D point")? else {
                        return Err("short 3D point".into());
                    };
                    for (operand, prior) in [x, y, z].into_iter().zip(&mut prev) {
                        let value = i_of(operand)?;
                        deltas.push(delta(value, *prior)?);
                        *prior = value;
                    }
                }
                enc_deltas(w, &deltas);
            }
        }
        "P3LL" => {
            let a = a.as_array().ok_or("P3LL")?;
            w.u(a.len() as u64);
            for pl in a {
                enc_field(w, "P3L", pl)?;
            }
        }
        "FL" => {
            let a = a.as_array().ok_or("FL")?;
            w.u(a.len() as u64);
            let mut prev = 0i64;
            for face in a {
                let face = face.as_array().ok_or("face")?;
                w.u(face.len() as u64);
                for i in face {
                    let i = i_of(i)?;
                    w.s(delta(i, prev)?);
                    prev = i;
                }
            }
        }
        "GL" => {
            let a = a.as_array().ok_or("GL")?;
            let q = byte_of(a.get(0).ok_or("missing encoding operand")?)?;
            let pts = points_of(a.get(1).ok_or("missing encoding operand")?)?;
            w.u8(q);
            let scale = 1i64.checked_shl(u32::from(q)).filter(|v| *v > 0).ok_or("coordinate shift out of range")?;
            enc_deltas(w, &pts_to_deltas(&pts, scale)?);
        }
        _ => return Err(format!("bad field {f}")),
    }
    Ok(())
}

fn enc_one(w: &mut W, pen: &mut Pen, f: &str, a: &Value) -> Result<(), String> {
    match f {
        "u" => w.u(u_of(a)?),
        "s" => w.s(i_of(a)?),
        "b" => w.u8(byte_of(a)?),
        "str" => w.tstr(a.as_str().unwrap_or("")),
        "P" => {
            let (x, y) = xy(a)?;
            w.s(delta(x, pen.x)?);
            w.s(delta(y, pen.y)?);
            pen.x = x;
            pen.y = y;
        }
        "C3" => single(w, pen, &points_of(a)?, L_C3)?,
        "Q2" => single(w, pen, &points_of(a)?, L_Q2)?,
        "S2" => single(w, pen, &points_of(a)?, L_S2)?,
        "L" => {
            let pts = points_of(a)?;
            let groups: Vec<_> = pts.into_iter().map(|p| vec![p]).collect();
            enc_chain(w, pen, &groups, L_PT)?;
        }
        "LC3" => enc_chain(w, pen, &groups_of(a)?, L_C3)?,
        "LQ2" => enc_chain(w, pen, &groups_of(a)?, L_Q2)?,
        "LS2" => enc_chain(w, pen, &groups_of(a)?, L_S2)?,
        "ulist" => {
            let a = a.as_array().ok_or("ulist")?;
            w.u(a.len() as u64);
            for v in a {
                w.u(u_of(v)?);
            }
        }
        "stops" => {
            let a = a.as_array().ok_or("stops")?;
            w.u(a.len() as u64);
            for s in a {
                let s = s.as_array().ok_or("stop")?;
                w.u8(byte_of(s.get(0).ok_or("missing encoding operand")?)?);
                w.u(u_of(s.get(1).ok_or("missing encoding operand")?)?);
            }
        }
        "TBL" => enc_table(w, a)?,
        "ops" => {
            let mut iw = W::for_ops(w.options);
            let mut ip = Pen { x: 0, y: 0, shift: 0 };
            enc_ops(&mut iw, &mut ip, a)?;
            w.u(iw.b.len() as u64);
            w.raw(&iw.b);
        }
        "NOTES" => enc_notes(w, a)?,
        "keys" => enc_keys(w, a)?,
        _ => enc_field(w, f, a)?,
    }
    Ok(())
}

fn enc_table(w: &mut W, a: &Value) -> Result<(), String> {
    let a = a.as_array().ok_or("TBL")?;
    let flags = byte_of(a.get(0).ok_or("missing encoding operand")?)?;
    let colw = a.get(1).ok_or("missing encoding operand")?.as_array().ok_or("colw")?;
    let rowh = u_of(a.get(2).ok_or("missing encoding operand")?)?;
    let cells = a.get(3).ok_or("missing encoding operand")?.as_array().ok_or("cells")?;
    w.u8(flags);
    w.u(colw.len() as u64);
    w.u(cells.len() as u64);
    w.u(rowh);
    for c in colw {
        w.u(u_of(c)?);
    }
    for row in cells {
        for cell in row.as_array().ok_or("row")? {
            if let Some(s) = cell.as_str() {
                let d = s.as_bytes();
                w.u((d.len() as u64) << 1);
                w.raw(d);
            } else if let Some(arr) = cell.as_array() {
                if arr.first().and_then(|v| v.as_str()) == Some("F") {
                    w.u((u_of(arr.get(1).ok_or("missing encoding operand")?)?) << 1 | 1);
                } else {
                    return Err("table cell".into());
                }
            } else {
                return Err("table cell".into());
            }
        }
    }
    Ok(())
}

fn enc_notes(w: &mut W, a: &Value) -> Result<(), String> {
    let a = a.as_array().ok_or("NOTES")?;
    w.u(a.len() as u64);
    let mut pv = 100i64;
    for n in a {
        let n = n.as_array().ok_or("note")?;
        w.u(u_of(n.get(0).ok_or("missing encoding operand")?)?);
        let nb = byte_of(n.get(1).ok_or("missing encoding operand")?)?;
        let v = i_of(n.get(2).ok_or("missing encoding operand")?)?;
        if v != pv {
            w.u8(nb | 0x80);
            w.u8(u8::try_from(v).map_err(|_| "note volume out of range")?);
            pv = v;
        } else {
            w.u8(nb & 0x7f);
        }
        w.u(u_of(n.get(3).ok_or("missing encoding operand")?)?);
    }
    Ok(())
}

fn enc_keys(w: &mut W, a: &Value) -> Result<(), String> {
    let a = a.as_array().ok_or("keys")?;
    w.u(a.len() as u64);
    let mut pt = 0i64;
    let mut pv = 0i64;
    for k in a {
        let k = k.as_array().ok_or("key")?;
        let t = i_of(k.get(0).ok_or("missing encoding operand")?)?;
        let v = i_of(k.get(1).ok_or("missing encoding operand")?)?;
        w.u(unsigned(t.checked_sub(pt).ok_or("key time difference out of range")?)?);
        w.s(delta(v, pv)?);
        pt = t;
        pv = v;
    }
    Ok(())
}

const TIME_EPOCH: i64 = 1_735_689_600;
const SERIES_BLOCK: usize = 32;

fn prec_of(v: &Value) -> Option<(u8, u8, u8, u64)> {
    let a = v.get("$prec")?.as_array()?;
    let c = byte_of(a.get(0)?).ok()?;
    let e = byte_of(a.get(1)?).ok()?;
    let t = byte_of(a.get(2)?).ok()?;
    let d = u_of(a.get(3)?).ok()?;
    if c == 0 && e == 0 && t == 0 && d == 0 {
        None
    } else {
        Some((c, e, t, d))
    }
}

fn split_prec<'a>(args: &'a [Value], n: usize) -> (&'a [Value], Option<(u8, u8, u8, u64)>) {
    let prefix = args.get(..n.min(args.len())).unwrap_or(args);
    (prefix, args.get(n).and_then(prec_of))
}

fn write_prec(w: &mut W, pr: (u8, u8, u8, u64)) {
    w.u8(pr.0 | pr.1 << 2 | pr.2 << 4 | if pr.3 != 0 { 64 } else { 0 });
    if pr.3 != 0 {
        w.u(pr.3);
    }
}

fn enc_series(w: &mut W, vals: &[i64]) {
    if vals.is_empty() {
        return;
    }
    for chunk in vals.chunks(SERIES_BLOCK) {
        enc_deltas(w, chunk);
    }
}

fn enc_simple(w: &mut W, kinds: &[&str], args: &[Value]) -> Result<(), String> {
    if args.len() < kinds.len() {
        return Err("short codec".into());
    }
    for (k, v) in kinds.iter().zip(args.iter()) {
        match *k {
            "u" => w.u(u_of(v)?),
            "s" => w.s(i_of(v)?),
            "b" => w.u8(byte_of(v)?),
            "str" => w.tstr(v.as_str().unwrap_or("")),
            _ => return Err("simple kind".into()),
        }
    }
    Ok(())
}

fn enc_simple_p(w: &mut W, kinds: &[&str], flag_idx: usize, args: &[Value]) -> Result<(), String> {
    let (base, pr) = split_prec(args, kinds.len());
    for (i, (k, v)) in kinds.iter().zip(base.iter()).enumerate() {
        if *k == "str" {
            w.tstr(v.as_str().unwrap_or(""));
            continue;
        }
        match *k {
            "u" => w.u(u_of(v)?),
            "s" => w.s(i_of(v)?),
            "b" => w.u8(byte_of(v)? | if i == flag_idx && pr.is_some() { 128 } else { 0 }),
            _ => return Err("simple_p".into()),
        }
        if i == flag_idx {
            if let Some(pr) = pr {
                write_prec(w, pr);
            }
        }
    }
    Ok(())
}

fn enc_wpt(w: &mut W, args: &[Value]) -> Result<(), String> {
    let (a, pr) = split_prec(args, 8);
    let ele = a.get(3).ok_or("missing encoding operand")?;
    let tm = a.get(4).ok_or("missing encoding operand")?;
    let cmt = a.get(7).ok_or("missing encoding operand")?.as_str().unwrap_or("");
    let fl = u8::from(!ele.is_null())
        | (u8::from(!tm.is_null()) << 1)
        | (u8::from(!cmt.is_empty()) << 2)
        | (u8::from(pr.is_some()) << 7);
    w.u(u_of(a.get(0).ok_or("missing encoding operand")?)?);
    w.u8(fl);
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    w.s(i_of(a.get(1).ok_or("missing encoding operand")?)?);
    w.s(i_of(a.get(2).ok_or("missing encoding operand")?)?);
    if !ele.is_null() {
        w.s(i_of(ele)?);
    }
    if !tm.is_null() {
        let tl = pr.map(|p| p.2).unwrap_or(0);
        w.s(relative_time(i_of(tm)?, tl)?);
    }
    w.u(u_of(a.get(5).ok_or("missing encoding operand")?)?);
    w.tstr(a.get(6).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
    if !cmt.is_empty() {
        w.tstr(cmt);
    }
    Ok(())
}

fn enc_route(w: &mut W, args: &[Value]) -> Result<(), String> {
    let (a, pr) = split_prec(args, 4);
    w.u(u_of(a.get(0).ok_or("missing encoding operand")?)?);
    w.tstr(a.get(1).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
    w.u8(byte_of(a.get(2).ok_or("missing encoding operand")?)? | if pr.is_some() { 128 } else { 0 });
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    let items = a.get(3).ok_or("missing encoding operand")?.as_array().ok_or("route")?;
    w.u(items.len() as u64);
    let mut pla = 0i64;
    let mut plo = 0i64;
    for it in items {
        let it = it.as_array().ok_or("route item")?;
        if it.get(0).ok_or("missing encoding operand")?.as_str() == Some("w") {
            w.u((u_of(it.get(1).ok_or("missing encoding operand")?)?) << 1 | 1);
        } else {
            let la = i_of(it.get(1).ok_or("missing encoding operand")?)?;
            let lo = i_of(it.get(2).ok_or("missing encoding operand")?)?;
            w.u(0);
            w.s(delta(la, pla)?);
            w.s(delta(lo, plo)?);
            pla = la;
            plo = lo;
        }
    }
    Ok(())
}

fn point_i(p: &Value, k: usize) -> Result<i64, String> {
    let a = p.as_array().ok_or("pt")?;
    if a.get(k).map(|v| v.is_null()).unwrap_or(true) {
        return Ok(0);
    }
    i_of(a.get(k).ok_or("missing encoding operand")?)
}

fn enc_track(w: &mut W, args: &[Value]) -> Result<(), String> {
    let (a, pr) = split_prec(args, 4);
    let flags = byte_of(a.get(2).ok_or("missing encoding operand")?)?;
    let segs = a.get(3).ok_or("missing encoding operand")?.as_array().ok_or("segs")?;
    let has_e = flags & 1 != 0;
    let has_t = flags & 2 != 0;
    let tl = pr.map(|p| p.2).unwrap_or(0);
    let mut dts = Vec::new();
    if has_t {
        for sg in segs {
            let sg = sg.as_array().ok_or("seg")?;
            for w in sg.windows(2) {
                let [previous, next] = w else { continue };
                dts.push(delta(point_i(next, 3)?, point_i(previous, 3)?)?);
            }
        }
    }
    let interval = dts.first().copied().filter(|first| has_t && dts.iter().all(|d| d == first));
    let regular = interval.is_some();
    w.u(u_of(a.get(0).ok_or("missing encoding operand")?)?);
    w.tstr(a.get(1).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
    w.u8(flags | if regular { 4 } else { 0 } | if pr.is_some() { 128 } else { 0 });
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    if let Some(interval) = interval {
        w.u(unsigned(interval)?);
    }
    w.u(segs.len() as u64);
    for sg in segs {
        let sg = sg.as_array().ok_or("seg")?;
        w.u(sg.len() as u64);
        if sg.is_empty() {
            continue;
        }
        w.s(point_i(sg.get(0).ok_or("missing encoding operand")?, 0)?);
        w.s(point_i(sg.get(0).ok_or("missing encoding operand")?, 1)?);
        if has_e {
            w.s(point_i(sg.get(0).ok_or("missing encoding operand")?, 2)?);
        }
        if has_t {
            w.s(relative_time(point_i(sg.first().ok_or("missing track point")?, 3)?, tl)?);
        }
        let diff = |k: usize| -> Result<Vec<i64>, String> {
            sg.windows(2).map(|pair| {
                let [a,b] = pair else { return Err("missing track pair".into()) };
                delta(point_i(b,k)?, point_i(a,k)?)
            }).collect()
        };
        enc_series(w, &diff(0)?);
        enc_series(w, &diff(1)?);
        if has_e {
            enc_series(w, &diff(2)?);
        }
        if has_t && !regular {
            enc_series(w, &diff(3)?);
        }
    }
    Ok(())
}

fn enc_area(w: &mut W, args: &[Value]) -> Result<(), String> {
    let (a, pr) = split_prec(args, 4);
    w.u(u_of(a.get(0).ok_or("missing encoding operand")?)?);
    w.tstr(a.get(1).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
    w.u8(byte_of(a.get(2).ok_or("missing encoding operand")?)? | if pr.is_some() { 128 } else { 0 });
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    let rings = a.get(3).ok_or("missing encoding operand")?.as_array().ok_or("rings")?;
    w.u(rings.len() as u64);
    for ring in rings {
        let ring = ring.as_array().ok_or("ring")?;
        w.u(ring.len() as u64);
        if ring.is_empty() {
            continue;
        }
        w.s(point_i(ring.get(0).ok_or("missing encoding operand")?, 0)?);
        w.s(point_i(ring.get(0).ok_or("missing encoding operand")?, 1)?);
        let mut d0 = Vec::new();
        let mut d1 = Vec::new();
        for pair in ring.windows(2) {
            let [a, b] = pair else { continue };
            d0.push(delta(point_i(b, 0)?, point_i(a, 0)?)?);
            d1.push(delta(point_i(b, 1)?, point_i(a, 1)?)?);
        }
        enc_series(w, &d0);
        enc_series(w, &d1);
    }
    Ok(())
}

fn enc_mopt(w: &mut W, args: &[Value]) -> Result<(), String> {
    let flags = byte_of(args.get(0).ok_or("missing encoding operand")?)?;
    let units = byte_of(args.get(1).ok_or("missing encoding operand")?)?;
    let fmt = byte_of(args.get(2).ok_or("missing encoding operand")?)?;
    let mut ext = if args.len() > 3 && !args.get(3).ok_or("missing encoding operand")?.is_null() { byte_of(args.get(3).ok_or("missing encoding operand")?)? } else { 0 };
    let date = args.get(4).filter(|v| !v.is_null());
    let datum = if args.len() > 5 && !args.get(5).ok_or("missing encoding operand")?.is_null() { u_of(args.get(5).ok_or("missing encoding operand")?)? } else { 0 };
    if date.is_some() {
        ext |= 4;
    }
    if datum != 0 {
        ext |= 8;
    }
    w.u8(flags | if ext != 0 { 128 } else { 0 });
    w.u8(units);
    w.u8(fmt);
    if ext != 0 {
        w.u8(ext);
        if ext & 4 != 0 {
            w.u(u_of(date.unwrap())?);
        }
        if ext & 8 != 0 {
            w.u(datum);
        }
    }
    Ok(())
}

fn enc_mdecl(w: &mut W, args: &[Value]) -> Result<(), String> {
    let date = args.get(3).filter(|v| !v.is_null());
    w.u8(byte_of(args.get(0).ok_or("missing encoding operand")?)?);
    w.u(u_of(args.get(1).ok_or("missing encoding operand")?)?);
    w.u8(byte_of(args.get(2).ok_or("missing encoding operand")?)? | if date.is_some() { 2 } else { 0 });
    if let Some(d) = date {
        w.u(u_of(d)?);
    }
    Ok(())
}

fn enc_mlayer(w: &mut W, args: &[Value]) -> Result<(), String> {
    let area = args.get(3).filter(|v| v.is_array());
    w.u8(byte_of(args.get(0).ok_or("missing encoding operand")?)?);
    w.u8(byte_of(args.get(1).ok_or("missing encoding operand")?)? | if area.is_some() { 1 } else { 0 });
    w.u(u_of(args.get(2).ok_or("missing encoding operand")?)?);
    if let Some(area) = area {
        for v in area.as_array().unwrap() {
            w.s(i_of(v)?);
        }
    }
    Ok(())
}

fn enc_legend(w: &mut W, args: &[Value]) -> Result<(), String> {
    w.u8(byte_of(args.get(0).ok_or("missing encoding operand")?)?);
    let entries = args.get(1).ok_or("missing encoding operand")?.as_array().ok_or("legend")?;
    w.u(entries.len() as u64);
    for e in entries {
        let e = e.as_array().ok_or("entry")?;
        w.u8(byte_of(e.get(0).ok_or("missing encoding operand")?)?);
        w.u(u_of(e.get(1).ok_or("missing encoding operand")?)?);
        w.tstr(e.get(2).ok_or("missing encoding operand")?.as_str().unwrap_or(""));
    }
    Ok(())
}

fn enc_codec(w: &mut W, name: &str, args: &[Value]) -> Result<(), String> {
    match name {
        "PFX" => {
            let mut values = args.iter();
            w.u(u_of(values.next().ok_or("missing PFX slot")?)?);
            let flags = byte_of(values.next().ok_or("missing PFX flags")?)?;
            if flags > 31 { return Err("reserved PFX flags".into()); }
            w.u8(flags);
            for bit in [1, 1, 2, 4, 8] {
                if flags & bit != 0 {
                    let v = values.next().ok_or("missing PFX operand")?;
                    if bit < 4 { w.s(i_of(v)?); } else { w.u(u_of(v)?); }
                }
            }
            if values.next().is_some() { return Err("extra PFX operand".into()); }
        }
        "SSTYLE" => crate::lstyle::encode_row(w, args)?,
        "LSTYLE" => {
            let [kind] = args else { return Err("LSTYLE requires one kind".into()) };
            w.u(kind.as_u64().ok_or("LSTYLE requires an unsigned integer")?);
        }
        "TEXTURE" => crate::texture::wire::encode(w, args)?,
        "SCHEM" => {
            let b = hex_bytes(args.get(0).ok_or("missing encoding operand")?)?;
            if w.options.is_some() {
                crate::schem::encode_v2(&b, w).map_err(|e| format!("invalid schematic body: {e}"))?;
            } else {
                w.raw(&b);
            }
        }
        "WPT" => enc_wpt(w, args)?,
        "ROUTE" => enc_route(w, args)?,
        "GTRACK" => enc_track(w, args)?,
        "AREA" => enc_area(w, args)?,
        "MOPT" => enc_mopt(w, args)?,
        "MWPT" => enc_simple(w, &["u", "b", "u"], args)?,
        "MROUTE" => enc_simple(w, &["u", "b"], args)?,
        "MTRACK" => enc_simple(w, &["u", "b"], args)?,
        "MAREA" => enc_simple(w, &["u", "b", "u", "u"], args)?,
        "MRINGS" => enc_simple_p(w, &["s", "s", "u", "u", "b", "b"], 5, args)?,
        "MLINE" => enc_simple_p(w, &["s", "s", "s", "s", "b", "str"], 4, args)?,
        "MRAY" => enc_simple_p(w, &["s", "s", "u", "u", "b", "b", "str"], 5, args)?,
        "MGRID" => enc_simple(w, &["b", "u", "b"], args)?,
        "MSCALE" => enc_simple(w, &["b", "b"], args)?,
        "MNORTH" => enc_simple(w, &["b", "u"], args)?,
        "MLEGEND" => enc_legend(w, args)?,
        "MCOORD" => enc_simple_p(w, &["s", "s", "b", "b", "str"], 3, args)?,
        "MTEXT" => enc_simple_p(w, &["s", "s", "b", "str"], 2, args)?,
        "MDECL" => enc_mdecl(w, args)?,
        "MLAYER" => enc_mlayer(w, args)?,
        "MORPH" => {
            w.u(u_of(args.get(0).ok_or("missing encoding operand")?)?);
            w.u8(byte_of(args.get(1).ok_or("missing encoding operand")?)?);
            let targets = args.get(2).and_then(Value::as_array).ok_or("MORPH targets")?;
            w.u(targets.len() as u64);
            for target in targets {
                let flat = target.as_array().ok_or("MORPH target")?;
                w.u(flat.len() as u64);
                for d in flat { w.s(i_of(d)?); }
            }
        }
        "PMORPH" => {
            w.u(u_of(args.get(0).ok_or("missing encoding operand")?)?);
            w.u8(byte_of(args.get(1).ok_or("missing encoding operand")?)? & 1);
            let paints = args.get(2).and_then(Value::as_array).ok_or("PMORPH paints")?;
            w.u(paints.len() as u64);
            for p in paints { w.u(u_of(p)?); }
        }
        other => return Err(format!("codec {other}")),
    }
    Ok(())
}

impl W {
    fn code_of(&self, name: &str) -> Option<(u8, &'static [&'static str])> {
        if self.options.is_some() {
            if let Some(native) = native_code_of(name) { return Some(native); }
        }
        let (alpha_code, fields) = code_of(name)?;
        let code = if self.options.is_some() {
            u8::try_from(*v02_tables::V02_OF_ALPHA.get(usize::from(alpha_code))?).ok()?
        } else {
            alpha_code
        };
        Some((code, fields))
    }
}

fn op_name(op: &Value) -> Option<&str> { op.get(0)?.as_str() }

fn global_operand(global: u64, page: u64) -> (u8, u64) {
    // Encoder pages come exclusively from global / 128.
    match global.checked_sub(page << 7) {
        Some(local) => (v02_tables_ext::USE, local),
        None => (v02_tables_ext::USEG, global),
    }
}

fn uleb_len(v: u64) -> usize {
    let bits = u64::BITS.saturating_sub(v.leading_zeros()).max(1);
    usize::try_from(bits.div_ceil(7)).expect("at most ten bytes")
}

/// Cheapest page for each successive USE. For a given destination all
/// switches have the same cost, so only the cheapest prior state competes
/// with staying put. Record one switch decision per cell and one source per row.
fn class_pages<'a>(ops: impl Iterator<Item = &'a Value>) -> Result<Vec<u64>, String> {
    let mut globals = Vec::new();
    let mut pages = std::collections::BTreeSet::from([0]);
    for op in ops.filter(|op| op_name(op) == Some("USE")) {
        let g = v02_tables_ext::global_use_id(u_of(op.get(1).ok_or("missing USE id")?)?);
        pages.insert(g >> 7);
        globals.push(g);
    }
    if pages.len() == 1 { return Ok(Vec::new()); }
    let pages: Vec<_> = pages.into_iter().collect();
    let cells = globals.len().saturating_mul(pages.len());
    check_encoder_work(cells)?;
    let mut costs = vec![usize::MAX; pages.len()];
    *costs.first_mut().ok_or("missing page zero")? = 0;
    let mut switches = Vec::with_capacity(cells);
    let mut sources = Vec::with_capacity(globals.len());
    let mut cheapest = 0;
    for &g in &globals {
        sources.push(cheapest);
        let prior = *costs.get(cheapest).ok_or("missing predecessor")?;
        let mut lowest_cost = usize::MAX;
        for (index, (&page, cost)) in pages.iter().zip(&mut costs).enumerate() {
            let switched = prior.saturating_add(1).saturating_add(uleb_len(page));
            switches.push(switched < *cost);
            let (_, operand) = global_operand(g, page);
            *cost = switched.min(*cost).saturating_add(uleb_len(operand));
            if *cost < lowest_cost {
                cheapest = index;
                lowest_cost = *cost;
            }
        }
    }
    for ((page, row), source) in globals.iter_mut().rev()
        .zip(switches.rchunks_exact(pages.len())).zip(sources.into_iter().rev())
    {
        *page = *pages.get(cheapest).ok_or("missing class page")?;
        if *row.get(cheapest).ok_or("missing class decision")? { cheapest = source; }
    }
    Ok(globals)
}

fn omitted_solid(op: &Value) -> bool {
    matches!(op.as_array().map(Vec::as_slice), Some([name, kind]) if name == "LSTYLE" && kind.as_u64() == Some(0))
}

fn fusion(ops: &[Value]) -> Option<(u8, usize)> {
    // Look through omitted solid selections. Keep source positions so the
    // per-command size API can still attribute zero bytes to each omission.
    let mut prefix = [("", 0usize); 3];
    for (entry, (at, op)) in prefix.iter_mut().zip(ops.iter().enumerate().filter(|(_, op)| !omitted_solid(op))) {
        *entry = (op_name(op)?, at.saturating_add(1));
    }
    for len in [3, 2] {
        let group = prefix.get(..len)?;
        for &(code, names) in &v02_tables::FUSED {
            if group.iter().map(|&(name, _)| name).eq(names.iter().copied()) {
                return Some((code, group.last()?.1));
            }
        }
    }
    None
}

/// Encode one independent op list and return its top-level wire opcode count.
fn enc_list(
    w: &mut W, pen: &mut Pen, mut ops: &[Value], mut sizes: Option<&mut Vec<u32>>,
) -> Result<u64, String> {
    let pages = if w.options.is_some_and(|o| o.classes) {
        class_pages(ops.iter())?
    } else { Vec::new() };
    let mut plan = pages.into_iter();
    let mut page = 0;
    let mut count = 0u64;
    while let Some(first) = ops.first() {
        if w.options.is_some() && omitted_solid(first) {
            if let Some(sizes) = sizes.as_deref_mut() { sizes.push(0); }
            ops = ops.get(1..).ok_or("missing LSTYLE")?;
            continue;
        }
        let mut start = w.b.len();
        if op_name(first) == Some("USE") {
            if let Some(next) = plan.next().filter(|next| *next != page) {
                w.u8(v02_tables_ext::CLASS);
                w.u(next);
                page = next;
                count = count.saturating_add(1);
            }
        }
        let fused = w.options.filter(|o| o.fusion).and_then(|_| fusion(ops));
        let len = if let Some((code, len)) = fused {
            w.u8(code);
            len
        } else { 1 };
        let (group, rest) = ops.split_at_checked(len).ok_or("short fused group")?;
        for op in group {
            if fused.is_some() && omitted_solid(op) {
                if let Some(sizes) = sizes.as_deref_mut() { sizes.push(0); }
                continue;
            }
            enc_base(w, pen, op, fused.is_none(), page)?;
            if let Some(sizes) = sizes.as_deref_mut() {
                check_encoder_work(1)?;
                let size = w.b.len().saturating_sub(start);
                sizes.push(u32::try_from(size).map_err(|_| "command size exceeds u32")?);
                w.b.clear();
                start = 0;
            }
        }
        count = count.saturating_add(1);
        ops = rest;
    }
    Ok(count)
}

fn enc_ops(w: &mut W, pen: &mut Pen, ops: &Value) -> Result<(), String> {
    enc_list(w, pen, ops.as_array().ok_or("ops")?, None)?;
    Ok(())
}

/// Per-command payload sizes with the same coordinate history as the encoder.
pub fn command_sizes(ops: &Value) -> Result<Vec<u32>, String> {
    command_sizes_for_grammar(ops, crate::decode::CORE_VERSION)
}

/// Per-command payload sizes for the specified wire grammar.
pub fn command_sizes_for_grammar(ops: &Value, grammar: u8) -> Result<Vec<u32>, String> {
    let _author = crate::fuel::AuthorScope::enter();
    admit_author_value(ops)?;
    let mut w = W::for_ops((grammar == hdr02::GRAMMAR).then(EncoderOptions::default));
    let mut sizes = Vec::new();
    enc_list(&mut w, &mut Pen::new(), ops.as_array().ok_or("ops")?, Some(&mut sizes))?;
    Ok(sizes)
}

fn enc_op(w: &mut W, pen: &mut Pen, op: &Value) -> Result<(), String> {
    enc_base(w, pen, op, true, 0)
}

fn enc_base(w: &mut W, pen: &mut Pen, op: &Value, write_code: bool, page: u64) -> Result<(), String> {
    let op = op.as_array().ok_or("op")?;
    let name = op.first().ok_or("missing encoding operand")?.as_str().ok_or("op name")?;
    check_encoder_work(32)?; // Per-base-op authoring budget, including fused entries.
    let (code, fields) = w.code_of(name).ok_or_else(|| {
        if w.options.is_none() && native_code_of(name).is_some() {
            REQUIRES_GRAMMAR_2.into()
        } else { format!("unknown op {name}") }
    })?;
    let symbol = if w.options.is_some() && name == "USE" {
        let g = v02_tables_ext::global_use_id(u_of(op.get(1).ok_or("missing USE id")?)?);
        Some(global_operand(g, page))
    } else { None };
    if write_code { w.u8(symbol.map_or(code, |(c, _)| c)); }
    let args = op.get(1..).ok_or("missing op arguments")?;
    if fields == ["!"] {
        let mut sub = W::for_ops(w.options);
        enc_codec(&mut sub, name, args)?;
        w.u(sub.b.len() as u64);
        w.raw(&sub.b);
        return Ok(());
    }
    if args.len() < fields.len() {
        return Err(format!("{name} short"));
    }
    for (index, (f, a)) in fields.iter().zip(args.iter()).enumerate() {
        if let Some((_, operand)) = symbol.filter(|_| index == 0) {
            w.u(operand);
        } else if *f == "str" && a.as_object().and_then(|o| o.get("$raw")).is_some() {
            let s = a["$raw"].as_str().unwrap_or("");
            let d = s.as_bytes();
            w.u((d.len() as u64) << 1);
            w.raw(d);
        } else {
            enc_one(w, pen, f, a)?;
        }
    }
    if w.options.is_some() && name == "HATCH" && matches!(args.get(1).and_then(Value::as_u64), Some(7 | 8)) {
        if args.len() != 7 { return Err("angled HATCH requires one angle".into()); }
        w.s(i_of(args.get(6).ok_or("missing HATCH angle")?)?);
    } else if name == "HATCH" && args.len() != 6 {
        return Err("unexpected HATCH tail".into());
    }
    if name == "SHIFT" {
        pen.shift = u32::try_from(u_of(args.get(0).ok_or("missing encoding operand")?)?).map_err(|_| "shift out of range")?;
    }
    Ok(())
}

pub(crate) fn write_palette(w: &mut W, canvas: &Value) -> Result<(), String> {
    let ops = canvas.get("ops").map(|v| v.as_array().ok_or("invalid canvas palette")).transpose()?;
    let supplied = canvas.get("npal").map(|v| v.as_u64().ok_or("invalid npal")).transpose()?;
    if ops.is_none() && supplied.unwrap_or(0) != 0 {
        return Err("canvas palette count mismatch".into());
    }
    let mut palette = W::for_ops(w.options);
    let count = enc_list(&mut palette, &mut Pen::new(), ops.map(Vec::as_slice).unwrap_or_default(), None)?;
    w.u(count);
    w.raw(&palette.b);
    Ok(())
}

fn write_ops(w: &mut W, c: &Value) -> Result<(), String> {
    enc_ops(w, &mut Pen::new(), &c["ops"])
}

fn chunk_payload(c: &Value) -> Result<Vec<u8>, String> {
    chunk_payload_for_grammar(c, None)
}

fn chunk_payload_for_grammar(c: &Value, options: Option<EncoderOptions>) -> Result<Vec<u8>, String> {
    let typ = c["type"].as_str().unwrap_or("");
    let mut w = W::for_ops(options);
    match typ {
        "H" => {
            w.u(u_of(&c["w"])?);
            w.u(u_of(&c["h"])?);
            w.u(u_of(&c["bg"])?);
            write_ops(&mut w, c)?;
        }
        "D" => {
            w.u8(byte_of(&c["pass"])?);
            write_ops(&mut w, c)?;
        }
        "T" => {
            w.u(u_of(&c["tid"])?);
            w.u(u_of(&c["w"])?);
            w.u(u_of(&c["h"])?);
            w.u(u_of(&c["bg"])?);
            write_ops(&mut w, c)?;
        }
        "S" | "A" | "u" | "r" => write_ops(&mut w, c)?,
        "G" => {
            w.u(u_of(&c["page"])?);
            w.tstr(c["title"].as_str().unwrap_or(""));
        }
        "X" | "x" => {
            w.u(u_of(&c["ext_id"])?);
            if let Some(data) = c.get("data") {
                if data.get("$hex").is_some() {
                    w.raw(&hex_bytes(data)?);
                }
            }
        }
        "F" => {
            w.u(u_of(&c["tid"])?);
            let crc = u16::try_from(u_of(&c["tcrc"])?).map_err(|_| "template CRC out of range")?;
            w.raw(&crc.to_be_bytes());
            let vals = c["values"].as_array().ok_or("F values")?;
            w.u(vals.len() as u64);
            for v in vals {
                w.tstr(v.as_str().unwrap_or(""));
            }
        }
        _ => {
            if let Some(data) = c.get("data") {
                if data.get("$hex").is_some() {
                    w.raw(&hex_bytes(data)?);
                }
            }
        }
    }
    Ok(w.b)
}

/// Write a logical D as either a pass-zero D or a later L.
fn drawing02(chunk: &Value, options: EncoderOptions) -> Result<(u8, Vec<u8>), String> {
    let pass = byte_of(&chunk["pass"])?;
    let mut drawing = W::for_ops(Some(options));
    let letter = if pass == 0 {
        b'D'
    } else {
        drawing.u8(pass);
        b'L'
    };
    write_ops(&mut drawing, chunk)?;
    Ok((letter, drawing.b))
}

fn frame(typ: u8, payload: &[u8]) -> Result<Vec<u8>, String> {
    frame_with_crc(typ, payload, true)
}

fn frame_with_crc(typ: u8, payload: &[u8], crc: bool) -> Result<Vec<u8>, String> {
    let mut w = W::metered();
    w.u8(typ);
    w.u(payload.len() as u64);
    w.raw(payload);
    check_encoder_work(w.b.len())?;
    if crc { w.raw(&crc16(&w.b).to_be_bytes()); }
    Ok(w.b)
}

fn encoder_work_error() -> String { crate::fuel::active_exhausted().into() }

fn check_encoder_work(units: usize) -> Result<(), String> {
    if crate::fuel::charge(units) { Ok(()) } else { Err(encoder_work_error()) }
}

pub(crate) fn write_libset(w: &mut W, doc: &Value, libset: u64) -> Result<(), String> {
    w.u(libset);
    if libset == 0 {
        let libs = doc["libs"].as_array().map(Vec::as_slice).unwrap_or_default();
        w.u(libs.len() as u64);
        for lib in libs {
            check_encoder_work(1)?;
            let lib = lib.as_array().ok_or("lib")?;
            w.u(u_of(lib.first().ok_or("missing encoding operand")?)?);
            w.u(u_of(lib.get(1).ok_or("missing encoding operand")?)?);
            let h = hex_bytes(lib.get(2).ok_or("missing encoding operand")?)?;
            if h.len() < 2 {
                return Err("lib hash".into());
            }
            w.raw(h.get(..2).ok_or("lib hash")?);
        }
    }
    Ok(())
}

/// Encode a decoded document JSON object to file-form `.sbrd` bytes.
pub fn encode_doc(doc: &Value) -> Result<Vec<u8>, String> {
    encode_doc_with_options(doc, EncoderOptions::default())
}

/// Encode with independent fusion and CLASS choices for grammar-2 op lists.
pub fn encode_doc_with_options(doc: &Value, options: EncoderOptions) -> Result<Vec<u8>, String> {
    let _author = crate::fuel::AuthorScope::enter();
    admit_author_value(doc)?;
    v02_tables_ext::take_use_alias();
    let out = encode_document(doc, options);
    if v02_tables_ext::take_use_alias() && doc["grammar"] == 2 {
        return Err("USE id cannot be represented in grammar 2 without aliasing another symbol".into());
    }
    out
}

/// Serialize already-admitted, bounded expansion data using the caller's ledger.
pub(crate) fn encode_doc_in_scope(doc: &Value) -> Result<Vec<u8>, String> {
    encode_document(doc, EncoderOptions::default())
}

/// Python's pin_canvas follows selections through symbols, patterns and repeats.
fn pin_line_art(canvas: &Value, chunks: &[Value]) -> Option<Value> {
    use crate::lstyle::{recipe, row_number};
    use std::collections::HashSet;
    let entries = match canvas.get("ops") { Some(v) => v.as_array()?.as_slice(), None => &[] };
    if entries.iter().any(|op| op[0] == "REQLIB" && op[1] == 17) { return None; }
    let mut rows = HashSet::new();
    let mut selections = HashSet::new();
    let mut lists = vec![entries];
    lists.extend(chunks.iter().filter_map(|c| c["ops"].as_array().map(Vec::as_slice)));
    let mut direct = false;
    while let Some(list) = lists.pop() {
        for op in list {
            match op[0].as_str().unwrap_or("") {
                "SSTYLE" if op[2].get("kind").and_then(Value::as_u64).and_then(recipe::catalogue).is_some() => {
                    rows.extend(op[1].as_u64());
                }
                "LSTYLE" => {
                    let kind = op[1].as_u64().unwrap_or(0);
                    direct |= recipe::catalogue(kind).is_some();
                    selections.extend(row_number(kind));
                }
                name => if let Some(body) = airtrim::body_index(name).and_then(|i| op[i].as_array()) {
                    lists.push(body);
                },
            }
        }
    }
    if !direct && rows.is_disjoint(&selections) { return None; }
    let mut pinned = canvas.clone();
    let mut ops = entries.to_vec();
    ops.push(json!(["REQLIB",17,1,{"$hex": recipe::HASH}]));
    pinned.as_object_mut()?.insert("ops".into(), Value::Array(ops));
    Some(pinned)
}

fn encode_document(doc: &Value, options: EncoderOptions) -> Result<Vec<u8>, String> {
    let v02 = doc["grammar"] == hdr02::GRAMMAR;
    let mut w = W::for_ops(v02.then_some(options));
    let form = doc["form"].as_str().unwrap_or("file");
    if form == "file" {
        w.raw(FILE_MAGIC);
    }
    let chunks = doc["chunks"].as_array().ok_or("chunks")?;
    let caps = if doc["caps"].is_null() { 0 } else { u_of(&doc["caps"])? };
    let mut chunks = chunks.as_slice();
    let nocrc = v02 && doc["nocrc"] == true;
    if v02 {
        let mut canvas = doc.get("canvas");
        // Accept a leading logical H when migrating a decoded alpha document.
        if let Some((h, rest)) = chunks.split_first().filter(|(c, _)| c["type"] == "H") {
            if canvas.is_some() { return Err("two canvases".into()); }
            canvas = Some(h);
            chunks = rest;
        }
        let libset = if doc["libset"].is_null() { hdr02::DEFAULT_LIBSET } else { u_of(&doc["libset"])? };
        let pinned = canvas.and_then(|canvas| pin_line_art(canvas, chunks));
        hdr02::write_header(&mut w, doc, caps, libset, pinned.as_ref().or(canvas), nocrc)?;
    } else {
        w.u8(if doc["version"].is_null() { 1 } else { byte_of(&doc["version"])? });
        w.u(caps);
        let libset = if doc["libset"].is_null() { 0 } else { u_of(&doc["libset"])? };
        write_libset(&mut w, doc, libset)?;
    }
    // A decoded T carries the checksum of its received payload. Canonical
    // spelling must never change which F records are admitted by the receiver.
    // Authored F chunks carry the alpha template CRC; grammar 2 binds to the grammar-2 payload.
    let rebound: Vec<Value>;
    if v02 {
        let mut owned = Vec::with_capacity(chunks.len());
        for c in chunks {
            let mut c = c.clone();
            if c.get("type").and_then(Value::as_str) == Some("F") && c.get("received_tcrc").is_none() {
                let tid = c.get("tid").and_then(Value::as_u64);
                // A tid can be reused by a later T chunk, so match the template whose alpha CRC the F carries.
                for t in chunks.iter().filter(|t| {
                    t.get("type").and_then(Value::as_str) == Some("T")
                        && t.get("tid").and_then(Value::as_u64) == tid
                        && t.get("received_tcrc").is_none()
                }) {
                    let alpha = match chunk_payload_for_grammar(t, None) {
                        Ok(payload) => u64::from(crc16(&payload)),
                        // A native template is bound to its default grammar-2 payload.
                        Err(e) if e == REQUIRES_GRAMMAR_2 => {
                            u64::from(crc16(&chunk_payload_for_grammar(t, Some(EncoderOptions::default()))?))
                        }
                        Err(e) => return Err(e),
                    };
                    let new = u64::from(crc16(&chunk_payload_for_grammar(t, Some(options))?));
                    if c.get("tcrc").and_then(Value::as_u64) == Some(alpha) && new != alpha {
                        if let Some(slot) = c.get_mut("tcrc") {
                            *slot = json!(new);
                        }
                        break;
                    }
                }
            }
            owned.push(c);
        }
        rebound = owned;
        chunks = rebound.as_slice();
    }
    let bindings: std::collections::HashSet<_> = chunks.iter()
        .filter(|c| c["type"] == "F")
        .filter_map(|c| Some((c["tid"].as_u64()?,c["tcrc"].as_u64()?))).collect();
    for c in chunks {
        let typ = c["type"].as_str().unwrap_or("?");
        let cmode = c.get("cmode").and_then(|v| v.as_u64()).unwrap_or(0);
        // The 0.2 reference writer defaults to raw frames for logical chunks.
        if !v02 && cmode != 0 {
            return Err(format!("compressed chunk {typ} is not re-encoded (cmode {cmode})"));
        }
        let (tb, payload) = match (v02, typ) {
            (true, "D") => drawing02(c, options)?,
            (true, "H" | "L") => return Err("invalid logical chunk for grammar 2".into()),
            _ => (typ.as_bytes().first().copied().unwrap_or(b'?'), chunk_payload_for_grammar(c, v02.then_some(options))?),
        };
        if typ == "T" {
            if let (Some(tid),Some(original)) = (c["tid"].as_u64(),c["tcrc"].as_u64()) {
                let canonical = u64::from(crc16(&payload));
                if original != canonical && (bindings.contains(&(tid,original)) || bindings.contains(&(tid,canonical))) {
                    return Err("canonical encoding would change a form binding; edit the received template with its receipt".into());
                }
            }
        }
        check_encoder_work(1)?;
        w.raw(&frame_with_crc(tb, &payload, !nocrc)?);
    }
    check_encoder_work(1)?;
    Ok(w.b)
}

mod airtrim;
mod pathpick;
pub use airtrim::encode_for_air;

mod editor;
pub use editor::edit_frame;

/// Split a file into chunk records for the on-air byte counter.
#[deny(clippy::arithmetic_side_effects)]
pub fn chunk_account(bytes: &[u8]) -> Vec<(char, usize)> {
    let _scope = crate::fuel::Scope::enter();
    if bytes.len() > crate::fuel::MAX_INPUT_BYTES { return Vec::new(); }
    let mut r = R::new(bytes.strip_prefix(FILE_MAGIC).unwrap_or(bytes));
    let Ok(with_crc) = hdr02::skip_stream_header(&mut r) else { return Vec::new() };
    let mut out = Vec::new();
    while r.p < r.end {
        let start = r.p;
        let Ok(tb) = r.u8() else { break };
        let Ok(n) = r.size() else { break };
        if r.raw(n).is_err() || (with_crc && r.raw(2).is_err()) {
            break;
        }
        let Some(size) = r.p.checked_sub(start) else { break };
        out.push((char::from(tb & 0x7f), size));
    }
    out
}

#[cfg(test)]
mod cast_tests {
    use super::*;

    #[test]
    fn authored_integer_fields_preserve_valid_boundaries() {
        assert_eq!(u_of(&serde_json::json!(u64::MAX)), Ok(u64::MAX));
        assert!(u_of(&serde_json::json!(-1)).is_err());
        assert!(i_of(&serde_json::json!(u64::MAX)).is_err());
        assert_eq!(i_of(&serde_json::json!(i64::MIN)), Ok(i64::MIN));
        assert_eq!(byte_of(&serde_json::json!(255)), Ok(255));
        assert!(byte_of(&serde_json::json!(256)).is_err());
        assert_eq!(pack_delta_nibbles(-8, 7), 0x87);
        assert_eq!(zz(i64::MIN), u64::MAX);
        assert_eq!(zz(i64::MAX), u64::MAX - 1);
        let mut w = W::new();
        w.u(u64::MAX);
        assert_eq!(w.b, [255, 255, 255, 255, 255, 255, 255, 255, 255, 1]);
    }
}

#[cfg(test)]
mod authoring_json_tests {
    use super::*;
    #[test]
    fn authoring_json_admits_combined_utf8_bytes_before_parse() {
        let _receive = crate::fuel::Scope::enter();
        assert!(crate::fuel::charge(crate::fuel::LIMIT));
        let values = ["{}", "[]"];
        assert!(with_authoring_json_at_limit(values, 4, |[a, b]| {
            assert!(crate::fuel::authoring());
            assert!(a.is_object() && b.is_array());
            Ok(())
        }).is_ok());
        let result = with_authoring_json_at_limit(values, 3, |_| panic!("already over cap"));
        assert_eq!(result, Err::<(), _>("authoring JSON exceeds SCRIBE input limit".to_owned()));
        assert_eq!(crate::fuel::remaining(), 0);
    }

}
