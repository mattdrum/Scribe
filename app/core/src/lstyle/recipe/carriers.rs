use super::*;
use std::cell::Cell;

/// Geometry callbacks are infallible. Remember a failed sample and discard the whole fit.
fn sampled<T>(
    f: impl Fn(f64) -> Result<f64>,
    run: impl FnOnce(&dyn Fn(f64) -> f64) -> Result<T>,
) -> Result<T> {
    let failed = Cell::new(false);
    let result = run(&|s| {
        f(s).unwrap_or_else(|_| {
            failed.set(true);
            0.
        })
    });
    if failed.get() {
        Err(Invalid)
    } else {
        result
    }
}
pub(super) fn fit(
    f: impl Fn(f64) -> Pt,
    a: f64,
    b: f64,
    step: f64,
    zoom: f64,
) -> Result<Vec<Cubic>> {
    if step <= 0. {
        return Err(Invalid);
    }
    if a == b {
        return Ok(vec![]);
    }
    let n = f64_usize(((b - a).abs() / step).ceil().max(1.));
    limit("fit intervals", n, g::MAX_SAMPLES)?;
    let lo = a.min(b);
    let hi = a.max(b);
    let slope = |t: f64| {
        let x = lo.max(t - 0.001);
        let y = hi.min(t + 0.001);
        g::mul(g::sub(f(y), f(x)), 1. / (y - x))
    };
    let mut knots: Vec<_> = (0..n)
        .map(|i| lo + (hi - lo) * i as f64 / n as f64)
        .collect();
    knots.push(hi);
    let mut cs = g::fit_curve(&f, slope, &knots, zoom)?;
    if a > b {
        cs.reverse();
        for c in &mut cs {
            c.reverse();
        }
    }
    Ok(cs)
}
pub(super) fn warp(sp: &Spine) -> impl Fn(f64, f64) -> Pt + '_ {
    let mut corrections = vec![];
    let mut a = 0.;
    if !sp.corners().is_empty() {
        for (&c, &b) in sp.cubics().iter().zip(sp.ends()) {
            corrections.push((
                a,
                b,
                g::sub(sp.miter_normal(a), g::right(g::tangent(c, 0.))),
                g::sub(sp.miter_normal(b), g::right(g::tangent(c, 1.))),
            ));
            a = b;
        }
    }
    move |s, d| {
        if corrections.is_empty() {
            return sp.point(s, d);
        }
        let s = if sp.closed() {
            s.rem_euclid(sp.length())
        } else {
            s.clamp(0., sp.length())
        };
        let (i, t) = sp.locate(s);
        let &(a, b, left, right) = corrections.get(i).expect("one correction per cubic");
        let c = *sp.cubics().get(i).expect("located cubic");
        let normal = g::add(
            g::right(g::tangent(c, t)),
            g::lerp(left, right, (s - a) / (b - a)),
        );
        g::add(g::bezier(c, t), g::mul(normal, d))
    }
}
fn clip(poly: Vec<Pt>, boundary: f64, sign: f64) -> Vec<Pt> {
    let mut result = vec![];
    let Some(mut a) = poly.last().copied() else {
        return result;
    };
    for b in poly {
        let inside = sign * (b.0 - boundary) >= 0.;
        if (sign * (a.0 - boundary) >= 0.) != inside {
            let t = (boundary - a.0) / (b.0 - a.0);
            result.push(Pt(boundary, a.1 + (b.1 - a.1) * t));
        }
        if inside {
            result.push(b);
        }
        a = b;
    }
    result
}
impl<'a> Placement<'a> {
    pub(super) fn rail_stroke(
        &self,
        draw: &mut Drawing,
        n: &'a Node,
        e: &Env<'a>,
        anchor: f64,
    ) -> Result<()> {
        let sp = self.sp;
        let len = sp.length();
        let a = anchor + n.default("start", e, 0.)?;
        let b = anchor + n.default("end", e, len)?;
        let w = n.default("w", e, 1.)?;
        if b <= a || w <= 0. {
            return Ok(());
        }
        let step = n.default("step", e, 8.)?;
        if step <= 0. {
            return Err(Invalid);
        }
        let range = if sp.closed() {
            let first = (a / len).floor();
            let last = (b / len).ceil();
            limit("rail turns", f64_usize(last - first), g::MAX_UNITS)?;
            f64_i64(first)..f64_i64(last)
        } else {
            0..1
        };
        let displacement = |s| {
            let mut local = e.clone();
            local.extend([
                ("t", Val::Num(s)),
                ("u", Val::Num((s - a) / (b - a))),
                ("mv", Val::Num(self.mv)),
            ]);
            bindings(n, "sample", &mut local)?;
            n.val("d", &local)
        };
        for i in range {
            let left = self.lo + i as f64 * len;
            let right = self.hi + i as f64 * len;
            let start = a.max(left);
            let end = b.min(right);
            let local_start = start - left + self.lo;
            let local_end = len.min(end - left + self.lo);
            if end <= start || local_end <= local_start {
                continue;
            }
            let segs = sampled(displacement, |d| {
                if sp.corners().is_empty() {
                    Ok(chain(&fit(
                        |s| sp.point(s, d(s)),
                        start,
                        end,
                        step,
                        draw.zoom,
                    )?))
                } else {
                    let sec = section(sp, local_start, local_end);
                    Ok(poly(
                        g::offset_curve(
                            &sec,
                            g::Offset::Profile(&|s| d(s + start)),
                            draw.zoom,
                            &[],
                        )?
                        .points,
                        false,
                    ))
                }
            })?;
            let cap = n.get("cap").map_or(Ok(4), |v| {
                u8::try_from(v.literal_int()?).map_err(|_| Invalid)
            })?;
            draw.stroke(
                segs,
                n.col("stroke", e)?,
                w,
                cap,
                n.default("alpha", e, 1.)?,
            )?;
        }
        Ok(())
    }
    fn stripes(&self, draw: &mut Drawing, n: &Node, e: &Env) -> Result<()> {
        let period = self.period(n.val("every", e)?);
        let dx = n.val("dx", e)?;
        let d0 = n.val("d0", e)?;
        let d1 = n.val("d1", e)?;
        let w = n.val("w", e)?;
        if period <= 0. || w <= 0. || d0 == d1 {
            return Ok(());
        }
        let slope = dx / (d1 - d0);
        let half = w * (1. + slope * slope).sqrt() / 2.;
        let reach = dx.abs() + half;
        let fill = draw.solid(n.col("fill", e)?, n.default("alpha", e, 1.)?);
        let point = warp(self.sp);
        let shift = n.default("shift", e, 0.)?;
        for (_, origin, _, _) in g::cycle_spans(
            self.hi - self.lo + 2. * reach,
            period,
            -self.phase,
            self.mv + shift + reach - self.lo,
        )? {
            let a = origin + self.lo - reach;
            let b = a + dx;
            let pts = clip(
                clip(
                    vec![
                        Pt(a - half, d0),
                        Pt(a + half, d0),
                        Pt(b + half, d1),
                        Pt(b - half, d1),
                    ],
                    self.lo,
                    1.,
                ),
                self.hi,
                -1.,
            );
            if pts.len() < 3 {
                continue;
            }
            draw.add_units(1)?;
            let mut segs = vec![];
            for (&Pt(x, y), &Pt(x1, y1)) in pts.iter().zip(pts.iter().cycle().skip(1)) {
                if x == x1 && y == y1 {
                    continue;
                }
                let cs = fit(
                    |t| point(x + (x1 - x) * t, y + (y1 - y) * t),
                    0.,
                    1.,
                    1f64.min(8. / 8f64.max((x1 - x).abs())),
                    draw.zoom,
                )?;
                segs.extend(chain(&cs).into_iter().skip(usize::from(!segs.is_empty())));
            }
            if !segs.is_empty() {
                segs.push(Seg::Z);
                draw.fill(segs, fill.clone())?;
            }
        }
        Ok(())
    }
    fn sag(&self, draw: &mut Drawing, n: &Node, e: &Env) -> Result<()> {
        let supports: Vec<_> = self
            .pos(e.get("S").ok_or(Invalid)?.num()?, self.phase)?
            .into_iter()
            .map(|(_, s)| s)
            .collect();
        let sp = self.sp;
        let mut ends = supports.clone();
        ends.extend([0., sp.length()]);
        ends.sort_by(f64::total_cmp);
        ends.dedup();
        let w = n.val("w", e)?;
        let depth = n.val("depth", e)?;
        let ramp = n.key("ramp")?.eval(e)?.ramp()?;
        for &[mut a, mut b] in ends.array_windows() {
            let mut both = supports.contains(&a) && supports.contains(&b);
            if sp.closed() && !supports.is_empty() && !both {
                if a == 0. {
                    a = supports.last().ok_or(Invalid)? - sp.length();
                }
                if b == sp.length() {
                    b = supports.first().ok_or(Invalid)? + sp.length();
                }
                both = true;
            }
            let start = self.lo.max(a);
            let end = self.hi.min(b);
            if end <= start {
                continue;
            }
            for (off, c, width, alpha) in [(0., ramp[1], w, 1.), (-w * 0.25, ramp[3], w * 0.3, 0.7)]
            {
                let d = |s| {
                    let u = (s - a) / (b - a);
                    off + if both { depth * 4. * u * (1. - u) } else { 0. }
                };
                let segs = if sp.corners().is_empty() {
                    chain(&fit(|s| sp.point(s, d(s)), start, end, 8., draw.zoom)?)
                } else {
                    poly(
                        g::offset_curve(
                            &section(sp, start, end),
                            g::Offset::Profile(&|t| d(t + start)),
                            draw.zoom,
                            &[],
                        )?
                        .points,
                        false,
                    )
                };
                draw.stroke(segs, c, width, 5, alpha)?;
            }
        }
        Ok(())
    }
    pub(super) fn carrier(&self, draw: &mut Drawing, n: &'a Node, e: &Env<'a>) -> Result<()> {
        let sp = self.sp;
        let lo = self.lo;
        let hi = self.hi;
        match n.word("type")? {
            "stroke" => self.rail_stroke(draw, n, e, 0.),
            "stripe" => self.stripes(draw, n, e),
            "sag" => self.sag(draw, n, e),
            "rope3" => self.rope(draw, n, e),
            "ribbon" => {
                let step = n.val("step", e)?;
                let point = warp(sp);
                let edge = |key| {
                    sampled(
                        |t| {
                            let mut local = e.clone();
                            local.insert("t", Val::Num(t));
                            n.val(key, &local)
                        },
                        |d| fit(|t| point(t, d(t)), lo, hi, step, draw.zoom),
                    )
                };
                let mut segs = chain(&edge("d0")?);
                let mut bottom = edge("d1")?;
                bottom.reverse();
                for c in &mut bottom {
                    c.reverse();
                }
                segs.push(Seg::L(bottom.first().ok_or(Invalid)?[0]));
                segs.extend(chain(&bottom).into_iter().skip(1));
                segs.push(Seg::Z);
                let Pt(d0, d1) = n.key("gradient")?.pair(e)?;
                let mid = (lo + hi) / 2.;
                let fill = Paint::Lin {
                    a: sp.point(mid, d0),
                    b: sp.point(mid, d1),
                    stops: layers::stops(draw, n, e, 1.)?,
                };
                draw.fill(segs, Paint::Affine(Box::new(fill), draw.matrix))
            }
            "band" => {
                let mut pts = rail(sp, n.val("d0", e)?, lo, hi, draw.zoom)?;
                pts.extend(
                    rail(sp, n.val("d1", e)?, lo, hi, draw.zoom)?
                        .into_iter()
                        .rev(),
                );
                draw.fill(
                    poly(pts, true),
                    draw.solid(n.col("fill", e)?, n.default("alpha", e, 1.)?),
                )
            }
            "edges" => {
                for d in n.key("d")?.arr()? {
                    draw.stroke(
                        poly(rail(sp, d.n(e)?, lo, hi, draw.zoom)?, false),
                        n.col("stroke", e)?,
                        n.val("w", e)?,
                        4,
                        1.,
                    )?;
                }
                Ok(())
            }
            _ => Err(Invalid),
        }
    }
}
