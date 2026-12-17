//! Edit the fields in an existing SCHEM payload. Unknown extension bytes,
//! component parameters and untouched value encodings pass through verbatim.
//!
//! This module builds or edits schematics in the local authoring UI. The
//! receive dispatcher does not call it; it validates payloads using the
//! separate metered schematic reader. Do not route received bytes here.
use super::*;
use crate::encode::{zz, W};
use std::collections::BTreeSet;

pub(super) struct Record {
    pub orientation: usize,
    pub xy_end: usize,
    pub value_at: usize,
    pub value_end: usize,
}

pub(super) struct Layout {
    pub origin: [i64; 2],
    pub step: f64,
    pub flag_at: usize,
    pub flags: u8,
    pub extent_end: usize,
    pub count_at: usize,
    pub records: Vec<Record>,
    pub nets_at: usize,
    pub nets_end: usize,
    pub wires_end: usize,
}

pub fn palette() -> Value {
    Value::Array(
        lib()
            .iter()
            .enumerate()
            .map(|(id, s)| {
                json!({
                    "id":id,"name":s.name,"group":s.category,"prefix":s.prefix,"unit":s.unit
                })
            })
            .collect(),
    )
}

pub fn empty(origin: [i32; 2], step: u32, iec: bool) -> Result<String, String> {
    if !(1..=128).contains(&step) {
        return Err("Grid spacing must be from 1 to 128.".into());
    }
    let mut w = W::new();
    w.s(origin[0].into());
    w.s(origin[1].into());
    w.u(step.into());
    w.u8(u8::from(iec));
    w.u(1);
    w.u(1);
    w.u(0);
    Ok(hex_string(&w.b))
}

fn hex_string(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}

fn numeric(text: &str) -> Option<(i64, i32)> {
    let t = ["ohm", "Ω", "Hz", "F", "H", "V", "A"]
        .iter()
        .find_map(|u| text.strip_suffix(u))
        .unwrap_or(text);
    let mut power = 0_i32;
    let mut digits = t.to_owned();
    for (i, c) in t.char_indices() {
        let p = match c {
            'f' => -15,
            'p' => -12,
            'n' => -9,
            'µ' | 'u' => -6,
            'm' => -3,
            'R' => 0,
            'k' | 'K' => 3,
            'M' => 6,
            'G' => 9,
            'T' => 12,
            _ => continue,
        };
        let (whole, rest) = t.split_at(i);
        let frac = rest.strip_prefix(c)?;
        if whole.is_empty() || (!frac.is_empty() && whole.contains('.')) {
            return None;
        }
        digits = if frac.is_empty() {
            whole.into()
        } else {
            format!("{whole}.{frac}")
        };
        power = p;
        break;
    }
    let (whole, frac) = digits.split_once('.').unwrap_or((&digits, ""));
    if !frac.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    let mut m: i64 = format!("{whole}{frac}").parse().ok()?;
    power = power.checked_sub(i32::try_from(frac.len()).ok()?)?;
    if m == 0 {
        return Some((0, 0));
    }
    while m % 10 == 0 && power < 16 {
        m /= 10;
        power = power.checked_add(1)?;
    }
    if !(-15..=16).contains(&power) || m.unsigned_abs() >= 1 << 58 {
        return None;
    }
    Some((m, power))
}

fn encode_value(text: &str) -> (u8, Vec<u8>) {
    let mut w = W::new();
    let text = text.trim();
    if text.is_empty() {
        return (0, w.b);
    }
    let (first, tail) = text.split_once(char::is_whitespace).unwrap_or((text, ""));
    let quantity = numeric(first);
    let label = if quantity.is_some() {
        tail.trim()
    } else {
        text
    };
    if let Some((m, e)) = quantity {
        // numeric() bounds the mantissa to 58 bits and the exponent to -15..=16.
        w.u((zz(m) << 5) | u64::from(e.abs_diff(-15)));
    }
    if !label.is_empty() {
        let idx = include_str!("../../assets/schematic-part-names.txt")
            .lines()
            .position(|s| s == label);
        w.u(idx.and_then(|i| i.checked_add(1)).unwrap_or(0) as u64);
        if idx.is_none() {
            w.tstr(label);
        }
    }
    (
        u8::from(quantity.is_some()) | (u8::from(!label.is_empty()) << 1),
        w.b,
    )
}

fn grid(v: &Value) -> Result<[i64; 2], String> {
    let axis = |i: usize| {
        v[i].as_i64()
            .filter(|n| (-4096..=4096).contains(n))
            .ok_or("Grid coordinates must be integers from −4096 to 4096.")
    };
    Ok([axis(0)?, axis(1)?])
}

fn difference(at: i64, before: i64) -> Result<i64, String> {
    at.checked_sub(before).ok_or_else(|| "Grid delta is out of range.".into())
}

fn delta(at: [i64; 2], before: [i64; 2]) -> Result<Vec<u8>, String> {
    let mut w = W::new();
    w.s(difference(at[0], before[0])?);
    w.s(difference(at[1], before[1])?);
    Ok(w.b)
}

fn after(index: usize) -> Result<usize, String> {
    index.checked_add(1).ok_or_else(|| "Schematic index is out of range.".into())
}

fn angle(v: &Value) -> Result<u8, String> {
    match v.as_u64() {
        Some(0) => Ok(0),
        Some(90) => Ok(1),
        Some(180) => Ok(2),
        Some(270) => Ok(3),
        _ => Err("Choose a quarter-turn rotation.".into()),
    }
}

fn index(v: &Value, error: &'static str) -> Result<usize, String> {
    v.as_u64()
        .and_then(|n| usize::try_from(n).ok())
        .ok_or_else(|| error.into())
}

fn selected_pin(v: &Value) -> Result<(usize, usize), String> {
    Ok((index(&v[0], "Select two pins.")?, index(&v[1], "Select two pins.")?))
}

fn extent_cell(edge: f64) -> Result<u64, String> {
    let edge = edge.ceil();
    if !(0.0..18446744073709551616.0).contains(&edge) {
        return Err("Schematic extent out of range.".into());
    }
    crate::casts::f64_u64(edge)
        .checked_add(1)
        .ok_or_else(|| "Schematic extent out of range.".into())
}

fn connect(scene: &Schematic, change: &Value) -> Result<Vec<u8>, String> {
    let global = |part: usize, pin: usize| -> Result<usize, String> {
        if !scene
            .components
            .get(part)
            .is_some_and(|p| pin < p.pins.len())
        {
            return Err("Select an existing pin.".into());
        }
        scene.components[..part]
            .iter()
            .try_fold(pin, |total, p| total.checked_add(p.pins.len()))
            .ok_or_else(|| "Pin index is out of range.".into())
    };
    let target = |v: &Value| -> Result<usize, String> {
        let (part, pin) = selected_pin(v)?;
        global(part, pin)
    };
    let a = target(&change["from"])?;
    let b = target(&change["to"])?;
    if a == b {
        return Err("Select two different pins.".into());
    }
    let mut list: Vec<(String, BTreeSet<usize>)> = Vec::new();
    let mut joined = BTreeSet::from([a, b]);
    let mut name = change["name"].as_str().unwrap_or("").trim().to_string();
    let mut slot = None;
    for net in &scene.nets {
        let mut members = BTreeSet::new();
        for p in net["pins"].as_array().unwrap() {
            members.insert(global(
                index(&p["part"], "Unknown component.")?,
                index(&p["index"], "Unknown pin.")?,
            )?);
        }
        let old_name = net["name"].as_str().unwrap_or("");
        if members.contains(&a) || members.contains(&b) {
            if !old_name.is_empty() && !name.is_empty() && name != old_name {
                return Err("These pins belong to differently named nets.".into());
            }
            if name.is_empty() {
                name = old_name.into();
            }
            slot.get_or_insert(list.len());
            joined.extend(members);
        } else {
            list.push((old_name.into(), members));
        }
    }
    list.insert(slot.unwrap_or(list.len()), (name, joined));
    let mut w = W::new();
    w.u(list.len() as u64);
    for (name, pins) in list {
        w.u((pins.len() as u64) << 1 | u64::from(!name.is_empty()));
        if !name.is_empty() {
            w.tstr(&name);
        }
        let mut base = 0;
        for pin in pins {
            w.u(pin.checked_sub(base).ok_or("Pins must be in ascending order.")? as u64);
            base = after(pin)?;
        }
    }
    Ok(w.b)
}

type Point = (i64, i64);

fn pin_at(pin: &Value) -> Point {
    (
        pin["grid"][0].as_i64().unwrap(),
        pin["grid"][1].as_i64().unwrap(),
    )
}

fn bridge(a: Point, b: Point) -> Vec<Point> {
    if a.0 == b.0 || a.1 == b.1 {
        vec![a, b]
    } else {
        vec![a, (b.0, a.1), b]
    }
}

fn encode_wires(paths: &[Vec<Point>]) -> Result<Vec<u8>, String> {
    // Explicit grid starts keep unmodified paths in place when a pin moves.
    let mut w = W::new();
    w.u(paths.len() as u64);
    let mut cursor: Point = (0, 0);
    for path in paths {
        let axis = |a: Point, b: Point| {
            if a.0 == b.0 {
                Some(true)
            } else if a.1 == b.1 {
                Some(false)
            } else {
                None
            }
        };
        let axes: Vec<_> = path.windows(2).map(|s| axis(s[0], s[1])).collect();
        if !axes.is_empty()
            && axes.iter().all(Option::is_some)
            && axes.windows(2).all(|pair| pair[0] != pair[1])
        {
            w.u((axes.len() as u64) << 2 | u64::from(axes[0] == Some(true)));
            w.s(difference(path[0].0, cursor.0)?);
            w.s(difference(path[0].1, cursor.1)?);
            for (segment, vertical) in path.windows(2).zip(axes) {
                // Exactly one axis moves. Subtract only that coordinate.
                w.s(if vertical == Some(true) {
                    difference(segment[1].1, segment[0].1)?
                } else {
                    difference(segment[1].0, segment[0].0)?
                });
            }
        } else {
            w.u(0);
            w.u(path.len() as u64);
            for &(x, y) in path {
                w.s(difference(x, cursor.0)?);
                w.s(difference(y, cursor.1)?);
                cursor = (x, y);
            }
        }
        if let Some(&end) = path.last() {
            cursor = end;
        }
    }
    Ok(w.b)
}

fn moved_wires(scene: &Schematic, index: usize, updated: &Component) -> Result<Vec<u8>, String> {
    let mut paths = scene.wires.clone();
    for (pin, new_pin) in scene.components[index].pins.iter().zip(&updated.pins) {
        let old = pin_at(pin);
        let new = pin_at(new_pin);
        if old == new {
            continue;
        }
        let attached = scene
            .wires
            .iter()
            .any(|w| w.first() == Some(&old) || w.last() == Some(&old));
        let shared = scene
            .components
            .iter()
            .enumerate()
            .any(|(i, p)| i != index && p.pins.iter().any(|pin| pin_at(pin) == old));
        if attached || shared {
            paths.push(bridge(old, new));
        }
    }
    encode_wires(&paths)
}

/// Apply a local edit. Parse the existing payload under the receive budget;
/// the edit is an authoring operation, not a receive-decoder entry point.
pub fn change(hex: &str, change: &Value) -> Result<String, String> {
    let _scope = crate::fuel::Scope::enter();
    let mut raw = hex_decode(hex)?;
    let scene = read(hex)?;
    let l = &scene.layout;
    if scene.components.iter().any(|p| p.kind.is_empty()) {
        return Err(
            "This schematic contains a custom component. Its original encoding is preserved."
                .into(),
        );
    }
    let mut edits: Vec<(usize, usize, Vec<u8>)> = Vec::new();
    let mut resize = false;
    let previous = |i: usize| {
        i.checked_sub(1).map_or([0, 0], |prev| scene.components[prev].grid)
    };
    match change["action"].as_str() {
        Some("edit") => {
            let i = index(&change["index"], "Select a component.")?;
            let r = l.records.get(i).ok_or("Unknown component.")?;
            let part = &scene.components[i];
            let mut o = raw[r.orientation];
            if let Some(value) = change["value"].as_str().filter(|v| *v != part.value) {
                let (kind, bytes) = encode_value(value);
                o = (o & !24) | (kind << 3);
                edits.push((r.value_at, r.value_end, bytes));
            }
            if !change["rotation"].is_null() {
                o = (o & !3) | angle(&change["rotation"])?;
            }
            if let Some(m) = change["mirror"].as_bool() {
                o = (o & !4) | (u8::from(m) << 2);
            }
            if let Some(flip) = change["flip"].as_bool() {
                o = (o & !64) | (u8::from(flip) << 6);
            }
            resize = (o ^ raw[r.orientation]) & 7 != 0;
            if !change["grid"].is_null() {
                let at = grid(&change["grid"])?;
                if at != part.grid {
                    resize = true;
                    edits.push((after(r.orientation)?, r.xy_end, delta(at, previous(i))?));
                    let j = after(i)?;
                    if let Some(next) = l.records.get(j) {
                        edits.push((
                            after(next.orientation)?,
                            next.xy_end,
                            delta(scene.components[j].grid, at)?,
                        ));
                    }
                }
            }
            edits.push((r.orientation, after(r.orientation)?, vec![o]));
        }
        Some("add") => {
            let id = change["type"].as_u64().ok_or("Select a symbol.")?;
            let s = lib().get(index(&change["type"], "Unknown library symbol.")?).ok_or("Unknown library symbol.")?;
            let at = grid(&change["grid"])?;
            let (kind, value) = encode_value(change["value"].as_str().unwrap_or(""));
            let mut w = W::new();
            w.u(id);
            w.u8(angle(&change["rotation"])?
                | (u8::from(change["mirror"].as_bool() == Some(true)) << 2)
                | (u8::from(change["flip"].as_bool() == Some(true)) << 6)
                | kind << 3);
            w.raw(&delta(at, previous(l.records.len()))?);
            if s.name == "ic" {
                let pins = body(s, if l.flags & 1 != 0 { "iec" } else { "ieee" }, None)
                    .ok_or("IC body unavailable.")?
                    .1
                    .len();
                for _ in 0..pins {
                    w.u(0);
                    w.tstr("");
                }
            }
            w.raw(&value);
            edits.push((l.nets_at, l.nets_at, w.b));
            let mut count = W::new();
            count.u(after(l.records.len())? as u64);
            let mut r = R::new(&raw);
            r.p = l.count_at;
            r.u().map_err(|e| e.0)?;
            edits.push((l.count_at, r.p, count.b));
            resize = true;
        }
        Some("connect") => {
            let nets = connect(&scene, change)?;
            if l.flags & 128 != 0 {
                if l.flags & 64 == 0
                    && change["name"]
                        .as_str()
                        .is_some_and(|v| !v.trim().is_empty())
                {
                    return Err(
                        "This circuit stores wire paths only. Leave the net name empty.".into(),
                    );
                }
                let at = |key: &str| -> Result<Point, String> {
                    let (part, pin) = selected_pin(&change[key])?;
                    let p = scene.components.get(part)
                        .and_then(|c| c.pins.get(pin))
                        .ok_or("Select an existing pin.")?;
                    Ok(pin_at(p))
                };
                let mut paths = scene.wires.clone();
                paths.push(bridge(at("from")?, at("to")?));
                edits.push((l.nets_end, l.wires_end, encode_wires(&paths)?));
            }
            if l.flags & 128 == 0 || l.flags & 64 != 0 {
                edits.push((l.nets_at, l.nets_end, nets));
                edits.push((l.flag_at, after(l.flag_at)?, vec![l.flags | 64]));
            }
        }
        _ => return Err("Unknown schematic change.".into()),
    }
    edits.sort_by_key(|e| std::cmp::Reverse(e.0));
    for (start, end, bytes) in edits {
        raw.splice(start..end, bytes);
    }
    if resize {
        let mut updated = expand_r(&mut R::new(&raw)).map_err(|e| e.0)?;
        if l.flags & 128 != 0 && change["action"] == "edit" {
            let i = index(&change["index"], "Select a component.")?;
            let bytes = moved_wires(&scene, i, &updated.components[i])?;
            raw.splice(updated.layout.nets_end..updated.layout.wires_end, bytes);
            updated = expand_r(&mut R::new(&raw)).map_err(|e| e.0)?;
        }
        let mut edge = [0_f64; 2];
        for p in &updated.components {
            for ((e, bound), origin) in edge.iter_mut().zip(p.bounds.iter().skip(2)).zip(l.origin) {
                *e = e.max((bound - origin as f64) / l.step);
            }
        }
        if l.flags & 128 != 0 {
            for &(x, y) in updated.wires.iter().flatten() {
                edge[0] = edge[0].max(x as f64);
                edge[1] = edge[1].max(y as f64);
            }
        }
        let mut extent = W::new();
        for e in edge {
            extent.u(extent_cell(e)?);
        }
        raw.splice(after(l.flag_at)?..l.extent_end, extent.b);
    }
    Ok(hex_string(&raw))
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checked_grid_and_wire_deltas() {
        assert!(after(usize::MAX).is_err());
        assert!(delta([4096, 0], [i64::MIN, 0]).is_err());
        assert!(encode_wires(&[vec![(i64::MIN, 0), (i64::MAX, 0)]]).is_err());
        assert!(encode_wires(&[vec![(0, i64::MIN), (1, i64::MAX)]]).is_err());
        let wire = vec![(0, 0), (5, 0), (5, -3)];
        assert_eq!(encode_wires(&[wire]).unwrap(), [1, 8, 0, 0, 10, 5]);
    }

    #[test]
    fn numeric_units_preserve_encoded_exponent_limits() {
        assert_eq!(numeric("4k7"), Some((47, 2)));
        assert_eq!(numeric("1µF"), Some((1, -6)));
        assert_eq!(numeric("1f"), Some((1, -15)));
        assert_eq!(numeric("10000T"), Some((1, 16)));
        assert_eq!(encode_value("1f").1, [64]);
        assert_eq!(encode_value("10000T").1, [95]);
        assert_eq!(numeric("0.1f"), None);
    }

    #[test]
    fn edit_and_connect_reject_out_of_range_indices() {
        let fixture = empty([0, 0], 1, false).unwrap();
        let added = change(&fixture, &json!({
            "action": "add", "type": 0, "grid": [0, 0], "rotation": 0, "value": "1k"
        })).unwrap();
        let edited = change(&added, &json!({
            "action": "edit", "index": 0, "grid": [2, 3], "value": "2k"
        })).unwrap();
        let scene = read(&edited).unwrap();
        assert_eq!(scene.components[0].grid, [2, 3]);
        assert!(change(&added, &json!({"action":"edit", "index": 4294967296_u64})).is_err());
        assert!(change(&added, &json!({
            "action":"connect", "from":[0, 4294967296_u64], "to":[0, 1]
        })).is_err());
    }

    #[test]
    fn extent_keeps_rounding_and_rejects_nonrepresentable_edges() {
        assert_eq!(extent_cell(0.0), Ok(1));
        assert_eq!(extent_cell(4.1), Ok(6));
        assert!(extent_cell(-1.0).is_err());
        assert!(extent_cell(f64::NAN).is_err());
        assert!(extent_cell(18446744073709551616.0).is_err());
    }
}
