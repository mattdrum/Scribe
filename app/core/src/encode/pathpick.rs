//! Choose exact path encodings using the same wire costs and tie order as the Python writer.
use super::airtrim::{body_mut, name};
use serde_json::{json, Value};

const PICK_SEGMENTS: usize = 2048;
const PICK_WINDOW: usize = 256;

type Point = [i64; 2];

fn point(value: &Value) -> Option<Point> {
    let [x, y] = value.as_array()?.as_slice() else { return None };
    Some([x.as_i64()?, y.as_i64()?])
}

fn sub([x, y]: Point, [a, b]: Point) -> Option<Point> {
    Some([x.checked_sub(a)?, y.checked_sub(b)?])
}

fn vsize(mut value: u64) -> usize {
    let mut bytes = 1usize;
    while value >= 128 {
        value >>= 7;
        bytes = bytes.saturating_add(1);
    }
    bytes
}

fn zsize(value: i64) -> usize {
    vsize(((value << 1) ^ (value >> 63)).cast_unsigned())
}

fn header(count: usize, nibble: bool) -> Option<usize> {
    Some(vsize(u64::try_from(count).ok()?.checked_mul(2)? | u64::from(nibble)))
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Family {
    Line,
    Cubic,
    Quad,
}

fn family(n: &str) -> Option<Family> {
    match n {
        "P_LINE" | "P_LINES" => Some(Family::Line),
        "P_CUBIC" | "P_CUBICS" | "P_SCUBIC" | "P_SCUBICS" => Some(Family::Cubic),
        "P_QUAD" | "P_QUADS" | "P_TQUAD" | "P_TQUADS" => Some(Family::Quad),
        _ => None,
    }
}

#[derive(Clone, Copy)]
enum Segment {
    Line(Point),
    Cubic(Option<Point>, Point, Point),
    Quad(Option<Point>, Point),
}
use Segment::*;

// An unrecognized shape clears path state. A non-integer point also rules out
// changing shifts in this body, since its wire deltas cannot be costed exactly.
enum Invalid {
    Shape,
    Point,
}

impl Segment {
    fn parse(stem: &str, arg: &Value) -> Result<Self, Invalid> {
        let point = |v: &Value| point(v).ok_or(Invalid::Point);
        let points = || arg.as_array().map(Vec::as_slice).ok_or(Invalid::Shape);
        Ok(match stem {
            "P_LINE" => Line(point(arg)?),
            "P_TQUAD" => Quad(None, point(arg)?),
            "P_SCUBIC" | "P_QUAD" => {
                let [c, e] = points()? else { return Err(Invalid::Shape) };
                if stem == "P_QUAD" {
                    Quad(Some(point(c)?), point(e)?)
                } else {
                    Cubic(None, point(c)?, point(e)?)
                }
            }
            "P_CUBIC" => {
                let [a, b, e] = points()? else { return Err(Invalid::Shape) };
                Cubic(Some(point(a)?), point(b)?, point(e)?)
            }
            _ => return Err(Invalid::Shape),
        })
    }

    fn end(self) -> Point {
        match self {
            Line(e) | Cubic(_, _, e) | Quad(_, e) => e,
        }
    }

    fn smooth(self) -> bool {
        matches!(self, Cubic(None, ..) | Quad(None, _))
    }

    fn deltas(self, pen: Point) -> Option<Vec<Point>> {
        Some(match self {
            Line(e) | Quad(None, e) => vec![sub(e, pen)?],
            Quad(Some(c), e) => vec![sub(c, pen)?, sub(e, c)?],
            Cubic(None, b, e) => vec![sub(e, pen)?, sub(e, b)?],
            Cubic(Some(a), b, e) => vec![sub(a, pen)?, sub(e, pen)?, sub(e, b)?],
        })
    }

    fn arg(self) -> (&'static str, Value) {
        match self {
            Line(e) => ("P_LINE", json!(e)),
            Quad(None, e) => ("P_TQUAD", json!(e)),
            Quad(Some(c), e) => ("P_QUAD", json!([c, e])),
            Cubic(None, b, e) => ("P_SCUBIC", json!([b, e])),
            Cubic(Some(a), b, e) => ("P_CUBIC", json!([a, b, e])),
        }
    }

    // Explicit form first, then smooth, including smooth when its control is unknown.
    fn forms(self, state: &State) -> Option<[Option<Self>; 2]> {
        let control = match self {
            Line(_) => return Some([Some(self), None]),
            Cubic(c, ..) | Quad(c, _) => c,
        };
        let implied = state.implied(self)?;
        let form = |c| match self {
            Cubic(_, b, e) => Cubic(c, b, e),
            _ => Quad(c, self.end()),
        };
        Some([
            control.or(implied).map(|p| form(Some(p))),
            (control.is_none() || control == implied).then(|| form(None)),
        ])
    }
}

fn split(op: &Value) -> Result<Vec<Segment>, Invalid> {
    let [tag, arg] = op.as_array().ok_or(Invalid::Shape)?.as_slice() else { return Err(Invalid::Shape) };
    let n = tag.as_str().ok_or(Invalid::Shape)?;
    if let Some(stem) = n.strip_suffix('S') {
        let args = arg.as_array().ok_or(Invalid::Shape)?;
        if args.is_empty() {
            return Err(Invalid::Shape);
        }
        args.iter().map(|a| Segment::parse(stem, a)).collect()
    } else {
        Ok(vec![Segment::parse(n, arg)?])
    }
}

#[derive(Clone, Copy, Default)]
struct State {
    pen: Option<Point>,
    start: Option<Point>,
    // The renderer moves back to start on P_CLOSE, while the wire pen stays put.
    cp: Option<Point>,
    cubic: Option<Point>,
    quad: Option<Point>,
}

impl State {
    fn implied(&self, seg: Segment) -> Option<Option<Point>> {
        let Some([x, y]) = self.cp else { return Some(None) };
        let ctl = if matches!(seg, Cubic(..)) { self.cubic } else { self.quad };
        let p = match ctl {
            Some([a, b]) => [x.checked_mul(2)?.checked_sub(a)?, y.checked_mul(2)?.checked_sub(b)?],
            None => [x, y],
        };
        Some(Some(p))
    }

    fn advance(&mut self, seg: Segment) -> Option<()> {
        let end = seg.end();
        let quad = match seg {
            Quad(None, _) => self.implied(seg)?,
            Quad(c, _) => c,
            _ => None,
        };
        self.cubic = if let Cubic(_, b, _) = seg { Some(b) } else { None };
        self.quad = quad;
        self.cp = if matches!(seg, Quad(..)) && quad.is_none() { None } else { Some(end) };
        self.pen = Some(end);
        Some(())
    }

    // Return the parsed segments for shift costing as we advance the original path.
    fn step(&mut self, op: &Value) -> Option<Vec<Segment>> {
        match name(op) {
            n if family(n).is_some() => match split(op) {
                Ok(segs) => {
                    for &seg in &segs {
                        self.advance(seg)?;
                    }
                    return Some(segs);
                }
                Err(Invalid::Shape) => *self = Self::default(),
                Err(Invalid::Point) => return None,
            },
            "P_MOVE" => {
                *self = Self::default();
                if let [_, arg] = op.as_array()?.as_slice() {
                    let p = Some(point(arg)?);
                    *self = Self { pen: p, start: p, cp: p, ..Self::default() };
                }
            }
            "P_CLOSE" | "P_END" => {
                if name(op) == "P_CLOSE" {
                    self.cp = self.start;
                } else {
                    // The next path starts a fresh PathState at the renderer's current point.
                    self.start = self.cp;
                    self.cp = None;
                }
                self.cubic = None;
                self.quad = None;
            }
            "P_CATMULL" | "P_CATMULL_CL" | "P_BSPLINE" | "P_BSPLINE_CL" => {
                let start = self.start;
                *self = Self::default();
                if let [_, arg] = op.as_array()?.as_slice() {
                    if let Some(pts) = arg.as_array().filter(|pts| !pts.is_empty()) {
                        for p in pts {
                            self.pen = Some(point(p)?);
                        }
                        self.start = start;
                    }
                }
            }
            _ => *self = Self::default(),
        }
        Some(Vec::new())
    }
}

// Prefix totals let the search price any group without re-reading its points.
#[derive(Clone, Copy, Default)]
struct Prefix {
    invalid: usize,
    outliers: usize,
    pairs: usize,
    bytes: usize,
}

impl Prefix {
    fn push(mut self, seg: Option<Segment>, pen: Point) -> Option<Self> {
        if let Some(seg) = seg {
            let d = seg.deltas(pen)?;
            self.pairs = self.pairs.checked_add(d.len())?;
            for v in d.into_iter().flatten() {
                self.outliers = self.outliers.checked_add(usize::from(!(-8..=7).contains(&v)))?;
                self.bytes = self.bytes.checked_add(zsize(v))?;
            }
        } else {
            self.invalid = self.invalid.checked_add(1)?;
        }
        Some(self)
    }
}

fn cost(start: Prefix, end: Prefix, count: usize, single: bool, fused: bool) -> Option<usize> {
    let bytes = end.bytes.checked_sub(start.bytes)?;
    if single {
        return bytes.checked_add(usize::from(!fused));
    }
    let nibble = start.outliers == end.outliers;
    let body = if nibble { end.pairs.checked_sub(start.pairs)? } else { bytes };
    body.checked_add(header(count, nibble)?)?.checked_add(1)
}

#[derive(Clone, Copy, Default)]
struct Group {
    cost: usize,
    start: usize,
    kind: usize,
    single: bool,
}

fn pick_run(run: &[Value], mut state: State, fused: bool) -> Option<Vec<Value>> {
    let mut opts = Vec::new();
    let mut pref = vec![[Prefix::default(); 2]];
    let mut original = 0usize;
    for op in run {
        let segs = split(op).ok()?;
        let count = segs.len();
        let start = opts.len();
        if start.checked_add(count)? > PICK_SEGMENTS {
            return None;
        }
        let kind = usize::from(segs.first()?.smooth());
        let before = *pref.last()?.get(kind)?;
        for seg in segs {
            let forms = seg.forms(&state)?;
            let [e, s] = *pref.last()?;
            let [explicit, smooth] = forms;
            let pen = state.pen?;
            pref.push([e.push(explicit, pen)?, s.push(smooth, pen)?]);
            opts.push(forms);
            state.advance(seg)?;
        }
        let single = !name(op).ends_with('S');
        original = original.checked_add(cost(before, *pref.last()?.get(kind)?, count, single, fused && start == 0)?)?;
    }

    // Keep the first minimum: earliest start, explicit before smooth, single before chain.
    let mut best = vec![Group::default()];
    for end in 1..=opts.len() {
        let mut pick: Option<Group> = None;
        for start in end.saturating_sub(PICK_WINDOW)..end {
            let count = end.checked_sub(start)?;
            for (kind, (&a, &b)) in pref.get(start)?.iter().zip(pref.get(end)?).enumerate() {
                if a.invalid != b.invalid {
                    continue;
                }
                let candidates: &[bool] = if count == 1 { &[true, false] } else { &[false] };
                for &single in candidates {
                    let total = best.get(start)?.cost.checked_add(cost(a, b, count, single, fused && start == 0)?)?;
                    if pick.is_none_or(|p| total < p.cost) {
                        pick = Some(Group { cost: total, start, kind, single });
                    }
                }
            }
        }
        best.push(pick?);
    }
    if best.last()?.cost >= original {
        return None;
    }
    let mut out = Vec::new();
    let mut end = opts.len();
    while end > 0 {
        let &Group { start, kind, single, .. } = best.get(end)?;
        let mut args = Vec::new();
        let mut stem = "";
        for forms in opts.get(start..end)? {
            let (n, arg) = forms.get(kind)?.as_ref()?.arg();
            stem = n;
            args.push(arg);
        }
        out.push(if single { json!([stem, args.pop()?]) } else { json!([format!("{stem}S"), args]) });
        end = start;
    }
    out.reverse();
    Some(out)
}

fn visit_bodies(ops: &mut [Value], visit: fn(&mut Vec<Value>)) {
    for children in ops.iter_mut().filter_map(body_mut) {
        visit(children);
    }
}

pub(super) fn paths(ops: &mut Vec<Value>) {
    visit_bodies(ops, paths);
    if ops.iter().any(|op| name(op) == "SHIFT") {
        return;
    }
    let mut state = State::default();
    let mut input = std::mem::take(ops).into_iter().peekable();
    while let Some(op) = input.next() {
        if let (Some(fam), Some(_)) = (family(name(&op)), state.pen) {
            let mut run = vec![op];
            while let Some(next) = input.next_if(|v| family(name(v)) == Some(fam)) {
                run.push(next);
            }
            let fused = fam == Family::Line && ops.last().is_some_and(|v| name(v) == "P_MOVE");
            let picked = pick_run(&run, state, fused);
            for v in &run {
                if state.step(v).is_none() {
                    state = State::default();
                }
            }
            ops.extend(picked.unwrap_or(run));
        } else {
            if state.step(&op).is_none() {
                state = State::default();
            }
            ops.push(op);
        }
    }
}
