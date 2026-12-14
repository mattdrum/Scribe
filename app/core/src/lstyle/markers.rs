//! End marker attachment, carrier back-off and local glyphs (v02-12 §7).
use super::{
    geom::*,
    kinds_a::{defaults, section, Piece},
};
use serde_json::Value;

#[derive(Clone, Copy)]
pub(crate) struct End {
    kind: u64,
    size: f64,
    offset: f64,
    pub(crate) inset: f64,
}
pub(crate) type Ends = [Option<End>; 2];

fn flip(k: u64) -> u64 {
    for (a, b) in [(1, 2), (3, 17), (5, 13), (6, 7), (8, 9), (20, 21)] {
        if k == a {
            return b;
        }
        if k == b {
            return a;
        }
    }
    k
}

fn back(k: u64) -> f64 {
    match k {
        1 | 11 | 12 => 0.9,
        2 | 13 | 17 => 1.,
        3 | 5 | 20 => 0.5,
        7 => 0.6,
        8 | 9 | 21 => 0.7,
        14 => 1.55,
        15 => 0.55,
        29 => 0.3,
        _ => 0.,
    }
}

pub(crate) fn ends(kind: u64, fields: &Value, width: f64) -> Ends {
    let record = &fields["markers"];
    let params = defaults(kind).unwrap_or_default();
    let keys: &[&str] = if matches!(kind, 77 | 90 | 92 | 96 | 98 | 99) {
        &["DS"]
    } else {
        &["PS", "GAP"]
    };
    let default = keys
        .iter()
        .find_map(|&key| {
            let (_, base) = params.iter().find(|p| p.0 == key)?;
            let wire = fields["params"]
                .get(key)
                .and_then(Value::as_f64)
                .or_else(|| {
                    if key == "GAP" {
                        fields["geometry"].get(0).and_then(Value::as_f64)
                    } else {
                        None
                    }
                });
            Some(wire.map_or(*base, |n| n / 2.))
        })
        .unwrap_or(4. * width)
        .max(2. * width)
        .min(63.5);
    let flags = record["mflags"].as_u64().unwrap_or(0);
    [
        ("start_type", "start_size", "start_offset", 32),
        ("end_type", "end_size", "end_offset", 64),
    ]
    .map(|(id, sz, off, flag)| {
        let kind = record[id].as_u64()?;
        let kind = if flags & flag != 0 { flip(kind) } else { kind };
        let size = record[sz].as_f64().map_or(default, |n| n / 2.);
        ((1..=33).contains(&kind) && size > 0.).then(|| End {
            kind,
            size,
            offset: record[off].as_f64().unwrap_or(0.) / 2.,
            inset: record["inset"]
                .as_f64()
                .map_or(back(kind) * size, |n| n / 2.),
        })
    })
}

pub(crate) fn trim(sp: Spine, ends: Ends) -> Option<Spine> {
    let [start, end] = ends.map(|e| e.map_or(0., |m| m.inset));
    if start + end >= sp.length() {
        return None;
    }
    if start == 0. && end == 0. {
        return Some(sp);
    }
    Some(section(&sp, start, sp.length() - end).into_owned())
}

pub(crate) fn covered(sp: &Spine, ends: Ends) -> bool {
    let [start, end] = ends.map(|e| e.map_or(0., |m| m.inset));
    start + end >= sp.length()
}

/// The part of a polyline between two fractions of its arc length.
fn slice(points: &[Pt], t0: f64, t1: f64) -> Vec<Pt> {
    let steps: Vec<f64> = points.array_windows().map(|&[p, q]| length(sub(q, p))).collect();
    let total: f64 = steps.iter().sum();
    if total == 0. {
        return points.to_vec();
    }
    let (d0, d1) = (t0 * total, t1 * total);
    let mut out: Vec<Pt> = vec![];
    let mut walked = 0.;
    for (&[p, q], &n) in points.array_windows().zip(&steps) {
        let (s0, s1) = (walked, walked + n);
        walked = s1;
        if n == 0. || s1 < d0 || s0 > d1 {
            continue;
        }
        if out.is_empty() {
            out.push(if d0 > s0 { lerp(p, q, (d0 - s0) / n) } else { p });
        }
        out.push(if d1 < s1 { lerp(p, q, (d1 - s0) / n) } else { q });
    }
    out
}

/// Clip generated pieces to the inset carrier. Dashes, gradients and width
/// profiles keep the distance domain of the full path.
/// Sutherland-Hodgman clip of a closed polygon to dot(P - origin, normal) >= 0.
fn clip_half(points: &[Pt], origin: Pt, normal: Pt) -> Vec<Pt> {
    let mut out = Vec::new();
    let side: Vec<f64> = points.iter().map(|&p| dot(sub(p, origin), normal)).collect();
    for (i, &p) in points.iter().enumerate() {
        let j = i.saturating_add(1).checked_rem(points.len()).unwrap_or(0);
        let (Some(&q), Some(&sp), Some(&sq)) = (points.get(j), side.get(i), side.get(j)) else {
            continue;
        };
        if sp >= 0. {
            out.push(p);
        }
        if (sp >= 0.) != (sq >= 0.) {
            out.push(lerp(p, q, sp / (sp - sq)));
        }
    }
    out
}

fn clip_band(sp: &Spine, mut points: Vec<Pt>, lo: f64, hi: f64) -> Vec<Pt> {
    if lo > 0. {
        let (origin, normal) = sp.at(lo);
        points = clip_half(&points, origin, normal);
    }
    if hi < sp.length() {
        let (origin, Pt(tx, ty)) = sp.at(hi);
        points = clip_half(&points, origin, Pt(-tx, -ty));
    }
    points
}

pub(crate) fn trim_pieces(sp: &Spine, pieces: Vec<Piece>, ends: Ends) -> Vec<Piece> {
    let [start, end] = ends.map(|e| e.map_or(0., |m| m.inset));
    if start == 0. && end == 0. {
        return pieces;
    }
    let (a, b) = (start, sp.length() - end);
    let mut out = vec![];
    let mut joined = false;
    for mut p in pieces {
        if p.filled && p.start != p.end && !sp.closed() {
            // Continuous filled bands are clipped to the surviving interval.
            let (lo, hi) = (a.max(p.start), b.min(p.end));
            let points = if lo < hi {
                clip_band(sp, std::mem::take(&mut p.points), lo, hi)
            } else {
                Vec::new()
            };
            let keep = points.len() >= 3;
            let reaches_end = hi == p.end;
            if keep {
                p.points = points;
                p.continues = p.continues && joined && lo == p.start;
                (p.start, p.end) = (lo, hi);
                out.push(p);
            }
            joined = keep && reaches_end;
            continue;
        }
        if p.start == p.end || p.closed || p.filled {
            let keep = a <= (p.start + p.end) / 2. && (p.start + p.end) / 2. <= b;
            if keep {
                p.continues = p.continues && joined;
                out.push(p);
            }
            joined = keep;
            continue;
        }
        let (lo, hi) = (a.max(p.start), b.min(p.end));
        if lo >= hi {
            joined = false;
            continue;
        }
        if (lo, hi) == (p.start, p.end) {
            p.continues = p.continues && joined;
            out.push(p);
            joined = true;
            continue;
        }
        let span = p.end - p.start;
        let points = slice(&p.points, (lo - p.start) / span, (hi - p.start) / span);
        if points.len() < 2 {
            joined = false;
            continue;
        }
        p.points = points;
        p.continues = p.continues && joined && lo == p.start;
        if lo != p.start {
            p.start_tangent = None;
        }
        if hi != p.end {
            p.end_tangent = None;
        }
        (p.start, p.end) = (lo, hi);
        joined = hi == p.end;
        out.push(p);
    }
    out
}

pub(crate) fn trim_drafting(
    sp: &Spine,
    pieces: Vec<Piece>,
    ends: Ends,
    zoom: f64,
) -> StyleResult<Vec<Piece>> {
    let [start, end] = ends.map(|e| e.map_or(0., |m| m.inset));
    let mut out = vec![];
    for mut p in pieces {
        let a = start.max(p.start);
        let b = (sp.length() - end).min(p.end);
        if p.start != p.end && (a != p.start || b != p.end) {
            if a >= b {
                continue;
            }
            p.points = flatten(section(sp, a, b).cubics(), zoom, MAX_SAMPLES)?;
            p.start = a;
            p.end = b;
        }
        out.push(p);
    }
    Ok(out)
}

fn cut_prefix(points: &mut Vec<Pt>, rem: &mut f64) {
    if *rem <= 0. {
        return;
    }
    for (i, &[a, b]) in points.array_windows().enumerate() {
        let len = length(sub(b, a));
        if *rem < len {
            let p = lerp(a, b, *rem / len);
            points.drain(..i);
            *points.first_mut().expect("cut segment") = p;
            *rem = 0.;
            return;
        }
        *rem -= len;
    }
    points.clear();
}

pub(crate) fn trim_waves(pieces: &mut Vec<Piece>, ends: Ends) {
    for chain in pieces.chunk_by_mut(|_, next| next.continues) {
        let [mut start, mut end] = ends.map(|e| e.map_or(0., |m| m.inset));
        for p in chain.iter_mut() {
            cut_prefix(&mut p.points, &mut start);
        }
        for p in chain.iter_mut().rev() {
            if end == 0. {
                break;
            }
            p.points.reverse();
            cut_prefix(&mut p.points, &mut end);
            p.points.reverse();
        }
        if let Some(first) = chain.iter_mut().find(|p| !p.points.is_empty()) {
            first.continues = false;
        }
    }
    pieces.retain(|p| !p.points.is_empty());
}

pub(crate) type Frames = [(Pt, Pt); 2];

/// The two (tip, inward unit tangent) frames on the untrimmed carrier.
pub(crate) fn spine_frames(sp: &Spine) -> Option<Frames> {
    let (&a, &b) = (sp.cubics().first()?, sp.cubics().last()?);
    Some([(a[0], tangent(a, 0.)), (b[3], mul(tangent(b, 1.), -1.))])
}

/// A multi-strand wave has one marker per end, attached to its first strand.
pub(crate) fn frames(base: Frames, waves: &[Piece]) -> Frames {
    if let Some(strand) = waves.chunk_by(|_, p| p.continues).next() {
        let first = strand.first().expect("nonempty strand");
        let last = strand.last().expect("nonempty strand");
        if let (Some(t), Some(u)) = (first.start_tangent, last.end_tangent) {
            return [
                (*first.points.first().expect("drawable piece"), t),
                (*last.points.last().expect("drawable piece"), mul(u, -1.)),
            ];
        }
    }
    base
}

pub(crate) fn paths(
    sp: &Spine,
    waves: &[Piece],
    ends: Ends,
    width: f64,
    zoom: f64,
) -> StyleResult<Vec<Piece>> {
    let Some(base) = spine_frames(sp) else {
        return Ok(vec![]);
    };
    let frames = frames(base, waves);
    let mut out = vec![];
    for (end, (tip, inward)) in ends.into_iter().zip(frames) {
        if let Some(end) = end {
            Glyph {
                tip: sub(tip, mul(inward, end.offset)),
                inward,
                normal: right(inward),
                size: end.size,
                width,
                zoom,
                pieces: &mut out,
            }
            .draw(end.kind)?;
        }
    }
    Ok(out)
}

struct Glyph<'a> {
    tip: Pt,
    inward: Pt,
    normal: Pt,
    size: f64,
    width: f64,
    zoom: f64,
    pieces: &'a mut Vec<Piece>,
}
impl Glyph<'_> {
    fn path(&mut self, points: &[(f64, f64)], closed: bool, filled: bool, extra: f64) {
        self.pieces.push(Piece {
            points: points
                .iter()
                .map(|&(x, y)| {
                    add(
                        self.tip,
                        add(
                            mul(self.inward, x * self.size),
                            mul(self.normal, y * self.size),
                        ),
                    )
                })
                .collect(),
            closed,
            filled,
            width: if filled { 0.5 } else { self.width + extra },
            opacity: 1.,
            ..Default::default()
        });
    }
    fn line(&mut self, pts: &[(f64, f64)]) {
        self.path(pts, false, false, 0.);
    }
    fn bar(&mut self, x: f64, half: f64, extra: f64) {
        self.path(&[(x, -half), (x, half)], false, false, extra);
    }
    fn ring(&mut self, x: f64, r: f64, filled: bool) -> StyleResult<()> {
        let ring = circle(x * self.size, 0., r * self.size, self.zoom)?;
        let mut pts = flatten(ring.cubics(), self.zoom, MAX_SAMPLES)?;
        pts.pop();
        self.path(
            &pts.into_iter()
                .map(|Pt(a, b)| (a / self.size, b / self.size))
                .collect::<Vec<_>>(),
            true,
            filled,
            0.,
        );
        Ok(())
    }
    fn draw(&mut self, k: u64) -> StyleResult<()> {
        match k {
            1 | 2 => self.path(&[(0., 0.), (1., 0.38), (1., -0.38)], true, k == 1, 0.),
            3 | 17 => self.ring(0.5, 0.5, k != 17)?,
            29 => self.ring(0., 0.3, true)?,
            4 | 10 => {
                self.bar(0., 0.5, if k == 4 { 0.6 } else { 0.5 });
                if k == 10 {
                    self.line(&[(0., 0.), (0.6, 0.)]);
                }
            }
            5 | 13 => self.path(
                &[(0., 0.), (0.5, 0.35), (1., 0.), (0.5, -0.35)],
                true,
                k == 5,
                0.,
            ),
            6 | 16 | 28 => {
                let (x, y) = if k == 28 { (0.7, 0.5) } else { (1., 0.45) };
                self.line(&[(x, y), (0., 0.), (x, -y)]);
            }
            7 | 15 => {
                let (y, x) = if k == 7 { (0.45, 0.6) } else { (0.4, 0.55) };
                self.path(&[(0., 0.), (1., y), (x, 0.), (1., -y)], true, true, 0.);
            }
            8 | 9 => self.path(
                &[(0., -0.35), (0.7, -0.35), (0.7, 0.35), (0., 0.35)],
                true,
                k == 9,
                0.,
            ),
            11 | 12 => self.path(
                &[(0., 0.), (1., if k == 11 { 0.5 } else { -0.5 }), (1., 0.)],
                true,
                true,
                0.,
            ),
            14 => {
                for x in [0., 0.75] {
                    self.path(
                        &[(x, 0.), (x + 0.8, 0.38), (x + 0.8, -0.38)],
                        true,
                        true,
                        0.,
                    );
                }
            }
            18 => self.path(&[(-0.4, -0.5), (0.4, 0.5)], false, false, 0.4),
            19 => {
                self.line(&[(-0.35, -0.35), (0.35, 0.35)]);
                self.line(&[(-0.35, 0.35), (0.35, -0.35)]);
            }
            20 | 21 => {
                let pts = (0..10)
                    .map(|i| {
                        let r = if i % 2 == 0 { 0.5 } else { 0.2 };
                        let t = 0.5 + f64::from(i) / 10.;
                        (0.5 + r * cos_turn(t), r * sin_turn(t))
                    })
                    .collect::<Vec<_>>();
                self.path(&pts, true, k == 20, 0.);
            }
            22..=26 => {
                if matches!(k, 22 | 25 | 26) {
                    self.line(&[(0., 0.45), (0.8, 0.), (0., -0.45)]);
                    self.line(&[(0.8, 0.), (1.6, 0.)]);
                }
                if matches!(k, 23 | 25) {
                    self.bar(0.55, 0.45, 0.3);
                }
                if matches!(k, 24 | 26) {
                    self.ring(if k == 26 { 1.05 } else { 0.55 }, 0.25, false)?;
                }
                if k == 24 {
                    self.bar(0.95, 0.45, 0.3);
                }
            }
            27 => {
                for (x, h) in [(0., 0.55), (0.3, 0.35), (0.6, 0.15)] {
                    self.bar(x, h, 0.3);
                }
            }
            30 | 31 => {
                let pts = (0..17)
                    .map(|i| {
                        let t = f64::from(i) / 32. - if k == 30 { 0.25 } else { 0. };
                        (0.5 * (1. - cos_turn(t)), 0.5 * sin_turn(t))
                    })
                    .collect::<Vec<_>>();
                self.path(&pts, k == 30, k == 30, 0.);
            }
            32 => self.line(&[(0.35, 0.5), (0., 0.5), (0., -0.5), (0.35, -0.5)]),
            33 => {
                self.line(&[(0., 0.), (0., 0.9)]);
                self.path(
                    &[(0., 0.9), (0.25, 0.6), (0.5, 0.9), (0.25, 0.3)],
                    true,
                    true,
                    0.,
                );
            }
            _ => {}
        }
        Ok(())
    }
}
