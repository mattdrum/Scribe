//! Composite arc-length spine and ordered crossing redraws for the three-strand carrier.
use super::{
    carriers::{fit, warp},
    *,
};
use std::{borrow::Cow, f64::consts::TAU};
fn overhand(size: f64) -> impl Fn(f64) -> Pt {
    let half = 2.05 * size;
    let scale = size / 2.6;
    let t0 = 1.445;
    let eps = 0.30;
    let body = move |t| {
        Pt(
            -scale * (g::sin_turn(t / TAU) + 2. * g::sin_turn(2. * t / TAU)),
            scale * 0.62 * (g::cos_turn(t / TAU) - 2. * g::cos_turn(2. * t / TAU)),
        )
    };
    let baseline = body(t0).1;
    let arc = move |t| {
        let Pt(x, y) = body(t);
        Pt(x, y - baseline)
    };
    let a = t0 + eps;
    let b = t0 + TAU - eps;
    let h = half * 0.55;
    let handle = |t| g::mul(g::unit(g::sub(arc(t + 0.0001), arc(t - 0.0001))), h);
    let entry = [
        Pt(-half, 0.),
        Pt(-half + h, 0.),
        g::sub(arc(a), handle(a)),
        arc(a),
    ];
    let exit = [
        arc(b),
        g::add(arc(b), handle(b)),
        Pt(half - h, 0.),
        Pt(half, 0.),
    ];
    move |u| {
        if u <= 1. {
            g::bezier(entry, u)
        } else if u <= 2. {
            arc(a + (u - 1.) * (TAU - 2. * eps))
        } else {
            g::bezier(exit, u - 2.)
        }
    }
}
struct Knot {
    a: f64,
    b: f64,
    crossings: [f64; 4],
    flip: f64,
}
fn knotted<'a>(
    sp: Cow<'a, Spine>,
    size: f64,
    pos: &[(i64, f64)],
    alternate: bool,
    zoom: f64,
) -> Result<(Cow<'a, Spine>, Vec<Knot>)> {
    if size <= 0. || pos.is_empty() {
        return Ok((sp, vec![]));
    }
    let curve = overhand(size);
    let half = 2.05 * size;
    let mut arc = [0.; 301];
    let mut length = 0.;
    let mut prev = curve(0.);
    for (i, d) in arc.iter_mut().enumerate().skip(1) {
        let point = curve(i as f64 / 100.);
        length += g::length(g::sub(point, prev));
        *d = length;
        prev = point;
    }
    let seam = if sp.closed() {
        pos.first().ok_or(Invalid)?.1 - half
    } else {
        0.
    };
    let mut cur = seam;
    let mut cs = vec![];
    let mut marks = vec![];
    {
        let point = warp(&sp);
        for &(k, s) in pos {
            if !sp.closed() && !(0. < s - half && s + half < sp.length()) {
                continue;
            }
            let flip = if alternate && k % 2 != 0 { -1. } else { 1. };
            cs.extend(fit(|s| sp.point(s, 0.), cur, s - half, 12., zoom)?);
            marks.push((cs.len(), flip));
            let warped = |u| {
                let Pt(x, y) = curve(u);
                point(s + x, y * flip)
            };
            for a in [0., 1., 2.] {
                cs.extend(fit(warped, a, a + 1., 0.5, zoom.max(5.))?);
            }
            cur = s + half;
            limit("knot cubics", cs.len(), g::MAX_SAMPLES)?;
        }
    }
    if marks.is_empty() {
        return Ok((sp, vec![]));
    }
    cs.extend(fit(
        |s| sp.point(s, 0.),
        cur,
        seam + sp.length(),
        12.,
        zoom,
    )?);
    let comp = Spine::new(cs, sp.closed(), sp.at(0.).0);
    let mut knots = vec![];
    for (i, flip) in marks {
        let a = match i.checked_sub(1) {
            None => 0.,
            Some(i) => *comp.ends().get(i).ok_or(Invalid)?,
        };
        knots.push(Knot {
            a,
            b: a + length,
            crossings: [arc[80], arc[111], arc[148], arc[185]].map(|v| a + v),
            flip,
        });
    }
    Ok((Cow::Owned(comp), knots))
}
type Frame = (Pt, Pt);
fn at((p, normal): Frame, d: f64) -> Pt {
    g::add(p, g::mul(normal, d))
}
struct Strand<'a> {
    sp: &'a Spine,
    mv: f64,
    pitch: f64,
    amplitude: f64,
    width: f64,
    ramp: [Rgba; 5],
}
impl Strand<'_> {
    fn paint(&self, draw: &mut Drawing, a: f64, b: f64, j: f64, front: bool) -> Result<()> {
        let width = self.width;
        let ramp = self.ramp;
        let inner = width - 2. * 0.25f64.max(width * 0.1);
        let mut layers = vec![(0., width, ramp[0])];
        for i in 0..6 {
            let t = f64::from(i) / 5.;
            let w = 0.05f64.max(inner * (1. - 0.84 * t));
            let shade = 3. * t;
            let j = f64_usize(shade).min(2);
            layers.push((
                -(inner - w) * 0.31,
                w,
                mix(
                    *ramp.get(j.saturating_add(1)).ok_or(Invalid)?,
                    *ramp.get(j.saturating_add(2)).ok_or(Invalid)?,
                    shade - j as f64,
                ),
            ));
        }
        let phase = |s| (s - self.mv) / self.pitch + j / 3.;
        let offset = |s| self.amplitude * g::sin_turn(phase(s));
        let sample = |s| {
            let (Pt(x, y), Pt(tx, ty)) = self.sp.at(s);
            let d = offset(s);
            (Pt(x - ty * d, y + tx * d), Pt(-ty, tx))
        };
        let tol = g::tolerance(draw.zoom) * 0.5;
        let highlight = layers.last().ok_or(Invalid)?.0;
        let mid = (a + b) / 2.;
        let centre = sample(mid);
        let left = sample(a);
        let mut frames = vec![left];
        let mut stack = vec![
            (mid, b, centre, sample(b), 0u8),
            (a, mid, left, centre, 0u8),
        ];
        while let Some((lo, hi, left, right, depth)) = stack.pop() {
            let mid = (lo + hi) / 2.;
            let centre = sample(mid);
            if depth < 18
                && [0., highlight].into_iter().any(|d| {
                    g::length(g::sub(
                        at(centre, d),
                        g::lerp(at(left, d), at(right, d), 0.5),
                    )) > tol
                })
            {
                let depth = depth.saturating_add(1);
                stack.extend([
                    (mid, hi, centre, right, depth),
                    (lo, mid, left, centre, depth),
                ]);
            } else {
                limit(
                    "strand vertices",
                    frames.len().saturating_add(1),
                    g::MAX_SAMPLES,
                )?;
                frames.push(right);
            }
        }
        for (d, w, col) in layers {
            draw.stroke(
                poly(frames.iter().map(|&f| at(f, d)).collect(), false),
                col,
                w,
                5,
                1.,
            )?;
        }
        if front {
            let gap = width * 0.5;
            let count = f64_usize(((b - a - gap * 0.9) / gap).ceil());
            limit("rope grooves", count, g::MAX_SAMPLES)?;
            for i in 0..count {
                let s = a + gap * (0.6 + i as f64);
                let slope = self.amplitude * TAU / self.pitch * g::cos_turn(phase(s));
                let dx = gap * 0.9 / (slope * slope + 1.).sqrt();
                let d = offset(s);
                let pts = [-1., 1.].map(|sign| {
                    let (Pt(x, y), Pt(tx, ty)) = self.sp.at(s + sign * dx * slope);
                    Pt(x - ty * (d + sign * dx), y + tx * (d + sign * dx))
                });
                draw.stroke(poly(pts.to_vec(), false), ramp[0], 0.26, 4, 0.5)?;
            }
        }
        Ok(())
    }
    fn spans(&self, draw: &mut Drawing, start: f64, end: f64) -> Result<()> {
        for front in [false, true] {
            for j in [0., 1., 2.] {
                for (k, _, lo, hi) in g::cycle_spans(
                    end - start,
                    self.pitch / 2.,
                    2. * j / 3. - 0.5,
                    self.mv - start,
                )? {
                    if (k % 2 != 0) == front && hi - lo > 0.001 {
                        self.paint(draw, start + lo, start + hi, j, front)?;
                    }
                }
            }
        }
        Ok(())
    }
}
impl Placement<'_> {
    pub(super) fn rope(&self, draw: &mut Drawing, n: &Node, e: &Env) -> Result<()> {
        let mut body = section(self.sp, self.lo, self.hi);
        let mut knots = vec![];
        let mut size = 0.;
        if let [detour] = self.rec.items("detours")? {
            size = detour.val("size", e)?;
            let mut pos = self.pos(detour.val("every", e)?, self.phase)?;
            for (_, s) in &mut pos {
                *s -= self.lo;
            }
            draw.add_units(pos.len())?;
            (body, knots) = knotted(body, size, &pos, detour.flag("alternate"), draw.zoom)?;
        }
        let pitch = n.val("pitch", e)?;
        let width = n.val("w", e)?;
        if width <= 0. || pitch <= 0. {
            return Ok(());
        }
        let sw = width / 1.85;
        let strand = Strand {
            sp: &body,
            ramp: n.key("ramp")?.eval(e)?.ramp()?,
            pitch,
            width: sw,
            mv: (self.mv - self.lo + n.default("phase", e, 0.)? * pitch).rem_euclid(pitch),
            amplitude: n.default("amplitude", e, (width - sw) / 2.)?,
        };
        for k in &knots {
            let Pt(x, y) = body.point((k.a + k.b) / 2., -k.flip * size * 0.55);
            let c = Pt(x + 0.4, y + 0.6);
            let r = size * 1.1;
            let stops = [(0., 64), (1., 0)]
                .map(|(t, a)| (t, draw.shade([0, 0, 0, a], 1.).into()))
                .to_vec();
            draw.fill(
                ellipse(c, r, r, draw.zoom)?,
                Paint::Affine(Box::new(Paint::Focal { c, f: c, r, stops }), draw.matrix),
            )?;
        }
        strand.spans(draw, 0., body.length())?;
        for k in knots {
            for s in k.crossings {
                let lo = k.a.max(s - width * 1.15);
                let hi = k.b.min(s + width * 1.15);
                draw.stroke(
                    chain(section(&body, lo, hi).cubics()),
                    [0, 0, 0, 255],
                    width + 1.,
                    5,
                    0.30,
                )?;
                strand.spans(
                    draw,
                    0f64.max(k.a - 1.).max(s - width),
                    body.length().min(k.b + 1.).min(s + width),
                )?;
            }
        }
        Ok(())
    }
}
