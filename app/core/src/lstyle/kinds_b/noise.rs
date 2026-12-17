use super::roads::DIRT;
use super::*;

fn check_knots(len: f64, period: f64) -> StyleResult<()> {
    if (len / period).ceil() + 1. > MAX_KNOTS as f64 {
        Err(StyleLimit("Line style noise knots exceeds 4096.".into()))
    } else {
        Ok(())
    }
}

fn level(seed: u32, kind: u32, j: i64, knots: i64) -> f64 {
    let index = j.checked_rem_euclid(knots).unwrap_or(j);
    f64::from(
        unit_stream(seed, kind, index)
            .next()
            .expect("infinite stream"),
    ) / 2147483648.
        - 1.
}

impl Drawing<'_> {
    fn seed(&self) -> u32 {
        // The PRNG uses only the low 32 bits of the authored seed.
        let bytes = self.fields["params"]
            .get("SD")
            .and_then(|v| v.as_u64())
            .unwrap_or_else(|| crate::casts::f64_u64(self.param("SD")))
            .to_le_bytes();
        u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]])
    }

    pub(super) fn dirt(&mut self) -> StyleResult<()> {
        let (w, len, seed, mv) = (self.gap, self.sp.length(), self.seed(), self.mv);
        let (closed, nofit) = (self.sp.closed(), self.nofit);
        let noisy = |off, amp, wavelength, sd| -> StyleResult<_> {
            let period = fitted_period(len, wavelength, closed, nofit);
            check_knots(len, period)?;
            let knots = if closed && !nofit {
                f64_i64((len / period).round_ties_even()).max(1)
            } else {
                0
            };
            let distance = move |s: f64| {
                let t = (s - mv) / period;
                let i = f64_i64(t.floor());
                let u = t - t.floor();
                let v = level(sd, 118, i, knots);
                let z = level(sd, 118, i.wrapping_add(1), knots);
                off + amp * (v + (z - v) * u * u * (3. - 2. * u))
            };
            let cuts = cycle_spans(len, period / 2., 0., mv)?
                .into_iter()
                .map(|x| x.2)
                .collect::<Vec<_>>();
            Ok((distance, cuts))
        };
        let (left, mut cuts) = noisy(-w / 2., 0.55, 9., seed)?;
        let (right, b) = noisy(w / 2., 0.55, 11., seed.wrapping_add(1))?;
        cuts.extend(b);
        cuts.sort_by(f64::total_cmp);
        cuts.dedup();
        let edges = self.band(
            Offset::Profile(&left),
            Offset::Profile(&right),
            &cuts,
            layer(0., DIRT[2]),
        )?;
        for pts in edges {
            self.emit(
                pts,
                0.,
                len,
                Ink {
                    closed,
                    opacity: 0.8,
                    ..layer(0.5, DIRT[0])
                },
            )?;
        }
        for (sign, delta) in [(-1., 2), (1., 4)] {
            let (rut, cuts) = noisy(sign * w * 0.24, 0.25, 7., seed.wrapping_add(delta))?;
            let pts = offset_curve(&self.sp, Offset::Profile(&rut), self.opts.zoom, &cuts)?.points;
            self.emit(
                pts,
                0.,
                len,
                Ink {
                    closed,
                    opacity: 0.55,
                    ..layer(0.7, DIRT[1])
                },
            )?;
        }
        for (k, s) in self.units(0.)? {
            let mut rng = unit_stream(seed, 118, k);
            let mut sample = || f64::from(rng.next().expect("infinite stream")) / 4294967296.;
            for i in 0..3 {
                let at = s + (sample() - 0.5) * self.pp;
                let across = (sample() - 0.5) * (w - 1.2).max(0.);
                let radius = 0.22 + sample() * 0.3;
                if closed || (0. ..=len).contains(&at) {
                    let Pt(x, y) = self.sp.point(at, across);
                    let ring = circle(x, y, radius, self.opts.zoom)?;
                    let pts = flatten(ring.cubics(), self.opts.zoom, MAX_SAMPLES)?;
                    self.emit(
                        pts,
                        s,
                        s,
                        Ink {
                            filled: true,
                            closed: true,
                            opacity: 0.8,
                            ..layer(0., if i == 1 { DIRT[3] } else { DIRT[0] })
                        },
                    )?;
                }
            }
        }
        Ok(())
    }
    pub(super) fn torn(&mut self) -> StyleResult<()> {
        let (len, closed) = (self.sp.length(), self.sp.closed());
        let period = fitted_period(len, self.pp, closed, self.nofit);
        let (ps, mv, seed) = (self.ps, self.mv, self.seed());
        if period == 0. || ps == 0. {
            return self.line(0., layer(self.opts.width, 0x1b1f2a));
        }
        let half = period / 2.;
        check_knots(len, half)?;
        let phase = self.phase * 2.;
        let cuts = cycle_spans(len, half, phase, mv)?
            .into_iter()
            .map(|x| x.2)
            .collect::<Vec<_>>();
        let knots = if closed && !self.nofit {
            f64_i64((len / half).round_ties_even()).max(2)
        } else {
            0
        };
        let edge = |s: f64| {
            let t = (s - mv) / half + phase;
            let j = f64_i64(t.floor());
            let v = level(seed, 113, j, knots);
            ps * (v + (level(seed, 113, j.wrapping_add(1), knots) - v) * (t - t.floor()))
        };
        let [pts, _] = self.band(
            Offset::Profile(&edge),
            Offset::Constant(-3. * ps),
            &cuts,
            Ink {
                opacity: 0.8,
                ..layer(0., 0xf1eee6)
            },
        )?;
        self.emit(
            pts,
            0.,
            len,
            Ink {
                closed,
                ..layer(self.opts.width, 0x1b1f2a)
            },
        )?;
        let fibres = offset_curve(
            &self.sp,
            Offset::Profile(&|s| 0.8 * edge(s) - 0.45 * ps),
            self.opts.zoom,
            &cuts,
        )?;
        self.emit(
            fibres.points,
            0.,
            len,
            Ink {
                closed,
                opacity: 0.6,
                ..layer(self.opts.width * 0.4, 0x9aa0ac)
            },
        )
    }
}

impl Drawing<'_> {
    fn variable_rail(
        &mut self,
        wavelength: f64,
        subdivisions: u32,
        ink: Ink,
        sample: impl Fn(i64, f64, i64) -> f64,
    ) -> StyleResult<()> {
        let len = self.sp.length();
        let closed = self.sp.closed();
        let period = fitted_period(len, wavelength, closed, self.nofit);
        if period == 0. {
            return self.line(0., ink);
        }
        waveform_samples(len / period, 0)?;
        let knots = if closed && !self.nofit {
            f64_i64((len / period).round_ties_even()).max(1)
        } else {
            0
        };
        let (phase, mv) = (self.phase, self.mv);
        let mut cuts = Vec::new();
        for (_, origin, lo, hi) in cycle_spans(len, period, phase, mv)? {
            cuts.extend(
                (0..subdivisions)
                    .map(|i| origin + period * (f64::from(i) / f64::from(subdivisions)))
                    .filter(|s| (lo..hi).contains(s)),
            );
        }
        let distance = |s: f64| {
            let t = (s - mv) / period + phase;
            let j = f64_i64(t.floor());
            sample(
                j.checked_rem_euclid(knots).unwrap_or(j),
                t - t.floor(),
                knots,
            )
        };
        if self.breaks.is_empty() {
            let rail = offset_curve(&self.sp, Offset::Profile(&distance), self.opts.zoom, &cuts)?;
            return self.emit(rail.points, 0., len, Ink { closed, ..ink });
        }
        // Along-path paint stops split the strand, keeping centreline distances.
        let bounds: Vec<f64> = std::iter::once(0.)
            .chain(self.breaks.iter().copied())
            .chain(std::iter::once(len))
            .collect();
        for &[a, b] in bounds.array_windows() {
            let sub = section(&self.sp, a, b);
            let local: Vec<f64> = cuts
                .iter()
                .filter(|&&s| a < s && s < b)
                .map(|s| s - a)
                .collect();
            let shifted = |s: f64| distance(s + a);
            let rail = offset_curve(&sub, Offset::Profile(&shifted), self.opts.zoom, &local)?;
            self.emit(
                rail.points,
                a,
                b,
                Ink {
                    continues: a > 0.,
                    ..ink
                },
            )?;
        }
        Ok(())
    }

    pub(super) fn map_wave(&mut self) -> StyleResult<()> {
        let (size, pp) = (self.ps, self.pp);
        let (separations, ink) = if self.kind == 93 {
            ([0.].as_slice(), material(WATER, 1.))
        } else {
            ([-1.3, 1.3].as_slice(), INK)
        };
        for &separation in separations {
            let before = self.pieces.len();
            self.variable_rail(pp, 4, ink, |_, u, _| size * (sin_turn(u) + separation))?;
            if self.sp.closed() || pp == 0. || self.pieces.len() == before {
                continue;
            }
            let frame = |&c @ [p, q, r, z]: &Cubic, t: f64, s: f64| {
                let u = (s - self.mv) / pp + self.phase;
                let i = (u * 1024.).floor();
                let slope = (sin_turn((i + 1.) / 1024.) - sin_turn(i / 1024.)) * 1024.;
                let d = size * (sin_turn(u) + separation);
                let axis = tangent(c, t);
                let normal = right(axis);
                let speed = length(derivative(c, t));
                let (a, b, e) = (sub(q, p), sub(r, q), sub(z, r));
                let acc = mul(lerp(sub(b, a), sub(e, b), t), 6.);
                let curvature = if speed > 0. {
                    cross(axis, acc) / (speed * speed)
                } else {
                    0.
                };
                unit(add(
                    add(axis, mul(mul(axis, -curvature), d)),
                    mul(normal, size * slope / pp),
                ))
            };
            let curves = self.sp.cubics();
            let first = curves.first().map(|c| frame(c, 0., 0.));
            let last = curves.last().map(|c| frame(c, 1., self.sp.length()));
            if let Some(piece) = self.pieces.last_mut() {
                piece.end_tangent = last;
            }
            if let Some(piece) = self
                .pieces
                .iter_mut()
                .skip(before)
                .find(|p| p.start == 0.)
            {
                piece.start_tangent = first;
            }
        }
        Ok(())
    }

    fn rough_stroke(
        &mut self,
        seed: u32,
        period: f64,
        amplitude: f64,
        offset: f64,
        ink: Ink,
    ) -> StyleResult<()> {
        if period > 0. {
            check_knots(self.sp.length(), period)?;
        }
        let kind = u32::try_from(self.kind).expect("built-in kind");
        self.variable_rail(period, 2, ink, |k, u, knots| {
            let a = level(seed, kind, k, knots);
            let b = level(seed, kind, k.wrapping_add(1), knots);
            offset + amplitude * (a + (b - a) * u * u * (3. - 2. * u))
        })
    }

    pub(super) fn hand_drawn(&mut self) -> StyleResult<()> {
        let (size, seed, width) = (self.ps, self.seed(), self.param("WD"));
        match self.kind {
            108 => {
                self.line(0., material(wires::STEEL[0], 1.))?;
                self.line(0., material(wires::STEEL[3], 0.4))?;
                if size > 0. {
                    for (index, s) in self.alternating_units(size)? {
                        let side = if index % 2 == 0 { -1. } else { 1. };
                        self.glyph(
                            s,
                            &[(-0.35, -0.1 * side), (0.35, 0.9 * side)],
                            size,
                            Ink {
                                index,
                                ..material(wires::STEEL[1], 1.)
                            },
                        )?;
                    }
                }
            }
            110 => {
                for (delta, rgb, weight, opacity) in [
                    (0, 0x2b2f3a, 0.85, 0.9),
                    (7, 0x4a4f5c, 0.5, 0.5),
                    (14, 0x6b7080, 0.35, 0.35),
                ] {
                    self.rough_stroke(
                        seed.wrapping_add(delta),
                        self.pp,
                        size,
                        0.,
                        Ink {
                            opacity,
                            ..material(rgb, weight)
                        },
                    )?;
                }
            }
            kind if width == 0. => {
                self.line(
                    0.,
                    material(if kind == 111 { 0x1b1f2a } else { 0x7f8794 }, 1.),
                )?;
            }
            111 => {
                for (seed, offset, weight, rgb, opacity) in [
                    (5, -0.24, 0.42, 0x1b1f2a, 0.75),
                    (12, 0., 0.8, 0x1b1f2a, 0.95),
                    (19, 0.24, 0.34, 0x4a4f5c, 0.65),
                ] {
                    self.rough_stroke(
                        seed,
                        17.,
                        width * 0.12,
                        width * offset,
                        Ink {
                            opacity,
                            ..material(rgb, weight * width / 3.6)
                        },
                    )?;
                }
            }
            _ => {
                for (delta, offset) in [(0, -1.), (1, 0.), (2, 1.)] {
                    self.rough_stroke(
                        seed.wrapping_add(delta),
                        self.pp,
                        size,
                        offset * width * 0.28,
                        Ink {
                            opacity: 0.55,
                            ..material(0x7f8794, width * 0.55 / 2.2)
                        },
                    )?;
                }
                if self.pp > 0. {
                    self.chalk_grain(width)?;
                }
            }
        }
        Ok(())
    }

    fn chalk_grain(&mut self, width: f64) -> StyleResult<()> {
        let (len, closed) = (self.sp.length(), self.sp.closed());
        let period = fitted_period(len, self.pp, closed, self.nofit);
        let knots = if closed && !self.nofit {
            f64_i64((len / period).round_ties_even()).max(1)
        } else {
            0
        };
        for (k, origin, lo, hi) in cycle_spans(len, period, self.phase, self.mv)? {
            let mut rng = unit_stream(self.seed(), 112, k.checked_rem_euclid(knots).unwrap_or(k));
            let mut sample = || f64::from(rng.next().expect("infinite stream")) / 4294967296.;
            for _ in 0..7 {
                let s = origin + period * sample();
                let d = (sample() - 0.5) * width * 1.5;
                let radius = width * (0.055 + 0.055 * sample());
                let rgb = if sample() > 0.7 { 0x4a4f5c } else { 0xffffff };
                if (lo..hi).contains(&s) {
                    let Pt(x, y) = self.sp.point(s, d);
                    let ring = circle(x, y, radius, self.opts.zoom)?;
                    self.emit(
                        flatten(ring.cubics(), self.opts.zoom, MAX_SAMPLES)?,
                        s,
                        s,
                        Ink {
                            index: k,
                            closed: true,
                            filled: true,
                            opacity: 0.55,
                            ..layer(0., rgb)
                        },
                    )?;
                }
            }
        }
        Ok(())
    }
}
