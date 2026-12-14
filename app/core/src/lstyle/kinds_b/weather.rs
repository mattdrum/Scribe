//! Weather fronts and repeated decorative marks.
use super::*;

const BLUE: Swatch = Swatch(0x1f5fd0, "front.cold");
const RED: Swatch = Swatch(0xd02a2a, "front.warm");
const LIGHTNING_BASE: Swatch = Swatch(0xf0a000, "lightning.base");
const LIGHTNING_GLOW: Swatch = Swatch(0xffd23a, "lightning.glow");

impl Drawing<'_> {
    fn local_arc(&self, radius: f64, side: f64, x: f64) -> StyleResult<Vec<(f64, f64)>> {
        let curves = arc(
            Pt(x, 0.),
            Pt(radius, radius),
            0.,
            side * 0.5,
            self.opts.zoom,
        )?;
        Ok(flatten(&curves, self.opts.zoom, MAX_SAMPLES)?
            .into_iter()
            .map(|Pt(x, y)| (x, y))
            .collect())
    }

    pub(super) fn weather(&mut self) -> StyleResult<()> {
        let size = self.ps;
        let rgb = match self.kind {
            32 => Material::from(BLUE),
            34 => Material::from(0x7b2fa0),
            36 => Material::from(0x800000),
            37 => Material::from(0xd9791c),
            _ => Material::from(RED),
        };
        let ink = material(rgb, 1.);
        match self.kind {
            36 => return self.dash_ink(&[size, self.pp], 0., ink),
            38 => {
                return self.dash_ink(
                    &[size, self.pp, size / 7., self.pp, size / 7., self.pp],
                    0.,
                    ink,
                )
            }
            _ => {}
        }
        let side = self.side(5);
        if self.kind == 35 {
            return self.stationary(side);
        }
        self.line(0., ink)?;
        if size == 0. {
            return Ok(());
        }
        let triangle = [(-0.5, 0.), (0.5, 0.), (0., 0.9 * side)];
        let semicircle = self.local_arc(size / 2., side, 0.)?;
        let units = if self.kind == 34 {
            self.alternating_units(size)?
        } else {
            self.units(size)?
        };
        for (index, s) in units {
            let (shape, scale) = if self.kind == 32 || self.kind == 34 && index % 2 == 0 {
                (triangle.as_slice(), size)
            } else {
                (semicircle.as_slice(), 1.)
            };
            self.glyph(
                s,
                shape,
                scale,
                Ink {
                    index,
                    filled: true,
                    ..ink
                },
            )?;
        }
        Ok(())
    }

    fn stationary(&mut self, side: f64) -> StyleResult<()> {
        let size = self.ps;
        let len = self.sp.length();
        let period = fitted_period(len, 2. * self.pp, self.sp.closed(), self.nofit);
        if period == 0. {
            return self.line(0., material(RED, 1.));
        }
        let triangle = [(-0.5 * size, 0.), (0.5 * size, 0.), (0., 0.9 * side * size)];
        let semicircle = if size == 0. {
            vec![]
        } else {
            self.local_arc(size / 2., -side, 0.)?
        };
        let spans = cycle_spans(len, period, self.phase, self.mv)?;
        let count = spans.len().saturating_mul(2);
        self.budget.add_units(count, 0)?;
        for (k, origin, lo, hi) in spans {
            let middle = origin + period * 0.5;
            let index = k.saturating_mul(2);
            for (a, b, index, rgb, shape) in [
                (origin, middle, index, BLUE, triangle.as_slice()),
                (
                    middle,
                    origin + period,
                    index.saturating_add(1),
                    RED,
                    semicircle.as_slice(),
                ),
            ] {
                let ink = Ink {
                    index,
                    ..material(rgb, 1.)
                };
                self.rail(0., a.max(lo), b.min(hi), ink)?;
                let s = (a + b) / 2.;
                if size > 0. && (lo..hi).contains(&s) {
                    self.glyph(
                        s,
                        shape,
                        1.,
                        Ink {
                            filled: true,
                            ..ink
                        },
                    )?;
                }
            }
        }
        Ok(())
    }

    pub(super) fn decorative(&mut self) -> StyleResult<()> {
        let kind = self.kind;
        let size = self.ps;
        if kind == 14 {
            self.line(0., INK)?;
        }
        if size == 0. {
            return Ok(());
        }
        let side = self.side(5);
        let (shapes, scale, ink) = match kind {
            14 => (
                vec![vec![(-0.5, 0.), (0., -0.5), (0.5, 0.), (0., 0.5)]],
                size,
                Ink {
                    filled: true,
                    ..INK
                },
            ),
            102 => (vec![vec![(-0.1, -0.5), (0.1, 0.5)]], size, INK),
            106 => (
                vec![self.local_arc(size / 2., side, 0.)?],
                1.,
                material(0x1b1f2a, 1.),
            ),
            _ => {
                let radius = size * 0.25;
                (
                    vec![
                        self.local_arc(radius, side, -radius)?,
                        self.local_arc(radius, side, radius)?,
                    ],
                    1.,
                    material(0x6b7a90, 1.),
                )
            }
        };
        for (index, s) in self.units(size)? {
            for shape in &shapes {
                self.glyph(s, shape, scale, Ink { index, ..ink })?;
            }
        }
        Ok(())
    }
}

impl Drawing<'_> {
    pub(super) fn lightning(&mut self) -> StyleResult<()> {
        let len = self.sp.length();
        let period = fitted_period(len, self.pp, self.sp.closed(), self.nofit);
        if period == 0. || self.ps == 0. {
            return self.line(0., material(LIGHTNING_BASE, 1.));
        }
        let vertices = [(0., 0.), (0.42, 1.), (0.3, -0.75), (0.82, 1.25), (1., 0.)];
        let mut points = Vec::new();
        let mut forks = Vec::new();
        for (index, origin, lo, hi) in cycle_spans(len, period, self.phase, self.mv)? {
            for (i, &[(x, y), (u, v)]) in vertices.array_windows().enumerate() {
                let (a, b) = (origin + x * period, origin + u * period);
                let (start, end) = if a < b {
                    (lo.max(a), hi.min(b))
                } else {
                    (hi.min(a), lo.max(b))
                };
                if (end - start) * (b - a) <= 0. {
                    continue;
                }
                let point = |s| {
                    self.sp
                        .point(s, self.ps * (y + (v - y) * ((s - a) / (b - a))))
                };
                let (p, q) = (point(start), point(end));
                if points
                    .last()
                    .is_none_or(|&last| length(sub(p, last)) > 1e-10)
                {
                    points.push(p);
                }
                points.push(q);
                if i == 2 && start == a && end == b {
                    let Pt(dx, dy) = sub(q, p);
                    forks.push((
                        index,
                        a,
                        vec![
                            p,
                            Pt(p.0 + dx * 0.8 + dy * 0.45, p.1 + dy * 0.8 - dx * 0.45),
                        ],
                    ));
                }
            }
        }
        for (weight, rgb, opacity) in [
            (2.8, LIGHTNING_GLOW, 0.2),
            (1.6, Swatch(0xffc21a, "lightning.shade"), 0.38),
            (1.15, LIGHTNING_BASE, 1.),
            (0.52, Swatch(0xfff6c0, "lightning.light"), 1.),
        ] {
            self.emit(
                points.clone(),
                0.,
                len,
                Ink {
                    opacity,
                    closed: self.sp.closed() && !self.nofit,
                    ..material(rgb, weight)
                },
            )?;
        }
        for (index, s, points) in forks {
            self.emit(
                points,
                s,
                s,
                Ink {
                    index,
                    ..material(LIGHTNING_GLOW, 0.45)
                },
            )?;
        }
        Ok(())
    }
}
