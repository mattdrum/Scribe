use super::*;

type Glyph = &'static [&'static [(f64, f64)]];
fn glyphs(kind: u64) -> Glyph {
    match kind {
        17 => &[&[(0., 0.), (0., -1.)]],
        18 => &[&[(-0.35, 0.), (0.35, -1.)]],
        19 => &[&[(-0.5, 0.), (0.5, 0.)], &[(0., -0.5), (0., 0.5)]],
        42 | 73 => &[&[(-1. / 3., 0.5), (1. / 3., -0.5)]],
        43 | 45 => &[&[(0., -0.5), (0., 0.5)]],
        74 => &[
            &[(-0.5, 0.15), (0.5, 0.15)],
            &[(-0.32, 0.42), (0.32, 0.42)],
            &[(-0.15, 0.68), (0.15, 0.68)],
        ],
        75 => &[&[
            (0.06, -0.55),
            (-0.27, 0.04),
            (-0.05, 0.04),
            (-0.13, 0.55),
            (0.28, -0.12),
            (0.06, -0.12),
        ]],
        _ => &[],
    }
}

impl Drawing<'_> {
    fn dash(&mut self, lengths: &[f64], distance: f64, weight: f64) -> StyleResult<()> {
        let mut lengths: Vec<_> = self.fields["dash"].as_array().map_or_else(
            || lengths.to_vec(),
            |a| a.iter().filter_map(Value::as_f64).collect(),
        );
        if !lengths.len().is_multiple_of(2) {
            lengths.extend_from_within(..);
        }
        let total: f64 = lengths.iter().sum();
        let len = self.sp.length();
        if total == 0. {
            self.rail(distance, 0., len, Ink { weight, ..INK })?;
            return Ok(());
        }
        let pp = fitted_period(len, total, self.sp.closed(), self.nofit);
        let mut count = 0usize;
        let first = self.pieces.len();
        let slots = i64::try_from(lengths.len()).expect("bounded dash count");
        let tones: Vec<_> = self.fields["tones"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(Value::as_u64)
            .collect();
        for (k, origin, lo, hi) in cycle_spans(len, pp, self.phase, self.mv - self.opts.dashoff)? {
            let mut pos = 0.;
            for (i, n) in lengths.iter().enumerate() {
                let a = origin + pp * (pos / total);
                pos += n;
                let b = origin + pp * (pos / total);
                let gap = i % 2 != 0;
                if !gap && a.max(lo) < b.min(hi) {
                    count = count.saturating_add(1);
                    if count > MAX_UNITS {
                        return Err(StyleLimit("Line style units per path exceeds 1000.".into()));
                    }
                }
                if !gap || !tones.is_empty() {
                    let index = k
                        .checked_mul(slots)
                        .and_then(|j| j.checked_add(i64::try_from(i).ok()?))
                        .ok_or_else(|| {
                            StyleLimit("Line style index exceeds integer range.".into())
                        })?;
                    let (from, to) = (a.max(lo), b.min(hi));
                    if !gap && a == b && from == to {
                        // A zero-length on dash is a dot when the caps are round or square.
                        let point = self.sp.point(from, distance);
                        self.emit(
                            vec![point, point],
                            from,
                            to,
                            Ink {
                                weight,
                                index,
                                gap,
                                ..INK
                            },
                        )?;
                    } else {
                        self.rail(
                            distance,
                            from,
                            to,
                            Ink {
                                weight,
                                index,
                                gap,
                                ..INK
                            },
                        )?;
                    }
                }
                let mid = (a + b) / 2.;
                if gap && lo <= mid && mid < hi {
                    match self.kind {
                        77 => {
                            for shape in glyphs(75) {
                                self.glyph(
                                    mid,
                                    shape,
                                    self.param("DS"),
                                    Ink {
                                        index: k,
                                        filled: true,
                                        ..INK
                                    },
                                )?;
                            }
                        }
                        78 => self.dot(mid, 3., k)?,
                        _ => {}
                    }
                }
            }
        }
        self.budget.add_units(count, 0)?;
        if self.sp.closed() && self.breaks.is_empty() && !self.nofit {
            let mut runs = self
                .pieces
                .iter()
                .enumerate()
                .skip(first)
                .filter(|(_, p)| p.start < p.end);
            if let (Some((h, head)), Some((t, tail))) = (runs.next(), runs.next_back()) {
                if head.start == 0.
                    && (tail.end - len).abs() < 1e-10
                    && head.index.checked_rem_euclid(slots) == tail.index.checked_rem_euclid(slots)
                    && tone(&tones, head.index, 0, head.gap)?
                        == tone(&tones, tail.index, 0, tail.gap)?
                {
                    let start = tail.start;
                    let mut curves = section(&self.sp, start, len).cubics().to_vec();
                    curves.extend(section(&self.sp, 0., head.end).cubics());
                    let join = Spine::new(curves, false, self.sp.at(start).0);
                    let points = if distance != 0. {
                        offset_curve(&join, Offset::Constant(distance), self.opts.zoom, &[])?.points
                    } else {
                        flatten(join.cubics(), self.opts.zoom, MAX_SAMPLES)?
                    };
                    let head = self.pieces.get_mut(h).expect("selected head");
                    head.start = start;
                    head.points = points;
                    self.pieces.remove(t);
                }
            }
        }
        Ok(())
    }
    fn arrows(&mut self) -> StyleResult<()> {
        if self.sp.closed() {
            return Ok(());
        }
        let (w, h) = if self.kind == 61 {
            (7., 7.)
        } else {
            (self.ps, self.pp)
        };
        for (s, sign) in [(0., 1.), (self.sp.length(), -1.)] {
            if self.kind != 64 || sign == -1. {
                self.glyph(
                    s,
                    &[(0., 0.), (sign * h, 0.38 * w), (sign * h, -0.38 * w)],
                    1.,
                    Ink {
                        filled: true,
                        ..INK
                    },
                )?;
            }
        }
        Ok(())
    }
    fn pipe(&mut self) -> StyleResult<()> {
        let tag = match self.kind {
            66 => "HWS",
            67 => "CWS",
            68 => "G",
            69 => "ST",
            _ => "D",
        };
        let (strokes, width) = crate::hershey::place(0, tag, 0., 0., self.ps, 5);
        let half = width / 2. + self.opts.width;
        let anchors = self.units(2. * half)?;
        let len = self.sp.length();
        let mut gaps = vec![];
        for &(_, s) in &anchors {
            let (a, b) = (s - half, s + half);
            gaps.push((a, b));
            if self.sp.closed() {
                if a < 0. {
                    gaps.push((a + len, b + len));
                }
                if b > len {
                    gaps.push((a - len, b - len));
                }
            }
        }
        gaps.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
        let mut cursor = 0_f64;
        for (a, b) in gaps.into_iter().chain([(len, len)]) {
            for d in [-self.gap / 2., self.gap / 2.] {
                self.rail(d, cursor, a.min(len), INK)?;
            }
            cursor = cursor.max(b);
        }
        for (index, s) in anchors {
            for line in &strokes {
                self.glyph(
                    s,
                    line,
                    1.,
                    Ink {
                        index,
                        weight: 0.8,
                        ..INK
                    },
                )?;
            }
        }
        Ok(())
    }
    pub(super) fn build(&mut self) -> StyleResult<()> {
        let kind = self.kind;
        let len = self.sp.length();
        if is_wave(kind) {
            return self.wave();
        }
        if matches!(kind, 1 | 2 | 4 | 5 | 10 | 11 | 49 | 61 | 65 | 77 | 78)
            || kind == 0 && self.fields.get("dash").is_some()
        {
            let base = crate::lstyle::base_dash(kind);
            let first = f64::from(base.first().copied().unwrap_or(1));
            let pattern: Vec<_> = base
                .iter()
                .enumerate()
                .map(|(i, &n)| {
                    if i % 2 != 0 {
                        self.pp
                    } else {
                        self.ps * (f64::from(n) / first)
                    }
                })
                .collect();
            self.dash(
                &pattern,
                0.,
                match kind {
                    61 => 1.7,
                    65 => 0.7,
                    _ => 1.,
                },
            )?;
            if kind == 61 {
                self.arrows()?;
            }
            return Ok(());
        }
        match kind {
            3 => {
                for (k, s) in self.units(self.ps)? {
                    self.dot(s, self.ps, k)?;
                }
                return Ok(());
            }
            66..=70 => return self.pipe(),
            62..=64 => {
                self.rail(
                    0.,
                    if kind == 63 && !self.sp.closed() {
                        self.ps
                    } else {
                        0.
                    },
                    len,
                    INK,
                )?;
                if kind != 63 {
                    self.arrows()?;
                }
                return Ok(());
            }
            60 => {
                let mid = len / 2.;
                let half = mid.min(self.pp / 2.);
                self.rail(0., 0., mid - half, INK)?;
                let points = [
                    (-1., 0.),
                    (-0.5, -0.16),
                    (-0.16, 0.5),
                    (0.16, -0.5),
                    (0.5, 0.16),
                    (1., 0.),
                ]
                .map(|(x, y)| self.sp.point(mid + x * half, y * self.ps));
                self.emit(points.to_vec(), mid - half, mid + half, INK)?;
                self.rail(0., mid + half, len, INK)?;
                return Ok(());
            }
            _ => {}
        }
        let mut rails = vec![];
        if matches!(kind,6|39|43..=45|59|71..=73) {
            if kind == 72 && self.gap != 0. {
                self.rail(
                    0.,
                    0.,
                    len,
                    Ink {
                        weight: self.gap / self.opts.width.max(0.5),
                        opacity: 0.25,
                        ..INK
                    },
                )?;
            }
            for (index, d) in [(0, -self.gap / 2.), (1, self.gap / 2.)] {
                if let Some(r) = self.rail(
                    d,
                    0.,
                    len,
                    Ink {
                        index,
                        weight: if kind == 44 { 0.8 } else { 1. },
                        ..INK
                    },
                )? {
                    rails.push(r);
                }
            }
        }
        if kind == 41 {
            for d in [-self.gap / 2., self.gap / 2.] {
                self.dash(&[self.pp * 5. / 8., self.pp * 3. / 8.], d, 0.8)?;
            }
        }
        if kind == 44 {
            self.dash(&[self.pp * 3. / 7., self.pp * 4. / 7.], 0., 1.)?;
        }
        if kind == 71 {
            self.dash(&[10., 4., 1., 4.], 0., 0.7)?;
        }
        if matches!(kind,0|17..=19|39|41..=43|59|74..=76) {
            let weight = match kind {
                39 => 0.75,
                42 => 2.,
                76 => self.param("WD") / self.opts.width.max(0.5),
                _ => 1.,
            };
            self.rail(
                0.,
                0.,
                len,
                Ink {
                    weight,
                    index: if matches!(kind, 39 | 43 | 59) { 2 } else { 0 },
                    ..INK
                },
            )?;
        }
        let shapes = glyphs(kind);
        if !shapes.is_empty() {
            let size = if kind == 73 { self.gap } else { self.ps };
            for (index, s) in self.units(size)? {
                if rails.iter().all(|r| r.allows_rung(s)) {
                    for &line in shapes {
                        let mut line = Cow::Borrowed(line);
                        if matches!(kind, 17 | 18) && self.sp.closed() && !self.sp.clockwise() {
                            for p in line.to_mut() {
                                p.1 = -p.1;
                            }
                        }
                        self.glyph(
                            s,
                            &line,
                            size,
                            Ink {
                                index,
                                filled: kind == 75,
                                ..INK
                            },
                        )?;
                    }
                }
            }
        }
        Ok(())
    }
}
