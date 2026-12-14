//! Grammar-2 TEXTURE registry and integer RGBA sampler. The same sampler
//! feeds both native and browser paint servers.
mod field;
pub(crate) use field::sin;
pub(crate) mod wire;
use field::{compile, Field, Sample, Q};
use serde_json::Value;
use std::sync::LazyLock;

pub(crate) const OPCODE: u8 = 0x26;
pub(crate) const LIMIT_NOTE: &str = "Texture budget exceeded. Using the flat average.";
pub(crate) type Rgba = [u8; 4];

static ROWS: LazyLock<Vec<Value>> = LazyLock::new(|| {
    serde_json::from_str(include_str!("../../../spec/v02/textures.json"))
        .expect("bundled texture registry")
});

pub(crate) fn row(id: u64, opts: &Value) -> Option<&'static Value> {
    fn get(id: u64) -> Option<&'static Value> {
        ROWS.get(usize::try_from(id.checked_sub(1)?).ok()?)
    }
    let row = get(id)?;
    opts["variant"]
        .as_u64()
        .and_then(|v| row["variants"].get(v.to_string())?.as_u64())
        .and_then(get)
        .or(Some(row))
}

pub(crate) fn rgba(v: &Value) -> Rgba {
    std::array::from_fn(|i| {
        v[i].as_u64()
            .and_then(|n| u8::try_from(n).ok())
            .expect("registry RGBA")
    })
}

struct Layer {
    field: Field,
    ramp: &'static str,
    colors: [Rgba; 3],
    count: usize,
    tint: i64,
    threshold: i64,
    bands: i64,
    alpha: i64,
}

impl Layer {
    // A field value and lerp weight are unsigned Q16, colors are bytes.
    fn color(&self, (v, ch, tn): Sample) -> Rgba {
        let lerp = |a: i64, b: i64, t: i64| {
            a.wrapping_add(
                b.wrapping_sub(a)
                    .wrapping_mul(t)
                    .wrapping_add(32767)
                    .div_euclid(65535),
            )
        };
        let [low, mid, high] = self.colors;
        let mut result = [0; 4];
        for (i, (((&lo, &mi), &hi), out)) in
            low.iter().zip(&mid).zip(&high).zip(&mut result).enumerate()
        {
            let (a, b, c) = (i64::from(lo), i64::from(mi), i64::from(hi));
            let x = match self.ramp {
                "R0" => lerp(a, b, v),
                "R1" if v < 32768 => lerp(a, b, v.wrapping_mul(2)),
                "R1" => lerp(b, c, v.wrapping_sub(32768).wrapping_mul(2)),
                "R2" => {
                    if v >= self.threshold {
                        b
                    } else {
                        a
                    }
                }
                "R3" => match ch
                    .min(self.bands.wrapping_sub(1))
                    .min(i64::try_from(self.count).unwrap().wrapping_sub(1))
                {
                    0 => a,
                    1 => b,
                    _ => c,
                },
                "R4" if v == 0 => a,
                "R4" if i == 3 => b,
                "R4" => lerp(if self.count > 2 { c } else { b / 2 }, b, v),
                "R5" | "R6" if v == 0 => 0,
                "R5" | "R6" if i == 3 => 255,
                "R5" => {
                    let base = if ch > 127 { b } else { a };
                    lerp(base.wrapping_mul(5) / 8, base, v)
                }
                "R6" => lerp(a, b, v),
                "R7" => {
                    if v > 0 {
                        lerp(a, b, tn.wrapping_mul(257))
                    } else {
                        c
                    }
                }
                _ => unreachable!("unknown registry ramp"),
            };
            let x = if i == 3 {
                x.wrapping_mul(self.alpha) / 255
            } else {
                x.wrapping_add(tn.wrapping_sub(128).wrapping_mul(self.tint) >> 7)
            };
            *out = u8::try_from(x.clamp(0, 255)).unwrap();
        }
        result
    }
}

pub(crate) struct Texture {
    layers: Vec<Layer>,
    seed: i64,
    angle: i64,
    scale: i128,
    motion_cells: i64,
    motion_rem: i128,
    grid: i64,
}

// Low word of the reference's signed int64 texture coordinates.
fn low_i64(n: i128) -> i64 {
    let [a, b, c, d, e, f, g, h, ..] = n.to_le_bytes();
    i64::from_le_bytes([a, b, c, d, e, f, g, h])
}

impl Texture {
    // Split the translation before multiplying by 512. Even the product of
    // two signed 64-bit wire/time values fits i128, and each remainder is
    // bounded by a u64 scale. Only the final Q16 phase wraps to int64.
    pub(crate) fn new(row: &'static Value, opts: &Value, overrides: &[Rgba], t_ms: i64) -> Self {
        let scale = i128::from(
            opts["scale"]
                .as_u64()
                .or(row["scale"].as_u64())
                .unwrap()
                .max(1),
        );
        let speed = if row["flow"] == true {
            opts["motion"].as_i64().unwrap_or(0)
        } else {
            0
        };
        let t = i128::from(speed).wrapping_mul(i128::from(t_ms));
        let whole = t.div_euclid(125);
        let motion_cells = low_i64(whole.div_euclid(scale)).wrapping_mul(512);
        let motion_rem = whole
            .rem_euclid(scale)
            .wrapping_mul(512)
            .wrapping_add(t.rem_euclid(125).wrapping_mul(512) / 125);
        let amount = opts["amount"].as_u64().and_then(|n| u8::try_from(n).ok());
        let variant = opts["variant"].as_u64().and_then(|n| u8::try_from(n).ok());
        let layers = row["layers"]
            .as_array()
            .expect("registry layers")
            .iter()
            .map(|l| {
                let indices = l["idx"].as_array().expect("ramp indices");
                let mut colors = [[0; 4]; 3];
                for (dst, index) in colors.iter_mut().zip(indices) {
                    let i = usize::try_from(index.as_u64().unwrap()).unwrap();
                    *dst = overrides.get(i).copied().unwrap_or_else(|| {
                        rgba(row["colors"].get(i).expect("registry color index"))
                    });
                }
                Layer {
                    field: compile(l["f"].as_str().unwrap(), &l["P"], amount, variant),
                    ramp: l["ramp"].as_str().unwrap(),
                    colors,
                    count: indices.len(),
                    tint: l["tint"].as_i64().unwrap_or(0),
                    threshold: l["thr"].as_i64().unwrap_or(32768),
                    bands: l["k"].as_i64().unwrap_or(3),
                    alpha: l["alpha"].as_i64().unwrap_or(255),
                }
            })
            .collect();
        Self {
            layers,
            scale,
            motion_rem,
            motion_cells,
            grid: if row["layers"]
                .get(0)
                .and_then(|l| l.get("f"))
                .and_then(Value::as_str)
                == Some("T")
            {
                4
            } else {
                1
            },
            seed: i64::try_from(opts["seed"].as_u64().unwrap_or(0) & 0xffff_ffff).unwrap(),
            angle: opts["angle"]
                .as_i64()
                .or(row["angle"].as_i64())
                .unwrap_or(0),
        }
    }

    pub(crate) fn cost(&self) -> u64 {
        let grid = u64::try_from(self.grid).unwrap();
        u64::try_from(self.layers.len())
            .unwrap()
            .saturating_mul(grid.saturating_pow(2))
    }

    fn sample(&self, x: i64, y: i64) -> (Rgba, i64) {
        let (x, y) = field::rotate(x, y, self.angle);
        let u = low_i64(
            i128::from(x)
                .wrapping_sub(self.motion_rem)
                .div_euclid(self.scale),
        )
        .wrapping_sub(self.motion_cells);
        let v = low_i64(i128::from(y).div_euclid(self.scale));
        let mut layers = self.layers.iter().map(|l| {
            let sample = (l.field)(u, v, self.seed);
            (l.color(sample), sample.0)
        });
        let first = layers.next().expect("at least one registry layer");
        layers.fold(first, |(mut base, field), (top, v)| {
            let alpha = i64::from(top[3]);
            let blend = |a: i64, b: i64| {
                a.wrapping_mul(alpha)
                    .wrapping_add(b.wrapping_mul(255i64.wrapping_sub(alpha)))
                    .wrapping_add(127)
                    / 255
            };
            for (i, (b, t)) in base.iter_mut().zip(top).enumerate() {
                let val = i64::from(*b);
                *b = u8::try_from(if i == 3 {
                    val.wrapping_add(alpha.wrapping_mul(255i64.wrapping_sub(val)) / 255)
                } else {
                    blend(i64::from(t), val)
                })
                .unwrap();
            }
            (base, blend(v, field))
        })
    }

    #[cfg(test)]
    pub(crate) fn pixel(&self, x: i32, y: i32) -> (Rgba, u16) {
        self.pixel_at(x, y, |x, y| (x, y))
    }

    // Canvas pixel indices are i32. T samples use the 16 subpixel centres,
    // and resolve both straight RGBA and the scalar tint/mask field half up.
    pub(crate) fn pixel_at(&self, x: i32, y: i32, transform: impl Fn(i64, i64) -> (i64, i64)) -> (Rgba, u16) {
        let sample = |x, y| { let (u, v) = transform(x, y); self.sample(u, v) };
        let half_step = if self.grid == 1 { Q / 2 } else { Q / 8 };
        let centre = |p: i32, i: i64| {
            i64::from(p)
                .wrapping_mul(Q)
                .wrapping_add(i.wrapping_mul(2).wrapping_add(1).wrapping_mul(half_step))
        };
        if self.grid == 1 {
            let (rgba, field) = sample(centre(x, 0), centre(y, 0));
            return (rgba, u16::try_from(field).unwrap());
        }
        let mut sum = [0i64; 4];
        let mut field = 0i64;
        for j in 0..4 {
            for i in 0..4 {
                let (rgba, f) = sample(centre(x, i), centre(y, j));
                for (s, c) in sum.iter_mut().zip(rgba) {
                    *s = (*s).wrapping_add(i64::from(c));
                }
                field = field.wrapping_add(f);
            }
        }
        (
            sum.map(|n| u8::try_from(n.wrapping_add(8) / 16).unwrap()),
            u16::try_from(field.wrapping_add(8) / 16).unwrap(),
        )
    }
}

#[cfg(test)]
mod tests;
