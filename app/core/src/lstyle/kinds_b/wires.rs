use super::*;

type Ramp = [Swatch; 5];
pub(super) const COPPER: Ramp = ramp!("copper", 0x5e3212, 0x99561f, 0xc47a35, 0xe6a869, 0xfde6c4);
pub(super) const STEEL: Ramp = ramp!("steel", 0x2f343b, 0x5f6670, 0x8f97a2, 0xc3c9d1, 0xffffff);
pub(super) const ENAMEL: Ramp = ramp!("enamel", 0x5c2208, 0x963f14, 0xc4602b, 0xe88f57, 0xffd7b4);
pub(super) const ALUMINIUM: Ramp = ramp!(
    "aluminium",
    0x656d75,
    0x9aa2aa,
    0xc3c9cf,
    0xe3e7ea,
    0xffffff
);

impl Drawing<'_> {
    fn tube(
        &mut self,
        width: f64,
        [outline, shade, base, light, specular]: Ramp,
        a: f64,
        b: f64,
        axis: Option<&dyn Fn(f64) -> f64>,
    ) -> StyleResult<()> {
        let core = (width * 0.35).max(width - 2. * (0.28_f64).max(width * 0.07));
        let sub = axis.map(|_| section(&self.sp, a, b).into_owned());
        let mut stroke = |off, weight, colour| -> StyleResult<()> {
            if let (Some(axis), Some(sp)) = (axis, sub.as_ref()) {
                let pts = offset_curve(
                    sp,
                    Offset::Profile(&|s| axis(a + s) + off),
                    self.opts.zoom,
                    &[sp.length() / 2.],
                )?
                .points;
                self.emit(pts, a, b, layer(weight, colour))?;
            } else {
                self.rail(off, a, b, layer(weight, colour))?;
            }
            Ok(())
        };
        stroke(0., width, outline.into())?;
        for (i, col) in [
            shade.into(),
            Material::Blend(shade, base),
            base.into(),
            Material::Blend(base, light),
            light.into(),
            Material::Blend(light, specular),
            specular.into(),
        ]
        .into_iter()
        .enumerate()
        {
            let weight = core * (1. - 0.84 * (i as f64 / 6.));
            stroke(-0.31 * (core - weight), weight, col)?;
        }
        Ok(())
    }

    fn strands(&mut self, n: u32, bundle: f64, pitch: f64, ramp: Ramp) -> StyleResult<()> {
        let len = self.sp.length();
        let pitch = fitted_period(len, pitch, self.sp.closed(), self.nofit);
        if pitch == 0. {
            return self.tube(bundle, ramp, 0., len, None);
        }
        let sw = bundle / if n == 3 { 2.155 } else { 2. };
        let amplitude = (bundle - sw) / 2.;
        let mv = self.mv;
        // Paint the rear half-turns of every strand before any foreground turn.
        for front in [false, true] {
            for j in 0..n {
                let phase = self.phase + f64::from(j) / f64::from(n);
                let axis = |s: f64| amplitude * sin_turn((s - mv) / pitch + phase);
                for (k, _, a, b) in cycle_spans(len, pitch / 2., (phase - 0.25) * 2., mv)? {
                    if (k % 2 != 0) == front {
                        self.tube(sw, ramp, a, b, Some(&axis))?;
                    }
                }
            }
        }
        Ok(())
    }

    fn ribs(&mut self, braided: bool) -> StyleResult<()> {
        let (w, len) = (self.ps, self.sp.length());
        self.tube(w, STEEL, 0., len, None)?;
        let pitch = fitted_period(len, self.pp, self.sp.closed(), self.nofit);
        if pitch == 0. {
            return Ok(());
        }
        self.budget.add_units(f64_usize((len / pitch).ceil()), 0)?;
        let run = pitch * if braided { 2.2 } else { 2.6 };
        let width = (w * 0.55).min(pitch * if braided { 0.62 } else { 0.8 });
        let across = w - width;
        let shift = self.mv.rem_euclid(pitch);
        let mut rib = |origin, direction, t0: f64, t1: f64| -> StyleResult<()> {
            let a = 0_f64.max(origin + t0 * run);
            let b = len.min(origin + t1 * run);
            if a >= b {
                return Ok(());
            }
            let sp = section(&self.sp, a, b).into_owned();
            for (off, thickness, col) in [
                (0., width, STEEL[0]),
                (0., width * 0.78, STEEL[2]),
                (-width * 0.14, width * 0.3, STEEL[3]),
            ] {
                let axis = |t| direction * across * ((a + t - origin) / run - 0.5) + off;
                let pts = offset_curve(&sp, Offset::Profile(&axis), self.opts.zoom, &[])?.points;
                self.emit(pts, a, b, layer(thickness, col))?;
            }
            Ok(())
        };
        let origins = (f64_i64(((-run - shift) / pitch).floor())
            ..f64_i64(((len - shift) / pitch).ceil()))
            .map(|i| i as f64 * pitch + shift);
        if braided {
            for s in origins.clone() {
                rib(s, -1., 0., 1.)?;
            }
        }
        for s in origins.clone() {
            rib(s, 1., 0., 1.)?;
        }
        if braided {
            let half = pitch / (4. * run);
            for s in origins {
                for m in [-1., 1.] {
                    let at = 0.5 + m * pitch / (2. * run);
                    rib(s, -1., at - half, at + half)?;
                }
            }
        }
        self.line(
            w * 0.28,
            Ink {
                opacity: 0.35,
                ..layer(w * 0.16, STEEL[0])
            },
        )?;
        for sign in [-1., 1.] {
            self.line(sign * w * 0.48, layer(w * 0.04, STEEL[0]))?;
        }
        Ok(())
    }

    pub(super) fn wire(&mut self) -> StyleResult<()> {
        let (w, len) = (self.ps, self.sp.length());
        if w == 0. {
            return Ok(());
        }
        match self.kind {
            161 => self.strands(3, w, self.pp, COPPER),
            163 | 164 => self.ribs(self.kind == 164),
            167 => {
                self.strands(2, w * (3.2 / 13.), 10., STEEL)?;
                for (_, s) in self.units(w)? {
                    for sign in [-1., 1.] {
                        for side in [-1., 1.] {
                            let tip = (sign * 0.2, side * 0.5);
                            self.mark(
                                s,
                                &[(sign * 0.06 - 0.05, 0.), tip, (sign * 0.06 + 0.05, 0.)],
                                w,
                                0.,
                                STEEL[1],
                            )?;
                            self.mark(
                                s,
                                &[(sign * 0.06, 0.), (tip.0 * 0.8, tip.1 * 0.8)],
                                w,
                                w * 0.018,
                                STEEL[3],
                            )?;
                        }
                    }
                    let wrap = ellipse(0., 0., w * (1.5 / 13.), w * (2.3 / 13.), self.opts.zoom)?;
                    let pts = flatten(wrap.cubics(), self.opts.zoom, MAX_SAMPLES)?
                        .into_iter()
                        .map(|Pt(x, y)| (x, y))
                        .collect::<Vec<_>>();
                    self.mark(s, &pts, 1., 0., STEEL[2])?;
                    self.mark(s, &[(-0.08, -0.09), (0.08, 0.09)], w, w * 0.025, STEEL[4])?;
                }
                Ok(())
            }
            kind => {
                let ramp = match kind {
                    160 => COPPER,
                    162 => STEEL,
                    165 => ENAMEL,
                    166 => ALUMINIUM,
                    _ => unreachable!(),
                };
                self.tube(w, ramp, 0., len, None)?;
                if kind == 165 {
                    self.rail(
                        w * 0.23,
                        w / 2.,
                        len - w / 2.,
                        Ink {
                            opacity: 0.25,
                            ..layer(w * 0.12, ramp[0])
                        },
                    )?;
                    if !self.sp.closed() {
                        let end = len.min(w * 1.5);
                        self.tube(w * 0.8, COPPER, 0., end, None)?;
                        self.mark(end, &[(0., -0.42), (0., 0.42)], w, 0.35, ramp[0])?;
                    }
                } else if kind == 166 {
                    for off in [-0.18, 0.12, 0.3] {
                        self.rail(
                            off * w,
                            w / 2.,
                            len - w / 2.,
                            Ink {
                                opacity: 0.35,
                                ..layer(0.2, ramp[1])
                            },
                        )?;
                    }
                }
                Ok(())
            }
        }
    }
}
