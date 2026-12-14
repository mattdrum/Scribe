//! Layered materials, roads, wires, and torn paper in local spine coordinates.
pub use super::kinds_a::geometry;
use super::{
    geom::*,
    kinds_a::{section, Drawing, Ink, INK},
};
use crate::casts::{f64_i64, f64_u8, f64_usize};
mod carriers;
mod noise;
mod roads;
mod wires;

pub fn supported(kind: u64) -> bool {
    matches!(kind, 30 | 32 | 90 | 92 | 96 | 98 | 99 | 113..=125 | 159..=167)
}

pub fn size_width(kind: u64) -> bool {
    matches!(kind, 114..=125 | 159..=167)
}

#[derive(Clone, Copy)]
pub enum Material {
    Rgb(u32),
    Accent(u32),
}

impl From<u32> for Material {
    fn from(rgb: u32) -> Self {
        Self::Rgb(rgb)
    }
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

impl Material {
    pub(crate) fn paint(self, kind: u64, toggle: bool, [r, g, b, a]: [u8; 4]) -> [u8; 4] {
        let mono = matches!(kind, 30 | 32 | 70 | 75 | 77 | 78 | 114..=125) ^ toggle;
        let rgb = match self {
            Self::Accent(_) if !mono => return [r, g, b, a],
            Self::Accent(c) | Self::Rgb(c) => c,
        };
        let [_, sr, sg, sb] = rgb.to_be_bytes();
        if !mono {
            return [sr, sg, sb, a];
        }
        let luminance =
            |r, g, b| 0.2126 * f64::from(r) + 0.7152 * f64::from(g) + 0.0722 * f64::from(b);
        let y = luminance(sr, sg, sb);
        let base = luminance(r, g, b);
        let channel = |c| {
            let c = f64::from(c);
            let value = if y == base {
                c
            } else if y < base {
                c * (y / base)
            } else {
                c + (255. - c) * ((y - base) / (255. - base))
            };
            f64_u8(value.round_ties_even())
        };
        [channel(r), channel(g), channel(b), a]
    }
}

fn layer(width: f64, colour: impl Into<Material>) -> Ink {
    Ink {
        width: Some(width),
        material: Some(colour.into()),
        ..INK
    }
}

impl Drawing<'_> {
    pub(super) fn build_b(&mut self) -> StyleResult<()> {
        match self.kind {
            113 => self.torn(),
            114..=125 | 159 => self.road(),
            160..=167 => self.wire(),
            _ => self.marker_carrier(),
        }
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
        let points = a.iter().chain(b.iter().rev()).copied().collect();
        self.emit(
            points,
            0.,
            self.sp.length(),
            Ink {
                closed: true,
                filled: true,
                ..ink
            },
        )?;
        Ok([a, b])
    }
    fn mark(
        &mut self,
        s: f64,
        points: &[(f64, f64)],
        size: f64,
        width: f64,
        colour: u32,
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
