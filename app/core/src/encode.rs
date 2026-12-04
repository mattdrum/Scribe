//! SCRIBE encoder. Field layout follows `scribe/scribe/format.py` so a decoded
//! document re-encodes to the same bytes as the Python reference.

use crate::decode::known_code;
use crate::read::{crc16, R};
use crate::stx;
use serde_json::Value;

const FILE_MAGIC: &[u8] = b"\x89SCRB\r\n\x1a";

pub(crate) struct W {
    pub(crate) b: Vec<u8>,
}

impl W {
    pub(crate) fn new() -> Self {
        Self { b: Vec::new() }
    }
    pub(crate) fn u8(&mut self, v: u8) {
        self.b.push(v);
    }
    pub(crate) fn u(&mut self, mut v: u64) {
        loop {
            let x = (v & 0x7f) as u8;
            v >>= 7;
            if v != 0 {
                self.b.push(x | 0x80);
            } else {
                self.b.push(x);
                return;
            }
        }
    }
    pub(crate) fn s(&mut self, v: i64) {
        self.u(zz(v));
    }
    pub(crate) fn raw(&mut self, d: &[u8]) {
        self.b.extend_from_slice(d);
    }
    pub(crate) fn tstr(&mut self, t: &str) {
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

fn zz(v: i64) -> u64 {
    ((v << 1) ^ (v >> 63)) as u64
}

struct Pen {
    x: i64,
    y: i64,
    shift: u32,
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

fn i_of(v: &Value) -> Result<i64, String> {
    v.as_i64().or_else(|| v.as_u64().map(|u| u as i64)).or_else(|| v.as_f64().map(|f| f as i64)).ok_or_else(|| format!("expected int, got {v}"))
}

fn xy(v: &Value) -> Result<(i64, i64), String> {
    let a = v.as_array().ok_or("point")?;
    Ok((i_of(&a[0])?, i_of(&a[1])?))
}

pub(crate) fn hex_bytes(v: &Value) -> Result<Vec<u8>, String> {
    let s = v.get("$hex").and_then(|h| h.as_str()).ok_or("expected $hex")?;
    parse_hex(s)
}

fn parse_hex(s: &str) -> Result<Vec<u8>, String> {
    if s.len() % 2 != 0 {
        return Err("odd hex".into());
    }
    (0..s.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&s[i..i + 2], 16).map_err(|e| e.to_string()))
        .collect()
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
        for i in (0..v.len()).step_by(2) {
            w.u8((((v[i] & 0xf) as u8) << 4) | ((v[i + 1] & 0xf) as u8));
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
        let dx = x - prev.0;
        let dy = y - prev.1;
        if dx % q != 0 || dy % q != 0 {
            return Err(format!("point not on quantum {q}"));
        }
        out.push(dx / q);
        out.push(dy / q);
        prev = (x, y);
    }
    Ok(out)
}

fn pts1_to_deltas(pts: &[i64], q: i64) -> Result<Vec<i64>, String> {
    let mut prev = 0i64;
    let mut out = Vec::new();
    for &x in pts {
        let d = x - prev;
        if d % q != 0 {
            return Err("slist quantum".into());
        }
        out.push(d / q);
        prev = x;
    }
    Ok(out)
}

fn enc_chain(w: &mut W, pen: &mut Pen, groups: &[Vec<(i64, i64)>], lay: Layout) -> Result<(), String> {
    let q = 1i64 << pen.shift;
    let mut deltas = Vec::new();
    let mut cur = (pen.x, pen.y);
    for g in groups {
        if g.len() < lay.npts {
            return Err("short curve group".into());
        }
        for &(pref, idx) in lay.steps {
            let rf = match pref {
                Pref::Cur => cur,
                Pref::At(i) => g[i],
            };
            let dx = g[idx].0 - rf.0;
            let dy = g[idx].1 - rf.1;
            if dx % q != 0 || dy % q != 0 {
                return Err("chain quantum".into());
            }
            deltas.push(dx / q);
            deltas.push(dy / q);
        }
        cur = g[lay.end];
    }
    let nib = nib_ok(&deltas);
    w.u(((groups.len() as u64) << 1) | u64::from(nib));
    if nib {
        let mut v = deltas;
        if v.len() % 2 != 0 {
            v.push(0);
        }
        for i in (0..v.len()).step_by(2) {
            w.u8((((v[i] & 0xf) as u8) << 4) | ((v[i + 1] & 0xf) as u8));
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
            Pref::At(i) => pts[i],
        };
        w.s(pts[idx].0 - rf.0);
        w.s(pts[idx].1 - rf.1);
    }
    pen.x = pts[lay.end].0;
    pen.y = pts[lay.end].1;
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
                let k = i_of(&row[0])? as u64;
                w.u(k);
                if k & 1 == 1 {
                    w.tstr(row[1].as_str().unwrap_or(""));
                } else {
                    w.s(i_of(&row[1])?);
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
                w.tstr(row[0].as_str().unwrap_or(""));
                enc_field(w, "slist", &row[1])?;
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
                    for i in 0..3 {
                        let x = i_of(&p[i])?;
                        deltas.push(x - prev[i]);
                        prev[i] = x;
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
                    w.s(i - prev);
                    prev = i;
                }
            }
        }
        "GL" => {
            let a = a.as_array().ok_or("GL")?;
            let q = i_of(&a[0])? as u8;
            let pts = points_of(&a[1])?;
            w.u8(q);
            enc_deltas(w, &pts_to_deltas(&pts, 1i64 << q)?);
        }
        _ => return Err(format!("bad field {f}")),
    }
    Ok(())
}

fn enc_one(w: &mut W, pen: &mut Pen, f: &str, a: &Value) -> Result<(), String> {
    match f {
        "u" => w.u(i_of(a)? as u64),
        "s" => w.s(i_of(a)?),
        "b" => w.u8(i_of(a)? as u8),
        "str" => w.tstr(a.as_str().unwrap_or("")),
        "P" => {
            let (x, y) = xy(a)?;
            w.s(x - pen.x);
            w.s(y - pen.y);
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
                w.u(i_of(v)? as u64);
            }
        }
        "stops" => {
            let a = a.as_array().ok_or("stops")?;
            w.u(a.len() as u64);
            for s in a {
                let s = s.as_array().ok_or("stop")?;
                w.u8(i_of(&s[0])? as u8);
                w.u(i_of(&s[1])? as u64);
            }
        }
        "TBL" => enc_table(w, a)?,
        "ops" => {
            let inner = W::new();
            let mut iw = inner;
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
    let flags = i_of(&a[0])? as u8;
    let colw = a[1].as_array().ok_or("colw")?;
    let rowh = i_of(&a[2])?;
    let cells = a[3].as_array().ok_or("cells")?;
    w.u8(flags);
    w.u(colw.len() as u64);
    w.u(cells.len() as u64);
    w.u(rowh as u64);
    for c in colw {
        w.u(i_of(c)? as u64);
    }
    for row in cells {
        for cell in row.as_array().ok_or("row")? {
            if let Some(s) = cell.as_str() {
                let d = s.as_bytes();
                w.u((d.len() as u64) << 1);
                w.raw(d);
            } else if let Some(arr) = cell.as_array() {
                if arr.first().and_then(|v| v.as_str()) == Some("F") {
                    w.u((i_of(&arr[1])? as u64) << 1 | 1);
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
        w.u(i_of(&n[0])? as u64);
        let nb = i_of(&n[1])? as u8;
        let v = i_of(&n[2])?;
        if v != pv {
            w.u8(nb | 0x80);
            w.u8(v as u8);
            pv = v;
        } else {
            w.u8(nb & 0x7f);
        }
        w.u(i_of(&n[3])? as u64);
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
        let t = i_of(&k[0])?;
        let v = i_of(&k[1])?;
        w.u((t - pt) as u64);
        w.s(v - pv);
        pt = t;
        pv = v;
    }
    Ok(())
}

const TIME_EPOCH: i64 = 1_735_689_600;
const SERIES_BLOCK: usize = 32;

fn prec_of(v: &Value) -> Option<(u8, u8, u8, u64)> {
    let a = v.get("$prec")?.as_array()?;
    let c = i_of(&a[0]).ok()? as u8;
    let e = i_of(&a[1]).ok()? as u8;
    let t = i_of(&a[2]).ok()? as u8;
    let d = i_of(&a[3]).ok()? as u64;
    if c == 0 && e == 0 && t == 0 && d == 0 {
        None
    } else {
        Some((c, e, t, d))
    }
}

fn split_prec<'a>(args: &'a [Value], n: usize) -> (&'a [Value], Option<(u8, u8, u8, u64)>) {
    if args.len() > n {
        if let Some(pr) = prec_of(&args[n]) {
            return (&args[..n], Some(pr));
        }
    }
    (&args[..n.min(args.len())], None)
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
            "u" => w.u(i_of(v)? as u64),
            "s" => w.s(i_of(v)?),
            "b" => w.u8(i_of(v)? as u8),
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
        let mut n = i_of(v)?;
        if i == flag_idx && pr.is_some() {
            n |= 128;
        }
        match *k {
            "u" => w.u(n as u64),
            "s" => w.s(n),
            "b" => w.u8(n as u8),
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
    let ele = &a[3];
    let tm = &a[4];
    let cmt = a[7].as_str().unwrap_or("");
    let fl = u8::from(!ele.is_null())
        | (u8::from(!tm.is_null()) << 1)
        | (u8::from(!cmt.is_empty()) << 2)
        | (u8::from(pr.is_some()) << 7);
    w.u(i_of(&a[0])? as u64);
    w.u8(fl);
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    w.s(i_of(&a[1])?);
    w.s(i_of(&a[2])?);
    if !ele.is_null() {
        w.s(i_of(ele)?);
    }
    if !tm.is_null() {
        let tl = pr.map(|p| p.2).unwrap_or(0);
        w.s(i_of(tm)? - TIME_EPOCH * 10i64.pow(tl as u32));
    }
    w.u(i_of(&a[5])? as u64);
    w.tstr(a[6].as_str().unwrap_or(""));
    if !cmt.is_empty() {
        w.tstr(cmt);
    }
    Ok(())
}

fn enc_route(w: &mut W, args: &[Value]) -> Result<(), String> {
    let (a, pr) = split_prec(args, 4);
    w.u(i_of(&a[0])? as u64);
    w.tstr(a[1].as_str().unwrap_or(""));
    w.u8(i_of(&a[2])? as u8 | if pr.is_some() { 128 } else { 0 });
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    let items = a[3].as_array().ok_or("route")?;
    w.u(items.len() as u64);
    let mut pla = 0i64;
    let mut plo = 0i64;
    for it in items {
        let it = it.as_array().ok_or("route item")?;
        if it[0].as_str() == Some("w") {
            w.u((i_of(&it[1])? as u64) << 1 | 1);
        } else {
            let la = i_of(&it[1])?;
            let lo = i_of(&it[2])?;
            w.u(0);
            w.s(la - pla);
            w.s(lo - plo);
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
    i_of(&a[k])
}

fn enc_track(w: &mut W, args: &[Value]) -> Result<(), String> {
    let (a, pr) = split_prec(args, 4);
    let flags = i_of(&a[2])? as u8;
    let segs = a[3].as_array().ok_or("segs")?;
    let has_e = flags & 1 != 0;
    let has_t = flags & 2 != 0;
    let tl = pr.map(|p| p.2).unwrap_or(0);
    let mut dts = Vec::new();
    if has_t {
        for sg in segs {
            let sg = sg.as_array().ok_or("seg")?;
            for w in sg.windows(2) {
                dts.push(point_i(&w[1], 3)? - point_i(&w[0], 3)?);
            }
        }
    }
    let regular = has_t && !dts.is_empty() && dts.iter().all(|d| *d == dts[0]);
    w.u(i_of(&a[0])? as u64);
    w.tstr(a[1].as_str().unwrap_or(""));
    w.u8(flags | if regular { 4 } else { 0 } | if pr.is_some() { 128 } else { 0 });
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    if regular {
        w.u(dts[0] as u64);
    }
    w.u(segs.len() as u64);
    for sg in segs {
        let sg = sg.as_array().ok_or("seg")?;
        w.u(sg.len() as u64);
        if sg.is_empty() {
            continue;
        }
        w.s(point_i(&sg[0], 0)?);
        w.s(point_i(&sg[0], 1)?);
        if has_e {
            w.s(point_i(&sg[0], 2)?);
        }
        if has_t {
            w.s(point_i(&sg[0], 3)? - TIME_EPOCH * 10i64.pow(tl as u32));
        }
        let diff = |k: usize| -> Result<Vec<i64>, String> {
            (1..sg.len()).map(|i| Ok(point_i(&sg[i], k)? - point_i(&sg[i - 1], k)?)).collect()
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
    w.u(i_of(&a[0])? as u64);
    w.tstr(a[1].as_str().unwrap_or(""));
    w.u8(i_of(&a[2])? as u8 | if pr.is_some() { 128 } else { 0 });
    if let Some(pr) = pr {
        write_prec(w, pr);
    }
    let rings = a[3].as_array().ok_or("rings")?;
    w.u(rings.len() as u64);
    for ring in rings {
        let ring = ring.as_array().ok_or("ring")?;
        w.u(ring.len() as u64);
        if ring.is_empty() {
            continue;
        }
        w.s(point_i(&ring[0], 0)?);
        w.s(point_i(&ring[0], 1)?);
        let mut d0 = Vec::new();
        let mut d1 = Vec::new();
        for i in 1..ring.len() {
            d0.push(point_i(&ring[i], 0)? - point_i(&ring[i - 1], 0)?);
            d1.push(point_i(&ring[i], 1)? - point_i(&ring[i - 1], 1)?);
        }
        enc_series(w, &d0);
        enc_series(w, &d1);
    }
    Ok(())
}

fn enc_mopt(w: &mut W, args: &[Value]) -> Result<(), String> {
    let flags = i_of(&args[0])? as u8;
    let units = i_of(&args[1])? as u8;
    let fmt = i_of(&args[2])? as u8;
    let mut ext = if args.len() > 3 && !args[3].is_null() { i_of(&args[3])? as u8 } else { 0 };
    let date = args.get(4).filter(|v| !v.is_null());
    let datum = if args.len() > 5 && !args[5].is_null() { i_of(&args[5])? as u64 } else { 0 };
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
            w.u(i_of(date.unwrap())? as u64);
        }
        if ext & 8 != 0 {
            w.u(datum);
        }
    }
    Ok(())
}

fn enc_mdecl(w: &mut W, args: &[Value]) -> Result<(), String> {
    let date = args.get(3).filter(|v| !v.is_null());
    w.u8(i_of(&args[0])? as u8);
    w.u(i_of(&args[1])? as u64);
    w.u8(i_of(&args[2])? as u8 | if date.is_some() { 2 } else { 0 });
    if let Some(d) = date {
        w.u(i_of(d)? as u64);
    }
    Ok(())
}

fn enc_mlayer(w: &mut W, args: &[Value]) -> Result<(), String> {
    let area = args.get(3).filter(|v| v.is_array());
    w.u8(i_of(&args[0])? as u8);
    w.u8(i_of(&args[1])? as u8 | if area.is_some() { 1 } else { 0 });
    w.u(i_of(&args[2])? as u64);
    if let Some(area) = area {
        for v in area.as_array().unwrap() {
            w.s(i_of(v)?);
        }
    }
    Ok(())
}

fn enc_legend(w: &mut W, args: &[Value]) -> Result<(), String> {
    w.u8(i_of(&args[0])? as u8);
    let entries = args[1].as_array().ok_or("legend")?;
    w.u(entries.len() as u64);
    for e in entries {
        let e = e.as_array().ok_or("entry")?;
        w.u8(i_of(&e[0])? as u8);
        w.u(i_of(&e[1])? as u64);
        w.tstr(e[2].as_str().unwrap_or(""));
    }
    Ok(())
}

fn enc_codec(w: &mut W, name: &str, args: &[Value]) -> Result<(), String> {
    match name {
        "CHARTX" => crate::parametric::encode(name, w, args)?,
        "PRIM" => crate::parametric::encode(name, w, args)?,
        "TFX" => crate::parametric::encode(name, w, args)?,
        "TEXTURE" => crate::parametric::encode(name, w, args)?,
        "MATH" => crate::parametric::encode(name, w, args)?,
        "DIAGRAM" => crate::parametric::encode(name, w, args)?,
        "ALT" => crate::parametric::encode(name, w, args)?,
        "SCHEM" => {
            let b = hex_bytes(&args[0])?;
            w.raw(&b);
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
        other => return Err(format!("codec {other}")),
    }
    Ok(())
}

fn code_of(name: &str) -> Option<(u8, &'static [&'static str])> {
    for c in 0..=255u8 {
        if let Some((n, f)) = known_code(c) {
            if n == name {
                return Some((c, f));
            }
        }
    }
    None
}

fn enc_ops(w: &mut W, pen: &mut Pen, ops: &Value) -> Result<(), String> {
    let ops = ops.as_array().ok_or("ops")?;
    for op in ops {
        enc_op(w, pen, op)?;
    }
    Ok(())
}

/// Per-command payload sizes with the same coordinate history as the encoder.
pub fn command_sizes(ops: &Value) -> Result<Vec<u32>, String> {
    let mut w = W::new();
    let mut pen = Pen { x: 0, y: 0, shift: 0 };
    ops.as_array().ok_or("ops")?.iter().map(|op| {
        w.b.clear();
        enc_op(&mut w, &mut pen, op)?;
        Ok(w.b.len() as u32)
    }).collect()
}

fn enc_op(w: &mut W, pen: &mut Pen, op: &Value) -> Result<(), String> {
    let op = op.as_array().ok_or("op")?;
    let name = op[0].as_str().ok_or("op name")?;
    let (code, fields) = code_of(name).ok_or_else(|| format!("unknown op {name}"))?;
    w.u8(code);
    let args = &op[1..];
    if fields == ["!"] {
        let mut sub = W::new();
        enc_codec(&mut sub, name, args)?;
        w.u(sub.b.len() as u64);
        w.raw(&sub.b);
        return Ok(());
    }
    if args.len() < fields.len() {
        return Err(format!("{name} short"));
    }
    for (f, a) in fields.iter().zip(args.iter()) {
        if *f == "str" && a.as_object().and_then(|o| o.get("$raw")).is_some() {
            let s = a["$raw"].as_str().unwrap_or("");
            let d = s.as_bytes();
            w.u((d.len() as u64) << 1);
            w.raw(d);
        } else {
            enc_one(w, pen, f, a)?;
        }
    }
    if name == "SHIFT" {
        pen.shift = i_of(&args[0])? as u32;
    }
    Ok(())
}

fn write_ops(w: &mut W, c: &Value) -> Result<(), String> {
    let mut pen = Pen { x: 0, y: 0, shift: 0 };
    enc_ops(w, &mut pen, &c["ops"])
}

fn chunk_payload(c: &Value) -> Result<Vec<u8>, String> {
    let typ = c["type"].as_str().unwrap_or("");
    let mut w = W::new();
    match typ {
        "H" => {
            w.u(i_of(&c["w"])? as u64);
            w.u(i_of(&c["h"])? as u64);
            w.u(i_of(&c["bg"])? as u64);
            write_ops(&mut w, c)?;
        }
        "D" => {
            w.u8(i_of(&c["pass"])? as u8);
            write_ops(&mut w, c)?;
        }
        "T" => {
            w.u(i_of(&c["tid"])? as u64);
            w.u(i_of(&c["w"])? as u64);
            w.u(i_of(&c["h"])? as u64);
            w.u(i_of(&c["bg"])? as u64);
            write_ops(&mut w, c)?;
        }
        "S" | "A" | "u" | "r" => write_ops(&mut w, c)?,
        "G" => {
            w.u(i_of(&c["page"])? as u64);
            w.tstr(c["title"].as_str().unwrap_or(""));
        }
        "X" | "x" => {
            w.u(i_of(&c["ext_id"])? as u64);
            if let Some(data) = c.get("data") {
                if data.get("$hex").is_some() {
                    w.raw(&hex_bytes(data)?);
                }
            }
        }
        "F" => {
            w.u(i_of(&c["tid"])? as u64);
            let crc = i_of(&c["tcrc"])? as u16;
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

fn frame(typ: u8, payload: &[u8]) -> Vec<u8> {
    let mut w = W::new();
    w.u8(typ);
    w.u(payload.len() as u64);
    w.raw(payload);
    let crc = crc16(&w.b);
    w.raw(&crc.to_be_bytes());
    w.b
}

/// Encode a decoded document JSON object to file-form `.sbrd` bytes.
pub fn encode_doc(doc: &Value) -> Result<Vec<u8>, String> {
    let mut w = W::new();
    let form = doc["form"].as_str().unwrap_or("file");
    if form == "file" {
        w.raw(FILE_MAGIC);
    }
    let v = i_of(&doc["version"]).unwrap_or(1) as u8;
    let uses_v2 = doc["chunks"].as_array().into_iter().flatten().any(|c| crate::parametric::uses_v2(&c["ops"]));
    w.u8(if uses_v2 { v.max(2) } else { v });
    w.u(i_of(&doc["caps"]).unwrap_or(0) as u64);
    let libset = i_of(&doc["libset"]).unwrap_or(0) as u64;
    w.u(libset);
    if libset == 0 {
        let libs = doc["libs"].as_array().cloned().unwrap_or_default();
        w.u(libs.len() as u64);
        for lib in libs {
            let lib = lib.as_array().ok_or("lib")?;
            w.u(i_of(&lib[0])? as u64);
            w.u(i_of(&lib[1])? as u64);
            let h = hex_bytes(&lib[2])?;
            if h.len() < 2 {
                return Err("lib hash".into());
            }
            w.raw(&h[..2]);
        }
    }
    for c in doc["chunks"].as_array().ok_or("chunks")? {
        let typ = c["type"].as_str().unwrap_or("?");
        let tb = typ.as_bytes().first().copied().unwrap_or(b'?');
        let cmode = c.get("cmode").and_then(|v| v.as_u64()).unwrap_or(0);
        if cmode != 0 {
            return Err(format!("compressed chunk {typ} is not re-encoded (cmode {cmode})"));
        }
        let payload = chunk_payload(c)?;
        w.raw(&frame(tb, &payload));
    }
    Ok(w.b)
}

/// Split a file into chunk records for the on-air byte counter.
pub fn chunk_account(bytes: &[u8]) -> Vec<(char, usize)> {
    let mut r = R::new(bytes);
    if bytes.len() >= 8 && bytes.starts_with(FILE_MAGIC) {
        r.p = 8;
    }
    let _ = r.u8();
    let _ = r.u();
    let libset = r.u().unwrap_or(0);
    if libset == 0 {
        if let Ok(n) = r.u() {
            for _ in 0..n {
                let _ = r.u();
                let _ = r.u();
                r.p += 2;
            }
        }
    }
    let mut out = Vec::new();
    while r.p < r.end {
        let start = r.p;
        let Ok(tb) = r.u8() else { break };
        let Ok(n) = r.u() else { break };
        if r.raw(n as usize).is_err() {
            break;
        }
        r.p += 2;
        out.push((tb as char, r.p - start));
    }
    out
}
