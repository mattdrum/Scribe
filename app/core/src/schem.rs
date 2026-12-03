//! SCHEM (0x6A) expansion: placed parts from library 9, explicit wires, and the
//! same orthogonal autorouter as `scribe/schematic/router.py` when the sender
//! sent a netlist instead of wires.

use crate::decode::tstr;
use crate::read::{unzz, R, ReadError};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::sync::OnceLock;

struct LibSym {
    name: String,
    prefix: String,
    klass: String,
    unit: String,
    /// (style, param key) -> (ops, pins, bbox in symbol units)
    bodies: HashMap<(String, String), (Vec<Value>, Vec<Pin>, (f64, f64, f64, f64))>,
}
#[derive(Clone)]
struct Pin {
    name: String,
    x: f64,
    y: f64,
    dir: String,
}

fn lib() -> &'static Vec<LibSym> {
    static L: OnceLock<Vec<LibSym>> = OnceLock::new();
    L.get_or_init(|| {
        let v: Value = serde_json::from_str(include_str!("../assets/schem.json")).unwrap_or(json!([]));
        let mut out = Vec::new();
        for s in v.as_array().unwrap_or(&vec![]) {
            let mut bodies = HashMap::new();
            if let Some(styles) = s.get("styles").and_then(|x| x.as_object()) {
                for (style, params) in styles {
                    if let Some(params) = params.as_object() {
                        for (pk, body) in params {
                            let ops = body.get("ops").and_then(|o| o.as_array()).cloned().unwrap_or_default();
                            let pins = body.get("pins").and_then(|p| p.as_array()).map(|arr| {
                                arr.iter().map(|pin| Pin {
                                    name: pin.get(0).and_then(|v| v.as_str()).unwrap_or("").into(),
                                    x: pin.get(1).and_then(|v| v.as_f64()).unwrap_or(0.0),
                                    y: pin.get(2).and_then(|v| v.as_f64()).unwrap_or(0.0),
                                    dir: pin.get(3).and_then(|v| v.as_str()).unwrap_or("R").into(),
                                }).collect()
                            }).unwrap_or_default();
                            let boxv = body.get("box").and_then(|b| b.as_array());
                            let bb = (
                                boxv.and_then(|b| b.get(0)).and_then(|v| v.as_f64()).unwrap_or(-16.0),
                                boxv.and_then(|b| b.get(1)).and_then(|v| v.as_f64()).unwrap_or(-12.0),
                                boxv.and_then(|b| b.get(2)).and_then(|v| v.as_f64()).unwrap_or(16.0),
                                boxv.and_then(|b| b.get(3)).and_then(|v| v.as_f64()).unwrap_or(12.0),
                            );
                            bodies.insert((style.clone(), pk.clone()), (ops, pins, bb));
                        }
                    }
                }
            }
            out.push(LibSym {
                name: s.get("name").and_then(|v| v.as_str()).unwrap_or("").into(),
                prefix: s.get("prefix").and_then(|v| v.as_str()).unwrap_or("").into(),
                klass: s.get("klass").and_then(|v| v.as_str()).unwrap_or("part").into(),
                unit: s.get("unit").and_then(|v| v.as_str()).unwrap_or("").into(),
                bodies,
            });
        }
        out
    })
}

fn body<'a>(sym: &'a LibSym, style: &str, param: Option<u64>) -> Option<&'a (Vec<Value>, Vec<Pin>, (f64, f64, f64, f64))> {
    let key = param.map(|p| p.to_string()).unwrap_or_else(|| "null".into());
    sym.bodies.get(&(style.into(), key.clone())).or_else(|| sym.bodies.get(&(style.into(), "null".into())))
}

fn op(name: &str, args: Vec<Value>) -> Value {
    let mut a = vec![Value::String(name.into())];
    a.extend(args);
    Value::Array(a)
}
fn num(i: i64) -> Value { json!(i) }
fn pt(x: i64, y: i64) -> Value { json!([x, y]) }

pub(crate) struct Schematic {
    pub ops: Vec<Value>,
    pub spice: String,
    pub wires: Vec<Vec<(i64, i64)>>,
    pub components: Vec<Component>,
    placements: Vec<Placement>,
    step: f64,
}

struct Placement {
    start: usize,
    end: usize,
    x: i64,
    y: i64,
    orientation: u8,
}

pub(crate) struct Component {
    pub index: usize,
    pub reference: String,
    pub kind: String,
    pub value: String,
    pub bounds: [f64; 4],
}

pub fn expand(hex: &str) -> Result<Vec<Value>, String> {
    Ok(read(hex)?.ops)
}

pub fn spice(hex: &str) -> String {
    read(hex).map(|s| s.spice).unwrap_or_else(|e| format!("* SCHEM could not be read: {e}\n"))
}

pub fn net_wires(hex: &str) -> Result<Vec<Vec<(i64, i64)>>, String> {
    Ok(read(hex)?.wires)
}

/// Placement metadata in schematic grid units, used by the editor for an existing record.
pub fn editable_parts(hex: &str) -> Result<Value, String> {
    let scene = read(hex)?;
    Ok(Value::Array(scene.components.iter().map(|part| {
        let p = &scene.placements[part.index];
        json!({"index":part.index,"reference":part.reference,"bounds":part.bounds,
               "x":p.x,"y":p.y,"rotation":p.orientation & 3,"step":scene.step})
    }).collect()))
}

/// Positions are delta-coded. Compensate the next part so its absolute position stays fixed.
pub fn edit_part(hex: &str, index: usize, x: i32, y: i32, rotation: u8) -> Result<String, String> {
    let scene = read(hex)?;
    let parts = &scene.placements;
    let part = parts.get(index).ok_or("Unknown schematic part")?;
    let mut raw = hex_decode(hex)?;
    let (x, y) = (i64::from(x), i64::from(y));
    let rewrite = |raw: &mut Vec<u8>, at: &Placement, orientation: u8, x: i64, y: i64| {
        let mut w = crate::encode::W::new();
        w.b.push(orientation);
        w.s(x);
        w.s(y);
        raw.splice(at.start..at.end, w.b);
    };
    if let Some(next) = parts.get(index + 1) {
        rewrite(&mut raw, next, next.orientation,
                next.x.checked_sub(x).ok_or("X out of range")?, next.y.checked_sub(y).ok_or("Y out of range")?);
    }
    let previous = index.checked_sub(1).map(|i| &parts[i]);
    rewrite(&mut raw, part, (part.orientation & !3) | (rotation & 3),
            x.checked_sub(previous.map_or(0,|p|p.x)).ok_or("X out of range")?,
            y.checked_sub(previous.map_or(0,|p|p.y)).ok_or("Y out of range")?);
    Ok(raw.iter().map(|b| format!("{b:02x}")).collect())
}

pub(crate) fn read(hex: &str) -> Result<Schematic, String> {
    let raw = hex_decode(hex).map_err(|e| e.to_string())?;
    expand_r(&mut R::new(&raw)).map_err(|e| e.0)
}

fn expand_r(r: &mut R) -> Result<Schematic, ReadError> {
    let ox = r.s()?;
    let oy = r.s()?;
    let step = r.u()? as f64;
    let fl = r.u8()?;
    let (ew, eh) = (r.u()? as i64, r.u()? as i64);
    let style = if fl & 1 != 0 { "iec" } else { "ieee" };
    let mut symdefs: HashMap<u64, LibSym> = HashMap::new();
    if fl & 32 != 0 {
        let n = r.u()?;
        for _ in 0..n {
            let tag = r.u()?;
            let ln = r.u()? as usize;
            let body = r.raw(ln)?.to_vec();
            if tag == 1 {
                let _ts = R::new(&body).u().ok();
            }
            let _ = body;
            let _ = &mut symdefs;
        }
    }
    let nparts = r.u()? as usize;
    let lib = lib();
    struct Part {
        kind: String,
        explicit_ref: Option<u64>,
        idx: usize,
        x: i64,
        y: i64,
        rot: u8,
        mirror: bool,
        param: Option<u64>,
        value: String,
        prefix: String,
        klass: String,
        pins: Vec<Pin>,
        ops: Vec<Value>,
        bbox: (f64, f64, f64, f64),
    }
    let mut parts = Vec::new();
    let mut placements = Vec::new();
    let mut px = 0i64;
    let mut py = 0i64;
    for i in 0..nparts {
        let ty = r.u()?;
        let start = r.p;
        let o = r.u8()?;
        px += r.s()?;
        py += r.s()?;
        placements.push(Placement { start, end:r.p, x:px, y:py, orientation:o });
        let param = if o & 128 != 0 { Some(r.u()?) } else { None };
        let sym = lib.get(ty as usize);
        let sym_name = sym.map(|s| s.name.clone()).unwrap_or_default();
        let (mut ops, mut pins, prefix, klass, unit, mut bbox) = if let Some(sym) = sym {
            let b = body(sym, style, param);
            let (ops, pins, bbox) = b.map(|b| (b.0.clone(), b.1.clone(), b.2)).unwrap_or((vec![], vec![], (-16.0, -12.0, 16.0, 12.0)));
            (ops, pins, sym.prefix.clone(), sym.klass.clone(), sym.unit.clone(), bbox)
        } else {
            (vec![], vec![], "U".into(), "part".into(), String::new(), (-16.0, -12.0, 16.0, 12.0))
        };
        if sym_name == "ic" && pins.is_empty() {
            if let Some(p) = param {
                let (o, pn, bb) = synth_ic(p);
                ops = o;
                pins = pn;
                bbox = bb;
            }
        }
        if klass == "ic" || prefix == "U" && pins.is_empty() {
            // pin names may follow for ic; skip if the library said so
        }
        if sym.map(|s| s.klass.as_str()) == Some("ic") || (sym.is_some() && lib.get(ty as usize).unwrap().bodies.values().next().map(|b| b.1.len()).unwrap_or(0) > 0 && false) {
        }
        // IC pin names
        let is_ic = sym_name == "ic";
        if is_ic {
            for _ in 0..pins.len() {
                let _ = dec_pinname(r)?;
            }
        }
        let vk = (o >> 3) & 3;
        let value = match vk {
            1 => { let (m, e) = dec_me(r)?; fmt_me(m, e, &unit) }
            2 => dec_text(r)?,
            3 => { let (m, e) = dec_me(r)?; let t = dec_text(r)?; format!("{} {t}", fmt_me(m, e, &unit)) }
            _ => String::new(),
        };
        let explicit_ref = if o & 32 != 0 { Some(r.u()?) } else { None };
        parts.push(Part { kind: sym_name, explicit_ref, idx: i, x: px, y: py, rot: o & 3, mirror: o & 4 != 0, param, value, prefix, klass, pins, ops, bbox });
    }
    // nets
    let mut nets: Vec<Vec<(usize, usize)>> = Vec::new();
    if fl & 64 != 0 {
        let nn = r.u()? as usize;
        let mut owner = Vec::new();
        for (i, p) in parts.iter().enumerate() {
            for j in 0..p.pins.len() { owner.push((i, j)); }
        }
        for _ in 0..nn {
            let h = r.u()?;
            if h & 1 == 1 { let _ = tstr(r)?; }
            let k = (h >> 1) as usize;
            let mut pins = Vec::new();
            let mut prev: Option<u64> = None;
            for _ in 0..k {
                let x = if prev.is_none() { r.u()? } else { prev.unwrap() + 1 + r.u()? };
                if (x as usize) < owner.len() { pins.push(owner[x as usize]); }
                prev = Some(x);
            }
            nets.push(pins);
        }
    }
    let mut wires: Vec<Vec<(i64, i64)>> = Vec::new();
    if fl & 128 != 0 {
        let mut cur = (0i64, 0i64);
        let nw = r.u()? as usize;
        let mut owner = Vec::new();
        for p in &parts {
            for j in 0..p.pins.len() { owner.push((p.x, p.y, j)); }
        }
        for _ in 0..nw {
            let h = r.u()?;
            let nseg = (h >> 2) as usize;
            if nseg == 0 {
                let k = r.u()? as usize;
                let mut pts = Vec::new();
                for _ in 0..k {
                    cur = (cur.0 + r.s()?, cur.1 + r.s()?);
                    pts.push(cur);
                }
                wires.push(pts);
            } else {
                let st = if h & 2 != 0 {
                    let pin = r.u()? as usize;
                    let mut n = 0usize;
                    let mut found = None;
                    for p in &parts {
                        if pin < n + p.pins.len() {
                            found = pin_grid_raw(&p.pins, p.x, p.y, p.rot, p.mirror, pin - n);
                            break;
                        }
                        n += p.pins.len();
                    }
                    found.unwrap_or(cur)
                } else {
                    cur = (cur.0 + r.s()?, cur.1 + r.s()?);
                    cur
                };
                let mut pts = vec![st];
                let mut vert = h & 1 != 0;
                for _ in 0..nseg {
                    let len = r.s()?;
                    let (x, y) = *pts.last().unwrap();
                    pts.push(if vert { (x, y + len) } else { (x + len, y) });
                    vert = !vert;
                }
                cur = *pts.last().unwrap();
                wires.push(pts);
            }
        }
    } else if !nets.is_empty() {
        let gparts: Vec<crate::route::GPart> = parts.iter().map(|p| {
            let pins = (0..p.pins.len()).filter_map(|j| {
                Some(crate::route::GPin {
                    at: pin_grid_raw(&p.pins, p.x, p.y, p.rot, p.mirror, j)?,
                    dir: pin_dir_idx(&p.pins, p.rot, p.mirror, j),
                })
            }).collect();
            let (mut x0, mut y0) = tf_xy(p.bbox.0, p.bbox.1, p.rot, p.mirror);
            let (mut x1, mut y1) = tf_xy(p.bbox.2, p.bbox.3, p.rot, p.mirror);
            x0 = x0 / 8.0 + p.x as f64;
            y0 = y0 / 8.0 + p.y as f64;
            x1 = x1 / 8.0 + p.x as f64;
            y1 = y1 / 8.0 + p.y as f64;
            crate::route::GPart { klass: p.klass.clone(), pins, bbox: (x0, y0, x1, y1) }
        }).collect();
        wires.extend(crate::route::route(&gparts, &nets));
    }
    let _ = (ew, eh);
    // emit drawing ops
    let mut ops = vec![
        op("PUSH", vec![]),
        op("CAPJOIN", vec![num(5)]),
        op("STROKE", vec![num(1)]),
        op("FILL", vec![num(0)]),
    ];
    let k = step / 8.0;
    let wc = (0.11 * step).max(0.5);
    ops.push(op("WIDTH", vec![num((2.0 * wc / k).round().max(1.0) as i64)]));
    let mut components = Vec::new();
    let mut refs: HashMap<String, u64> = HashMap::new();
    for p in &parts {
        let cx = ox as f64 + p.x as f64 * step;
        let cy = oy as f64 + p.y as f64 * step;
        ops.push(op("PUSH", vec![]));
        ops.push(op("TRANSLATE", vec![num(cx.round() as i64), num(cy.round() as i64)]));
        if p.rot != 0 {
            ops.push(op("ROTATE", vec![num(256 * p.rot as i64)]));
        }
        let sc = (k * 256.0).round() as i64;
        ops.push(op("SCALE", vec![num(if p.mirror { -sc } else { sc }), num(sc)]));
        if p.ops.is_empty() {
            ops.push(op("RECT", vec![pt(-16, -12), num(32), num(24)]));
        } else {
            ops.extend(p.ops.iter().cloned());
        }
        ops.push(op("POP", vec![]));
        if p.klass == "part" && !p.prefix.is_empty() {
            let n = refs.entry(p.prefix.clone()).or_insert(0);
            *n = p.explicit_ref.map(|r| r >> 3).unwrap_or(*n + 1);
            let mut label = format!("{}{}", p.prefix, *n);
            if let Some(unit @ 1..=7) = p.explicit_ref.map(|r| (r & 7) as u8) {
                label.push(char::from(b'A' + unit - 1));
            }
            let a = tf_xy(p.bbox.0, p.bbox.1, p.rot, p.mirror);
            let b = tf_xy(p.bbox.2, p.bbox.3, p.rot, p.mirror);
            components.push(Component {
                index: p.idx,
                reference: label.clone(), kind: p.kind.clone(), value: p.value.clone(),
                bounds: [cx + k*a.0.min(b.0), cy + k*a.1.min(b.1), cx + k*a.0.max(b.0), cy + k*a.1.max(b.1)],
            });
            let ts = (1.2 * step).round().max(4.0) as i64;
            ops.push(op("TSIZE", vec![num(ts)]));
            ops.push(op("TALIGN", vec![num(1)]));
            ops.push(op("WIDTH", vec![num((0.18 * step).round().max(1.0) as i64)]));
            if fl & 8 == 0 {
                ops.push(op("TEXT", vec![pt(cx.round() as i64, (cy - 0.9 * step).round() as i64), Value::String(label)]));
            }
            if fl & 16 == 0 && !p.value.is_empty() {
                ops.push(op("TEXT", vec![pt(cx.round() as i64, (cy + 1.3 * step).round() as i64), Value::String(p.value.clone())]));
            }
        }
    }
    ops.push(op("WIDTH", vec![num((2.0 * wc).round().max(1.0) as i64)]));
    ops.push(op("STROKE", vec![num(1)]));
    ops.push(op("FILL", vec![num(0)]));
    for w in &wires {
        if w.len() < 2 { continue; }
        let pts: Vec<Value> = w.iter().skip(1).map(|(x, y)| pt((ox as f64 + *x as f64 * step).round() as i64, (oy as f64 + *y as f64 * step).round() as i64)).collect();
        let p0 = ((ox as f64 + w[0].0 as f64 * step).round() as i64, (oy as f64 + w[0].1 as f64 * step).round() as i64);
        ops.push(op("MOVE", vec![pt(p0.0, p0.1)]));
        ops.push(op("POLYLINE", vec![Value::Array(pts)]));
    }
    ops.push(op("POP", vec![]));
    let mut spice = String::from("* SCRIBE schematic\n");
    for part in &components {
        let value = if part.value.is_empty() { "part" } else { &part.value };
        spice.push_str(&format!("{} {value}\n", part.reference));
    }
    spice.push_str(".end\n");
    Ok(Schematic { ops, spice, wires, components, placements, step })
}

fn synth_ic(p: u64) -> (Vec<Value>, Vec<Pin>, (f64, f64, f64, f64)) {
    let nl = (p & 31) as i64;
    let nr = ((p >> 5) & 31) as i64;
    let nt = ((p >> 10) & 15) as i64;
    let nb = ((p >> 14) & 15) as i64;
    let mut w = (p >> 18) as i64;
    if w == 0 {
        w = 6;
    }
    let g = 8.0;
    let big_w = w as f64 * 2.0 * g;
    let rows = (nl.max(nr).max(1)) as f64;
    let big_h = rows * 2.0 * g;
    let x0 = -big_w / 2.0;
    let y0 = -big_h / 2.0;
    let mut ops = vec![
        op("FILL", vec![num(0)]),
        op("RECT", vec![pt(x0.round() as i64, y0.round() as i64), num(big_w.round() as i64), num(big_h.round() as i64)]),
    ];
    let mut pins = Vec::new();
    let mut add = |ops: &mut Vec<Value>, pins: &mut Vec<Pin>, x: f64, y: f64, dir: &str, x2: f64, y2: f64| {
        ops.push(op("MOVE", vec![pt(x.round() as i64, y.round() as i64)]));
        ops.push(op("LINE", vec![pt(x2.round() as i64, y2.round() as i64)]));
        pins.push(Pin { name: format!("{}", pins.len() + 1), x, y, dir: dir.into() });
    };
    for k in 0..nl {
        let y = y0 + g + 2.0 * g * k as f64;
        add(&mut ops, &mut pins, x0 - 2.0 * g, y, "L", x0, y);
    }
    for k in 0..nr {
        let y = y0 + g + 2.0 * g * k as f64;
        add(&mut ops, &mut pins, -x0 + 2.0 * g, y, "R", -x0, y);
    }
    for k in 0..nt {
        let x = x0 + 2.0 * g * (k as f64 + 1.0);
        add(&mut ops, &mut pins, x, y0 - 2.0 * g, "U", x, y0);
    }
    for k in 0..nb {
        let x = x0 + 2.0 * g * (k as f64 + 1.0);
        add(&mut ops, &mut pins, x, -y0 + 2.0 * g, "D", x, -y0);
    }
    let bb = (
        if nl > 0 { x0 - 2.0 * g } else { x0 },
        if nt > 0 { y0 - 2.0 * g } else { y0 },
        if nr > 0 { -x0 + 2.0 * g } else { -x0 },
        if nb > 0 { -y0 + 2.0 * g } else { -y0 },
    );
    (ops, pins, bb)
}

fn tf_xy(mut px: f64, mut py: f64, rot: u8, mirror: bool) -> (f64, f64) {
    if mirror {
        px = -px;
    }
    for _ in 0..rot {
        let nx = -py;
        py = px;
        px = nx;
    }
    (px, py)
}

fn pin_dir_idx(pins: &[Pin], rot: u8, mirror: bool, j: usize) -> usize {
    let d = pins.get(j).map(|p| p.dir.as_str()).unwrap_or("R");
    let (vx, vy) = match d {
        "L" => (-1.0, 0.0),
        "D" => (0.0, 1.0),
        "U" => (0.0, -1.0),
        _ => (1.0, 0.0),
    };
    let (x, y) = tf_xy(vx, vy, rot, mirror);
    match (x.round() as i64, y.round() as i64) {
        (1, 0) => 0,
        (0, 1) => 1,
        (-1, 0) => 2,
        (0, -1) => 3,
        _ => 0,
    }
}

fn pin_grid_raw(pins: &[Pin], x: i64, y: i64, rot: u8, mirror: bool, j: usize) -> Option<(i64, i64)> {
    let pin = pins.get(j)?;
    let (mut px, mut py) = (pin.x, pin.y);
    if mirror { px = -px; }
    for _ in 0..rot {
        let nx = -py;
        py = px;
        px = nx;
    }
    Some((x + (px / 8.0).round() as i64, y + (py / 8.0).round() as i64))
}

fn dec_me(r: &mut R) -> Result<(i64, i64), ReadError> {
    let v = r.u()?;
    Ok((unzz(v >> 5), (v & 31) as i64 - 15))
}

fn fmt_me(m: i64, e: i64, unit: &str) -> String {
    if m == 0 { return format!("0{unit}"); }
    let mut v = (m as f64) * 10f64.powi(e as i32);
    let neg = v < 0.0;
    v = v.abs();
    let mut exp3 = 0i32;
    while v >= 1000.0 && exp3 < 12 { v /= 1000.0; exp3 += 3; }
    while v < 1.0 && exp3 > -15 { v *= 1000.0; exp3 -= 3; }
    let pre = match exp3 { -15 => "f", -12 => "p", -9 => "n", -6 => "u", -3 => "m", 0 => "", 3 => "k", 6 => "M", 9 => "G", 12 => "T", _ => "" };
    let u = match unit { "F" => "F", "H" => "H", "Hz" => "Hz", "V" => "V", "A" => "A", _ => "" };
    format!("{}{:.4}{pre}{u}", if neg { "-" } else { "" }, v).replace(".0000", "").trim_end_matches('0').trim_end_matches('.').to_string()
}

fn dec_text(r: &mut R) -> Result<String, ReadError> {
    let k = r.u()?;
    if k == 0 { tstr(r) } else { Ok(part_name((k - 1) as usize).to_string()) }
}

fn dec_pinname(r: &mut R) -> Result<String, ReadError> {
    let k = r.u()?;
    if k == 0 { tstr(r) } else { Ok(format!("p{k}")) }
}

fn part_name(i: usize) -> &'static str {
    const P: &[&str] = &["2N3904", "2N3906", "2N2222A", "2N2907", "2N4401", "2N4403", "BC547", "BC557", "2N7000", "BS170", "IRF510", "IRF530", "BS250", "MPF102", "J310", "2N5457", "2N3819", "BF998", "BF981", "3N211", "40673", "1N4148", "1N914", "1N4001", "1N4007", "1N5817", "1N5819", "1N34A", "1N60", "BAT41", "BAT85", "BB112", "MV209", "1N4733A", "1N4742A", "1N5408", "LM386", "NE602", "SA612", "NE5532", "TL072", "LM358", "LM741", "NE555", "LM317", "7805", "7809", "7812", "78L05", "78L09", "LM7805", "TDA2822", "MC1350", "CD4066", "74HC00", "74HC04", "74HC74", "ATTINY85", "ATMEGA328P", "SI5351", "AD9850"];
    P.get(i).copied().unwrap_or("?")
}

fn _hex_unused() {}
fn hex_decode(s: &str) -> Result<Vec<u8>, String> {
    if s.len() % 2 != 0 { return Err("odd hex".into()); }
    (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).map_err(|e| e.to_string())).collect()
}

