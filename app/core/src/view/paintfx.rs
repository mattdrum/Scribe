//! Integer sample coordinates for v02-09 paint transforms, hatch and conic.
use super::*;
use crate::casts::f64_i64;
use crate::texture::{sin, Rgba};
use std::sync::LazyLock;

const Q: i64 = 65536;
static ATAN: LazyLock<[u8; 256]> = LazyLock::new(|| {
    serde_json::from_str::<Vec<u8>>(include_str!("../../../../spec/library/atan256.json"))
        .expect("bundled atan table")
        .try_into()
        .expect("256 first-octant entries")
});

// Round signed division to nearest, ties away from zero.
fn rounded(n: i128, d: i128) -> i128 {
    let q = n.checked_div(d).unwrap_or(0);
    let rem = n.checked_rem(d).unwrap_or(0);
    if d != 0 && rem.unsigned_abs().saturating_mul(2) >= d.unsigned_abs() {
        q.saturating_add(n.signum().saturating_mul(d.signum()))
    } else {
        q
    }
}

fn narrow(n: i128) -> i64 {
    i64::try_from(n.clamp(i128::from(i64::MIN), i128::from(i64::MAX))).unwrap()
}

#[derive(Clone, Copy)]
pub(super) struct Pfx {
    ox: i64,
    oy: i64,
    angle: i64,
    sx: u64,
    sy: u64,
    anchor: bool,
}

impl Pfx {
    fn read(op: &Value) -> Self {
        let flags = nu(&op[2]);
        let mut v = op.as_array().into_iter().flatten().skip(3);
        let mut signed = |bit| {
            if flags & bit != 0 {
                v.next().and_then(Value::as_i64).unwrap_or(0)
            } else {
                0
            }
        };
        let (ox, oy, angle) = (signed(1), signed(1), signed(2));
        let sx = if flags & 4 != 0 {
            v.next().map(nu).unwrap_or(256).max(1)
        } else {
            256
        };
        let sy = if flags & 8 != 0 {
            v.next().map(nu).unwrap_or(sx).max(1)
        } else {
            sx
        };
        Self {
            ox,
            oy,
            angle,
            sx,
            sy,
            anchor: flags & 16 != 0,
        }
    }

    pub(super) fn is_identity(self, matrix: Mat) -> bool {
        self.ox == 0
            && self.oy == 0
            && self.angle & 1023 == 0
            && self.sx == 256
            && self.sy == 256
            && (!self.anchor || matrix == IDENT)
    }

    pub(super) fn forward(self, matrix: Mat) -> Mat {
        let s = sin(self.angle) as f64 / 32768.0;
        let c = sin(self.angle.wrapping_add(256)) as f64 / 32768.0;
        let (sx, sy) = (self.sx as f64 / 256.0, self.sy as f64 / 256.0);
        mul(
            if self.anchor { matrix } else { IDENT },
            [
                c * sx,
                s * sx,
                -s * sy,
                c * sy,
                self.ox as f64,
                self.oy as f64,
            ],
        )
    }

    pub(super) fn coordinates(self, matrix: Mat) -> Coordinates {
        let inv = self.anchor.then(|| {
            let [a, b, c, d, tx, ty] =
                matrix.map(|v| i128::from(f64_i64((v * 65536.0).round_ties_even())));
            let det = a.saturating_mul(d).saturating_sub(b.saturating_mul(c));
            let coef = |v: i128| narrow(rounded(v << 32, det));
            [
                coef(d),
                coef(b.saturating_neg()),
                coef(c.saturating_neg()),
                coef(a),
                narrow(tx),
                narrow(ty),
            ]
        });
        Coordinates { pfx: self, inv }
    }
}

#[derive(Clone, Copy)]
pub(super) struct Coordinates {
    pfx: Pfx,
    inv: Option<[i64; 6]>,
}

impl Coordinates {
    pub(super) fn inverse_matrix(matrix: Mat) -> Self {
        Pfx {
            ox: 0,
            oy: 0,
            angle: 0,
            sx: 256,
            sy: 256,
            anchor: true,
        }
        .coordinates(matrix)
    }

    pub(super) fn at(self, mut x: i64, mut y: i64) -> (i64, i64) {
        if let Some([a, b, c, d, tx, ty]) = self.inv {
            let u = i128::from(x).saturating_sub(tx.into());
            let v = i128::from(y).saturating_sub(ty.into());
            let coord = |a: i64, b: i64| {
                narrow(rounded(
                    u.saturating_mul(a.into())
                        .saturating_add(v.saturating_mul(b.into())),
                    Q.into(),
                ))
            };
            (x, y) = (coord(a, c), coord(b, d));
        }
        let p = self.pfx;
        let u = i128::from(x).saturating_sub(i128::from(p.ox) << 16);
        let v = i128::from(y).saturating_sub(i128::from(p.oy) << 16);
        let (x, y) = rotate_wide(u, v, p.angle);
        let scale = |n: i128, d: u64| narrow(rounded(n << 8, i128::from(d)));
        (scale(x, p.sx), scale(y, p.sy))
    }
}

fn rotate_wide(x: i128, y: i128, angle: i64) -> (i128, i128) {
    let (s, c) = (
        i128::from(sin(angle)),
        i128::from(sin(angle.wrapping_add(256))),
    );
    (
        x.saturating_mul(c).saturating_add(y.saturating_mul(s)) >> 15,
        y.saturating_mul(c).saturating_sub(x.saturating_mul(s)) >> 15,
    )
}

fn atan2(y: i128, x: i128) -> i64 {
    let (ax, ay) = (x.unsigned_abs(), y.unsigned_abs());
    let k = (ax.min(ay) << 8).checked_div(ax.max(ay)).unwrap_or(0);
    let mut t = ATAN
        .get(usize::try_from(k).unwrap())
        .map_or(128, |a| i64::from(*a));
    if ay > ax {
        t = 256i64.wrapping_sub(t);
    }
    if x < 0 {
        t = 512i64.wrapping_sub(t);
    }
    if y < 0 {
        t = t.wrapping_neg();
    }
    t & 1023
}

pub(super) enum PixelPaint {
    Hatch {
        style: u8,
        period: i128,
        width: i128,
        angle: i64,
        ink: Rgba,
        paper: Rgba,
    },
    Conic {
        cx: i128,
        cy: i128,
        start: i64,
        stops: Vec<(u8, Rgba)>,
    },
}

impl PixelPaint {
    fn at(&self, x: i64, y: i64) -> Rgba {
        match self {
            Self::Hatch {
                style,
                period,
                width,
                angle,
                ink,
                paper,
            } => {
                let (x, y) = (i128::from(x), i128::from(y));
                let (x, y) = if matches!(style, 7 | 8) {
                    rotate_wide(x, y, *angle)
                } else {
                    (x, y)
                };
                let dist = |v: i128| {
                    let m = v.checked_rem_euclid(*period).unwrap_or(0);
                    m.min(period.saturating_sub(m))
                };
                let dx = dist(x.saturating_sub(period / 2));
                let dy = dist(y.saturating_sub(period / 2));
                let line = |d: i128| d.saturating_mul(4) <= width.saturating_mul(Q.into());
                let covered = match style {
                    0 => line(dy),
                    1 => line(dx),
                    4 => line(dx.min(dy)),
                    2 | 3 | 5 => {
                        let slash = dist(x.saturating_add(y));
                        let back = dist(y.saturating_sub(x));
                        let d = match style {
                            2 => slash,
                            3 => back,
                            _ => slash.min(back),
                        };
                        d.saturating_mul(4) <= width.saturating_mul(92682)
                    }
                    6 => {
                        dx.saturating_pow(2).saturating_add(dy.saturating_pow(2))
                            <= (width.saturating_mul(Q.into()) / 2).saturating_pow(2)
                    }
                    7 => line(dist(y)),
                    8 => line(dist(x).min(dist(y))),
                    _ => false,
                };
                if covered {
                    *ink
                } else {
                    *paper
                }
            }
            Self::Conic {
                cx,
                cy,
                start,
                stops,
            } => {
                let (x, y) = (
                    i128::from(x).saturating_sub(*cx),
                    i128::from(y).saturating_sub(*cy),
                );
                let pos = if x == 0 && y == 0 {
                    0
                } else {
                    u8::try_from(
                        ((atan2(y, x).wrapping_sub(*start) & 1023)
                            .wrapping_mul(255)
                            .wrapping_add(512))
                            >> 10,
                    )
                    .unwrap()
                };
                let index = stops.partition_point(|(p, _)| *p <= pos);
                let Some(&(hi, b)) = stops.get(index) else {
                    return stops.last().map_or([0; 4], |s| s.1);
                };
                let Some(&(lo, a)) = index.checked_sub(1).and_then(|i| stops.get(i)) else {
                    return b;
                };
                let d = u32::from(hi.saturating_sub(lo));
                let t = u32::from(pos.saturating_sub(lo));
                let mut out = [0; 4];
                for ((c, a), b) in out.iter_mut().zip(a).zip(b) {
                    let n = u32::from(a)
                        .saturating_mul(d.saturating_sub(t))
                        .saturating_add(u32::from(b).saturating_mul(t));
                    *c = u8::try_from(n.saturating_add(d / 2).checked_div(d).unwrap()).unwrap();
                }
                out
            }
        }
    }
}

impl St {
    pub(super) fn concat(&mut self, m: Mat, angle: Option<i64>) {
        if angle.is_some() || self.paint_matrix.is_some() {
            let paint = angle.map_or(m, |angle| {
                let s = sin(angle) as f64 / 32768.0;
                let c = sin(angle.wrapping_add(256)) as f64 / 32768.0;
                [c, s, -s, c, m[4], m[5]]
            });
            self.paint_matrix = Some(mul(self.paint_matrix.unwrap_or(self.m), paint));
        }
        self.m = mul(self.m, m);
    }
}

impl Interp {
    pub(super) fn define_pfx(&mut self, op: &Value) {
        let key = texture_paint::op_key(op);
        let mut budget = self.texture_budget.borrow_mut();
        if budget.pfx_ops.len() < 64 {
            budget.pfx_ops.insert(key);
        }
        if !budget.pfx_ops.contains(&key) {
            drop(budget);
            self.note_once(
                "Paint transform limit exceeded. Later transforms in this chunk are skipped.",
            );
            return;
        }
        let slots = Arc::make_mut(&mut self.st.pfx);
        if nu(&op[2]) == 0 {
            slots.remove(&nu(&op[1]));
        } else {
            slots.insert(nu(&op[1]), Pfx::read(op));
        }
    }

    pub(super) fn pixel_paint(
        &self,
        slot: u64,
        alpha: f64,
        transformed: bool,
    ) -> Option<PixelPaint> {
        let color = |r| {
            let (r, g, b, a) = self.color_of(r);
            [
                r,
                g,
                b,
                f64_u8((f64::from(a) * alpha / 255.0).round_ties_even()),
            ]
        };
        Some(match self.slots.get(&slot)? {
            Slot::Hatch {
                style,
                angle,
                spacing,
                width,
                fg,
                bg,
            } if angle.is_some() || transformed => PixelPaint::Hatch {
                style: *style,
                angle: angle.unwrap_or(0),
                period: i128::from((*spacing).max(1)) << 16,
                width: (*width).into(),
                ink: color(*fg),
                paper: if *bg == 0 { [0; 4] } else { color(*bg) },
            },
            Slot::Conic {
                cx,
                cy,
                start,
                stops,
            } => {
                let mut last = 0;
                let stops = stops
                    .iter()
                    .map(|(pos, refer)| {
                        last = last.max(*pos);
                        (last, color(*refer))
                    })
                    .collect();
                PixelPaint::Conic {
                    cx: i128::from(*cx) << 16,
                    cy: i128::from(*cy) << 16,
                    start: *start,
                    stops,
                }
            }
            _ => return None,
        })
    }

    pub(super) fn raster_paint(
        &mut self,
        paint: PixelPaint,
        coords: Option<Coordinates>,
        segs: &[Seg],
        pad: f64,
    ) -> Option<Paint> {
        let (left, top, right, bottom) = self.paint_bounds(segs, pad);
        let w = u32::try_from(right.checked_sub(left)?).ok()?;
        let h = u32::try_from(bottom.checked_sub(top)?).ok()?;
        if w == 0 || h == 0 {
            return None;
        }
        let pixels = u64::from(w).saturating_mul(h.into());
        let mut budget = self.texture_budget.borrow_mut();
        let Some(remaining) = budget.paint_pixels.checked_sub(pixels) else {
            drop(budget);
            self.note_once("pattern or hatch omitted: offscreen pixel budget exceeded");
            let [r, g, b, a] = match paint {
                PixelPaint::Hatch { paper, .. } => paper,
                PixelPaint::Conic { stops, .. } => stops.first().map_or([0; 4], |s| s.1),
            };
            return Some(Paint::Solid(r, g, b, a));
        };
        budget.paint_pixels = remaining;
        drop(budget);
        let mut bytes = Vec::with_capacity(usize::try_from(pixels.checked_mul(4)?).ok()?);
        let centre = |p: i32| (i64::from(p) << 16).wrapping_add(Q / 2);
        for y in top..bottom {
            for x in left..right {
                let (x, y) = (centre(x), centre(y));
                let (x, y) = coords.map_or((x, y), |c| c.at(x, y));
                bytes.extend_from_slice(&paint.at(x, y));
            }
        }
        Self::png_paint(left, top, w, h, &bytes)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::decode::{decode, Policy};
    use crate::encode::{encode_doc, parse_hex};
    use sha2::{Digest, Sha256};

    fn vectors() -> Value {
        serde_json::from_str(include_str!("../../../../spec/vectors/paints.json")).unwrap()
    }

    #[test]
    fn table_and_octants() {
        let vectors = vectors();
        let table = include_bytes!("../../../../spec/library/atan256.json");
        assert_eq!(
            format!("{:x}", Sha256::digest(table)),
            vectors["atan256_json_sha256"]
        );
        for kat in vectors["atan2_xy_turn1024"].as_array().unwrap() {
            assert_eq!(
                atan2(
                    kat[1].as_i64().unwrap().into(),
                    kat[0].as_i64().unwrap().into()
                ),
                kat[2].as_i64().unwrap()
            );
        }
    }

    #[test]
    fn decoded_cards_match_python_pixel_hashes() {
        for case in vectors()["swatches_16x16_rgba8"].as_array().unwrap() {
            let wire = parse_hex(case["card_hex"].as_str().unwrap()).unwrap();
            let doc = decode(&wire, Policy::Reject).unwrap().value;
            assert_eq!(encode_doc(&doc).unwrap(), wire);
            let mut it = Interp::new(0.0);
            it.begin_canvas(16.0, 16.0, Some(0), doc["canvas"]["ops"].as_array().unwrap());
            it.exec(doc["chunks"][0]["ops"].as_array().unwrap());
            assert!(it.incomplete.is_empty());
            let Some(Paint::Texture {
                png, w: 16, h: 16, ..
            }) = &it.cmds.last().unwrap().fill
            else {
                panic!("expected a full swatch")
            };
            let mut reader = png::Decoder::new(std::io::Cursor::new(png))
                .read_info()
                .unwrap();
            let mut rgba = vec![0; reader.output_buffer_size()];
            reader.next_frame(&mut rgba).unwrap();
            assert_eq!(
                format!("{:x}", Sha256::digest(rgba)),
                case["rgba_sha256"],
                "{}",
                case["name"]
            );
        }
    }

    #[test]
    fn limits_keep_following_paint() {
        let mut it = Interp::new(0.0);
        let mut ops: Vec<Value> = (0..65).map(|i| json!(["PFX", 16, 2, i])).collect();
        let stops: Vec<Value> = (0..17).map(|i| json!([i, 1])).collect();
        ops.push(json!(["CONIC", 16, 0, 0, 0, stops]));
        it.begin_canvas(16.0, 16.0, Some(0), &ops);
        assert_eq!(it.st.pfx[&16].angle, 63);
        assert!(matches!(it.slots.get(&16),Some(Slot::Conic {stops,..}) if stops.len()==16));
        assert_eq!(it.incomplete.len(), 2);
        it.exec(&[json!(["FILL", 17]), json!(["RECT", [0, 0], 16, 16])]);
        assert_eq!(it.cmds.len(), 1);
    }
}
