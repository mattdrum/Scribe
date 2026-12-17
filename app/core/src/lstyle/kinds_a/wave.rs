use super::*;

fn sine(t: f64) -> (f64, f64) {
    let i = (t * 1024.).floor();
    (
        sin_turn(t),
        (sin_turn((i + 1.) / 1024.) - sin_turn(i / 1024.)) * 1024.,
    )
}

impl Drawing<'_> {
    fn random(&self, k: i64) -> u32 {
        let seed = self
            .params
            .iter()
            .find(|p| p.0 == "SD")
            .map_or(1, |p| u32::try_from(f64_i64(p.1)).unwrap_or_default());
        unit_stream(seed, u32::try_from(self.kind).expect("built-in kind"), k)
            .next()
            .expect("infinite stream")
    }
    fn bit(&self, k: i64) -> f64 {
        let wire = &self.fields["params"];
        let bits = &wire["BT"];
        if let Some(i) = bits[0]
            .as_i64()
            .and_then(|n| k.checked_rem_euclid(n))
            .and_then(|i| usize::try_from(i).ok())
        {
            let off = (i / 8).saturating_mul(2);
            if let Some(byte) = bits[1]
                .as_str()
                .and_then(|s| s.get(off..off.saturating_add(2)))
                .and_then(|s| u8::from_str_radix(s, 16).ok())
            {
                return f64::from((byte >> (7usize.saturating_sub(i % 8))) & 1);
            }
        }
        f64::from(self.random(k) >> 31)
    }
    fn vertices(&self, k: i64, ring: i64) -> StyleResult<Vec<(f64, f64)>> {
        let v = match self.kind {
            8 | 51 => vec![(0., 0.), (0.25, 1.), (0.75, -1.), (1., 0.)],
            46 => {
                let d = 0.25 / 1.7;
                vec![
                    (0., 0.),
                    (d, 1.),
                    (0.5 - d, 1.),
                    (0.5 + d, -1.),
                    (1. - d, -1.),
                    (1., 0.),
                ]
            }
            52 | 79 => {
                let sign = if self.kind == 52 { 1. } else { -1. };
                vec![(0., -sign), (1., sign)]
            }
            58 => {
                let knot = |off| {
                    let j = k.wrapping_mul(2).wrapping_add(off);
                    f64::from(
                        self.random(j.checked_rem_euclid(ring.saturating_mul(2)).unwrap_or(j)),
                    ) / 2147483648.
                        - 1.
                };
                vec![(0., knot(0)), (0.5, knot(1)), (1., knot(2))]
            }
            82 => {
                let steps = f64_usize(self.param("ST")).max(1);
                waveform_samples(1., steps.saturating_mul(2))?;
                (0..steps)
                    .flat_map(|i| {
                        [i, i.saturating_add(1)].map(|x| {
                            (
                                x as f64 / steps as f64,
                                2. * i as f64 / steps.saturating_sub(1).max(1) as f64 - 1.,
                            )
                        })
                    })
                    .collect()
            }
            87 => vec![
                (0., 0.),
                (0.12, 0.),
                (0.17, 0.18),
                (0.22, 0.),
                (0.30, 0.),
                (0.33, -0.15),
                (0.37, 1.),
                (0.41, -0.35),
                (0.45, 0.),
                (0.55, 0.),
                (0.62, 0.3),
                (0.72, 0.),
                (1., 0.),
            ],
            88 | 89 => {
                let v = if self.bit(k) != 0. { 1. } else { -1. };
                if self.kind == 88 {
                    vec![(0., v), (1., v)]
                } else {
                    vec![(0., v), (0.5, v), (0.5, -v), (1., -v)]
                }
            }
            50 | 53 | 85 => {
                let mut duty = self.param("DU") / 255.;
                if self.kind == 85 {
                    let modulation = if self.fields["params"].get("BT").is_some() {
                        self.bit(k)
                    } else {
                        f64::from(self.random(k)) / 4294967296.
                    } - 0.5;
                    duty += modulation * duty.min(1. - duty);
                }
                let low = if self.kind == 50 { -1. } else { 0. };
                vec![(0., 1.), (duty, 1.), (duty, low), (1., low)]
            }
            _ => vec![],
        };
        Ok(v)
    }
    fn smooth(&self, s: f64, u: f64, pp: f64) -> (f64, f64) {
        let (v, d) = sine(u);
        let d = d / pp;
        let len = self.sp.length();
        match self.kind {
            48 => {
                let (v, d) = sine(u + 0.25);
                (-v, -d / pp)
            }
            54 => {
                let rate = self.param("DA") / (16. * pp);
                let e = (-rate * s).exp();
                (v * e, (d - rate * v) * e)
            }
            55 | 56 => {
                let rate = self.param("MC") / (8. * len);
                if self.kind == 55 {
                    let (m, dm) = sine(rate * s + 0.25);
                    let depth = self.param("DP") / 510.;
                    let env = 1. - depth * (1. + m);
                    (v * env, d * env - v * depth * dm * rate)
                } else {
                    let (m, dm) = sine(rate * s);
                    let index = self.param("DP") / (16. * std::f64::consts::TAU);
                    let (v, d) = sine(u + index * m);
                    (v, d * (1. / pp + index * dm * rate))
                }
            }
            57 => {
                let slope = (self.param("RT").max(1.) / 16. - 1.) / len;
                let phase = if slope != 0. {
                    (slope * s).ln_1p() / (pp * slope)
                } else {
                    s / pp
                };
                let (v, d) = sine(phase + self.phase - self.mv.rem_euclid(pp) / pp);
                (v, d / (pp * (1. + slope * s)))
            }
            80 if u >= 0.5 => (0., 0.),
            81 => {
                let (v, d) = sine(u * 0.5);
                (v, d / (2. * pp))
            }
            83 | 84 => {
                let rate = self.param("DA") / 16.;
                let v = (-rate * u).exp();
                if self.kind == 83 {
                    (v, -rate * v / pp)
                } else {
                    (1. - v, rate * v / pp)
                }
            }
            86 => {
                let sigma = self.param("DU").max(1.) / 255.;
                let z = (u - 0.5) / sigma;
                let v = (-0.5 * z * z).exp();
                (v, -z * v / (sigma * pp))
            }
            47 => {
                let v = (4. * u * (1. - u)).max(0.).sqrt();
                (
                    v,
                    if v != 0. {
                        2. * (1. - 2. * u) / (v * pp)
                    } else {
                        0.
                    },
                )
            }
            _ => (v, d),
        }
    }

    pub(super) fn wave(&mut self) -> StyleResult<()> {
        let len = self.sp.length();
        let pp = fitted_period(len, self.pp, self.sp.closed(), self.nofit);
        if pp == 0. {
            self.rail(0., 0., len, INK)?;
            return Ok(());
        }
        waveform_samples(len / pp, 0)?;
        if self.kind == 58 && (len / pp * 2.).ceil() + 1. > MAX_KNOTS as f64 {
            return Err(StyleLimit("Line style noise knots exceed 4096.".into()));
        }
        let amp = if matches!(self.kind, 40 | 46..=48) {
            self.ps / 2.
        } else {
            self.ps
        };
        let ring = if self.sp.closed() && !self.nofit {
            f64_i64((len / pp + 0.5).floor()).max(1)
        } else {
            0
        };
        let joins = self
            .sp
            .cubics()
            .iter()
            .zip(self.sp.ends())
            .scan(0., |a, (&c, &b)| {
                let corrections = (
                    sub(self.sp.miter_normal(*a), right(tangent(c, 0.))),
                    sub(self.sp.miter_normal(b), right(tangent(c, 1.))),
                );
                *a = b;
                Some(corrections)
            })
            .collect::<Vec<_>>();
        for index in 0..if self.kind == 40 { 2 } else { 1 } {
            let first_piece = self.pieces.len();
            let mut w = Wave {
                pp,
                amp,
                joins: &joins,
                index,
                start: 0.,
                points: vec![],
                first_tangent: None,
                last_tangent: None,
            };
            for (k, origin, lo, hi) in
                cycle_spans(len, pp, self.phase + index as f64 * 0.5, self.mv)?
            {
                let verts = self.vertices(k.checked_rem_euclid(ring).unwrap_or(k), ring)?;
                if verts.is_empty() {
                    let n = match self.kind {
                        55 | 56 => {
                            let rate = self.param("MC") / 8. * pp / len;
                            4usize.saturating_add(f64_usize(
                                (4. * rate
                                    * if self.kind == 56 {
                                        1. + self.param("DP") / 16.
                                    } else {
                                        1.
                                    })
                                .ceil(),
                            ))
                        }
                        57 => f64_usize((4. / (self.param("RT").max(1.) / 16.).min(1.)).ceil()),
                        _ => 4,
                    };
                    waveform_samples(0., n)?;
                    for j in 0..n {
                        let a = lo.max(origin + pp * (j as f64 / n as f64));
                        let b = hi.min(origin + pp * (j.saturating_add(1) as f64 / n as f64));
                        if a < b {
                            w.interval(self, origin, a, b, |d, s, u| d.smooth(s, u, pp))?;
                        }
                    }
                } else {
                    for &[(a, v), (b, y)] in verts.array_windows() {
                        let start = lo.max(origin + a * pp);
                        let end = hi.min(origin + b * pp);
                        if start < end && a < b {
                            let slope = (y - v) / (b - a);
                            w.interval(self, origin, start, end, |_, _, u| {
                                (v + (u - a) * slope, slope / pp)
                            })?;
                        }
                    }
                }
            }
            self.emit(
                w.points,
                w.start,
                len,
                Ink {
                    index,
                    closed: self.sp.closed() && self.breaks.is_empty(),
                    continues: w.start > 0.,
                    ring: self.sp.closed(),
                    ..INK
                },
            )?;
            if let Some(chain) = self.pieces.get_mut(first_piece..) {
                if let Some(p) = chain.first_mut() {
                    p.start_tangent = w.first_tangent;
                }
                if let Some(p) = chain.last_mut() {
                    p.end_tangent = w.last_tangent;
                }
            }
        }
        Ok(())
    }
}

struct Wave<'a> {
    pp: f64,
    amp: f64,
    joins: &'a [(Pt, Pt)],
    index: i64,
    start: f64,
    points: Vec<Pt>,
    first_tangent: Option<Pt>,
    last_tangent: Option<Pt>,
}
impl Wave<'_> {
    fn interval(
        &mut self,
        d: &mut Drawing<'_>,
        origin: f64,
        lo: f64,
        hi: f64,
        level: impl Fn(&Drawing<'_>, f64, f64) -> (f64, f64),
    ) -> StyleResult<()> {
        let pp = self.pp;
        let ends = d.sp.ends();
        let interior = ends
            .get(ends.partition_point(|&s| s <= lo)..ends.partition_point(|&s| s < hi))
            .unwrap_or_default();
        let mut cuts = vec![lo, hi];
        cuts.extend(interior);
        cuts.extend(
            (1..8)
                .map(|j| origin + pp * (f64::from(j) / 8.))
                .filter(|&s| lo < s && s < hi),
        );
        cuts.extend(d.interiors(lo, hi));
        cuts.sort_by(f64::total_cmp);
        cuts.dedup();
        for &[a, b] in cuts.array_windows() {
            let sp = &d.sp;
            let i = sp
                .ends()
                .partition_point(|&s| s <= a)
                .min(sp.ends().len().saturating_sub(1));
            let edge_start = i
                .checked_sub(1)
                .and_then(|j| sp.ends().get(j))
                .copied()
                .unwrap_or(0.);
            let edge_end = *sp.ends().get(i).expect("nonempty spine");
            let begin = lo.max(edge_start);
            let end = hi.min(edge_end);
            let &(mut n0, mut n1) = self.joins.get(i).expect("one join per cubic");
            if begin != edge_start {
                n0 = Pt(0., 0.);
            }
            if end != edge_end {
                n1 = Pt(0., 0.);
            }
            let correction = mul(sub(n1, n0), 1. / (end - begin));
            let (mut scale, mut end_scale) = (self.amp, self.amp);
            if !d.profile.is_empty() {
                let width = d.opts.width;
                scale *= width_profile(&d.profile, a, sp.length(), width)? / width.max(0.5);
                end_scale *= width_profile(&d.profile, b, sp.length(), width)? / width.max(0.5);
            }
            let c = *sp.cubics().get(i).expect("one end per cubic");
            let sample = |t: f64| {
                let (f, df) = if d.kind == 47 {
                    (t * t * (3. - 2. * t), 6. * t * (1. - t))
                } else {
                    (t, 1.)
                };
                let s = if t == 0. {
                    a
                } else if t == 1. {
                    b
                } else {
                    a + (b - a) * f
                };
                let u = ((s - origin) / pp).clamp(0., 1.);
                let (v, dv) = level(d, s, u);
                let amp = scale + (end_scale - scale) * f;
                let ct = if s <= edge_start {
                    0.
                } else if s >= edge_end {
                    1.
                } else {
                    sp.locate(s).1
                };
                let tan = tangent(c, ct);
                let normal = right(tan);
                let speed = length(derivative(c, ct));
                let [e0, e1, e2] = [sub(c[1], c[0]), sub(c[2], c[1]), sub(c[3], c[2])];
                let acc = mul(lerp(sub(e1, e0), sub(e2, e1), ct), 6.);
                let curvature = if speed == 0. {
                    0.
                } else {
                    cross(tan, acc) / (speed * speed)
                };
                let n = add(normal, lerp(n0, n1, (s - begin) / (end - begin)));
                let dn = add(mul(tan, -curvature), correction);
                let offset = -amp * v;
                let mut point = add(bezier(c, ct), mul(n, offset));
                let mut slope = add(
                    add(tan, mul(dn, offset)),
                    mul(n, -amp * dv - v * (end_scale - scale) / (b - a)),
                );
                if d.kind == 48 {
                    let (sn, ds) = sine(u);
                    point = add(point, mul(tan, -amp * sn));
                    slope = sub(
                        slope,
                        add(
                            mul(tan, amp * ds / pp),
                            mul(mul(normal, curvature), amp * sn),
                        ),
                    );
                }
                let deriv =
                    if d.kind == 47 && (t == 0. || t == 1.) && !(1e-12..=1. - 1e-12).contains(&u) {
                        mul(
                            n,
                            (if t == 0. { -1. } else { 1. }) * amp * (12. * (b - a) / pp).sqrt(),
                        )
                    } else {
                        mul(slope, (b - a) * df)
                    };
                (point, deriv)
            };
            let curves = fit_curve(|t| sample(t).0, |t| sample(t).1, &[0., 1.], d.opts.zoom)?;
            if self.first_tangent.is_none() {
                self.first_tangent = curves.first().map(|&c| tangent(c, 0.));
            }
            self.last_tangent = curves.last().map(|&c| tangent(c, 1.));
            let pts = flatten(&curves, d.opts.zoom, MAX_SAMPLES)?;
            let skip = self
                .points
                .last()
                .zip(pts.first())
                .is_some_and(|(&p, &q)| length(sub(p, q)) < 1e-10);
            self.points.extend(pts.into_iter().skip(usize::from(skip)));
            waveform_samples(0., self.points.len().saturating_add(d.count))?;
            if d.breaks.binary_search_by(|s| s.total_cmp(&b)).is_ok() {
                let last = *self.points.last().expect("interval has endpoints");
                d.emit(
                    std::mem::replace(&mut self.points, vec![last]),
                    self.start,
                    b,
                    Ink {
                        index: self.index,
                        continues: self.start > 0.,
                        ring: sp.closed(),
                        ..INK
                    },
                )?;
                self.start = b;
            }
        }
        Ok(())
    }
}
