//! Optional grammar-2 authoring trims. Paint references are one-based.
use super::encode_doc;
use crate::{fuel, hdr02, starter};
use serde_json::{json, Value};
use std::collections::{BTreeSet, HashMap, HashSet};

fn ops(c: &Value) -> &[Value] {
    c["ops"].as_array().map(Vec::as_slice).unwrap_or_default()
}

fn name(op: &Value) -> &str {
    op.get(0).and_then(Value::as_str).unwrap_or("")
}

const SCALARS: [(&str, u64); 11] = [
    ("FILL", 0),
    ("STROKE", 1),
    ("WIDTH", 2),
    ("FONT", 0),
    ("TSIZE", 20),
    ("TALIGN", 0),
    ("TCOLOR", 1),
    ("CAPJOIN", 0),
    ("ALPHA", 255),
    ("SHIFT", 0),
    ("DASHOFF", 0),
];

fn primitive(n: &str) -> bool {
    matches!(
        n,
        "MOVE"
            | "LINE"
            | "POLYLINE"
            | "POLYGON"
            | "RECT"
            | "RRECT"
            | "CIRCLE"
            | "ELLIPSE"
            | "ARC"
            | "PIE"
            | "CLIP"
            | "CLIPRECT"
            | "P_MOVE"
            | "P_LINE"
            | "P_LINES"
            | "P_CUBIC"
            | "P_CUBICS"
            | "P_SCUBIC"
            | "P_QUAD"
            | "P_QUADS"
            | "P_TQUAD"
            | "P_CATMULL"
            | "P_CATMULL_CL"
            | "P_BSPLINE"
            | "P_BSPLINE_CL"
            | "P_CLOSE"
            | "P_END"
            | "TEXT"
            | "TEXTPATH"
            | "TRANSLATE"
            | "SCALE"
            | "ROTATE"
            | "MATRIX"
    )
}

fn states(ops: &mut Vec<Value>) {
    let mut state: HashMap<_, _> = SCALARS.iter().map(|&(key, value)| (key, json!([key, value]))).collect();
    state.insert("DASH", json!(["DASH", []]));
    state.insert("MARKERS", json!(["MARKERS", 0, 0, 0]));
    ops.retain(|op| {
        let key = match name(op) {
            "DASH" => Some("DASH"),
            "MARKERS" => Some("MARKERS"),
            n => SCALARS.iter().find(|(key, _)| *key == n).map(|&(key, _)| key),
        };
        if let Some(key) = key {
            if state.get(key) == Some(op) {
                return false;
            }
            state.insert(key, op.clone());
            return true;
        }
        if !primitive(name(op)) {
            state.clear();
        }
        true
    });
}

fn paint(n: &str) -> bool {
    matches!(n, "FILL" | "STROKE" | "TCOLOR")
}

fn palette(canvas: &mut Value, chunks: &mut [Value]) {
    let entries = ops(canvas);
    if entries.is_empty() {
        return;
    }
    let mut deps: HashMap<u64, Vec<u64>> = HashMap::new();
    for op in entries {
        let Some(id) = op[1].as_u64().and_then(|id| id.checked_add(1)) else { return };
        match name(op) {
            "LINGRAD" | "RADGRAD" => {
                let Some(stops) = op.as_array().and_then(|a| a.last()).and_then(Value::as_array) else {
                    return;
                };
                deps.entry(id).or_default().extend(stops.iter().filter_map(|pair| pair[1].as_u64()));
            }
            "HATCH" => {
                deps.entry(id).or_default().extend([op[5].as_u64(), op[6].as_u64()].into_iter().flatten())
            }
            "COLOR" | "COLORA" => (),
            _ => return,
        }
    }
    let mut used = HashSet::from([1, canvas["bg"].as_u64().unwrap_or(0)]);
    for c in chunks.iter() {
        match c["type"].as_str() {
            Some("r" | "u" | "G" | "p") => continue,
            Some("D") => (),
            _ => return,
        }
        for op in ops(c) {
            if paint(name(op)) {
                if let Some(p) = op[1].as_u64() {
                    used.insert(p);
                }
            } else if !primitive(name(op))
                && !matches!(name(op), "MARKERS" | "DASH")
                && !SCALARS.iter().any(|(k, _)| *k == name(op))
            {
                return;
            }
        }
    }
    // Pin the transitive dependencies so stop and hatch operands keep their IDs.
    let mut pinned = HashSet::new();
    let mut pending: Vec<_> = used.iter().copied().collect();
    while let Some(id) = pending.pop() {
        for &paint in deps.get(&id).into_iter().flatten() {
            pinned.insert(paint);
            if used.insert(paint) {
                pending.push(paint);
            }
        }
    }
    let custom: BTreeSet<_> = entries
        .iter()
        .filter_map(|op| op[1].as_u64()?.checked_add(1))
        .filter(|&p| p > 16 && !pinned.contains(&p))
        .collect();
    let remap: HashMap<_, _> =
        custom.iter().copied().filter(|p| used.contains(p)).zip(custom.iter().copied()).collect();
    if let Some(entries) = canvas["ops"].as_array_mut() {
        entries.retain_mut(|op| {
            let Some(p) = op[1].as_u64().and_then(|n| n.checked_add(1)) else { return false };
            if let Some(to) = remap.get(&p) {
                op[1] = json!(to.saturating_sub(1));
            }
            used.contains(&p)
        });
    }
    let rewrite = |v: &mut Value| {
        if let Some(to) = v.as_u64().and_then(|p| remap.get(&p)) {
            *v = json!(to);
        }
    };
    rewrite(&mut canvas["bg"]);
    for c in chunks.iter_mut().filter(|c| c["type"] == "D") {
        if let Some(ops) = c["ops"].as_array_mut() {
            for op in ops.iter_mut().filter(|op| paint(name(op))) {
                rewrite(&mut op[1]);
            }
        }
    }
}

fn grid(word: &str) -> Option<(u64, u64)> {
    let n = word.len();
    if !(2..=10).contains(&n) || n % 2 != 0 {
        return None;
    }
    let mut result = 0u64;
    for (i, byte) in word.bytes().enumerate() {
        let (base, radix) = match i {
            0 | 1 => (b'A', 18),
            4 | 5 | 8 | 9 => (b'A', 24),
            _ => (b'0', 10),
        };
        let digit = byte.to_ascii_uppercase().checked_sub(base)?;
        if digit >= radix {
            return None;
        }
        result = result.checked_mul(u64::from(radix))?.checked_add(u64::from(digit))?;
    }
    Some((result, n as u64))
}

fn grids(chunks: &mut Vec<Value>, canvas: Option<&Value>, msg: &Value, drawn: &[String]) {
    if !chunks.iter().any(|c| c["type"] == "r" && ops(c).iter().any(|op| name(op) == "GRID")) {
        return;
    }
    let mut duplicates: HashSet<_> =
        msg.pointer("/loc/grid").and_then(Value::as_str).and_then(grid).into_iter().collect();
    let mut words = |line: &str| {
        let mut previous = "";
        for word in line.split(|c: char| !c.is_ascii_alphanumeric() && c != '_').filter(|s| !s.is_empty()) {
            if word.len() > 2 || line.trim() == word || previous.eq_ignore_ascii_case("grid") {
                duplicates.extend(grid(word));
            }
            previous = word;
        }
    };
    for line in drawn {
        words(line);
    }
    let layers: HashMap<_, _> = canvas.into_iter().flat_map(ops).filter(|op| name(op) == "LAYER")
        .filter_map(|op| Some((op[1].as_u64()?, op[2].as_u64()?))).collect();
    for c in chunks.iter().filter(|c| c["type"] == "D") {
        if layers.get(&c["pass"].as_u64().unwrap_or(0)).is_some_and(|flags| flags & 1 != 0) { continue; }
        for op in ops(c).iter().filter(|op| name(op) == "TEXT") {
            if let Some(line) = op[2].as_str() {
                words(line);
            }
        }
    }
    for op in chunks.iter().filter(|c| c["type"] == "r").flat_map(ops).filter(|op| name(op) == "VCARD") {
        if let Some(kv) = op[1].as_array() {
            if let Some(v) = kv.iter().rev().find(|pair| pair[0] == 20).and_then(|pair| pair[1].as_u64()) {
                let n = v & 7;
                duplicates.insert((v >> 3, if n == 0 { 8 } else { n }));
            }
        }
    }
    chunks.retain_mut(|c| {
        if c["type"] != "r" {
            return true;
        }
        let Some(ops) = c["ops"].as_array_mut().filter(|ops| !ops.is_empty()) else { return true };
        ops.retain(|op| {
            name(op) != "GRID" || !op[1].as_u64().zip(op[2].as_u64()).is_some_and(|g| duplicates.contains(&g))
        });
        !ops.is_empty()
    });
}

/// Encode an authoring document with lossless on-air trims.
pub fn encode_for_air(doc: &Value) -> Result<Vec<u8>, String> {
    let _author = fuel::AuthorScope::enter();
    let baseline = encode_doc(doc)?;
    let chunks = doc["chunks"].as_array().ok_or("chunks")?;
    if doc["grammar"] != 2
        || chunks
            .iter()
            .any(|c| c["type"] == "r" && ops(c).iter().any(|op| matches!(name(op), "SIG" | "HASH")))
    {
        return Ok(baseline);
    }
    let msg = if let Some(msg) = doc.get("msg") {
        hdr02::decode_message(&hdr02::encode_message(msg)?, &mut Vec::new()).map_err(|e| e.0)?
    } else {
        Value::Null
    };
    let mut doc = doc.clone();
    let fields = doc.as_object_mut().ok_or("expected document")?;
    let mut canvas = fields.remove("canvas");
    let chunks = fields.get_mut("chunks").and_then(Value::as_array_mut).ok_or("chunks")?;
    if chunks.first().is_some_and(|c| c["type"] == "H") {
        canvas = Some(chunks.remove(0));
    }
    let mut drawn = Vec::new();
    let mut first_drawing = true;
    for c in chunks.iter_mut() {
        if c["type"] == "x" && c["ext_id"] == 67 {
            if let Some((tmpl, fields)) = starter::trim_reference(c, &msg)? {
                drawn.extend(fields);
                if first_drawing
                    && canvas.as_ref().is_some_and(|h| {
                        ops(h).is_empty()
                            && h["w"] == tmpl["w"]
                            && h["h"] == tmpl["h"]
                            && (h["bg"] == 0 || h["bg"] == tmpl["bg"])
                    })
                {
                    canvas = None;
                }
            }
        } else if c["type"] == "D" {
            if let Some(ops) = c["ops"].as_array_mut() {
                states(ops);
            }
        }
        if !matches!(c["type"].as_str(), Some("r" | "u" | "p")) { first_drawing = false; }
    }
    if let Some(canvas) = &mut canvas {
        palette(canvas, chunks);
    }
    grids(chunks, canvas.as_ref(), &msg, &drawn);
    if let Some(canvas) = canvas {
        fields.insert("canvas".into(), canvas);
    }
    let result = encode_doc(&doc)?;
    Ok(if result.len() <= baseline.len() { result } else { baseline })
}
