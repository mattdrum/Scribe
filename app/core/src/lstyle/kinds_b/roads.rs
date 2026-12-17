use super::*;

const ASPHALT: [Swatch; 5] = ramp!("asphalt", 0x23262d, 0x3a3e47, 0x4f545f, 0x6b717d, 0x9097a3);
pub(super) const DIRT: [Swatch; 5] =
    ramp!("dirt", 0x5a4326, 0x8a6a3c, 0xb99461, 0xd6b987, 0xefdcb4);
const WHITE: u32 = 0xe2e5ea;
const YELLOW: Material = Material::Accent(0xe8b800);

impl Drawing<'_> {
    fn road_band(
        &mut self,
        half: f64,
        colour: impl Into<Material>,
        opacity: f64,
    ) -> StyleResult<()> {
        self.band(
            Offset::Constant(-half),
            Offset::Constant(half),
            &[],
            Ink {
                opacity,
                ..layer(0., colour)
            },
        )?;
        Ok(())
    }
    fn casing(
        &mut self,
        base: impl Into<Material>,
        outline: impl Into<Material>,
        rim: f64,
    ) -> StyleResult<()> {
        self.road_band(self.gap / 2. + rim, outline, 1.)?;
        self.road_band(self.gap / 2., base, 1.)
    }
    fn edges(&mut self, inset: f64, width: f64) -> StyleResult<()> {
        for sign in [-1., 1.] {
            self.line(sign * (self.gap / 2. - inset), layer(width, WHITE))?;
        }
        Ok(())
    }
    fn stripe(&mut self, off: f64, ink: Ink) -> StyleResult<()> {
        self.dash_ink(&[self.ps, self.pp], off, ink)
    }
    pub(super) fn road(&mut self) -> StyleResult<()> {
        let w = self.gap;
        if w == 0. {
            return Ok(());
        }
        match self.kind {
            118 => return self.dirt(),
            119 | 125 => {
                self.road_band(w / 2., DIRT[4], if self.kind == 119 { 0.55 } else { 0.7 })?;
                for sign in [-1., 1.] {
                    self.stripe(sign * w / 2., layer(0.8, DIRT[1]))?;
                }
            }
            122 => return self.bridge(),
            159 => {
                self.line(
                    1.4,
                    Ink {
                        opacity: 0.22,
                        ..layer(w + 2.8, 0)
                    },
                )?;
                self.casing(0x505665, 0x101216, 1.4)?;
                self.line(
                    -w * 0.2,
                    Ink {
                        opacity: 0.12,
                        ..layer(w * 0.3, 0xffffff)
                    },
                )?;
                self.edges(1.5, 0.9)?;
                self.stripe(0., layer(1.9, Material::Accent(0xf2c200)))?;
                self.stripe(-0.4, layer(0.5, Material::Accent(0xf7d759)))?;
            }
            115 => {
                self.casing(0xc8372d, 0x541713, 0.6)?;
                self.line(
                    -w * 0.22,
                    Ink {
                        opacity: 0.5,
                        ..layer(w * 0.22, 0xdb7d77)
                    },
                )?;
                self.stripe(0., layer(0.6, Material::Accent(WHITE)))?;
            }
            124 => {
                self.casing(0x2e9a46, 0x13411d, 0.45)?;
                self.line(
                    -w * 0.2,
                    Ink {
                        opacity: 0.45,
                        ..layer(w * 0.3, 0x77bd87)
                    },
                )?;
                for sign in [-1., 1.] {
                    self.dash_ink(&[4., 3.], sign * (w / 2. - 0.5), layer(0.45, 0xffffff))?;
                }
                self.bicycles()?;
            }
            kind => {
                self.casing(ASPHALT[2], ASPHALT[0], 0.55)?;
                match kind {
                    114 => {
                        self.line(0., layer(3., 0x6aae56))?;
                        self.line(
                            0.,
                            Ink {
                                opacity: 0.6,
                                ..layer(1.2, 0x8fcb74)
                            },
                        )?;
                        self.edges(1., 0.55)?;
                        for sign in [-1., 1.] {
                            self.line(sign * 1.5, layer(0.55, YELLOW))?;
                            self.dash_ink(
                                &[self.pp, self.pp * 0.75],
                                sign * (1.7 + (w / 2. - 2.5) / 2.),
                                layer(0.55, Material::Accent(WHITE)),
                            )?;
                        }
                    }
                    121 => {
                        self.edges(0.8, 1.1)?;
                        self.stripe(0., layer(1.1, Material::Accent(0xe8741c)))?;
                        for (_, s) in placements(
                            &self.sp,
                            self.pp * 7.,
                            PlacementOptions {
                                phase: self.phase,
                                mv: self.mv,
                                nofit: self.nofit,
                                ..Default::default()
                            },
                            Some(self.budget),
                        )? {
                            self.mark(
                                s,
                                &[(-1.2, 0.9), (1.2, 0.9), (1.2, 1.4), (-1.2, 1.4)],
                                1.,
                                0.,
                                ASPHALT[0],
                            )?;
                            self.mark(
                                s,
                                &[(-1., 0.9), (1., 0.9), (0.25, -1.6), (-0.25, -1.6)],
                                1.,
                                0.,
                                0xe8741c,
                            )?;
                            self.mark(
                                s,
                                &[(-0.7, 0.), (0.7, 0.), (0.55, -0.5), (-0.55, -0.5)],
                                1.,
                                0.,
                                WHITE,
                            )?;
                        }
                    }
                    _ => {
                        self.edges(0.9, 0.5)?;
                        match kind {
                            116 => self.stripe(0., layer(0.6, YELLOW))?,
                            117 => {
                                for off in [-0.6, 0.6] {
                                    self.line(off, layer(0.55, YELLOW))?;
                                }
                            }
                            120 | 123 => {
                                for (_, s) in self.units(self.ps)? {
                                    if kind == 120 {
                                        self.mark(
                                            s,
                                            &[
                                                (-0.5, -0.09),
                                                (0.12, -0.09),
                                                (0.12, -0.24),
                                                (0.5, 0.),
                                                (0.12, 0.24),
                                                (0.12, 0.09),
                                                (-0.5, 0.09),
                                            ],
                                            self.ps,
                                            0.,
                                            WHITE,
                                        )?;
                                    } else {
                                        self.mark(
                                            s,
                                            &[(-0.45, -0.55), (0.45, 0.), (-0.45, 0.55)],
                                            self.ps,
                                            0.8,
                                            WHITE,
                                        )?;
                                    }
                                }
                            }
                            _ => unreachable!(),
                        }
                    }
                }
            }
        }
        Ok(())
    }
    fn bicycles(&mut self) -> StyleResult<()> {
        let scale = self.ps / 8.;
        if scale == 0. {
            return Ok(());
        }
        let wheel = flatten(
            circle(0., 0., 1.55 * scale, self.opts.zoom)?.cubics(),
            self.opts.zoom,
            MAX_SAMPLES,
        )?;
        for (_, s) in self.units(self.ps)? {
            for x in [-2.6, 2.6] {
                let pts = wheel
                    .iter()
                    .map(|&Pt(a, b)| (a + x * scale, b + 0.6 * scale))
                    .collect::<Vec<_>>();
                self.mark(s, &pts, 1., 0.42, 0xffffff)?;
            }
            for frame in [
                &[(-2.6, 0.6), (-0.7, -0.9), (1.4, -0.9), (2.6, 0.6)][..],
                &[(-0.7, -0.9), (0., 0.6), (-2.6, 0.6)],
                &[(1.4, -0.9), (1.8, -1.8), (2.5, -1.8)],
            ] {
                self.mark(s, frame, scale, 0.42, 0xffffff)?;
            }
        }
        Ok(())
    }
    fn bridge(&mut self) -> StyleResult<()> {
        let len = self.sp.length();
        let (a, b, w) = (len * 0.12, len * 0.88, self.gap);
        for (lo, hi) in [(0., a), (b, len)] {
            self.rail(0., lo, hi, layer(w * 0.7 + 1.1, ASPHALT[0]))?;
            self.rail(0., lo, hi, layer(w * 0.7, ASPHALT[2]))?;
        }
        self.rail(0., a, b, layer(w + 2.2, ASPHALT[0]))?;
        self.rail(0., a, b, layer(w, 0xa9aebb))?;
        for (_, origin, lo, hi) in cycle_spans(b - a, 11., 0., 0.)? {
            self.rail(0., a + lo, a + hi.min(origin + 6.), layer(0.5, ASPHALT[1]))?;
        }
        let posts = f64_usize(((b - a) / 5.).floor()).saturating_add(1);
        self.budget.add_units(posts, 0)?;
        for sign in [-1., 1.] {
            self.rail(sign * (w / 2. - 0.6), a, b, layer(0.45, ASPHALT[0]))?;
            for i in 0..posts {
                self.mark(
                    a + 5. * i as f64,
                    &[(0., sign * (w / 2. + 1.)), (0., sign * (w / 2. - 0.2))],
                    1.,
                    0.5,
                    ASPHALT[0],
                )?;
            }
        }
        for (s, direction) in [(a, -1.), (b, 1.)] {
            let half = w / 2. + 1.4;
            self.mark(s, &[(0., -half), (0., half)], 1., 1.6, ASPHALT[0])?;
            for sign in [-1., 1.] {
                self.mark(
                    s,
                    &[
                        (0., sign * half),
                        (direction * self.ps * 0.72, sign * (half + self.ps * 0.56)),
                    ],
                    1.,
                    1.,
                    ASPHALT[0],
                )?;
            }
        }
        Ok(())
    }
}
