//! Path geometry shared with the Python reference (`scribe/geom.py`, `scribe/render.py`).
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::casts::{f64_i32};
pub const K: f64 = 0.5522847498;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pt(pub f64, pub f64);

#[derive(Clone, Debug, PartialEq)]
pub enum Seg {
    M(Pt),
    L(Pt),
    C(Pt, Pt, Pt),
    Q(Pt, Pt),
    Z,
}

pub type Mat = [f64; 6];
pub const IDENT: Mat = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0];

pub fn mul(a: Mat, b: Mat) -> Mat {
    [
        a[0] * b[0] + a[2] * b[1],
        a[1] * b[0] + a[3] * b[1],
        a[0] * b[2] + a[2] * b[3],
        a[1] * b[2] + a[3] * b[3],
        a[0] * b[4] + a[2] * b[5] + a[4],
        a[1] * b[4] + a[3] * b[5] + a[5],
    ]
}

pub fn apply(m: Mat, p: Pt) -> Pt {
    Pt(m[0] * p.0 + m[2] * p.1 + m[4], m[1] * p.0 + m[3] * p.1 + m[5])
}

pub fn mscale(m: Mat) -> f64 {
    (m[0] * m[3] - m[1] * m[2]).abs().sqrt()
}

impl Seg {
    pub(crate) fn transformed(&self, m: Mat) -> Seg {
        match *self {
            Seg::M(p) => Seg::M(apply(m, p)),
            Seg::L(p) => Seg::L(apply(m, p)),
            Seg::C(a, b, c) => Seg::C(apply(m, a), apply(m, b), apply(m, c)),
            Seg::Q(a, b) => Seg::Q(apply(m, a), apply(m, b)),
            Seg::Z => Seg::Z,
        }
    }
}

pub fn tf_segs(m: Mat, segs: &[Seg]) -> Vec<Seg> {
    segs.iter().map(|seg| seg.transformed(m)).collect()
}

pub fn ellipse_segs(cx: f64, cy: f64, rx: f64, ry: f64) -> Vec<Seg> {
    let (kx, ky) = (rx * K, ry * K);
    vec![
        Seg::M(Pt(cx + rx, cy)),
        Seg::C(Pt(cx + rx, cy + ky), Pt(cx + kx, cy + ry), Pt(cx, cy + ry)),
        Seg::C(Pt(cx - kx, cy + ry), Pt(cx - rx, cy + ky), Pt(cx - rx, cy)),
        Seg::C(Pt(cx - rx, cy - ky), Pt(cx - kx, cy - ry), Pt(cx, cy - ry)),
        Seg::C(Pt(cx + kx, cy - ry), Pt(cx + rx, cy - ky), Pt(cx + rx, cy)),
        Seg::Z,
    ]
}

pub fn arc_segs(cx: f64, cy: f64, r: f64, a0: f64, a1: f64, mov: bool) -> Vec<Seg> {
    let mut segs = Vec::new();
    let n = f64_i32(((a1 - a0).abs() / (std::f64::consts::FRAC_PI_2)).ceil().clamp(1.0, 64.0));
    let d = (a1 - a0) / n as f64;
    let k = 4.0 / 3.0 * (d / 4.0).tan();
    let p = Pt(cx + r * a0.cos(), cy + r * a0.sin());
    segs.push(if mov { Seg::M(p) } else { Seg::L(p) });
    for i in 0..n {
        let t0 = a0 + i as f64 * d;
        let t1 = a0 + f64::from(i.saturating_add(1)) * d;
        let p0 = Pt(cx + r * t0.cos(), cy + r * t0.sin());
        let p3 = Pt(cx + r * t1.cos(), cy + r * t1.sin());
        let c1 = Pt(p0.0 - k * r * t0.sin(), p0.1 + k * r * t0.cos());
        let c2 = Pt(p3.0 + k * r * t1.sin(), p3.1 - k * r * t1.cos());
        segs.push(Seg::C(c1, c2, p3));
    }
    segs
}

pub fn rrect_segs(x: f64, y: f64, w: f64, h: f64, r: f64) -> Vec<Seg> {
    let r = r.min(w / 2.0).min(h / 2.0);
    if r <= 0.0 {
        return vec![
            Seg::M(Pt(x, y)),
            Seg::L(Pt(x + w, y)),
            Seg::L(Pt(x + w, y + h)),
            Seg::L(Pt(x, y + h)),
            Seg::Z,
        ];
    }
    let mut s = Vec::new();
    s.extend(arc_segs(x + w - r, y + r, r, -std::f64::consts::FRAC_PI_2, 0.0, true));
    s.extend(arc_segs(x + w - r, y + h - r, r, 0.0, std::f64::consts::FRAC_PI_2, false));
    s.extend(arc_segs(x + r, y + h - r, r, std::f64::consts::FRAC_PI_2, std::f64::consts::PI, false));
    s.extend(arc_segs(x + r, y + r, r, std::f64::consts::PI, 1.5 * std::f64::consts::PI, false));
    s.push(Seg::Z);
    s
}

pub fn catmull_to_cubics(pts: &[Pt], closed: bool) -> Vec<(Pt, Pt, Pt, Pt)> {
    let n = pts.len();
    let mut out = Vec::new();
    if n < 2 {
        return out;
    }
    let count = if closed { n } else { n.saturating_sub(1) };
    for i in 0..count {
        let Some(&p1) = pts.get(i) else { break };
        let prev = i.checked_sub(1).unwrap_or_else(|| if closed { n.saturating_sub(1) } else { i });
        let next = i.saturating_add(1);
        let after = i.saturating_add(2);
        let p0 = pts.get(prev).copied().unwrap_or(p1);
        let get_next = |j: usize| {
            let index = if closed { j.checked_rem(n)? } else { j.min(n.saturating_sub(1)) };
            pts.get(index).copied()
        };
        let (Some(p2), Some(p3)) = (get_next(next), get_next(after)) else { break };
        let c1 = Pt(p1.0 + (p2.0 - p0.0) / 6.0, p1.1 + (p2.1 - p0.1) / 6.0);
        let c2 = Pt(p2.0 - (p3.0 - p1.0) / 6.0, p2.1 - (p3.1 - p1.1) / 6.0);
        out.push((p1, c1, c2, p2));
    }
    out
}

pub fn bspline_to_cubics(ctrl: &[Pt], closed: bool) -> Vec<(Pt, Pt, Pt, Pt)> {
    if ctrl.is_empty() {
        return vec![];
    }
    let q: Vec<Pt> = if closed {
        let mut q = ctrl.to_vec();
        q.extend(ctrl.iter().take(3).copied());
        q
    } else {
        let (Some(&first), Some(&last)) = (ctrl.first(), ctrl.last()) else { return vec![] };
        let mut q = vec![first, first];
        q.extend_from_slice(ctrl);
        q.extend([last, last]);
        q
    };
    let mut out = Vec::new();
    if q.len() < 4 {
        return out;
    }
    for [b0, b1, b2, b3] in q.array_windows::<4>().copied() {
        let p0 = Pt((b0.0 + 4.0 * b1.0 + b2.0) / 6.0, (b0.1 + 4.0 * b1.1 + b2.1) / 6.0);
        let c1 = Pt((2.0 * b1.0 + b2.0) / 3.0, (2.0 * b1.1 + b2.1) / 3.0);
        let c2 = Pt((b1.0 + 2.0 * b2.0) / 3.0, (b1.1 + 2.0 * b2.1) / 3.0);
        let p3 = Pt((b1.0 + 4.0 * b2.0 + b3.0) / 6.0, (b1.1 + 4.0 * b2.1 + b3.1) / 6.0);
        out.push((p0, c1, c2, p3));
    }
    if closed {
        out.truncate(ctrl.len());
    }
    out
}

pub struct PathState {
    pub segs: Vec<Seg>,
    pub cp: Pt,
    pub start: Pt,
    pub last_c: Option<Pt>,
    pub last_q: Option<Pt>,
}

impl PathState {
    pub fn new(start: Pt) -> Self {
        Self { segs: vec![Seg::M(start)], cp: start, start, last_c: None, last_q: None }
    }
    fn reset_ctl(&mut self) {
        self.last_c = None;
        self.last_q = None;
    }
    pub fn line_to(&mut self, p: Pt) {
        self.segs.push(Seg::L(p));
        self.cp = p;
        self.reset_ctl();
    }
    pub fn cubic(&mut self, c1: Pt, c2: Pt, e: Pt) {
        self.segs.push(Seg::C(c1, c2, e));
        self.cp = e;
        self.last_c = Some(c2);
        self.last_q = None;
    }
    pub fn quad(&mut self, c: Pt, e: Pt) {
        self.segs.push(Seg::Q(c, e));
        self.cp = e;
        self.last_q = Some(c);
        self.last_c = None;
    }
    pub fn close(&mut self) {
        self.segs.push(Seg::Z);
        self.cp = self.start;
        self.reset_ctl();
    }
}

/// Flatten curves the same way the reference does for text-on-path (n = 12).
pub fn flatten(segs: &[Seg], n: usize) -> Vec<Vec<Pt>> {
    let mut lines: Vec<Vec<Pt>> = Vec::new();
    for s in segs {
        match *s {
            Seg::M(p) => lines.push(vec![p]),
            Seg::L(p) => {
                if let Some(c) = lines.last_mut() {
                    c.push(p);
                }
            }
            Seg::C(c1, c2, e) => {
                if let Some(cur) = lines.last_mut() {
                    let p0 = *cur.last().unwrap();
                    for i in 1..=n {
                        let t = i as f64 / n as f64;
                        let u = 1.0 - t;
                        cur.push(Pt(
                            u.powi(3) * p0.0 + 3.0 * u * u * t * c1.0 + 3.0 * u * t * t * c2.0 + t.powi(3) * e.0,
                            u.powi(3) * p0.1 + 3.0 * u * u * t * c1.1 + 3.0 * u * t * t * c2.1 + t.powi(3) * e.1,
                        ));
                    }
                }
            }
            Seg::Q(c, e) => {
                if let Some(cur) = lines.last_mut() {
                    let p0 = *cur.last().unwrap();
                    for i in 1..=n {
                        let t = i as f64 / n as f64;
                        let u = 1.0 - t;
                        cur.push(Pt(
                            u * u * p0.0 + 2.0 * u * t * c.0 + t * t * e.0,
                            u * u * p0.1 + 2.0 * u * t * c.1 + t * t * e.1,
                        ));
                    }
                }
            }
            Seg::Z => {
                if let Some(cur) = lines.last_mut() {
                    if let Some(p0) = cur.first().copied() {
                        cur.push(p0);
                    }
                }
            }
        }
    }
    lines
}
