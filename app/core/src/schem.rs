//! SCHEM (0x6A) expansion: placed parts from library 9, explicit wires, and the
//! same orthogonal autorouter as `scribe/schematic/router.py` when the sender
//! sent a netlist instead of wires.

use crate::decode::tstr;
use crate::read::{unzz, R, ReadError};
use serde_json::{json, Value};
use std::collections::HashMap;
use std::sync::OnceLock;

fn spice_identifier(text: &str) -> bool {
    !text.is_empty() && text.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
}

fn spend(n: usize) -> Result<(), ReadError> {
    if crate::fuel::charge(n) { Ok(()) } else { Err(ReadError(crate::fuel::EXHAUSTED.into())) }
}

// Local editor operations are tracked separately in #68. The editor calls
// into the linted receiver, never the other way around.
#[allow(clippy::arithmetic_side_effects, clippy::indexing_slicing)]
pub mod editor;
mod labels;
mod v2;
use v2::Conversion;

struct LibSym {
    encoded_len: usize,
    default_param: Option<u64>,
    category: String,
    label_side: String,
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
                encoded_len: 0,
                default_param: s["param"].as_u64(),
                label_side: s["label"].as_str().unwrap_or("").into(),
                category: s["category"].as_str().unwrap_or("Parts").into(),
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
    let key = param.or(sym.default_param).map(|p| p.to_string()).unwrap_or_else(|| "null".into());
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
    layout: editor::Layout,
    pub ops: Vec<Value>,
    spice: Option<String>,
    pub wires: Vec<Vec<(i64, i64)>>,
    pub components: Vec<Component>,
    pub nets: Vec<Value>,
}

pub(crate) struct Component {
    pub pins: Vec<Value>,
    pub grid: [i64; 2],
    pub rotation: u16,
    pub mirror: bool,
    pub flip: bool,
    pub labels: Vec<[f64; 4]>,
    pub reference: String,
    pub kind: String,
    pub value: String,
    pub bounds: [f64; 4],
}

/// Drawing-local inspection metadata. The original SCHEM payload remains authoritative.
#[deny(clippy::arithmetic_side_effects)]
pub fn inspect(hex: &str) -> Result<Value, String> {
    let _scope = crate::fuel::Scope::enter();
    let scene = read(hex)?;
    spend(scene.components.len()).map_err(|e| e.0)?;
    let parts: Vec<_> = scene.components.iter().map(|p| json!({
        "reference": p.reference, "kind": p.kind, "value": p.value,
        "grid": p.grid, "rotation": p.rotation, "mirror": p.mirror, "flip":p.flip,
        "bounds": p.bounds, "labels": p.labels, "pins": p.pins,
    })).collect();
    Ok(json!({"parts": parts, "nets": scene.nets, "origin":scene.layout.origin,"step":scene.layout.step,"explicitWires":scene.layout.flags & 128 != 0}))
}

#[deny(clippy::arithmetic_side_effects)]
pub fn expand(hex: &str) -> Result<Vec<Value>, String> {
    Ok(read(hex)?.ops)
}

#[deny(clippy::arithmetic_side_effects)]
pub fn spice(hex: &str) -> Option<String> {
    let _scope = crate::fuel::Scope::enter();
    let raw = hex_decode(hex).ok()?;
    expand_mode(&mut R::new(&raw), false, true, 1).ok()?.spice
}

#[deny(clippy::arithmetic_side_effects)]
pub fn net_wires(hex: &str) -> Result<Vec<Vec<(i64, i64)>>, String> {
    Ok(read(hex)?.wires)
}

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn read(hex: &str) -> Result<Schematic, String> {
    read_with_ink(hex, 1)
}

pub(crate) fn read_with_ink(hex: &str, ink: u64) -> Result<Schematic, String> {
    let _scope = crate::fuel::Scope::enter();
    let raw = hex_decode(hex).map_err(|e| e.to_string())?;
    expand_mode(&mut R::new(&raw), true, false, ink).map_err(|e| e.0)
}

/// Validate the received body without autorouting. Keep the original bytes in
/// the decoded document for preserve mode and the local editor.
#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn validate(raw: &[u8], table_work: &mut usize) -> Result<(), ReadError> {
    let _scope = crate::fuel::Scope::enter();
    expand_with_budget(&mut R::new(raw), false, false, 1, table_work, Conversion::ValidateAlpha).map(|_| ())
}

pub(crate) fn decode_v2(raw: &[u8], table_work: &mut usize) -> Result<Vec<u8>, ReadError> {
    let mut alpha = crate::encode::W::new();
    expand_with_budget(&mut R::new(raw), false, false, 1, table_work, Conversion::Unpack(&mut alpha))?;
    Ok(alpha.b)
}

pub(crate) fn encode_v2(raw: &[u8], out: &mut crate::encode::W) -> Result<(), ReadError> {
    let mut table_work = crate::decode::MAX_TABLE_WORK;
    expand_with_budget(&mut R::new(raw), false, false, 1, &mut table_work, Conversion::Pack(out)).map(|_| ())
}

#[deny(clippy::arithmetic_side_effects)]
fn checked_render_int(v: f64) -> Result<i64, ReadError> {
    crate::casts::render_grid(v)
        .ok_or_else(|| ReadError("schematic render coordinate out of range".into()))
}

#[deny(clippy::arithmetic_side_effects)]
fn grid_add(value: i64, delta: i64) -> Result<i64, ReadError> {
    value.checked_add(delta).ok_or_else(|| ReadError("schematic coordinate out of range".into()))
}

#[deny(clippy::arithmetic_side_effects)]
fn expand_r(r: &mut R) -> Result<Schematic, ReadError> {
    expand_mode(r, true, false, 1)
}

fn local_definition(bytes: &[u8], table_work: &mut usize) -> Result<(u64, LibSym), ReadError> {
    let mut r = R::new(bytes);
    let idx = r.u()?;
    let name = tstr(&mut r)?;
    let prefix = tstr(&mut r)?;
    let side = ["n","e","s","w"].get(usize::from(r.u8()? & 3)).copied().unwrap_or("n");
    let bbox = (r.s()? as f64, r.s()? as f64, r.s()? as f64, r.s()? as f64);
    let mut pins = Vec::new();
    let mut stubs = Vec::new();
    for _ in 0..r.size()? {
        spend(1)?;
        let pname = tstr(&mut r)?;
        let x = r.s()?.checked_mul(8).ok_or_else(|| ReadError("pin coordinate out of range".into()))?;
        let y = r.s()?.checked_mul(8).ok_or_else(|| ReadError("pin coordinate out of range".into()))?;
        let dir = ["L","R","U","D"].get(usize::from(r.u8()? & 3)).copied().unwrap_or("R");
        let ex = (x as f64).max(bbox.0).min(bbox.2);
        let ey = (y as f64).max(bbox.1).min(bbox.3);
        if ex != x as f64 || ey != y as f64 {
            stubs.push(json!(["MOVE",[ex,ey]]));
            stubs.push(json!(["LINE",[x,y]]));
        }
        pins.push(Pin { name:pname, x:x as f64, y:y as f64, dir:dir.into() });
    }
    let len = r.size()?;
    let mut ops = vec![json!(["FILL",0])];
    if len > 0 {
        ops.extend(crate::decode::schematic_body(r.raw(len)?, table_work)?);
    } else {
        ops.push(json!(["RECT",[bbox.0,bbox.1],bbox.2-bbox.0,bbox.3-bbox.1]));
        ops.extend([json!(["TALIGN",5]),json!(["TSIZE",6]),
            json!(["TEXT",[0,(bbox.1+bbox.3)/2.0],name.chars().take(8).collect::<String>()])]);
    }
    ops.extend(stubs);
    let bodies = HashMap::from([(("local".into(),"null".into()),(ops,pins,bbox))]);
    Ok((idx,LibSym { encoded_len: bytes.len(), name,prefix,bodies,label_side:side.into(),default_param:None,
        category:"user".into(),klass:"part".into(),unit:String::new() }))
}

#[deny(clippy::arithmetic_side_effects)]
fn expand_mode(r: &mut R, autoroute: bool, export_spice: bool, ink: u64) -> Result<Schematic, ReadError> {
    let mut table_work = crate::decode::MAX_TABLE_WORK;
    expand_with_budget(r, autoroute, export_spice, ink, &mut table_work, Conversion::Logical)
}

#[deny(clippy::arithmetic_side_effects)]
fn expand_with_budget(r: &mut R, autoroute: bool, export_spice: bool, ink: u64, table_work: &mut usize, mut conversion: Conversion) -> Result<Schematic, ReadError> {
    let ox = r.s()?;
    let oy = r.s()?;
    let step = r.u()?;
    let flag_at = r.p;
    let flags = conversion.header(r, ox, oy, step)?;
    let fl = flags.alpha;
    let step = step as f64;
    let extent_end = r.p;
    let style = if fl & 1 != 0 { "iec" } else { "ieee" };
    let mut label_size = (1.2*step).round_ties_even().max(1.0);
    let mut symdefs: HashMap<u64, LibSym> = HashMap::new();
    if fl & 32 != 0 {
        let n = r.u()?;
        for _ in 0..n {
            spend(1)?;
            let tag = r.u()?;
            let ln = r.size()?;
            spend(ln)?;
            let body = r.raw(ln)?;
            if tag == 1 {
                if let Ok(n) = R::new(body).u() { if n>0 { label_size=n as f64; } }
            } else if tag == 2 {
                let (id, sym) = local_definition(body, table_work)?;
                symdefs.insert(id, sym);
            }
        }
    }
    let count_at = r.p;
    conversion.copy(r.b, extent_end, count_at)?;
    let nparts = r.size()?;
    if let Some(w) = conversion.output() { w.u(nparts as u64); }
    let mut copy_from = r.p;
    let mut records = Vec::new();
    let lib = lib();
    struct Part {
        kind: String,
        local: bool,
        explicit_ref: Option<u64>,
        idx: usize,
        x: i64,
        y: i64,
        rot: u8,
        mirror: bool,
        flip: bool,
        label_side: String,
        param: Option<u64>,
        value: String,
        electrical_value: Option<(i64, i64)>,
        prefix: String,
        klass: String,
        pins: Vec<Pin>,
        ops: Vec<Value>,
        bbox: (f64, f64, f64, f64),
    }
    let mut parts = Vec::new();
    let mut px = 0i64;
    let mut py = 0i64;
    for i in 0..nparts {
        spend(1)?;
        conversion.copy(r.b, copy_from, r.p)?;
        let v2::Placement { ty, orientation_at: orientation, o, dx, dy } = conversion.part(r, flags.compact)?;
        copy_from = r.p;
        px = grid_add(px, dx)?;
        py = grid_add(py, dy)?;
        let xy_end = r.p;
        let param = if o & 128 != 0 { Some(r.u()?) } else { None };
        let local = symdefs.get(&ty);
        let sym = local.or_else(|| usize::try_from(ty).ok().and_then(|i| lib.get(i)));
        let sym_name = sym.map(|s| s.name.clone()).unwrap_or_default();
        let (mut ops, mut pins, prefix, klass, unit, mut bbox) = if let Some(sym) = sym {
            spend(sym.encoded_len)?;
            let b = body(sym, if local.is_some() { "local" } else { style }, param);
            if let Some(b) = b { spend(b.0.len().saturating_add(b.1.len()))?; }
            let (ops, pins, bbox) = b.map(|b| (b.0.clone(), b.1.clone(), b.2)).unwrap_or((vec![], vec![], (-16.0, -12.0, 16.0, 12.0)));
            (ops, pins, sym.prefix.clone(), sym.klass.clone(), sym.unit.clone(), bbox)
        } else {
            (vec![], vec![], "U".into(), "part".into(), String::new(), (-16.0, -12.0, 16.0, 12.0))
        };
        if sym_name == "ic" && pins.is_empty() {
            if let Some(p) = param {
                let pin_count = (p & 31).saturating_add((p >> 5) & 31)
                    .saturating_add((p >> 10) & 15).saturating_add((p >> 14) & 15);
                spend(usize::try_from(pin_count).unwrap_or(usize::MAX).saturating_mul(3))?;
                let (o, pn, bb) = synth_ic(p);
                ops = o;
                pins = pn;
                bbox = bb;
            }
        }
        if sym_name == "ic" {
            for pin in &mut pins {
                spend(1)?;
                let name = dec_pinname(r)?;
                if !name.is_empty() {pin.name = name;}
            }
        }
        let value_at = r.p;
        let vk = (o >> 3) & 3;
        let mut electrical_value = None;
        let value = match vk {
            1 => {
                let (m, e) = dec_me(r)?;
                electrical_value = Some((m, e));
                let label = fmt_me(m, e, &unit);
                if sym_name == "rail_up" && m > 0 { format!("+{label}") } else { label }
            }
            2 => dec_text(r)?,
            3 => { let (m, e) = dec_me(r)?; let t = dec_text(r)?; format!("{} {t}", fmt_me(m, e, &unit)) }
            _ => String::new(),
        };
        let value_end = r.p;
        let explicit_ref = if o & 32 != 0 { Some(r.u()?) } else { None };
        records.push(editor::Record { orientation, xy_end, value_at, value_end });
        parts.push(Part { kind: sym_name, local: local.is_some(), explicit_ref, idx: i, x: px, y: py, rot: o & 3, mirror: o & 4 != 0, flip:o & 64 != 0, label_side:sym.map(|s|s.label_side.clone()).unwrap_or_default(), param, value, electrical_value, prefix, klass, pins, ops, bbox });
    }
    let nets_at = r.p;
    // nets
    let mut nets: Vec<Vec<(usize, usize)>> = Vec::new();
    let mut net_names = Vec::new();
    let mut valid_net_members = true;
    if fl & 64 != 0 {
        let nn = r.size()?;
        let mut owner = Vec::new();
        for (i, p) in parts.iter().enumerate() {
            spend(p.pins.len().saturating_add(1))?;
            for j in 0..p.pins.len() { owner.push((i, j)); }
        }
        for _ in 0..nn {
            spend(1)?;
            let h = r.u()?;
            net_names.push(if h & 1 == 1 { tstr(r)? } else { String::new() });
            let k = usize::try_from(h >> 1).map_err(|_| ReadError("net pin count does not fit".into()))?;
            let mut pins = Vec::new();
            let mut prev: Option<u64> = None;
            for _ in 0..k {
                spend(1)?;
                let delta = r.u()?;
                let x = match prev {
                    None => delta,
                    Some(last) => last.checked_add(1).and_then(|next| next.checked_add(delta))
                        .ok_or_else(|| ReadError("schematic net pin index out of range".into()))?,
                };
                if let Some(pin) = usize::try_from(x).ok().and_then(|i| owner.get(i)) {
                    pins.push(*pin);
                } else {
                    valid_net_members = false;
                }
                prev = Some(x);
            }
            nets.push(pins);
        }
    }
    let nets_end = r.p;
    let mut wires: Vec<Vec<(i64, i64)>> = Vec::new();
    if fl & 128 != 0 {
        let mut cur = (0i64, 0i64);
        let nw = r.size()?;
        for _ in 0..nw {
            spend(1)?;
            let h = r.u()?;
            let nseg = usize::try_from(h >> 2).map_err(|_| ReadError("wire segment count does not fit".into()))?;
            if nseg == 0 {
                let k = r.size()?;
                let mut pts = Vec::new();
                for _ in 0..k {
                    spend(1)?;
                    cur = (grid_add(cur.0, r.s()?)?, grid_add(cur.1, r.s()?)?);
                    pts.push(cur);
                }
                wires.push(pts);
            } else {
                let st = if h & 2 != 0 {
                    let pin = r.size()?;
                    let mut n = 0usize;
                    let mut found = None;
                    for p in &parts {
                        spend(1)?;
                        let end = n.checked_add(p.pins.len())
                            .ok_or_else(|| ReadError("schematic pin count out of range".into()))?;
                        if pin < end {
                            let local = pin.checked_sub(n).ok_or_else(|| ReadError("schematic pin index out of range".into()))?;
                            found = pin_grid_raw(&p.pins, p.x, p.y, p.rot, p.mirror, local)?;
                            break;
                        }
                        n = end;
                    }
                    found.unwrap_or(cur)
                } else {
                    cur = (grid_add(cur.0, r.s()?)?, grid_add(cur.1, r.s()?)?);
                    cur
                };
                let mut pts = vec![st];
                let mut vert = h & 1 != 0;
                for _ in 0..nseg {
                    spend(1)?;
                    let len = r.s()?;
                    let (x, y) = *pts.last().unwrap();
                    pts.push(if vert { (x, grid_add(y, len)?) } else { (grid_add(x, len)?, y) });
                    vert = !vert;
                }
                cur = *pts.last().unwrap();
                wires.push(pts);
            }
        }
    } else if !nets.is_empty() {
        let gparts = parts.iter().map(|p| {
            spend(p.pins.len().saturating_add(1))?;
            let mut pins = Vec::new();
            for j in 0..p.pins.len() {
                if let Some(at) = pin_grid_raw(&p.pins, p.x, p.y, p.rot, p.mirror, j)? {
                    pins.push(crate::route::GPin { at, dir: pin_dir_idx(&p.pins, p.rot, p.mirror, j) });
                }
            }
            let (mut x0, mut y0) = tf_xy(p.bbox.0, p.bbox.1, p.rot, p.mirror);
            let (mut x1, mut y1) = tf_xy(p.bbox.2, p.bbox.3, p.rot, p.mirror);
            x0 = x0 / 8.0 + p.x as f64;
            y0 = y0 / 8.0 + p.y as f64;
            x1 = x1 / 8.0 + p.x as f64;
            y1 = y1 / 8.0 + p.y as f64;
            Ok(crate::route::GPart { klass: p.klass.clone(), pins, bbox: (x0, y0, x1, y1) })
        }).collect::<Result<Vec<_>, ReadError>>()?;
        if autoroute {
            wires.extend(crate::route::route_metered(&gparts, &nets).map_err(|e| ReadError(e.into()))?);
        }
    }
    conversion.copy(r.b, copy_from, r.end)?;
    if let Some(at) = flags.missing_extent_at {
        // A grid position is integral, so the symbol edge can be rounded before
        // translation. This keeps single-cell offsets even for grids above 2^53.
        let mut right = 0_i128;
        let mut bottom = 0_i128;
        for p in &parts {
            spend(1)?;
            let a = tf_xy(p.bbox.0, p.bbox.1, p.rot, p.mirror);
            let b = tf_xy(p.bbox.2, p.bbox.3, p.rot, p.mirror);
            let dx = checked_render_int((a.0.max(b.0) / 8.0).ceil())?;
            let dy = checked_render_int((a.1.max(b.1) / 8.0).ceil())?;
            right = right.max(i128::from(p.x).saturating_add(i128::from(dx)));
            bottom = bottom.max(i128::from(p.y).saturating_add(i128::from(dy)));
        }
        for &(x, y) in wires.iter().flatten() {
            spend(1)?;
            right = right.max(i128::from(x));
            bottom = bottom.max(i128::from(y));
        }
        conversion.insert_extent(at, [right, bottom])?;
    }
    // emit drawing ops
    let mut ops = vec![
        op("PUSH", vec![]),
        op("CAPJOIN", vec![num(5)]),
        op("STROKE", vec![json!(ink)]),
        op("FILL", vec![num(0)]),
    ];
    let k = step / 8.0;
    let wc = (0.11 * step).max(0.5);
    ops.push(op("WIDTH", vec![num(checked_render_int((2.0 * wc / k).max(1.0))?)]));
    let mut components = Vec::new();
    let mut label_ops = Vec::new();
    let mut refs: HashMap<String, u64> = HashMap::new();
    for p in &parts {
        spend(p.ops.len().saturating_add(p.pins.len()).saturating_add(1))?;
        let cx = ox as f64 + p.x as f64 * step;
        let cy = oy as f64 + p.y as f64 * step;
        ops.push(op("PUSH", vec![]));
        ops.push(op("TRANSLATE", vec![num(checked_render_int(cx)?), num(checked_render_int(cy)?)]));
        if p.rot != 0 {
            ops.push(op("ROTATE", vec![num(256_i64.saturating_mul(i64::from(p.rot)))]));
        }
        let sc = checked_render_int(k * 256.0)?;
        ops.push(op("SCALE", vec![num(if p.mirror { sc.checked_neg().ok_or_else(|| ReadError("schematic scale out of range".into()))? } else { sc }), num(sc)]));
        if p.ops.is_empty() {
            ops.push(op("RECT", vec![pt(-16, -12), num(32), num(24)]));
        } else {
            for command in &p.ops {
                if !p.local && ink != 1 && command[0] == "FILL" && command[1] == 1 {
                    ops.push(op("FILL", vec![json!(ink)]));
                } else {
                    ops.push(command.clone());
                }
            }
        }
        ops.push(op("POP", vec![]));
        let mut label = String::new();
        let mut labels = Vec::new();
        if p.klass == "part" && !p.prefix.is_empty() {
            let n = refs.entry(p.prefix.clone()).or_insert(0);
            *n = match p.explicit_ref {
                Some(reference) => reference >> 3,
                None => n.checked_add(1).ok_or_else(|| ReadError("schematic reference count out of range".into()))?,
            };
            label = format!("{}{}", p.prefix, *n);
            if let Some(unit @ 1..=7) = p.explicit_ref.and_then(|r| u8::try_from(r & 7).ok()) {
                label.push(char::from(b'A'.saturating_add(unit.saturating_sub(1))));
            }
        }
        let a = tf_xy(p.bbox.0, p.bbox.1, p.rot, p.mirror);
        let b = tf_xy(p.bbox.2, p.bbox.3, p.rot, p.mirror);
        let bounds = [cx+k*a.0.min(b.0), cy+k*a.1.min(b.1), cx+k*a.0.max(b.0), cy+k*a.1.max(b.1)];
        let reference = if fl & 8 != 0 {""} else {&label};
        let value = if fl & 16 != 0 && p.klass=="part" {""} else {&p.value};
        for (x,y,text,align) in labels::anchors(reference,value,&p.label_side,p.rot,p.mirror,p.flip,
            &p.kind,&p.klass,&p.pins,bounds,[cx,cy],step,label_size) {
            spend(text.len().saturating_add(1))?;
            let width = crate::hershey::advance_width(0, text, crate::hershey::CAP) * label_size / crate::hershey::CAP;
            let x=x.round_ties_even(); let y=y.round_ties_even();
            let left = x - match align & 3 {1=>width/2.0,2=>width,_=>0.0};
            let bottom = if align & 4 != 0 {y+label_size/2.0} else {y};
            labels.push([left,bottom-label_size,left+width,bottom]);
            label_ops.push(op("TALIGN",vec![num(i64::from(align))]));
            label_ops.push(op("TEXT",vec![pt(checked_render_int(x)?,checked_render_int(y)?),json!(text)]));
        }
        components.push(Component {
            pins: p.pins.iter().enumerate().map(|(j,pin)| {
                let grid = pin_grid_raw(&p.pins, p.x, p.y, p.rot, p.mirror, j)?;
                Ok(json!({"name":pin.name,"grid":grid}))
            }).collect::<Result<Vec<_>, ReadError>>()?,
            reference: label, kind: p.kind.clone(), value: p.value.clone(),
            grid: [p.x, p.y], rotation: u16::from(p.rot) * 90, mirror: p.mirror, flip:p.flip, labels,
            bounds,
        });
    }
    ops.push(op("WIDTH", vec![num(checked_render_int((2.0 * wc).max(1.0))?)]));
    ops.push(op("STROKE", vec![json!(ink)]));
    ops.push(op("FILL", vec![num(0)]));
    for w in &wires {
        spend(w.len().saturating_add(1))?;
        if w.len() < 2 { continue; }
        let pts = w.iter().skip(1).map(|(x, y)| {
            Ok(pt(checked_render_int(ox as f64 + *x as f64 * step)?,
                  checked_render_int(oy as f64 + *y as f64 * step)?))
        }).collect::<Result<Vec<Value>, ReadError>>()?;
        let Some(&(x, y)) = w.first() else { continue };
        let p0 = (checked_render_int(ox as f64 + x as f64 * step)?, checked_render_int(oy as f64 + y as f64 * step)?);
        ops.push(op("MOVE", vec![pt(p0.0, p0.1)]));
        ops.push(op("POLYLINE", vec![Value::Array(pts)]));
    }
    ops.push(op("TSIZE", vec![num(checked_render_int(label_size)?)]));
    ops.push(op("WIDTH", vec![num(checked_render_int((0.18 * step).max(1.0))?)]));
    ops.extend(label_ops);
    ops.push(op("POP", vec![]));
    // Export only the explicit decoded electrical netlist. Geometry, label
    // visibility, and routed display wires never decide electrical topology.
    let mut spice = None;
    if export_spice && fl & 64 != 0 && valid_net_members {
        let mut nodes = HashMap::new();
        let mut used_names = std::collections::HashSet::new();
        let mut used_refs = std::collections::HashSet::new();
        let mut output = String::from("* SCRIBE schematic\n");
        let mut valid = true;
        for (index, (name, members)) in net_names.iter().zip(&nets).enumerate() {
            spend(members.len().saturating_mul(2).saturating_add(name.len()).saturating_add(1))?;
            let ground = name == "0" || members.iter().any(|&(i, _)| {
                parts.get(i).is_some_and(|p| p.kind.starts_with("ground"))
            });
            let node = if ground {
                String::from("0")
            } else if name.is_empty() {
                format!("__scribe_net_{index}")
            } else if spice_identifier(name) && !name.to_ascii_lowercase().starts_with("__scribe_")
                && used_names.insert(name.to_ascii_lowercase()) {
                name.to_owned()
            } else {
                valid = false;
                break;
            };
            spend(node.len().saturating_mul(members.len()))?;
            for &pin in members {
                if nodes.insert(pin, node.clone()).is_some() {
                    valid = false;
                    break;
                }
            }
        }
        for (i, (part, info)) in parts.iter().zip(&components).enumerate() {
            if !valid { break; }
            spend(part.pins.len().saturating_add(info.reference.len()).saturating_add(1))?;
            if part.kind.starts_with("ground") { continue; }
            let (prefix, pin_names, source): (char, [&str; 2], bool) = match part.kind.as_str() {
                "resistor" => ('R', ["1", "2"], false),
                "capacitor" => ('C', ["1", "2"], false),
                "capacitor_pol" => ('C', ["+", "-"], false),
                "inductor" => ('L', ["1", "2"], false),
                "battery" | "vsrc_dc" => ('V', ["+", "-"], true),
                "isrc" => ('I', ["+", "-"], true),
                _ => { valid = false; break; }
            };
            let Some((m, e)) = part.electrical_value else { valid = false; break; };
            let reference = if info.reference.starts_with(prefix) {
                info.reference.clone()
            } else {
                format!("{prefix}{}", info.reference)
            };
            if info.reference.is_empty() || !spice_identifier(&reference)
                || !used_refs.insert(reference.to_ascii_lowercase()) || part.pins.len() != 2 {
                valid = false;
                break;
            }
            let pin = |name| {
                let j = part.pins.iter().position(|p| p.name == name)?;
                let node = nodes.get(&(i, j));
                Some(node.map(String::as_str).unwrap_or(""))
            };
            let (Some(a), Some(b)) = (pin(pin_names.first().copied().unwrap_or_default()), pin(pin_names.last().copied().unwrap_or_default())) else {
                valid = false;
                break;
            };
            spend(a.len().saturating_add(b.len()).saturating_add(100))?;
            let a = if a.is_empty() { format!("__scribe_open_{i}_a") } else { a.to_owned() };
            let b = if b.is_empty() { format!("__scribe_open_{i}_b") } else { b.to_owned() };
            let kind = if source { "DC " } else { "" };
            output.push_str(&format!("{reference} {a} {b} {kind}{m}e{e}\n"));
        }
        if valid && !used_refs.is_empty() {
            output.push_str(".end\n");
            spice = Some(output);
        }
    }
    let nets = net_names.into_iter().zip(nets).map(|(name, members)| {
        spend(members.len().saturating_add(name.len()).saturating_add(1))?;
        let pins = members.into_iter().map(|(i, j)| {
            let pin = parts.get(i).and_then(|part| part.pins.get(j)).ok_or_else(|| ReadError("invalid schematic net pin".into()))?;
            spend(pin.name.len())?;
            Ok(json!({"part": i, "index":j, "pin": pin.name}))
        }).collect::<Result<Vec<_>, ReadError>>()?;
        Ok(json!({"name": name, "pins": pins}))
    }).collect::<Result<Vec<_>, ReadError>>()?;
    let layout = editor::Layout { origin:[ox,oy], step, flag_at, flags:fl, extent_end,count_at, records,nets_at,nets_end,wires_end:r.p };
    Ok(Schematic { layout, ops, spice, wires, components, nets })
}

#[deny(clippy::arithmetic_side_effects)]
fn synth_ic(p: u64) -> (Vec<Value>, Vec<Pin>, (f64, f64, f64, f64)) {
    let nl = i64::try_from(p & 31).expect("bounded packed IC field");
    let nr = i64::try_from((p >> 5) & 31).expect("bounded packed IC field");
    let nt = i64::try_from((p >> 10) & 15).expect("bounded packed IC field");
    let nb = i64::try_from((p >> 14) & 15).expect("bounded packed IC field");
    let mut w = i64::try_from(p >> 18).expect("bounded packed IC field");
    if w == 0 {
        w = 6;
    }
    const G: i64 = 8;
    const PITCH: i64 = 16;
    // The packed width is at most 2^46−1. At 16 units per column, body
    // dimensions and all pin coordinates remain below 2^50 in magnitude.
    let big_w = w.saturating_mul(PITCH);
    let big_h = nl.max(nr).max(1).saturating_mul(PITCH);
    let x0 = big_w.saturating_neg().div_euclid(2);
    let y0 = big_h.saturating_neg().div_euclid(2);
    let x1 = x0.saturating_neg();
    let y1 = y0.saturating_neg();
    let mut ops = vec![
        op("FILL", vec![num(0)]),
        op("RECT", vec![pt(x0, y0), num(big_w), num(big_h)]),
    ];
    let mut pins = Vec::new();
    let add = |ops: &mut Vec<Value>, pins: &mut Vec<Pin>, x: i64, y: i64, dir: &str, x2: i64, y2: i64| {
        ops.push(op("MOVE", vec![pt(x, y)]));
        ops.push(op("LINE", vec![pt(x2, y2)]));
        pins.push(Pin { name: pins.len().saturating_add(1).to_string(), x: x as f64, y: y as f64, dir: dir.into() });
    };
    let xmin = x0.saturating_sub(PITCH);
    let xmax = x1.saturating_add(PITCH);
    let ymin = y0.saturating_sub(PITCH);
    let ymax = y1.saturating_add(PITCH);
    for k in 0..nl {
        let y = y0.saturating_add(G).saturating_add(PITCH.saturating_mul(k));
        add(&mut ops, &mut pins, xmin, y, "L", x0, y);
    }
    for k in 0..nr {
        let y = y0.saturating_add(G).saturating_add(PITCH.saturating_mul(k));
        add(&mut ops, &mut pins, xmax, y, "R", x1, y);
    }
    for k in 0..nt {
        let x = x0.saturating_add(PITCH.saturating_mul(k.saturating_add(1)));
        add(&mut ops, &mut pins, x, ymin, "U", x, y0);
    }
    for k in 0..nb {
        let x = x0.saturating_add(PITCH.saturating_mul(k.saturating_add(1)));
        add(&mut ops, &mut pins, x, ymax, "D", x, y1);
    }
    let bbox = (
        if nl > 0 { xmin } else { x0 },
        if nt > 0 { ymin } else { y0 },
        if nr > 0 { xmax } else { x1 },
        if nb > 0 { ymax } else { y1 },
    );
    (ops, pins, (bbox.0 as f64, bbox.1 as f64, bbox.2 as f64, bbox.3 as f64))
}

#[deny(clippy::arithmetic_side_effects)]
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

#[deny(clippy::arithmetic_side_effects)]
fn pin_dir_idx(pins: &[Pin], rot: u8, mirror: bool, j: usize) -> usize {
    let d = pins.get(j).map(|p| p.dir.as_str()).unwrap_or("R");
    let (vx, vy) = match d {
        "L" => (-1.0, 0.0),
        "D" => (0.0, 1.0),
        "U" => (0.0, -1.0),
        _ => (1.0, 0.0),
    };
    let (x, y) = tf_xy(vx, vy, rot, mirror);
    match (crate::casts::f64_i64(x.round()), crate::casts::f64_i64(y.round())) {
        (1, 0) => 0,
        (0, 1) => 1,
        (-1, 0) => 2,
        (0, -1) => 3,
        _ => 0,
    }
}

#[deny(clippy::arithmetic_side_effects)]
fn pin_grid_raw(pins: &[Pin], x: i64, y: i64, rot: u8, mirror: bool, j: usize) -> Result<Option<(i64, i64)>, ReadError> {
    let Some(pin) = pins.get(j) else { return Ok(None); };
    let (mut px, mut py) = (pin.x, pin.y);
    if mirror { px = -px; }
    for _ in 0..rot {
        let nx = -py;
        py = px;
        px = nx;
    }
    Ok(Some((grid_add(x, checked_render_int(px / 8.0)?)?,
        grid_add(y, checked_render_int(py / 8.0)?)?)))
}

#[deny(clippy::arithmetic_side_effects)]
fn dec_me(r: &mut R) -> Result<(i64, i64), ReadError> {
    let v = r.u()?;
    Ok((unzz(v >> 5), i64::try_from(v & 31).expect("masked five-bit exponent").saturating_sub(15)))
}

#[deny(clippy::arithmetic_side_effects)]
fn fmt_me(m: i64, e: i64, unit: &str) -> String {
    let suffix = match unit { "F" | "H" | "Hz" | "V" | "A" => unit, _ => "" };
    if m == 0 { return format!("0{suffix}"); }
    // The wire value is an integer times a power of ten. Move the decimal
    // point directly to avoid rounding measurements or losing integer zeros.
    let mut digits = m.unsigned_abs().to_string();
    let len = i64::try_from(digits.len()).expect("at most 19 decimal digits");
    let order = len.saturating_sub(1).saturating_add(e);
    let exponent = (order.div_euclid(3).saturating_mul(3)).clamp(-15, 12);
    let point = len.saturating_add(e).saturating_sub(exponent);
    if point <= 0 {
        digits = format!("0.{}{digits}", "0".repeat(usize::try_from(point.unsigned_abs()).expect("bounded decimal offset")));
    } else if point < len {
        digits.insert(usize::try_from(point).expect("bounded decimal offset"), '.');
    } else {
        digits.push_str(&"0".repeat(usize::try_from(point).expect("bounded decimal offset").saturating_sub(digits.len())));
    }
    if digits.contains('.') {
        digits.truncate(digits.trim_end_matches('0').trim_end_matches('.').len());
    }
    let index = usize::try_from(exponent.saturating_add(15).div_euclid(3)).ok();
    let prefix = index.and_then(|i| ["f", "p", "n", "u", "m", "", "k", "M", "G", "T"].get(i)).copied().unwrap_or("");
    format!("{}{digits}{prefix}{suffix}", if m < 0 { "-" } else { "" })
}

#[deny(clippy::arithmetic_side_effects)]
fn dec_text(r: &mut R) -> Result<String, ReadError> {
    let k = r.u()?;
    if k == 0 { tstr(r) } else { Ok(usize::try_from(k.saturating_sub(1)).ok().map(part_name).unwrap_or("?").to_string()) }
}

#[deny(clippy::arithmetic_side_effects)]
fn dec_pinname(r: &mut R) -> Result<String, ReadError> {
    static NAMES: OnceLock<Vec<&str>> = OnceLock::new();
    let k = r.u()?;
    if k == 0 { return tstr(r); }
    let i = usize::try_from(k.saturating_sub(1)).map_err(|_| ReadError("pin name index does not fit".into()))?;
    let name = NAMES.get_or_init(|| include_str!("../assets/schematic-pin-names.txt").lines().collect())
        .get(i).copied().unwrap_or("?");
    spend(name.len())?;
    Ok(name.into())
}

#[deny(clippy::arithmetic_side_effects)]
fn part_name(i: usize) -> &'static str {
    static NAMES: OnceLock<Vec<&str>> = OnceLock::new();
    NAMES.get_or_init(|| include_str!("../assets/schematic-part-names.txt").lines().collect())
        .get(i).copied().unwrap_or("?")
}

fn _hex_unused() {}
#[deny(clippy::arithmetic_side_effects)]
fn hex_decode(s: &str) -> Result<Vec<u8>, String> {
    spend(s.len()).map_err(|e| e.0)?;
    let pairs = s.as_bytes().chunks_exact(2);
    if !pairs.remainder().is_empty() { return Err("odd hex".into()); }
    pairs.map(|pair| {
        let text = std::str::from_utf8(pair).map_err(|_| "invalid hex".to_string())?;
        u8::from_str_radix(text, 16).map_err(|e| e.to_string())
    }).collect()
}



#[cfg(test)]
mod geometry_tests {
    use super::*;

    #[test]
    fn packed_ic_geometry_keeps_exact_integer_width_and_pin_placement() {
        let (ops, pins, bbox) = synth_ic(1 | (1 << 5));
        assert_eq!(ops[1], json!(["RECT", [-48, -8], 96, 16]));
        assert_eq!(bbox, (-64.0, -8.0, 64.0, 8.0));
        assert_eq!(pin_grid_raw(&pins, 10, 3, 0, false, 0).unwrap(), Some((2, 3)));
        assert_eq!(pin_grid_raw(&pins, 10, 3, 1, false, 0).unwrap(), Some((10, -5)));
        assert_eq!(pin_grid_raw(&pins, 10, 3, 0, false, 2).unwrap(), None);
        let (ops, pins, _) = synth_ic(u64::MAX);
        assert_eq!(pins.len(), 92);
        assert_eq!(ops[1][2], json!(1_125_899_906_842_608_i64));
    }
}
