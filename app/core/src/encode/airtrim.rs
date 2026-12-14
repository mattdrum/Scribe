//! Optional grammar-2 authoring trims. Paint references are one-based.
use super::{encode_doc, pathpick};
use crate::{fuel, hdr02, starter};
use serde_json::{json, Value};
use std::collections::{BTreeSet, HashMap, HashSet};
use std::rc::Rc;

fn ops(c: &Value) -> &[Value] {
    c["ops"].as_array().map(Vec::as_slice).unwrap_or_default()
}

pub(super) fn name(op: &Value) -> &str {
    op.get(0).and_then(Value::as_str).unwrap_or("")
}

const SCALARS: [(&str, u64); 10] = [
    ("FILL", 0),
    ("STROKE", 1),
    ("WIDTH", 2),
    ("FONT", 0),
    ("TSIZE", 20),
    ("TALIGN", 0),
    ("TCOLOR", 1),
    ("CAPJOIN", 0),
    ("ALPHA", 255),
    ("DASHOFF", 0),
];

fn primitive(n: &str) -> bool {
    matches!(
        n,
        "NOP" | "END" | "MOVE"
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
            | "P_TQUADS"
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

type State = HashMap<&'static str, Rc<Value>>;

fn defaults() -> State {
    let mut state: State = SCALARS.iter().map(|&(key, value)| (key, Rc::new(json!([key, value])))).collect();
    state.insert("DASH", Rc::new(json!(["DASH", []])));
    state.insert("MARKERS", Rc::new(json!(["MARKERS", 0, 0, 0])));
    state
}

fn setter(n: &str) -> Option<&'static str> {
    match n {
        "DASH" => Some("DASH"),
        "MARKERS" => Some("MARKERS"),
        n => SCALARS.iter().find(|(key, _)| *key == n).map(|&(key, _)| key),
    }
}

pub(super) fn body_index(n: &str) -> Option<usize> {
    match n {
        "SYMDEF" => Some(2),
        "PATTERN" => Some(4),
        "REPEAT" => Some(5),
        _ => None,
    }
}

fn body(op: &Value, at: usize) -> &[Value] {
    op[at].as_array().map(Vec::as_slice).unwrap_or_default()
}

pub(super) fn body_mut(op: &mut Value) -> Option<&mut Vec<Value>> {
    let at = body_index(name(op))?;
    op.get_mut(at)?.as_array_mut()
}

// A row can be selected in another chunk, a symbol, or a pattern tile.
fn trim_style_rows(canvas: Option<&mut Value>, chunks: &mut [Value]) {
    use crate::lstyle;
    #[derive(Default)]
    struct Rows {
        count: u64,
        defined: HashSet<u64>,
        used: HashSet<u64>,
    }
    fn collect(list: &[Value], rows: &mut Rows) -> Option<()> {
        for op in list {
            match name(op) {
                "SSTYLE" => {
                    let row = op[1].as_u64()?;
                    rows.count = rows.count.checked_add(1)?;
                    if rows.count > lstyle::MAX_ROWS || !lstyle::within_limits(row, &op[2]) {
                        return None; // Pruning could remove a notice or admit a later definition.
                    }
                    rows.defined.insert(row);
                }
                "LSTYLE" => rows.used.extend(lstyle::row_number(op[1].as_u64()?)),
                n => if let Some(at) = body_index(n) { collect(body(op, at), rows)?; },
            }
        }
        Some(())
    }
    fn prune(list: &mut Vec<Value>, used: &HashSet<u64>) {
        list.retain_mut(|op| {
            if name(op) == "SSTYLE" { return op[1].as_u64().is_some_and(|row| used.contains(&row)); }
            if let Some(at) = body_index(name(op)) {
                if let Some(children) = op[at].as_array_mut() { prune(children, used); }
            }
            true
        });
    }
    let mut rows = Rows::default();
    for root in canvas.as_deref().into_iter().chain(chunks.iter()) {
        if collect(ops(root), &mut rows).is_none() { return; }
    }
    if rows.defined.is_subset(&rows.used) { return; }
    let bound: HashSet<_> = chunks.iter().filter(|c| c["type"] == "F").filter_map(|c| c["tid"].as_u64()).collect();
    for root in canvas.into_iter().chain(chunks.iter_mut()) {
        if root["type"] == "T" && root["tid"].as_u64().is_some_and(|tid| bound.contains(&tid)) { continue; }
        if let Some(list) = root.get_mut("ops").and_then(Value::as_array_mut) { prune(list, &rows.used); }
    }
}

fn states(ops: &mut Vec<Value>, mut state: State) {
    // Label boxes can choose text ink at draw time.
    if ops.iter().any(|op| name(op) == "XOP" && op[1] == 70) {
        return;
    }
    let mut stack = Vec::new();
    // The wire pen starts fresh in each body and is independent of PUSH/POP.
    let mut shift = Some(0);
    ops.retain_mut(|op| {
        let n = name(op);
        if let Some(key) = setter(n) {
            if state.get(key).map(Rc::as_ref) == Some(op) {
                return false;
            }
            state.insert(key, Rc::new(op.clone()));
        } else if let Some(at) = body_index(n) {
            let entry = match n {
                "REPEAT" => state.clone(),
                "PATTERN" => defaults(),
                _ => State::new(),
            };
            if let Some(children) = op[at].as_array_mut() {
                states(children, entry);
            }
        } else {
            match n {
                "SHIFT" => {
                    if shift == op[1].as_u64() {
                        return false;
                    }
                    shift = op[1].as_u64();
                }
                "PUSH" => stack.push(state.clone()),
                "POP" => state = stack.pop().unwrap_or_default(),
                "USE" => (),
                n if primitive(n) || palette_entry(n) => (),
                _ => {
                    state.clear();
                    stack.clear();
                }
            }
        }
        true
    });
}

fn paint(n: &str) -> bool {
    matches!(n, "FILL" | "STROKE" | "TCOLOR")
}

fn palette_entry(n: &str) -> bool {
    matches!(n, "COLOR" | "COLORA" | "LINGRAD" | "RADGRAD" | "CONIC" | "PFX" | "HATCH" | "PATTERN" | "TEXTURE")
}

fn paint_id(op: &Value) -> Option<u64> {
    op[1].as_u64()?.checked_add(1)
}

type Definitions<'a> = HashMap<u64, Vec<&'a Value>>;

fn index_defs<'a>(ops: &'a [Value], paints: &mut Definitions<'a>, symbols: &mut Definitions<'a>) -> Option<()> {
    for op in ops {
        let n = name(op);
        if palette_entry(n) {
            paints.entry(paint_id(op)?).or_default().push(op);
        } else if n == "SYMDEF" {
            if let Some(id) = op[1].as_u64() {
                symbols.entry(id).or_default().push(op);
            }
        }
        if let Some(at) = body_index(n) {
            index_defs(body(op, at), paints, symbols)?;
        }
    }
    Some(())
}

// The receiver prices REPEAT before drawing it. Shortening a heavily
// instantiated body can turn a refused expansion into a different picture.
const PROOF_BUDGET: usize = 32768;

fn state_work_fits(canvas: Option<&Value>, chunks: &[Value]) -> bool {
    fn cost(ops: &[Value], room: usize, depth: u32, symbols: &Definitions) -> Option<usize> {
        let mut left = room;
        for op in ops {
            left = left.checked_sub(1)?;
            if depth >= crate::decode::MAX_NEST_DEPTH {
                return None;
            }
            let child = depth.saturating_add(1);
            match name(op) {
                "REPEAT" => {
                    let turns = usize::try_from(op[1].as_u64()?).ok()?;
                    if let Some(per_turn) = left.checked_div(turns) {
                        let work = cost(body(op, 5), per_turn, child, symbols)?;
                        left = left.checked_sub(turns.checked_mul(work.checked_add(1)?)?)?;
                    }
                }
                "USE" => {
                    for def in symbols.get(&op[1].as_u64()?).into_iter().flatten() {
                        left = left.checked_sub(1)?;
                        left = left.checked_sub(cost(body(def, 2), left, child, symbols)?)?;
                    }
                }
                _ => (),
            }
        }
        room.checked_sub(left)
    }

    let mut roots: Vec<_> =
        chunks.iter().filter(|c| matches!(c["type"].as_str(), Some("D" | "S"))).map(ops).collect();
    let mut paints = Definitions::new();
    let mut symbols = Definitions::new();
    for list in roots.iter().copied().chain(canvas.map(ops)) {
        if index_defs(list, &mut paints, &mut symbols).is_none() {
            return false;
        }
    }
    roots.extend(paints.into_values().flatten().filter(|op| name(op) == "PATTERN").map(|op| body(op, 4)));
    roots
        .into_iter()
        .try_fold(PROOF_BUDGET, |left, list| left.checked_sub(cost(list, left, 0, &symbols)?))
        .is_some()
}

fn remap_paints(ops: &mut [Value], remap: &HashMap<u64, u64>) {
    for op in ops {
        if paint(name(op)) {
            if let Some(to) = op[1].as_u64().and_then(|p| remap.get(&p)) {
                op[1] = json!(to);
            }
        } else if let Some(at) = body_index(name(op)) {
            if let Some(children) = op[at].as_array_mut() {
                remap_paints(children, remap);
            }
        }
    }
}

fn palette(canvas: &mut Value, chunks: &mut [Value]) {
    let entries = ops(canvas);
    if entries.is_empty()
        || entries.iter().any(|op| !palette_entry(name(op)) && !matches!(name(op), "LAYER" | "REQLIB"))
    {
        return;
    }
    let mut paints = Definitions::new();
    let mut symbols = Definitions::new();
    let mut pending = Vec::new();
    if index_defs(entries, &mut paints, &mut symbols).is_none() {
        return;
    }
    for c in chunks.iter() {
        match c["type"].as_str() {
            Some("r" | "u" | "G" | "p") => {
                if ops(c).iter().any(|op| matches!(name(op), "XOP" | "XOPM")) {
                    return;
                }
            }
            Some("D" | "S") => {
                if index_defs(ops(c), &mut paints, &mut symbols).is_none() {
                    return;
                }
                pending.push(ops(c));
            }
            _ => return,
        }
    }
    // Removing an unused definition must not promote a texture past an
    // admission limit. Use the same conservative stream bound as Python.
    let mut texture_slots = 0usize;
    let mut texture_defs = 0usize;
    let mut pfx_defs = 0usize;
    for defs in paints.values() {
        if defs.iter().any(|op| name(op) == "CONIC" && op[5].as_array().is_some_and(|s| s.len() > 16)) {
            return; // Preserve the stop-limit notice even for an unused slot.
        }
        pfx_defs = pfx_defs.saturating_add(defs.iter().filter(|op| name(op) == "PFX").count());
        if pfx_defs > 64 { return; }
        let count = defs.iter().filter(|op| name(op) == "TEXTURE").count();
        texture_slots = texture_slots.saturating_add(usize::from(count != 0));
        texture_defs = texture_defs.saturating_add(count);
        if texture_slots > 32 || texture_defs > 64 { return; }
    }
    // Each used ID visits all its possible definitions once, even across
    // cycles between symbols and pattern tiles.
    let mut needed = vec![1, canvas["bg"].as_u64().unwrap_or(0)];
    let mut used = HashSet::new();
    let mut pinned = HashSet::new();
    let mut seen_symbols = HashSet::new();
    while !needed.is_empty() || !pending.is_empty() {
        if let Some(p) = needed.pop() {
            if !used.insert(p) {
                continue;
            }
            for &op in paints.get(&p).into_iter().flatten() {
                match name(op) {
                    "PATTERN" => pending.push(body(op, 4)),
                    "TEXTURE" => {
                        let opts = &op[3];
                        let colors = opts["colors"].as_array();
                        let mut refs: Vec<_> = colors.into_iter().flatten().filter_map(Value::as_u64).collect();
                        if refs.is_empty() && op[2].as_u64().and_then(|id| crate::texture::row(id, opts)).is_none() {
                            refs.push(28); // theme shade
                        }
                        refs.extend(opts["base"].get(1).and_then(Value::as_u64));
                        for id in refs {
                            needed.push(id);
                            pinned.insert(id);
                        }
                    }
                    "LINGRAD" | "RADGRAD" | "CONIC" | "HATCH" => {
                        let mut dependency = |p| {
                            needed.push(p);
                            pinned.insert(p);
                        };
                        if name(op) == "HATCH" {
                            for p in [op[5].as_u64(), op[6].as_u64()].into_iter().flatten() {
                                dependency(p);
                            }
                        } else if let Some(stops) = op.as_array().and_then(|a| a.last()).and_then(Value::as_array)
                        {
                            for p in stops.iter().filter_map(|pair| pair[1].as_u64()) {
                                dependency(p);
                            }
                        }
                    }
                    _ => (),
                }
            }
        } else if let Some(list) = pending.pop() {
            for op in list {
                match name(op) {
                    n if paint(n) => needed.extend(op[1].as_u64()),
                    "USE" => {
                        let Some(id) = op[1].as_u64().filter(|id| *id < 128) else { return };
                        let Some(defs) = symbols.get(&id) else { return };
                        if seen_symbols.insert(id) {
                            pending.extend(defs.iter().map(|def| body(def, 2)));
                        }
                    }
                    "REPEAT" => {
                        if op[1].as_u64().unwrap_or(0) > 0 {
                            pending.push(body(op, 5));
                        }
                    }
                    n if palette_entry(n) => pinned.extend(paint_id(op)),
                    "PUSH" | "POP" | "SYMDEF" | "SHIFT" => (),
                    n if primitive(n) || setter(n).is_some() => (),
                    _ => return, // opaque code may use any palette slot
                }
            }
        }
    }
    let custom: BTreeSet<_> = entries
        .iter()
        .filter(|op| palette_entry(name(op)))
        .filter_map(paint_id)
        .filter(|&p| p > 16 && !pinned.contains(&p))
        .collect();
    let remap: HashMap<_, _> =
        custom.iter().copied().filter(|p| used.contains(p)).zip(custom.iter().copied()).collect();
    if let Some(entries) = canvas["ops"].as_array_mut() {
        entries.retain_mut(|op| {
            if !palette_entry(name(op)) {
                return true;
            }
            let Some(p) = paint_id(op) else { return true };
            if let Some(to) = remap.get(&p) {
                op[1] = json!(to.saturating_sub(1));
            }
            used.contains(&p)
        });
        remap_paints(entries, &remap);
    }
    if let Some(to) = canvas["bg"].as_u64().and_then(|p| remap.get(&p)) {
        canvas["bg"] = json!(to);
    }
    for c in chunks.iter_mut().filter(|c| matches!(c["type"].as_str(), Some("D" | "S"))) {
        if let Some(ops) = c["ops"].as_array_mut() {
            remap_paints(ops, &remap);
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

type Grid = (u64, u64);

fn grid_words(line: &str) -> HashSet<Grid> {
    let mut previous = "";
    let mut values = HashSet::new();
    for word in line.split(|c: char| !c.is_ascii_alphanumeric() && c != '_').filter(|s| !s.is_empty()) {
        if word.len() > 2 || line.trim() == word || previous.eq_ignore_ascii_case("grid") {
            values.extend(grid(word));
        }
        previous = word;
    }
    values
}

#[derive(Clone, Copy, PartialEq)]
struct TextState {
    known: bool,
    x: f64,
    y: f64,
    sx: f64,
    sy: f64,
    ink: u64,
    alpha: u64,
    font: u64,
    size: f64,
    width: f64,
    fill: u64,
    stroke: u64,
    align: u8,
}

type Bounds = (f64, f64, f64, f64);

fn disjoint(a: Bounds, b: Bounds) -> bool {
    a.2 < b.0 || b.2 < a.0 || a.3 < b.1 || b.3 < a.1
}

struct Label<'a> {
    bounds: Bounds,
    grids: HashSet<Grid>,
    op: &'a Value,
    state: TextState,
}

struct DrawnGrids<'a> {
    width: f64,
    height: f64,
    inks: HashSet<u64>,
    symbols: HashMap<u64, HashMap<Option<u64>, &'a [Value]>>,
    labels: HashMap<u64, Vec<Label<'a>>>,
    painted: HashMap<u64, Vec<Bounds>>,
    page: u64,
    remaining: usize,
}

impl<'a> DrawnGrids<'a> {
    fn obscure(&mut self) {
        self.labels.entry(self.page).or_default().clear();
        self.painted.insert(self.page, vec![(0., 0., self.width, self.height)]);
    }

    fn mark(&mut self, bounds: Bounds) -> Option<()> {
        let labels = self.labels.entry(self.page).or_default();
        self.remaining = self.remaining.checked_sub(labels.len())?;
        labels.retain(|label| disjoint(label.bounds, bounds));
        self.painted.entry(self.page).or_default().push(bounds);
        Some(())
    }

    fn text(&mut self, op: &'a Value, st: TextState) -> Option<()> {
        let labels = self.labels.entry(self.page).or_default();
        if st.alpha == 0 || st.size == 0. || st.ink == 0 {
            return Some(());
        }
        let line = op[2].as_str().unwrap_or("");
        self.remaining = self.remaining.checked_sub(line.chars().count())?.checked_sub(labels.len())?;
        if !st.known
            || st.font != 0
            || line.len() > 256
            || !line.bytes().all(|b| (32..=126).contains(&b))
            || st.sx.min(st.sy) <= 0.
        {
            self.obscure();
            return Some(());
        }
        if labels.iter().any(|label| label.op == op && label.state == st) {
            return Some(());
        }
        let (strokes, _) = crate::hershey::place(
            0,
            line,
            op[1].get(0).and_then(Value::as_f64).unwrap_or(0.),
            op[1].get(1).and_then(Value::as_f64).unwrap_or(0.),
            st.size,
            st.align,
        );
        let mut points = strokes.into_iter().flatten().map(|(x, y)| (st.x + st.sx * x, st.y + st.sy * y));
        let Some((x, y)) = points.next() else { return Some(()) };
        let bounds = points.fold((x, y, x, y), |(l, t, r, b), (x, y)| (l.min(x), t.min(y), r.max(x), b.max(y)));
        let pad = st.width.max(1.) * st.sx.max(st.sy) / 2.;
        let bounds = (bounds.0 - pad, bounds.1 - pad, bounds.2 + pad, bounds.3 + pad);
        let (left, top, right, bottom) = bounds;
        let marks = self.painted.entry(self.page).or_default();
        self.remaining = self.remaining.checked_sub(marks.len())?;
        let clear = marks.iter().all(|&b| disjoint(b, bounds));
        self.mark(bounds)?;
        if clear
            && self.inks.contains(&st.ink)
            && 0. <= left
            && left < right
            && right <= self.width
            && 0. <= top
            && top < bottom
            && bottom <= self.height
        {
            let values = grid_words(line);
            if !values.is_empty() {
                self.labels.entry(self.page).or_default().push(Label { bounds, grids: values, op, state: st });
            }
        }
        Some(())
    }

    fn visit(&mut self, list: &'a [Value], mut st: TextState, depth: u32) -> Option<()> {
        let mut stack = Vec::new();
        for op in list {
            self.remaining = self.remaining.checked_sub(1)?;
            if depth >= crate::decode::MAX_NEST_DEPTH {
                return None;
            }
            let child_depth = depth.saturating_add(1);
            match name(op) {
                "SYMDEF" => {
                    self.symbols.entry(op[1].as_u64()?).or_default().insert(Some(self.page), body(op, 2));
                }
                "PUSH" => stack.push(st),
                "POP" => {
                    if let Some(saved) = stack.pop() {
                        st = saved;
                    }
                }
                "TCOLOR" => st.ink = op[1].as_u64()?,
                "ALPHA" => st.alpha = op[1].as_u64()?,
                "TSIZE" => st.size = op[1].as_f64()?,
                "FILL" => st.fill = op[1].as_u64()?,
                "STROKE" => st.stroke = op[1].as_u64()?,
                "WIDTH" => st.width = op[1].as_f64()?,
                "FONT" => st.font = op[1].as_u64()?,
                "TALIGN" => st.align = u8::try_from(op[1].as_u64()?).ok()?,
                "TRANSLATE" => {
                    st.x += st.sx * op[1].as_f64()?;
                    st.y += st.sy * op[2].as_f64()?;
                }
                "SCALE" => {
                    st.sx *= op[1].as_f64()? / 256.;
                    st.sy *= op[2].as_f64()? / 256.;
                }
                "MATRIX" | "ROTATE" | "CLIP" | "CLIPRECT" => st.known = false,
                "USE" => {
                    let defs = self.symbols.get(&op[1].as_u64()?);
                    if let Some(&children) = defs.and_then(|d| d.get(&Some(self.page)).or_else(|| d.get(&None))) {
                        let scale = op[3].as_f64()? / 16.;
                        let sub = TextState {
                            x: st.x + st.sx * op[2].get(0)?.as_f64()?,
                            y: st.y + st.sy * op[2].get(1)?.as_f64()?,
                            sx: st.sx * scale,
                            sy: st.sy * scale,
                            ..st
                        };
                        self.visit(children, sub, child_depth)?;
                    } else {
                        self.obscure();
                    }
                }
                "REPEAT" => {
                    let turns = usize::try_from(op[1].as_u64()?).ok()?;
                    self.remaining = self.remaining.checked_sub(turns)?;
                    if turns > 1 && op[4] != 0 {
                        return None;
                    }
                    for turn in 0..turns {
                        let sub = TextState {
                            x: st.x + st.sx * op[2].as_f64()? * turn as f64,
                            y: st.y + st.sy * op[3].as_f64()? * turn as f64,
                            ..st
                        };
                        self.visit(body(op, 5), sub, child_depth)?;
                    }
                }
                "RECT" if st.known && st.sx.min(st.sy) > 0. => {
                    let x = st.x + st.sx * op[1].get(0)?.as_f64()?;
                    let y = st.y + st.sy * op[1].get(1)?.as_f64()?;
                    let right = x + st.sx * op[2].as_f64()?;
                    let bottom = y + st.sy * op[3].as_f64()?;
                    if st.fill != 0 {
                        self.mark((x, y, right, bottom))?;
                    }
                    if st.stroke != 0 {
                        let pad = st.width.max(1.) * st.sx.max(st.sy);
                        for (a, b, c, d) in [
                            (x, y, right, y),
                            (x, bottom, right, bottom),
                            (x, y, x, bottom),
                            (right, y, right, bottom),
                        ] {
                            self.mark((a - pad, b - pad, c + pad, d + pad))?;
                        }
                    }
                }
                "TEXT" => self.text(op, st)?,
                "NOP" | "END" | "MOVE" | "SHIFT" => (),
                n if n.starts_with("P_") && n != "P_END" => (),
                n if setter(n).is_some() || palette_entry(n) => (),
                n => {
                    self.obscure();
                    if !primitive(n) {
                        st.known = false;
                    }
                }
            }
        }
        Some(())
    }
}

fn stable_resources(ops: &[Value], inks: &mut HashSet<u64>, tile: bool) -> Option<()> {
    for op in ops {
        let n = name(op);
        if tile && n == "SYMDEF" {
            return None;
        }
        if palette_entry(n) {
            inks.remove(&paint_id(op)?);
        }
        if let Some(at) = body_index(n) {
            stable_resources(body(op, at), inks, tile || n == "PATTERN")?;
        }
    }
    Some(())
}

fn drawn_grids(chunks: &[Value], canvas: &Value) -> Option<HashSet<Grid>> {
    let mut inks: HashSet<u64> = (1..=16).collect();
    let bg = canvas["bg"].as_u64()?;
    let paper = if bg == 0 { 2 } else { bg };
    if !inks.remove(&paper) {
        return None;
    }
    let mut layers = HashMap::new();
    for op in ops(canvas) {
        if name(op) == "LAYER" {
            layers.insert(op[1].as_u64()?, op[2].as_u64()?);
        } else if palette_entry(name(op)) {
            let id = paint_id(op)?;
            if id == bg {
                return None;
            }
            inks.remove(&id);
            let solid = name(op) == "COLOR" || name(op) == "COLORA" && op[5] == 255;
            if paper == 2 && solid && !(op[2] == 255 && op[3] == 255 && op[4] == 255) {
                inks.insert(id);
            }
        } else if name(op) != "REQLIB" {
            return None;
        }
    }
    for op in ops(canvas).iter().filter(|op| name(op) == "PATTERN") {
        stable_resources(body(op, 4), &mut inks, true)?;
    }
    for c in chunks.iter().filter(|c| matches!(c["type"].as_str(), Some("S" | "D"))) {
        stable_resources(ops(c), &mut inks, false)?;
    }
    let mut drawn = DrawnGrids {
        width: canvas["w"].as_f64()?,
        height: canvas["h"].as_f64()?,
        inks,
        symbols: HashMap::new(),
        labels: HashMap::new(),
        painted: HashMap::new(),
        page: 0,
        remaining: PROOF_BUDGET,
    };
    for c in chunks {
        match c["type"].as_str()? {
            "G" => drawn.page = c["page"].as_u64()?,
            "S" => {
                for op in ops(c) {
                    if name(op) != "SYMDEF" {
                        return None;
                    }
                    drawn.symbols.insert(op[1].as_u64()?, HashMap::from([(None, body(op, 2))]));
                }
            }
            "D" => {
                if layers.get(&c["pass"].as_u64().unwrap_or(0)).is_some_and(|flags| flags & 1 != 0) {
                    continue;
                }
                let st = TextState {
                    known: true,
                    x: 0.,
                    y: 0.,
                    sx: 1.,
                    sy: 1.,
                    alpha: 255,
                    font: 0,
                    size: 20.,
                    width: 2.,
                    fill: 0,
                    stroke: 1,
                    align: 0,
                    ink: 1,
                };
                drawn.visit(ops(c), st, 0)?;
            }
            "r" | "u" | "p" | "A" | "T" => (),
            _ => return None,
        }
    }
    Some(drawn.labels.into_values().flatten().flat_map(|label| label.grids).collect())
}

fn grids(chunks: &mut Vec<Value>, canvas: Option<&Value>, msg: &Value, drawn: &[String]) {
    if !chunks.iter().any(|c| c["type"] == "r" && ops(c).iter().any(|op| name(op) == "GRID")) {
        return;
    }
    let mut duplicates: HashSet<_> =
        msg.pointer("/loc/grid").and_then(Value::as_str).and_then(grid).into_iter().collect();
    for line in drawn {
        duplicates.extend(grid_words(line));
    }
    if let Some(values) = canvas.and_then(|c| drawn_grids(chunks, c)) {
        duplicates.extend(values);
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
        }
        if !matches!(c["type"].as_str(), Some("r" | "u" | "p")) { first_drawing = false; }
    }
    trim_style_rows(canvas.as_mut(), chunks);
    if let Some(canvas) = &mut canvas {
        palette(canvas, chunks);
    }
    if state_work_fits(canvas.as_ref(), chunks) {
        if let Some(entries) = canvas.as_mut().and_then(|c| c["ops"].as_array_mut()) {
            for op in entries.iter_mut().filter(|op| name(op) == "PATTERN") {
                if let Some(children) = body_mut(op) {
                    states(children, defaults());
                    pathpick::paths(children);
                }
            }
        }
        for c in chunks.iter_mut().filter(|c| matches!(c["type"].as_str(), Some("D" | "S"))) {
            let entry = if c["type"] == "D" { defaults() } else { State::new() };
            if let Some(ops) = c["ops"].as_array_mut() {
                states(ops, entry);
                pathpick::paths(ops);
            }
        }
    }
    grids(chunks, canvas.as_ref(), &msg, &drawn);
    if let Some(canvas) = canvas {
        fields.insert("canvas".into(), canvas);
    }
    let result = encode_doc(&doc)?;
    Ok(if result.len() <= baseline.len() { result } else { baseline })
}
