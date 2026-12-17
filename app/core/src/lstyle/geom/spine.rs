use super::*;
use crate::{casts::f64_usize, geom::Seg};

// Five-point Gauss–Legendre quadrature. Summation order affects the inverse.
const QUADRATURE: [(f64, f64); 5] = [
    (0.0, 0.5688888888888889),
    (-0.5384693101056831, 0.4786286704993665),
    (0.5384693101056831, 0.4786286704993665),
    (-0.906_179_845_938_664, 0.2369268850561891),
    (0.906_179_845_938_664, 0.2369268850561891),
];

pub(super) fn integral(c: Cubic, a: f64, b: f64) -> f64 {
    let (mid, half) = ((a + b) * 0.5, (b - a) * 0.5);
    let mut total = 0.0;
    for (node, weight) in QUADRATURE {
        total += weight * length(derivative(c, mid + half * node));
    }
    total * half
}

fn area(cubics: &[Cubic]) -> f64 {
    let Some(&[origin, ..]) = cubics.first() else {
        return 0.0;
    };
    let mut total = 0.0;
    for &c in cubics {
        for (node, weight) in QUADRATURE {
            let t = (1.0 + node) * 0.5;
            total += weight * cross(sub(bezier(c, t), origin), derivative(c, t));
        }
    }
    total * 0.5
}

#[derive(Clone, Debug)]
struct Leaf {
    index: usize,
    linear: bool,
    a: f64,
    b: f64,
    start: f64,
    end: f64,
}

/// One subpath and its zoom-independent cumulative arc-length table.
#[derive(Clone, Debug)]
pub struct Spine {
    cubics: Vec<Cubic>,
    ends: Vec<f64>,
    leaves: Vec<Leaf>,
    corners: Vec<f64>,
    origin: Pt,
    closed: bool,
    clockwise: bool,
    length: f64,
}

impl Spine {
    pub fn new(mut cubics: Vec<Cubic>, closed: bool, origin: Pt) -> Self {
        let origin = cubics.first().map_or(origin, |c| c[0]);
        cubics.retain(|&[a, b, c, d]| a != b || a != c || a != d);
        let origin = cubics.first().map_or(origin, |c| c[0]);
        let mut length_so_far = 0.0;
        let mut ends = Vec::with_capacity(cubics.len());
        let mut leaves = Vec::new();
        let mut stack = Vec::new();
        for (index, &c) in cubics.iter().enumerate() {
            if c == line(c[0], c[3]) {
                let start = length_so_far;
                length_so_far += length(sub(c[3], c[0]));
                leaves.push(Leaf {
                    index,
                    linear: true,
                    a: 0.0,
                    b: 1.0,
                    start,
                    end: length_so_far,
                });
            } else {
                stack.push((0.0, 1.0, integral(c, 0.0, 1.0), 0u32));
                while let Some((a, b, whole, depth)) = stack.pop() {
                    let m = (a + b) * 0.5;
                    let (left, right_len) = (integral(c, a, m), integral(c, m, b));
                    let total = left + right_len;
                    if (total - whole).abs() > (1e-8 * (b - a)).max(1e-14 * total) && depth < 24 {
                        let next = depth.saturating_add(1);
                        stack.extend([(m, b, right_len, next), (a, m, left, next)]);
                    } else {
                        let start = length_so_far;
                        length_so_far += total;
                        leaves.push(Leaf {
                            index,
                            linear: false,
                            a,
                            b,
                            start,
                            end: length_so_far,
                        });
                    }
                }
            }
            ends.push(length_so_far);
        }
        let clockwise = closed && !cubics.is_empty() && area(&cubics) >= 0.0;
        let sharp = |p, q| dot(tangent(p, 1.0), tangent(q, 0.0)) < cos_turn(20.0 / 360.0);
        let mut corners = Vec::new();
        if closed
            && cubics
                .last()
                .zip(cubics.first())
                .is_some_and(|(&p, &q)| sharp(p, q))
        {
            corners.push(0.0);
        }
        for (&[p, q], &s) in cubics.array_windows().zip(&ends) {
            if sharp(p, q) {
                corners.push(s);
            }
        }
        Self {
            cubics,
            ends,
            leaves,
            corners,
            origin,
            closed,
            clockwise,
            length: length_so_far,
        }
    }

    pub fn cubics(&self) -> &[Cubic] {
        &self.cubics
    }
    pub fn ends(&self) -> &[f64] {
        &self.ends
    }
    pub fn corners(&self) -> &[f64] {
        &self.corners
    }
    pub fn closed(&self) -> bool {
        self.closed
    }
    pub fn clockwise(&self) -> bool {
        self.clockwise
    }
    pub fn length(&self) -> f64 {
        self.length
    }

    pub fn polyline(points: &[Pt], closed: bool) -> Self {
        let Some(&origin) = points.first() else {
            return Self::new(Vec::new(), closed, Pt(0.0, 0.0));
        };
        let mut cubics: Vec<_> = points.array_windows().map(|&[a, b]| line(a, b)).collect();
        if let Some(&last) = points.last().filter(|p| closed && **p != origin) {
            cubics.push(line(last, origin));
        }
        outline(cubics, closed, origin)
    }

    /// Bisect the length table, then invert its integral using bracketed Newton steps.
    pub(in crate::lstyle) fn locate(&self, mut s: f64) -> (usize, f64) {
        if self.closed {
            s = s.rem_euclid(self.length);
        }
        if s <= 0.0 {
            return (0, 0.0);
        }
        if s >= self.length {
            return (self.cubics.len().saturating_sub(1), 1.0);
        }
        let j = self.leaves.partition_point(|leaf| leaf.end <= s);
        let leaf = self
            .leaves
            .get(j)
            .expect("interior distance has an arc leaf");
        let Leaf {
            index,
            a,
            b,
            start,
            end,
            linear,
        } = *leaf;
        if s == start {
            return (index, a);
        }
        let mut mid = a + (b - a) * ((s - start) / (end - start));
        if linear {
            return (index, mid);
        }
        let c = *self.cubics.get(index).expect("leaf belongs to a cubic");
        let (mut lo, mut hi) = (a, b);
        for _ in 0..48 {
            let delta = integral(c, a, mid) - (s - start);
            if delta.abs() <= 1e-11 {
                return (index, mid);
            }
            if delta < 0.0 {
                lo = mid;
            } else {
                hi = mid;
            }
            let speed = length(derivative(c, mid));
            let step = if speed != 0.0 {
                mid - delta / speed
            } else {
                lo
            };
            mid = if lo < step && step < hi {
                step
            } else {
                (lo + hi) * 0.5
            };
        }
        (index, (lo + hi) * 0.5)
    }

    /// Position and outgoing unit tangent at an arc distance.
    pub fn at(&self, s: f64) -> (Pt, Pt) {
        if self.length == 0.0 {
            return (self.origin, Pt(1.0, 0.0));
        }
        let (i, t) = self.locate(s);
        let c = *self.cubics.get(i).expect("located cubic");
        (bezier(c, t), tangent(c, t))
    }
    pub fn point(&self, s: f64, offset: f64) -> Pt {
        let (Pt(x, y), Pt(tx, ty)) = self.at(s);
        Pt(x - ty * offset, y + tx * offset)
    }
    pub fn side_signs(&self, side: u8, k: i64) -> &'static [i8] {
        let outside = self.closed && !self.clockwise;
        match side & 7 {
            0 => &[-1],
            1 => &[1],
            2 => &[-1, 1],
            3 if k % 2 != 0 => &[1],
            3 => &[-1],
            4 => &[0],
            6 if !outside => &[1],
            6 => &[-1],
            _ if outside => &[1],
            _ => &[-1],
        }
    }
    pub fn miter_normal(&self, s: f64) -> Pt {
        if self.length == 0.0 {
            return Pt(0.0, 1.0);
        }
        let (i, t) = self.locate(s);
        let n = right(tangent(*self.cubics.get(i).expect("located cubic"), t));
        if t != 0.0 || (i == 0 && !self.closed) {
            return n;
        }
        let prev = i
            .checked_sub(1)
            .and_then(|i| self.cubics.get(i))
            .or_else(|| self.cubics.last())
            .expect("nonempty spine");
        let axis = unit(add(right(tangent(*prev, 1.0)), n));
        mul(axis, 1.0 / (1.0_f64 / 3.0).max(dot(axis, n)))
    }
    /// Reverse about the authored seam, then advance to the new start.
    pub fn travel(mut self, reverse: bool, start: f64) -> Self {
        if !self.closed {
            return self;
        }
        if reverse {
            reverse_cubics(&mut self.cubics);
            self = Self::new(self.cubics, true, self.origin);
        }
        if start != 0.0 && self.length != 0.0 {
            let (i, t) = self.locate(start);
            self.cubics.rotate_left(i);
            let first = self.cubics.first_mut().expect("located cubic");
            let (a, b) = split(*first, t);
            *first = b;
            self.cubics.push(a);
            self = Self::new(self.cubics, true, self.origin);
        }
        self
    }
}

fn reverse_cubics(cubics: &mut [Cubic]) {
    cubics.reverse();
    for c in cubics {
        c.reverse();
    }
}

fn outline(mut cubics: Vec<Cubic>, closed: bool, origin: Pt) -> Spine {
    if closed && area(&cubics) < 0.0 {
        reverse_cubics(&mut cubics);
    }
    Spine::new(cubics, closed, origin)
}

/// Consume absolute M/L/Q/C/Z segments, preserving authored subpaths.
pub fn path_spines(segments: &[Seg]) -> Vec<Spine> {
    path_spines_with_direction(segments, true)
}

pub(crate) fn path_spines_with_direction(segments: &[Seg], normalize: bool) -> Vec<Spine> {
    let mut result = Vec::new();
    let mut cubics = Vec::new();
    let mut start = Pt(0.0, 0.0);
    let mut current = start;
    for seg in segments {
        match *seg {
            Seg::M(p) => {
                if !cubics.is_empty() {
                    result.push(Spine::new(std::mem::take(&mut cubics), false, start));
                }
                start = p;
                current = p;
            }
            Seg::Z => {
                if current != start {
                    cubics.push(line(current, start));
                }
                let curves = std::mem::take(&mut cubics);
                result.push(if normalize { outline(curves, true, start) } else { Spine::new(curves,true,start) });
                current = start;
            }
            Seg::L(end) => {
                cubics.push(line(current, end));
                current = end;
            }
            Seg::Q(q, end) => {
                cubics.push([
                    current,
                    lerp(current, q, 2.0 / 3.0),
                    lerp(end, q, 2.0 / 3.0),
                    end,
                ]);
                current = end;
            }
            Seg::C(a, b, end) => {
                cubics.push([current, a, b, end]);
                current = end;
            }
        }
    }
    if !cubics.is_empty() {
        result.push(Spine::new(cubics, false, start));
    }
    result
}

pub(crate) fn arc(center: Pt, radii: Pt, start: f64, sweep: f64, zoom: f64) -> StyleResult<Vec<Cubic>> {
    let n = f64_usize((sweep.abs() * 4.0).ceil()).max(1);
    limit("arc pieces", n, MAX_SAMPLES)?;
    let mut error = radii.0.max(radii.1) * 0.00028;
    let mut pieces = 1usize;
    while error > 1e-6_f64.min(tolerance(zoom) * 0.25) {
        pieces = pieces.saturating_mul(2);
        limit("arc pieces", n.saturating_mul(pieces), MAX_SAMPLES)?;
        error /= 64.0;
    }
    let point = |p: Pt| Pt(center.0 + radii.0 * p.0, center.1 + radii.1 * p.1);
    let direction = |t| unit(Pt(cos_turn(t), sin_turn(t)));
    let mut a = direction(start);
    let mut cubics = Vec::new();
    let mut stack = Vec::new();
    for i in 1..=n {
        let b = direction(start + sweep * i as f64 / n as f64);
        stack.push((a, b, pieces));
        while let Some((a, b, count)) = stack.pop() {
            if count > 1 {
                let mid = unit(add(a, b));
                stack.extend([(mid, b, count / 2), (a, mid, count / 2)]);
            } else {
                let den = 1.0 + dot(a, b);
                let k = (4.0 / 3.0) * cross(a, b) / (den + (2.0 * den).sqrt());
                cubics.push([
                    point(a),
                    point(add(a, mul(right(a), k))),
                    point(sub(b, mul(right(b), k))),
                    point(b),
                ]);
            }
        }
        a = b;
    }
    Ok(cubics)
}
pub fn ellipse(cx: f64, cy: f64, rx: f64, ry: f64, zoom: f64) -> StyleResult<Spine> {
    Ok(Spine::new(
        arc(Pt(cx, cy), Pt(rx, ry), 0.0, 1.0, zoom)?,
        true,
        Pt(cx + rx, cy),
    ))
}
pub fn circle(cx: f64, cy: f64, r: f64, zoom: f64) -> StyleResult<Spine> {
    ellipse(cx, cy, r, r, zoom)
}
pub fn rect(x: f64, y: f64, width: f64, height: f64, radius: f64, zoom: f64) -> StyleResult<Spine> {
    let r = radius.min(width / 2.0).min(height / 2.0).max(0.0);
    if r == 0.0 {
        return Ok(Spine::polyline(
            &[
                Pt(x, y),
                Pt(x + width, y),
                Pt(x + width, y + height),
                Pt(x, y + height),
            ],
            true,
        ));
    }
    let start = Pt(x + r, y);
    let mut p = start;
    let mut cubics = Vec::new();
    for (cx, cy, angle) in [
        (x + width - r, y + r, -0.25),
        (x + width - r, y + height - r, 0.0),
        (x + r, y + height - r, 0.25),
        (x + r, y + r, 0.5),
    ] {
        let arc = arc(Pt(cx, cy), Pt(r, r), angle, 0.25, zoom)?;
        cubics.push(line(p, arc.first().expect("arc has a piece")[0]));
        p = arc.last().expect("arc has a piece")[3];
        cubics.extend(arc);
    }
    Ok(Spine::new(cubics, true, start))
}
pub fn pie(cx: f64, cy: f64, r: f64, start: f64, sweep: f64, zoom: f64) -> StyleResult<Spine> {
    let center = Pt(cx, cy);
    let mut arc = arc(center, Pt(r, r), start, sweep, zoom)?;
    let first = arc.first().expect("arc has a piece")[0];
    let last = arc.last().expect("arc has a piece")[3];
    arc.insert(0, line(center, first));
    arc.push(line(last, center));
    Ok(Spine::new(arc, true, center))
}
