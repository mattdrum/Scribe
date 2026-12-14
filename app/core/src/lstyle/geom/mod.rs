//! Shared geometry for line styles (v02-12 §6.2). Keep binary64 operation
//! order in sync with scribe/linegeom.py. Coordinates use screen axes,
//! angles use turns, and distances are measured along the centreline.
pub use crate::geom::Pt;
use crate::{casts::f64_i64, texture};
use std::fmt;

mod paint;
mod pattern;
mod rail;
mod spine;
pub use paint::*;
pub use pattern::*;
pub use rail::*;
pub use spine::*;

pub type Cubic = [Pt; 4];
pub const MAX_UNITS: usize = 1000;
pub const MAX_RAIL: usize = 1000;
pub const MAX_CYCLES: usize = 2000;
pub const MAX_SAMPLES: usize = 20000;
pub const MAX_KNOTS: usize = 4096;

/// Display notice for a decoration that exceeded its receiver budget.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct StyleLimit(pub String);
impl fmt::Display for StyleLimit {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for StyleLimit {}
pub type StyleResult<T> = Result<T, StyleLimit>;

pub(super) fn limit(name: &str, count: usize, maximum: usize) -> StyleResult<()> {
    if count > maximum {
        Err(StyleLimit(format!("Line style {name} exceeds {maximum}.")))
    } else {
        Ok(())
    }
}

#[derive(Clone, Debug, Default)]
pub struct PictureBudget {
    pub units: usize,
    pub shapes: usize,
    pub animated_styles: usize,
    pub animated_vertices: usize,
    pub operations: usize,
}

impl PictureBudget {
    /// Charge only after all limits have passed.
    pub fn add_units(&mut self, count: usize, symbol_ops: usize) -> StyleResult<()> {
        limit("units per path", count, MAX_UNITS)?;
        let units = self.units.saturating_add(count);
        limit("units per picture", units, 20000)?;
        let shapes = self.shapes.saturating_add(count);
        limit("shapes per picture", shapes, 100000)?;
        limit("symbol unit body", symbol_ops, 256)?;
        let operations = self
            .operations
            .saturating_add(count.saturating_mul(symbol_ops));
        limit("expanded operations", operations, 5000000)?;
        self.units = units;
        self.shapes = shapes;
        self.operations = operations;
        Ok(())
    }

    pub fn add_animation(&mut self, styles: usize, vertices: usize) -> StyleResult<()> {
        let styles = self.animated_styles.saturating_add(styles);
        let vertices = self.animated_vertices.saturating_add(vertices);
        limit("animated styles", styles, 64)?;
        limit("animated vertices", vertices, 50000)?;
        self.animated_styles = styles;
        self.animated_vertices = vertices;
        Ok(())
    }
}

pub fn sin_turn(turn: f64) -> f64 {
    let index = turn * 1024.0;
    let whole = index.floor();
    let i = f64_i64(whole % 1024.0);
    let a = texture::sin(i) as f64;
    let b = texture::sin(i.saturating_add(1)) as f64;
    (a + (b - a) * (index - whole)) / 32768.0
}
pub fn cos_turn(turn: f64) -> f64 {
    sin_turn(turn + 0.25)
}

pub fn add(a: Pt, b: Pt) -> Pt {
    Pt(a.0 + b.0, a.1 + b.1)
}
pub fn sub(a: Pt, b: Pt) -> Pt {
    Pt(a.0 - b.0, a.1 - b.1)
}
pub fn mul(a: Pt, k: f64) -> Pt {
    Pt(a.0 * k, a.1 * k)
}
pub fn dot(a: Pt, b: Pt) -> f64 {
    a.0 * b.0 + a.1 * b.1
}
pub fn cross(a: Pt, b: Pt) -> f64 {
    a.0 * b.1 - a.1 * b.0
}
pub fn length(v: Pt) -> f64 {
    dot(v, v).sqrt()
}
pub fn unit(v: Pt) -> Pt {
    let n = length(v);
    if n == 0.0 {
        Pt(0.0, 0.0)
    } else {
        Pt(v.0 / n, v.1 / n)
    }
}
pub fn right(v: Pt) -> Pt {
    Pt(-v.1, v.0)
}
pub fn lerp(a: Pt, b: Pt, t: f64) -> Pt {
    add(a, mul(sub(b, a), t))
}
pub fn line(a: Pt, b: Pt) -> Cubic {
    [a, lerp(a, b, 1.0 / 3.0), lerp(b, a, 1.0 / 3.0), b]
}

pub fn split([p, q, r, s]: Cubic, t: f64) -> (Cubic, Cubic) {
    let (a, b, d) = (lerp(p, q, t), lerp(q, r, t), lerp(r, s, t));
    let (e, f) = (lerp(a, b, t), lerp(b, d, t));
    let g = lerp(e, f, t);
    ([p, a, e, g], [g, f, d, s])
}
pub fn bezier(c: Cubic, t: f64) -> Pt {
    if t == 0.0 {
        c[0]
    } else if t == 1.0 {
        c[3]
    } else {
        split(c, t).0[3]
    }
}
pub fn derivative([p, q, r, s]: Cubic, t: f64) -> Pt {
    if t == 0.0 {
        return mul(sub(q, p), 3.0);
    }
    if t == 1.0 {
        return mul(sub(s, r), 3.0);
    }
    let (a, b, d) = (sub(q, p), sub(r, q), sub(s, r));
    mul(lerp(lerp(a, b, t), lerp(b, d, t), t), 3.0)
}
pub fn tangent(c: Cubic, t: f64) -> Pt {
    let mut v = derivative(c, t);
    if v == Pt(0.0, 0.0) {
        // First nonzero one-sided derivative at a stationary point.
        let [p, q, r, s] = c;
        let (a, b, d) = (sub(q, p), sub(r, q), sub(s, r));
        v = lerp(sub(b, a), sub(d, b), t);
        if t == 1.0 {
            v = mul(v, -1.0);
        }
        if v == Pt(0.0, 0.0) {
            v = sub(add(a, d), mul(b, 2.0));
        }
    }
    unit(v)
}

pub fn tolerance(zoom: f64) -> f64 {
    (0.2 / zoom).min(0.05)
}

/// Fit each smooth interval separately. Reserve half the error for flattening.
pub fn fit_curve(
    value: impl Fn(f64) -> Pt,
    slope: impl Fn(f64) -> Pt,
    breaks: &[f64],
    zoom: f64,
) -> StyleResult<Vec<Cubic>> {
    let tol = tolerance(zoom) * 0.5;
    let mut cubics = Vec::new();
    let mut stack = Vec::new();
    for &[a, b] in breaks.array_windows() {
        if b <= a {
            continue;
        }
        stack.push((a, b, 0u32));
        while let Some((a, b, depth)) = stack.pop() {
            let h = b - a;
            let (p, q) = (value(a), value(b));
            let c = [
                p,
                add(p, mul(slope(a), h / 3.0)),
                sub(q, mul(slope(b), h / 3.0)),
                q,
            ];
            if [0.125, 0.25, 0.5, 0.75, 0.875]
                .into_iter()
                .any(|t| length(sub(bezier(c, t), value(a + t * h))) > tol)
            {
                let m = a + h * 0.5;
                if depth == 48 || m == a || m == b {
                    return Err(StyleLimit(
                        "Line style fit exhausted coordinate precision.".into(),
                    ));
                }
                let next = depth.saturating_add(1);
                stack.extend([(m, b, next), (a, m, next)]);
            } else {
                limit("fitted cubics", cubics.len().saturating_add(1), MAX_SAMPLES)?;
                cubics.push(c);
            }
        }
    }
    Ok(cubics)
}

fn flatness([p, q, r, s]: Cubic) -> f64 {
    length(sub(q, lerp(p, s, 1.0 / 3.0))).max(length(sub(r, lerp(s, p, 1.0 / 3.0))))
}

pub fn flatten(cubics: &[Cubic], zoom: f64, max_points: usize) -> StyleResult<Vec<Pt>> {
    let Some(first) = cubics.first() else {
        return Ok(Vec::new());
    };
    let tol = tolerance(zoom) * 0.5;
    let mut points = vec![first[0]];
    let mut stack = Vec::new();
    for &c in cubics {
        stack.push(c);
        while let Some(c) = stack.pop() {
            if flatness(c) <= tol {
                limit(
                    "flattened vertices",
                    points.len().saturating_add(1),
                    max_points,
                )?;
                points.push(c[3]);
            } else {
                let (a, b) = split(c, 0.5);
                if a == c || b == c {
                    return Err(StyleLimit(
                        "Line style flattening exhausted coordinate precision.".into(),
                    ));
                }
                stack.extend([b, a]);
            }
        }
    }
    Ok(points)
}
