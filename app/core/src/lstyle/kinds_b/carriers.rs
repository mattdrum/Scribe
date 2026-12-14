//! Map routes, boundaries, and decorated dashes.
use super::*;

const CHEVRON: &[(f64, f64)] = &[(-0.5, -0.5), (0.5, 0.), (-0.5, 0.5)];
const ARROW: &[(f64, f64)] = &[(-0.5, -1. / 2.2), (0.5, 0.), (-0.5, 1. / 2.2)];
const TIE: &[(f64, f64)] = &[(0., -0.5), (0., 0.5)];
const MAP_INK: u32 = 0x1b1f2a;

impl Drawing<'_> {
    fn map_circle(&mut self, s: f64, size: f64, ink: Ink) -> StyleResult<()> {
        let Pt(x, y) = self.sp.point(s, 0.);
        let ring = circle(x, y, size / 2., self.opts.zoom)?;
        self.emit(
            flatten(ring.cubics(), self.opts.zoom, MAX_SAMPLES)?,
            s,
            s,
            Ink {
                closed: true,
                ..ink
            },
        )
    }

    pub(super) fn map_marks(&mut self) -> StyleResult<()> {
        let kind = self.kind;
        let mut size = self.ps;
        let len = self.sp.length();
        let side = self.side(5);
        let ink = match kind {
            12 | 21 | 22 | 27 => material(MAP_INK, 1.),
            30 => material(0x800000, 0.6),
            31 => material(0x800000, 1.5),
            94 => material(WATER, 1.),
            _ => INK,
        };
        if kind == 12 {
            self.line(0., ink)?;
            let yellow = material(0xf2c200, 1.);
            return if self.pp > 0. {
                self.dash_ink(&[size, self.pp], 0., yellow)
            } else {
                self.line(0., yellow)
            };
        }
        if matches!(kind, 24..=27) {
            let mut rails = Vec::new();
            for d in [-self.gap / 2., self.gap / 2.] {
                if kind == 26 {
                    self.dash_ink(&[self.pp * 0.6, self.pp * 0.4], d, INK)?;
                } else {
                    rails.push(self.rail(d, 0., len, ink)?);
                }
            }
            if kind == 25 {
                return self.dash_ink(
                    &[self.pp * (4. / 7.), self.pp * (3. / 7.)],
                    0.,
                    Ink {
                        weight: 0.7,
                        material: Some(Material::Accent(0xd9791c)),
                        ..INK
                    },
                );
            }
            if kind == 26 {
                return Ok(());
            }
            if kind == 27 {
                size = self.gap;
            }
            let shape = if kind == 24 {
                TIE
            } else {
                &[(-1. / 3., -0.5), (1. / 3., 0.5)]
            };
            if size > 0. {
                for (index, s) in self.units(size)? {
                    if rails.iter().flatten().all(|rail| rail.allows_rung(s)) {
                        self.glyph(s, shape, size, Ink { index, ..ink })?;
                    }
                }
            }
            return Ok(());
        }
        if matches!(kind, 30 | 31) && self.fields.get("dash").is_some() {
            self.dash_ink(&[], 0., ink)?;
        } else {
            self.line(0., ink)?;
        }
        if kind == 28 && size > 0. {
            self.line(side * size, Ink { weight: 0.5, ..INK })?;
        }
        if size == 0. || matches!(kind, 30 | 31) {
            return Ok(());
        }
        let units = if kind == 29 {
            self.alternating_units(size)?
        } else {
            self.units(size)?
        };
        for (index, s) in units {
            let ink = Ink { index, ..ink };
            match kind {
                15 | 97 | 100 => self.glyph(s, CHEVRON, size, ink)?,
                16 => self.glyph(
                    s,
                    ARROW,
                    size,
                    Ink {
                        filled: true,
                        ..ink
                    },
                )?,
                20 => self.glyph(s, TIE, size, ink)?,
                21 => {
                    for shape in [[(-0.5, -0.5), (0.5, 0.5)], [(-0.5, 0.5), (0.5, -0.5)]] {
                        self.glyph(s, &shape, size, ink)?;
                    }
                }
                22 => self.map_circle(s, size, ink)?,
                23 => {
                    self.glyph(s, TIE, size, ink)?;
                    self.map_circle(
                        s,
                        size * (3.4 / 9.),
                        Ink {
                            filled: true,
                            weight: 0.,
                            ..ink
                        },
                    )?;
                }
                28 | 29 | 94 => {
                    let extent = if kind == 29 && index % 2 != 0 {
                        side * 0.5
                    } else {
                        side
                    };
                    let ink = if kind == 94 {
                        Ink {
                            index,
                            ..material(0x8fc0ee, 1.)
                        }
                    } else {
                        ink
                    };
                    self.glyph(s, &[(0., 0.), (0., extent)], size, ink)?;
                }
                _ => unreachable!(),
            }
        }
        Ok(())
    }

    pub(super) fn map_dashes(&mut self) -> StyleResult<()> {
        let pattern = if self.kind == 91 {
            vec![self.ps, self.pp, self.ps * (4. / 18.), self.pp]
        } else {
            vec![self.ps, self.pp]
        };
        let carrier = if self.kind == 95 {
            material(WATER, 0.6)
        } else {
            INK
        };
        self.dash_ink(&pattern, 0., carrier)?;
        let size = self.param("DS");
        if size == 0. {
            return Ok(());
        }
        let mut lengths = self.fields["dash"].as_array().map_or_else(
            || pattern,
            |a| a.iter().filter_map(|v| v.as_f64()).collect(),
        );
        if !lengths.len().is_multiple_of(2) {
            lengths.extend_from_within(..);
        }
        let total = lengths.iter().sum();
        let period = fitted_period(self.sp.length(), total, self.sp.closed(), self.nofit);
        let side = f64::from(
            *self
                .sp
                .side_signs(if self.sp.closed() { 6 } else { 1 }, 0)
                .first()
                .expect("one side"),
        );
        let slots = i64::try_from(lengths.len()).expect("bounded dash count");
        for (k, origin, lo, hi) in cycle_spans(
            self.sp.length(),
            period,
            self.phase,
            self.mv - self.opts.dashoff,
        )? {
            let mut pos = 0.;
            for (i, &n) in lengths.iter().enumerate() {
                let a = origin + period * (pos / total);
                pos += n;
                let b = origin + period * (pos / total);
                let s = (a + b) / 2.;
                if i % 2 == 0 || n == 0. || !(lo..hi).contains(&s) {
                    continue;
                }
                let index = k
                    .saturating_mul(slots)
                    .saturating_add(i64::try_from(i).expect("bounded dash count"));
                let ink = Ink { index, ..INK };
                match self.kind {
                    92 => {
                        self.map_circle(s, size, ink)?;
                    }
                    90 => {
                        for shape in [[(-0.5, 0.), (0.5, 0.)], [(0., -0.5), (0., 0.5)]] {
                            self.glyph(s, &shape, size, ink)?;
                        }
                    }
                    98 => self.glyph(s, &[(-0.35, 0.), (0.35, side)], size, ink)?,
                    96 | 99 => self.glyph(
                        s,
                        &[(-0.5, -1. / 2.2), (0.5, 0.), (-0.5, 1. / 2.2)],
                        size,
                        Ink {
                            filled: true,
                            ..ink
                        },
                    )?,
                    _ => unreachable!(),
                }
            }
        }
        Ok(())
    }
}
