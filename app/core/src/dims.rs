//! Dimension annotations, XOP extension 64. Labels match `scribe.dims.labels`.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::decode::tstr;
use crate::read::{R, ReadError};
use serde_json::{json, Value};

const UNIT_NAMES: [&str; 8] = ["mm", "cm", "m", "in", "ft", "λ", "km", "mil"];
const UNIT_MM: [f64; 8] = [1.0, 10.0, 1000.0, 25.4, 304.8, 1.0, 1e6, 0.0254];
const C_MM_MHZ: f64 = 299792.458;
const LAM: u8 = 5;
const MM: u8 = 0;

const MATERIALS: [&str; 10] = [
    "aluminium", "copper", "steel", "galvanized steel", "stainless steel", "brass", "fibreglass", "PVC",
    "copper-clad steel", "wood",
];
const POLARIZATION: [&str; 5] = ["horizontal", "vertical", "RHCP", "LHCP", "slant 45"];
const MATCHES: [&str; 11] = [
    "direct 50 ohm", "gamma", "hairpin", "beta", "T-match", "1:1 balun", "4:1 balun", "9:1 unun", "49:1 unun",
    "folded dipole", "none",
];

#[derive(Clone, Debug)]
pub struct Opts {
    pub unit: Option<u8>,
    pub prec: Option<u8>,
    pub tol: Option<u64>,
    pub tolpm: Option<(u64, u64)>,
    pub text: Option<String>,
    pub reference: bool,
    pub suffix: bool,
}

#[derive(Clone, Debug)]
pub enum Item {
    Setup { model: u8, disp: u8, prec: u8, tsize: u8, mult: u64, freq: u64, nosuffix: bool },
    Lin { a: (i64, i64, i64), b: (i64, i64, i64), off: Option<Off>, opts: Option<Opts> },
    Chain { axis: u8, base: (i64, i64, i64), oaxis: u8, d: i64, gaps: Vec<i64>, overall: bool, opts: Option<Opts> },
    Rad { diam: bool, axis: u8, c: (i64, i64, i64), r: u64, ang: u8, opts: Option<Opts> },
    Ang { v: (i64, i64, i64), p1: (i64, i64, i64), p2: (i64, i64, i64), arc: u64, opts: Option<Opts> },
    Note { anchor: (i64, i64, i64), dx: i64, dy: i64, text: String, flags: u8 },
    Param { title: Option<String>, x: u64, y: u64, right: bool, rows: Vec<(ParamKey, ParamVal)> },
    Ext(Vec<u8>),
    Stop(u8),
}

#[derive(Clone, Debug)]
pub enum Off {
    Axis(u8, i64),
    Vec(i64, i64, i64),
}

#[derive(Clone, Debug)]
pub enum ParamKey {
    Id(u8),
    Custom(String),
}
#[derive(Clone, Debug)]
pub enum ParamVal {
    Num(i64),
    Text(String),
}

#[derive(Clone, Copy)]
pub struct Setup {
    pub model: u8,
    pub disp: u8,
    pub prec: u8,
    pub tsize: u8,
    pub mult: u64,
    pub freq: u64,
    pub nosuffix: bool,
}

impl Setup {
    pub fn new() -> Self {
        Self { model: MM, disp: MM, prec: 0, tsize: 0, mult: 0, freq: 0, nosuffix: false }
    }
    pub fn text_size(self) -> f64 {
        if self.tsize == 0 { 7.0 } else { 4.0 + self.tsize as f64 }
    }
}

// Fixed estimates so native and WASM debit the same number of work units.
const ITEM_BYTES: usize = 192;
const PARAM_ROW_BYTES: usize = 64;
const _: () = {
    assert!(std::mem::size_of::<Item>() <= ITEM_BYTES);
    assert!(std::mem::size_of::<(ParamKey, ParamVal)>() <= PARAM_ROW_BYTES);
};

pub fn decode(data: &[u8]) -> Vec<Item> {
    let _fuel = crate::fuel::Scope::enter();
    if data.len() > crate::fuel::MAX_INPUT_BYTES {
        return Vec::new();
    }
    let mut r = R::new(data);
    let mut out = Vec::new();
    let mut pen = (0i64, 0i64, 0i64);
    while r.more() {
        let Ok(head) = r.u8() else { break };
        // Retained item storage must be admitted before decoding/staging it.
        // Double the inline size to account for geometric Vec capacity growth.
        if !crate::fuel::charge(ITEM_BYTES.saturating_mul(2)) { break; }
        let (k, fl) = (head & 15, head >> 4);
        if (7..=14).contains(&k) {
            if r.size().and_then(|n| r.raw(n)).is_err() { out.push(Item::Stop(k)); break; }
            continue;
        }
        let item = (|| -> Result<Item, ReadError> {
            match k {
                0 => {
                    let a = r.u8()?;
                    let b = r.u8()?;
                    let mult = if fl & 1 != 0 { r.u()? } else { 0 };
                    let freq = if fl & 2 != 0 { r.u()? } else { 0 };
                    Ok(Item::Setup { model: a & 7, disp: (a >> 3) & 7, prec: b & 15, tsize: b >> 4, mult, freq, nosuffix: fl & 4 != 0 })
                }
                1 => {
                    let a = r3(&mut r, pen)?;
                    let b = r3(&mut r, a)?;
                    let mode = fl & 7;
                    let off = if mode == 0 {
                        None
                    } else if mode <= 3 {
                        Some(Off::Axis(mode.checked_sub(1).ok_or_else(|| ReadError("invalid axis".into()))?, r.s()?))
                    } else {
                        Some(Off::Vec(r.s()?, r.s()?, r.s()?))
                    };
                    let opts = if fl & 8 != 0 { Some(opts(&mut r)?) } else { None };
                    pen = b;
                    Ok(Item::Lin { a, b, off, opts })
                }
                2 => {
                    let base = r3(&mut r, pen)?;
                    let v = r.u()?;
                    let d = r.s()?;
                    let mut gaps = Vec::new();
                    for _ in 0..(v >> 2) {
                        let gap = r.s()?;
                        if !crate::fuel::charge(16) {
                            return Err(ReadError(crate::fuel::EXHAUSTED.into()));
                        }
                        gaps.push(gap);
                    }
                    let opts = if fl & 8 != 0 { Some(opts(&mut r)?) } else { None };
                    pen = base;
                    Ok(Item::Chain { axis: fl & 3, base, oaxis: u8::try_from(v & 3).map_err(|_| ReadError("axis does not fit".into()))?, d, gaps, overall: fl & 4 != 0, opts })
                }
                3 => {
                    let c = r3(&mut r, pen)?;
                    let rr = r.u()?;
                    let ang = r.u8()?;
                    let opts = if fl & 8 != 0 { Some(opts(&mut r)?) } else { None };
                    pen = c;
                    Ok(Item::Rad { diam: fl & 1 != 0, axis: (fl >> 1) & 3, c, r: rr, ang, opts })
                }
                4 => {
                    let v = r3(&mut r, pen)?;
                    let p1 = r3(&mut r, v)?;
                    let p2 = r3(&mut r, v)?;
                    let arc = r.u()?;
                    let opts = if fl & 8 != 0 { Some(opts(&mut r)?) } else { None };
                    pen = v;
                    Ok(Item::Ang { v, p1, p2, arc, opts })
                }
                5 => {
                    let anchor = r3(&mut r, pen)?;
                    let dx = r.s()?;
                    let dy = r.s()?;
                    let text = tstr(&mut r)?;
                    pen = anchor;
                    Ok(Item::Note { anchor, dx, dy, text, flags: fl & 7 })
                }
                6 => {
                    let title = if fl & 1 != 0 { Some(tstr(&mut r)?) } else { None };
                    let x = r.u()?;
                    let y = r.u()?;
                    let n = r.size()?;
                    let mut rows = Vec::new();
                    let result = (|| -> Result<(), ReadError> {
                        for _ in 0..n {
                            let key = r.u8()?;
                            if !crate::fuel::charge(PARAM_ROW_BYTES.saturating_mul(2)) {
                                return Err(ReadError(crate::fuel::EXHAUSTED.into()));
                            }
                            if key == 0 {
                                rows.push((ParamKey::Custom(tstr(&mut r)?), ParamVal::Text(tstr(&mut r)?)));
                            } else {
                                let id = key & 127;
                                let meta = param_meta(id);
                                if key & 128 != 0 || meta.is_some_and(|m| m.1 == "str") {
                                    rows.push((ParamKey::Id(id), ParamVal::Text(tstr(&mut r)?)));
                                } else if meta.is_none() {
                                    let len = r.size()?;
                                    r.raw(len)?;
                                } else if meta.unwrap().1 == "s" {
                                    rows.push((ParamKey::Id(key), ParamVal::Num(r.s()?)));
                                } else {
                                    rows.push((ParamKey::Id(key), ParamVal::Num(r.i()?)));
                                }
                            }
                        }
                        Ok(())
                    })();
                    if let Err(e) = result {
                        if !rows.is_empty() && !crate::fuel::denied() {
                            out.push(Item::Param { title, x, y, right: fl & 2 != 0, rows });
                        }
                        return Err(e);
                    }
                    Ok(Item::Param { title, x, y, right: fl & 2 != 0, rows })
                }
                15 => {
                    let n = r.size()?;
                    Ok(Item::Ext(r.raw(n)?.to_vec()))
                }
                _ => Err(ReadError(format!("kind {k}"))),
            }
        })();
        match item {
            Ok(it) => out.push(it),
            Err(_) => {
                out.push(Item::Stop(k));
                break;
            }
        }
    }
    out
}

fn r3(r: &mut R, pen: (i64, i64, i64)) -> Result<(i64, i64, i64), ReadError> {
    let mut step = |coord: i64| -> Result<i64, ReadError> {
        coord.checked_add(r.s()?).ok_or_else(|| ReadError("dimension coordinate out of range".into()))
    };
    Ok((step(pen.0)?, step(pen.1)?, step(pen.2)?))
}

fn opts(r: &mut R) -> Result<Opts, ReadError> {
    let m = r.u8()?;
    Ok(Opts {
        unit: if m & 1 != 0 { Some(r.u8()?) } else { None },
        prec: if m & 2 != 0 { Some(r.u8()?) } else { None },
        tol: if m & 4 != 0 { Some(r.u()?) } else { None },
        tolpm: if m & 8 != 0 { Some((r.u()?, r.u()?)) } else { None },
        text: if m & 16 != 0 { Some(tstr(r)?) } else { None },
        reference: m & 32 != 0,
        suffix: m & 64 != 0,
    })
}

fn param_meta(key: u8) -> Option<(&'static str, &'static str, f64, &'static str, Option<&'static [&'static str]>)> {
    Some(match key {
        1 => ("Freq", "u", 1.0, "kHz", None),
        2 => ("Gain", "s", 0.1, "dBd", None),
        3 => ("Gain", "s", 0.1, "dBi", None),
        4 => ("F/B", "u", 0.1, "dB", None),
        5 => ("SWR", "u", 0.01, ":1", None),
        6 => ("Feed Z", "u", 0.1, "Ω", None),
        7 => ("Element dia", "u", 0.01, "mm", None),
        8 => ("Material", "enum", 0.0, "", Some(&MATERIALS)),
        9 => ("H beamwidth", "u", 1.0, "°", None),
        10 => ("V beamwidth", "u", 1.0, "°", None),
        11 => ("Boom", "str", 0.0, "", None),
        12 => ("Height", "u", 0.01, "m", None),
        13 => ("Polarization", "enum", 0.0, "", Some(&POLARIZATION)),
        14 => ("Bandwidth", "u", 1.0, "kHz", None),
        15 => ("Weight", "u", 1.0, "g", None),
        16 => ("Rated wind", "u", 1.0, "km/h", None),
        17 => ("Match", "enum", 0.0, "", Some(&MATCHES)),
        18 => ("Source", "str", 0.0, "", None),
        19 => ("Note", "str", 0.0, "", None),
        20 => ("Takeoff", "u", 0.1, "°", None),
        21 => ("Elements", "u", 1.0, "", None),
        22 => ("Max power", "u", 1.0, "W", None),
        23 => ("Wire", "u", 1.0, "AWG", None),
        24 => ("Sections", "u", 1.0, "", None),
        25 => ("Radials", "u", 1.0, "", None),
        26 => ("Model", "u", 1.0, "", None),
        _ => return None,
    })
}

fn fmt_num(v: f64, prec: u8) -> String {
    let s = format!("{:.*}", prec as usize, v);
    if s.starts_with("-0") && s.parse::<f64>().unwrap_or(1.0) == 0.0 {
        s.strip_prefix('-').unwrap_or(&s).to_owned()
    } else {
        s
    }
}

fn unit_factor(model: u8, mult: u64, disp: u8, freq_khz: u64) -> (f64, u8) {
    let unit = |u: u8| UNIT_MM.get(u as usize).copied().unwrap_or(1.0);
    let base = if model == LAM { unit(MM) } else { unit(model) };
    let mm = base * if mult != 0 { mult as f64 / 100.0 } else { 1.0 };
    // an unknown unit code (damaged stream or a newer writer) reads as millimetres
    let disp = if (disp as usize) < UNIT_MM.len() { disp } else { MM };
    if disp == LAM {
        if freq_khz == 0 {
            return (mm / 1.0, MM);
        }
        return (mm / (C_MM_MHZ / (freq_khz as f64 / 1000.0)), LAM);
    }
    (mm / unit(disp), disp)
}

pub(crate) const MAX_DIM_LABEL_BYTES: usize = 4096;

pub(crate) fn value_text_admitted(
    measure: f64, setup: Setup, opts: Option<&Opts>, kind: &str, prefix: &str,
    mut spend: impl FnMut(usize) -> bool,
) -> Option<String> {
    // Work to scan the template and format the bounded numeric body is charged
    // even if the final expanded length is rejected.
    let template = opts.and_then(|o| o.text.as_deref());
    let source_bytes = template.map_or(0, str::len);
    // A two-byte placeholder expands to at least one byte, so a longer
    // template could not fit even if every replacement were one digit.
    if source_bytes > MAX_DIM_LABEL_BYTES.saturating_mul(2)
        || !spend(source_bytes.saturating_mul(2).saturating_add(1)) { return None; }
    let o = opts;
    let (num, unit, tail) = if kind == "ang" {
        let prec = o.and_then(|o| o.prec).unwrap_or(0);
        let num = fmt_num(measure, prec);
        (num, "°".to_string(), "°".to_string())
    } else {
        let disp_req = o.and_then(|o| o.unit).unwrap_or(setup.disp);
        let (f, disp) = unit_factor(setup.model, setup.mult, disp_req, setup.freq);
        let prec = o.and_then(|o| o.prec).unwrap_or(if disp == LAM { setup.prec.max(2) } else { setup.prec });
        let num = fmt_num(measure * f, prec);
        let show = setup.nosuffix == o.map(|o| o.suffix).unwrap_or(false);
        let unit = if show { format!(" {}", UNIT_NAMES.get(usize::from(disp)).copied().unwrap_or("mm")) } else { String::new() };
        let tail = unit.clone();
        (num, unit, tail)
    };
    let prec = if kind == "ang" {
        o.and_then(|o| o.prec).unwrap_or(0)
    } else {
        let disp_req = o.and_then(|o| o.unit).unwrap_or(setup.disp);
        let (_, disp) = unit_factor(setup.model, setup.mult, disp_req, setup.freq);
        o.and_then(|o| o.prec).unwrap_or(if disp == LAM { setup.prec.max(2) } else { setup.prec })
    };
    let scale = 10f64.powi(prec as i32);
    let body = if let Some(tol) = o.and_then(|o| o.tol) {
        format!("{num} ±{}{tail}", fmt_num(tol as f64 / scale, prec))
    } else if let Some((p, m)) = o.and_then(|o| o.tolpm) {
        format!("{num} +{}/-{}{tail}", fmt_num(p as f64 / scale, prec), fmt_num(m as f64 / scale, prec))
    } else {
        format!("{num}{}", if kind == "ang" { "°" } else { &unit })
    };
    let reference = o.is_some_and(|o| o.reference);
    let length = if let Some(template) = template {
        let replacements = template.matches("<>").count();
        template.len().checked_sub(replacements.checked_mul(2)?)?
            .checked_add(replacements.checked_mul(body.len())?)?
    } else { body.len() };
    let length = length.checked_add(prefix.len())?.checked_add(if reference { 2 } else { 0 })?;
    if length > MAX_DIM_LABEL_BYTES || !spend(length) { return None; }
    let mut label = String::with_capacity(length);
    label.push_str(prefix);
    if reference { label.push('('); }
    if let Some(template) = template {
        let mut chunks = template.split("<>");
        label.push_str(chunks.next().unwrap_or_default());
        for chunk in chunks {
            label.push_str(&body);
            label.push_str(chunk);
        }
    } else {
        label.push_str(&body);
    }
    if reference { label.push(')'); }
    Some(label)
}

pub fn value_text(measure: f64, setup: Setup, opts: Option<&Opts>, kind: &str) -> String {
    value_text_admitted(measure, setup, opts, kind, "", crate::fuel::charge).unwrap_or_default()
}

pub fn param_text(key: u8, val: &ParamVal) -> (String, String) {
    let Some((label, typ, scale, unit, enm)) = param_meta(key) else {
        return (format!("#{key}"), match val { ParamVal::Text(s) => s.clone(), ParamVal::Num(n) => n.to_string() });
    };
    if let ParamVal::Text(s) = val {
        return (label.into(), s.clone());
    }
    let ParamVal::Num(val) = val else { unreachable!() };
    if typ == "enum" {
        let list = enm.unwrap_or(&[]);
        let shown = usize::try_from(*val).ok().and_then(|i| list.get(i)).map_or_else(|| format!("#{val}"), |v| v.to_string());
        return (label.into(), shown);
    }
    if key == 1 {
        let mhz = *val as f64 / 1000.0;
        let mut s = format!("{mhz:.3}");
        while s.ends_with('0') && s.contains('.') {
            s.pop();
        }
        if s.ends_with('.') {
            s.push('0');
        }
        return (label.into(), format!("{s} MHz"));
    }
    if key == 15 {
        return (label.into(), if *val >= 1000 { format!("{:.1} kg", *val as f64 / 1000.0) } else { format!("{val} g") });
    }
    if key == 5 {
        return (label.into(), format!("{:.2}:1", *val as f64 * scale));
    }
    let v = *val as f64 * scale;
    if key == 2 || key == 3 {
        return (label.into(), format!("{v:.1} {unit}"));
    }
    let s = if scale.fract() != 0.0 {
        let mut t = format!("{v:.2}");
        while t.contains('.') && t.ends_with('0') {
            t.pop();
        }
        if t.ends_with('.') {
            t.pop();
        }
        t
    } else {
        // integer scale: python `str(v)` of an int-valued float is like "4" or "12.19" only when scale is float.
        // integer scales are 1, so v is an integer.
        format!("{}", *val)
    };
    (label.into(), if unit.is_empty() { s } else { format!("{s} {unit}") })
}

// Absolute difference fits u64 for all i64 coordinates. Convert it after
// calculating the magnitude so nearby large coordinates keep their precision.
fn delta(a: i64, b: i64) -> f64 {
    let magnitude = a.abs_diff(b) as f64;
    if a >= b { magnitude } else { -magnitude }
}

fn dist(a: (i64, i64, i64), b: (i64, i64, i64)) -> f64 {
    let d = (delta(a.0, b.0), delta(a.1, b.1), delta(a.2, b.2));
    (d.0 * d.0 + d.1 * d.1 + d.2 * d.2).sqrt()
}

struct Dw(Vec<u8>);
impl Dw {
    fn u8(&mut self, v: u8) { self.0.push(v); }
    fn u(&mut self, mut v: u64) {
        loop {
            let x = u8::try_from(v & 0x7f).expect("masked seven-bit ULEB payload");
            v >>= 7;
            if v != 0 { self.0.push(x | 0x80); } else { self.0.push(x); return; }
        }
    }
    fn s(&mut self, v: i64) { self.u(crate::encode::zz(v)); }
    fn tstr(&mut self, t: &str) {
        let d = t.as_bytes();
        if !t.is_empty() {
            if let Some(z) = crate::stx::encode(t) {
                if z.len() < d.len() {
                    self.u(((z.len() as u64) << 1) | 1);
                    self.0.extend_from_slice(&z);
                    return;
                }
            }
        }
        self.u((d.len() as u64) << 1);
        self.0.extend_from_slice(d);
    }
    fn p3(&mut self, p: (i64, i64, i64), pen: (i64, i64, i64)) -> Option<()> {
        self.s(p.0.checked_sub(pen.0)?);
        self.s(p.1.checked_sub(pen.1)?);
        self.s(p.2.checked_sub(pen.2)?);
        Some(())
    }
    fn opts(&mut self, o: &Opts) {
        let mut m = 0u8;
        if o.unit.is_some() { m |= 1; }
        if o.prec.is_some() { m |= 2; }
        if o.tol.is_some() { m |= 4; }
        if o.tolpm.is_some() { m |= 8; }
        if o.text.is_some() { m |= 16; }
        if o.reference { m |= 32; }
        if o.suffix { m |= 64; }
        self.u8(m);
        if let Some(u) = o.unit { self.u8(u); }
        if let Some(p) = o.prec { self.u8(p); }
        if let Some(t) = o.tol { self.u(t); }
        if let Some((a, b)) = o.tolpm { self.u(a); self.u(b); }
        if let Some(t) = &o.text { self.tstr(t); }
    }
}

fn shift3(p: (i64, i64, i64), dx: i64, dy: i64) -> Option<(i64, i64, i64)> {
    Some((p.0.checked_add(dx)?, p.1.checked_add(dy)?, p.2))
}

/// Move every anchor by `(dx, dy)` and re-encode. Keep the input unchanged
/// when the translated geometry or the new pen deltas are unrepresentable.
pub fn translate(data: &[u8], dx: i64, dy: i64) -> Vec<u8> {
    if data.len() > crate::fuel::MAX_INPUT_BYTES {
        return Vec::new();
    }
    fn translated(data: &[u8], dx: i64, dy: i64) -> Option<Vec<u8>> {
        let mut items = decode(data);
        for it in &mut items {
            match it {
                Item::Lin { a, b, .. } => { *a = shift3(*a, dx, dy)?; *b = shift3(*b, dx, dy)?; }
                Item::Chain { base, .. } => *base = shift3(*base, dx, dy)?,
                Item::Rad { c, .. } => *c = shift3(*c, dx, dy)?,
                Item::Ang { v, p1, p2, .. } => {
                    *v = shift3(*v, dx, dy)?;
                    *p1 = shift3(*p1, dx, dy)?;
                    *p2 = shift3(*p2, dx, dy)?;
                }
                Item::Note { anchor, .. } => *anchor = shift3(*anchor, dx, dy)?,
                Item::Param { x, y, .. } => { *x = x.saturating_add_signed(dx); *y = y.saturating_add_signed(dy); }
                _ => {}
            }
        }
        encode_items(&items)
    }
    translated(data, dx, dy).unwrap_or_else(|| data.to_vec())
}

fn encode_items(items: &[Item]) -> Option<Vec<u8>> {
    let mut w = Dw(Vec::new());
    let mut pen = (0i64, 0, 0);
    for it in items {
        match it {
            Item::Setup { model, disp, prec, tsize, mult, freq, nosuffix } => {
                let fl = (*mult != 0) as u8 | ((*freq != 0) as u8) << 1 | (*nosuffix as u8) << 2;
                w.u8(fl << 4);
                w.u8(model | disp << 3);
                w.u8(prec | tsize << 4);
                if *mult != 0 { w.u(*mult); }
                if *freq != 0 { w.u(*freq); }
            }
            Item::Lin { a, b, off, opts } => {
                let (mode, extra) = match off {
                    None => (0u8, Vec::new()),
                    Some(Off::Axis(ax, d)) => (ax.checked_add(1)?, vec![*d]),
                    Some(Off::Vec(x, y, z)) => (4, vec![*x, *y, *z]),
                };
                w.u8(1 | (mode | if opts.is_some() { 8 } else { 0 }) << 4);
                w.p3(*a, pen)?;
                w.p3(*b, *a)?;
                for v in extra { w.s(v); }
                if let Some(o) = opts { w.opts(o); }
                pen = *b;
            }
            Item::Chain { axis, base, oaxis, d, gaps, overall, opts } => {
                w.u8(2 | (axis | if *overall { 4 } else { 0 } | if opts.is_some() { 8 } else { 0 }) << 4);
                w.p3(*base, pen)?;
                w.u(((gaps.len() as u64) << 2) | *oaxis as u64);
                w.s(*d);
                for g in gaps { w.s(*g); }
                if let Some(o) = opts { w.opts(o); }
                pen = *base;
            }
            Item::Rad { diam, axis, c, r, ang, opts } => {
                w.u8(3 | ((*diam as u8) | axis << 1 | if opts.is_some() { 8 } else { 0 }) << 4);
                w.p3(*c, pen)?;
                w.u(*r);
                w.u8(*ang);
                if let Some(o) = opts { w.opts(o); }
                pen = *c;
            }
            Item::Ang { v, p1, p2, arc, opts } => {
                w.u8(4 | (if opts.is_some() { 8 } else { 0 }) << 4);
                w.p3(*v, pen)?;
                w.p3(*p1, *v)?;
                w.p3(*p2, *v)?;
                w.u(*arc);
                if let Some(o) = opts { w.opts(o); }
                pen = *v;
            }
            Item::Note { anchor, dx, dy, text, flags } => {
                w.u8(5 | (flags & 7) << 4);
                w.p3(*anchor, pen)?;
                w.s(*dx);
                w.s(*dy);
                w.tstr(text);
                pen = *anchor;
            }
            Item::Param { title, x, y, right, rows } => {
                let fl = (title.is_some() as u8) | ((*right as u8) << 1);
                w.u8(6 | fl << 4);
                if let Some(t) = title { w.tstr(t); }
                w.u(*x);
                w.u(*y);
                w.u(rows.len() as u64);
                for (k, v) in rows {
                    match k {
                        ParamKey::Custom(name) => {
                            w.u8(0);
                            w.tstr(name);
                            if let ParamVal::Text(s) = v { w.tstr(s); }
                        }
                        ParamKey::Id(key) => {
                            let id = key & 127;
                            let meta = param_meta(id);
                            let as_str = matches!(v, ParamVal::Text(_)) || meta.is_some_and(|m| m.1 == "str");
                            if as_str {
                                w.u8(id | 128);
                                if let ParamVal::Text(s) = v { w.tstr(s); } else if let ParamVal::Num(n) = v { w.tstr(&n.to_string()); }
                            } else {
                                w.u8(*key);
                                let n = match v { ParamVal::Num(n) => *n, ParamVal::Text(s) => s.parse().unwrap_or(0) };
                                if meta.is_some_and(|m| m.1 == "s") { w.s(n); } else { w.u(u64::try_from(n).expect("unsigned parameter decoded with r.i()")); }
                            }
                        }
                    }
                }
            }
            Item::Ext(b) => { w.u8(15); w.u(b.len() as u64); w.0.extend_from_slice(b); }
            Item::Stop(_) => break,
        }
    }
    Some(w.0)
}

/// `[(kind, text) | (kind, rows)]` in the same order as `dims.labels`.
pub fn labels(data: &[u8]) -> Vec<Value> {
    let _fuel = crate::fuel::Scope::enter();
    let mut out = Vec::new();
    let mut setup = Setup::new();
    for item in decode(data) {
        match item {
            Item::Setup { model, disp, prec, tsize, mult, freq, nosuffix } => {
                setup = Setup { model, disp, prec, tsize, mult, freq, nosuffix };
            }
            Item::Lin { a, b, opts, .. } => {
                out.push(json!(["LIN", value_text(dist(b, a), setup, opts.as_ref(), "len")]));
            }
            Item::Chain { gaps, overall, opts, .. } => {
                for g in &gaps {
                    out.push(json!(["CHAIN", value_text(g.unsigned_abs() as f64, setup, opts.as_ref(), "len")]));
                }
                if overall && gaps.len() > 1 {
                    if let Some(sum) = gaps.iter().try_fold(0i128, |sum, &gap| sum.checked_add(i128::from(gap))) {
                        out.push(json!(["CHAIN", value_text(sum.unsigned_abs() as f64, setup, opts.as_ref(), "len")]));
                    }
                }
            }
            Item::Rad { diam, r, opts, .. } => {
                let prefix = if diam { "⌀" } else { "R" };
                let measure = if diam { 2.0 * r as f64 } else { r as f64 };
                out.push(json!(["RAD", value_text_admitted(measure, setup, opts.as_ref(), "len", prefix, crate::fuel::charge).unwrap_or_default()]));
            }
            Item::Ang { v, p1, p2, opts, .. } => {
                let a = (delta(p1.0, v.0), delta(p1.1, v.1), delta(p1.2, v.2));
                let b = (delta(p2.0, v.0), delta(p2.1, v.1), delta(p2.2, v.2));
                let na = (a.0 * a.0 + a.1 * a.1 + a.2 * a.2).sqrt().max(1e-30);
                let nb = (b.0 * b.0 + b.1 * b.1 + b.2 * b.2).sqrt().max(1e-30);
                let c = ((a.0 * b.0 + a.1 * b.1 + a.2 * b.2) / (na * nb)).clamp(-1.0, 1.0);
                out.push(json!(["ANG", value_text(c.acos().to_degrees(), setup, opts.as_ref(), "ang")]));
            }
            Item::Note { text, .. } => out.push(json!(["NOTE", text])),
            Item::Param { rows, .. } => {
                let rows: Vec<Value> = rows.iter().map(|(k, v)| {
                    let (a, b) = match k {
                        ParamKey::Id(id) => param_text(*id, v),
                        ParamKey::Custom(s) => (s.clone(), match v { ParamVal::Text(t) => t.clone(), ParamVal::Num(n) => n.to_string() }),
                    };
                    json!([a, b])
                }).collect();
                out.push(json!(["PARAM", rows]));
            }
            Item::Ext(_) | Item::Stop(_) => {}
        }
    }
    out
}

#[cfg(test)]
mod label_admission_tests {
    use super::*;

    fn options(text: String) -> Opts {
        Opts { unit: None, prec: None, tol: None, tolpm: None, text: Some(text),
            reference: false, suffix: false }
    }

    #[test]
    fn expanded_label_is_bounded_in_utf8_before_allocation() {
        let multibyte = options("é".repeat(2048));
        let fitting = value_text_admitted(1.0, Setup::new(), Some(&multibyte), "len", "", |_| true);
        assert_eq!(fitting.as_deref().map(str::len), Some(4096));
        assert!(value_text_admitted(1.0, Setup::new(), Some(&multibyte), "len", "R", |_| true).is_none());

        let ordinary = options("width <>; height <>".into());
        let result = value_text_admitted(1.0, Setup::new(), Some(&ordinary), "len", "", |_| true);
        assert_eq!(result.as_deref(), Some("width 1 mm; height 1 mm"));
        let mut charges = Vec::new();
        let result = value_text_admitted(1.0, Setup::new(), Some(&ordinary), "len", "", |n| {
            charges.push(n);
            charges.len() == 1
        });
        assert!(result.is_none());
        assert_eq!(charges.as_slice(), &[39, 23]);
    }
}
