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
