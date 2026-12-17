//! Built-in palette slots and luminance-preserving paint.
use crate::{casts::f64_u8, view::LinePalette};

#[derive(Clone, Copy)]
pub struct Swatch(pub u32, pub &'static str);

impl Swatch {
    fn resolve(self, mono: bool, palette: &LinePalette) -> u32 {
        if mono {
            self.0
        } else {
            lookup(palette, self.0, || self.1)
        }
    }
}

fn lookup<K: AsRef<str>>(palette: &LinePalette, default: u32, name: impl FnOnce() -> K) -> u32 {
    if palette.is_empty() {
        return default;
    }
    palette
        .get(name().as_ref())
        .map_or(default, |&[r, g, b]| u32::from_be_bytes([0, r, g, b]))
}

macro_rules! ramp {
    ($name:literal, $outline:expr, $shade:expr, $base:expr, $light:expr, $specular:expr) => {
        [
            Swatch($outline, concat!($name, ".outline")),
            Swatch($shade, concat!($name, ".shade")),
            Swatch($base, concat!($name, ".base")),
            Swatch($light, concat!($name, ".light")),
            Swatch($specular, concat!($name, ".specular")),
        ]
    };
}
pub(super) use ramp;

#[derive(Clone, Copy)]
pub enum Material {
    Rgb(u32),
    Accent(u32),
    Named(Swatch),
    Blend(Swatch, Swatch),
}

impl From<u32> for Material {
    fn from(rgb: u32) -> Self {
        Self::Rgb(rgb)
    }
}

impl From<Swatch> for Material {
    fn from(slot: Swatch) -> Self {
        Self::Named(slot)
    }
}

impl Material {
    pub(crate) fn paint(
        self,
        kind: u64,
        toggle: bool,
        authored: bool,
        line: [u8; 4],
        palette: &LinePalette,
    ) -> [u8; 4] {
        let mono_default = matches!(kind, 12 | 21 | 22 | 25 | 27 | 30..=38 | 70 | 75 | 77 | 78 | 93..=95 | 114..=125);
        let colour_default = matches!(kind, 106..=108 | 110..=113 | 151 | 159..=167);
        let mono = if mono_default {
            !toggle
        } else {
            colour_default && toggle
        };
        let rgb = match self {
            Self::Accent(_) if !mono => return line,
            Self::Accent(c) => c,
            Self::Rgb(c) if colour_default && !toggle || mono_default && toggle => {
                lookup(palette, c, || format!("kind.{kind}.{c:06x}"))
            }
            Self::Rgb(c) => c,
            Self::Named(s) => s.resolve(mono, palette),
            Self::Blend(a, b) => {
                let a = a.resolve(mono, palette);
                let b = b.resolve(mono, palette);
                // Round each RGB midpoint up without carries between channels.
                (a | b).wrapping_sub(((a ^ b) & 0xfefefe) >> 1)
            }
        };
        let [_, sr, sg, sb] = rgb.to_be_bytes();
        let [_, _, _, a] = line;
        let source = [sr, sg, sb, a];
        if mono {
            return mono_paint(source, line);
        }
        if kind == 151 && authored {
            let y = luminance(source);
            let anchor = luminance([0xf0, 0xa0, 0, a]);
            let base = luminance(line);
            let target = if y < anchor {
                base * y / anchor
            } else {
                base + (255. - base) * ((y - anchor) / (255. - anchor))
            };
            return at_luminance(line, target, base, a);
        }
        source
    }
}

fn luminance([r, g, b, _]: [u8; 4]) -> f64 {
    0.2126 * f64::from(r) + 0.7152 * f64::from(g) + 0.0722 * f64::from(b)
}

pub(crate) fn mono_paint(source: [u8; 4], line: [u8; 4]) -> [u8; 4] {
    let [_, _, _, a] = source;
    at_luminance(line, luminance(source), luminance(line), a)
}

fn at_luminance([r, g, b, _]: [u8; 4], y: f64, base: f64, a: u8) -> [u8; 4] {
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn mono_matches_python_known_answers() {
        let vectors: serde_json::Value = serde_json::from_str(include_str!(
            "../../../../../spec/vectors/lstyle_colour.json"
        ))
        .unwrap();
        for case in vectors["mono"].as_array().unwrap() {
            let rgba = |key: &str| serde_json::from_value::<[u8; 4]>(case[key].clone()).unwrap();
            assert_eq!(
                mono_paint(rgba("source"), rgba("line")),
                rgba("rgba"),
                "{}",
                case["name"]
            );
        }
    }
}
