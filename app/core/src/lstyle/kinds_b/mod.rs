//! Layered materials, roads, wires, and torn paper in local spine coordinates.
pub use super::kinds_a::geometry;
use super::{
    geom::*,
    kinds_a::{section, Drawing, Ink, INK},
};
use crate::casts::{f64_i64, f64_usize};
mod carriers;
mod colour;
pub use colour::Material;
pub(crate) use colour::mono_paint;
use colour::{ramp, Swatch};
mod noise;
mod roads;
mod weather;
mod wires;
const WATER: Swatch = Swatch(0x2a6fd6, "water.base");

pub fn supported(kind: u64) -> bool {
    matches!(kind, 12 | 14..=16 | 20..=38 | 90..=100 | 102..=103 | 106..=108 | 110..=125 | 151 | 159..=167)
}

pub fn size_width(kind: u64) -> bool {
    matches!(kind, 114..=125 | 159..=167)
}

pub(super) fn legacy_material(kind: u64) -> Option<Material> {
    Some(Material::Rgb(match kind {
        70 => 0x9a6a3a,
        75 => 0xd02a2a,
        77 => 0x1f5fd0,
        78 => 0x1b1f2a,
        _ => return None,
    }))
}

fn layer(width: f64, colour: impl Into<Material>) -> Ink {
    Ink {
        width: Some(width),
        material: Some(colour.into()),
        ..INK
    }
}

fn material(rgb: impl Into<Material>, weight: f64) -> Ink {
    Ink {
        material: Some(rgb.into()),
        weight,
        ..INK
    }
}

impl Drawing<'_> {
    pub(super) fn build_b(&mut self) -> StyleResult<()> {
        match self.kind {
            113 => self.torn(),
            114..=125 | 159 => self.road(),
            160..=167 => self.wire(),
            90..=92 | 95 | 96 | 98 | 99 => self.map_dashes(),
            32..=38 => self.weather(),
            14 | 102 | 106 | 107 => self.decorative(),
            93 | 103 => self.map_wave(),
            108 | 110..=112 => self.hand_drawn(),
            151 => self.lightning(),
            _ => self.map_marks(),
        }
    }
    fn side(&self, salt: u8) -> f64 {
        f64::from(*self.sp.side_signs(salt, 0).first().expect("one side"))
    }

    fn alternating_units(&mut self, size: f64) -> StyleResult<Vec<(i64, f64)>> {
        if !self.sp.closed() || self.nofit || self.pp == 0. {
            return self.units(size);
        }
        let pitch = fitted_period(self.sp.length(), 2. * self.pp, true, false) / 2.;
        placements(
            &self.sp,
            pitch,
            PlacementOptions {
                phase: self.phase,
                mv: self.mv,
                size,
                nofit: false,
                snap: true,
                centered: None,
            },
            Some(self.budget),
        )
    }

    fn line(&mut self, off: f64, ink: Ink) -> StyleResult<()> {
        self.rail(off, 0., self.sp.length(), ink)?;
        Ok(())
    }
    fn band(
        &mut self,
        left: Offset<'_>,
        right: Offset<'_>,
        cuts: &[f64],
        ink: Ink,
    ) -> StyleResult<[Vec<Pt>; 2]> {
        let a = offset_curve(&self.sp, left, self.opts.zoom, cuts)?.points;
        let b = offset_curve(&self.sp, right, self.opts.zoom, cuts)?.points;
        let ink = Ink {
            closed: true,
            filled: true,
            ..ink
        };
        if self.breaks.is_empty() {
            let points = a.iter().chain(b.iter().rev()).copied().collect();
            self.emit(points, 0., self.sp.length(), ink)?;
        } else {
            // Path gradients paint along the centreline, so split the band at
            // the gradient stops instead of shading across its width.
            let bounds: Vec<f64> = std::iter::once(0.)
                .chain(self.breaks.iter().copied())
                .chain(std::iter::once(self.sp.length()))
                .collect();
            for &[from, to] in bounds.array_windows() {
                let sub = section(&self.sp, from, to);
                let cuts: Vec<f64> = cuts
                    .iter()
                    .filter(|&&s| from < s && s < to)
                    .map(|s| s - from)
                    .collect();
                let shift = |off: Offset<'_>, s: f64| match off {
                    Offset::Constant(d) => d,
                    Offset::Profile(p) => p(s + from),
                };
                let fa = |s: f64| shift(left, s);
                let fb = |s: f64| shift(right, s);
                let ea = offset_curve(&sub, Offset::Profile(&fa), self.opts.zoom, &cuts)?.points;
                let eb = offset_curve(&sub, Offset::Profile(&fb), self.opts.zoom, &cuts)?.points;
                let points = ea.iter().chain(eb.iter().rev()).copied().collect();
                self.emit(points, from, to, ink)?;
            }
        }
        Ok([a, b])
    }
    fn mark(
        &mut self,
        s: f64,
        points: &[(f64, f64)],
        size: f64,
        width: f64,
        colour: impl Into<Material>,
    ) -> StyleResult<()> {
        self.glyph(
            s,
            points,
            size,
            Ink {
                filled: width == 0.,
                ..layer(width, colour)
            },
        )
    }
}
