//! Map and front carriers used by the marker conformance cards.
use super::*;

impl Drawing<'_> {
    pub(super) fn marker_carrier(&mut self) -> StyleResult<()> {
        if self.kind == 30 {
            let ink = Ink {
                weight: 0.6,
                material: Some(0x800000.into()),
                ..INK
            };
            return if self.fields.get("dash").is_some() {
                self.dash_ink(&[], 0., ink)
            } else {
                self.line(0., ink)
            };
        }
        if self.kind == 32 {
            let ink = Ink {
                material: Some(0x1f5fd0.into()),
                ..INK
            };
            self.line(0., ink)?;
            if self.ps > 0. {
                let side = f64::from(*self.sp.side_signs(5, 0).first().expect("one side"));
                for (index, s) in self.units(self.ps)? {
                    self.glyph(
                        s,
                        &[(-0.5, 0.), (0.5, 0.), (0., 0.9 * side)],
                        self.ps,
                        Ink {
                            filled: true,
                            index,
                            ..ink
                        },
                    )?;
                }
            }
            return Ok(());
        }
        let pattern = [self.ps, self.pp];
        self.dash_ink(&pattern, 0., INK)?;
        let size = self.param("DS");
        if size == 0. {
            return Ok(());
        }
        let mut lengths = self.fields["dash"].as_array().map_or_else(
            || pattern.to_vec(),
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
                        )?;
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
