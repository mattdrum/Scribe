//! Resolve texture paints while staging a path, so nested interpreters share
//! one evaluation allowance and final SVG serialization does no field work.
use super::*;
use crate::casts::f64_i64;
use crate::texture::{self, Rgba, Texture, LIMIT_NOTE};

// Symbol and pattern bodies outlive the current exec call. Keep the source
// identity of a TEXTURE when copying a body, so replaying a definition costs
// one wire op even if the owner redefines the symbol on every iteration.
pub(super) fn op_key(op: &Value) -> usize {
    let tag = if op[0] == "PFX" {
        op.as_array()
            .and_then(|a| a.last())
            .and_then(|v| v.get("source"))
    } else {
        op.get(4)
    };
    tag.and_then(Value::as_u64)
        .and_then(|n| usize::try_from(n).ok())
        .unwrap_or_else(|| std::ptr::from_ref(op) as usize)
}
pub(super) fn copy_body(ops: &[Value]) -> Arc<[Value]> {
    fn tag_copy(src: &[Value], dst: &mut [Value]) {
        for (op, copy) in src.iter().zip(dst) {
            let child = match op.get(0).and_then(Value::as_str) {
                Some("TEXTURE") => {
                    if let Some(args) = copy.as_array_mut().filter(|a| a.len() == 4) {
                        args.push(json!(op_key(op)));
                    }
                    continue;
                }
                Some("PFX") => {
                    if let Some(a) = copy
                        .as_array_mut()
                        .filter(|a| a.last().is_some_and(|v| !v.is_object()))
                    {
                        a.push(json!({"source":op_key(op)}));
                    }
                    continue;
                }
                Some("SYMDEF") => 2,
                Some("PATTERN") => 4,
                Some("REPEAT") => 5,
                _ => continue,
            };
            if let (Some(src), Some(dst)) = (
                op.get(child).and_then(Value::as_array),
                copy.get_mut(child).and_then(Value::as_array_mut),
            ) {
                tag_copy(src, dst);
            }
        }
    }
    let mut copy: Arc<[Value]> = Arc::from(ops);
    tag_copy(ops, Arc::get_mut(&mut copy).expect("fresh operation slice"));
    copy
}

pub(super) struct TextureBudget {
    remaining: u64,
    time_ms: i64,
    pub(super) ops: HashSet<usize>,
    pub(super) pfx_ops: HashSet<usize>,
    pub(super) paint_pixels: u64,
    slots: HashSet<u64>,
    moving: HashSet<u64>,
}
impl TextureBudget {
    pub(super) fn new(time: f64) -> Self {
        Self {
            remaining: 8_000_000,
            pfx_ops: HashSet::new(),
            paint_pixels: 4 * 1024 * 1024,
            time_ms: f64_i64((time * 1000.0).round_ties_even()),
            ops: HashSet::new(),
            slots: HashSet::new(),
            moving: HashSet::new(),
        }
    }
}

#[derive(Clone, Copy)]
pub(super) struct Bounds {
    left: f64,
    top: f64,
    right: f64,
    bottom: f64,
}
impl Bounds {
    pub(super) fn path(segs: &[Seg], pad: f64) -> Self {
        let mut b = Self {
            left: f64::INFINITY,
            top: f64::INFINITY,
            right: f64::NEG_INFINITY,
            bottom: f64::NEG_INFINITY,
        };
        let mut include = |p: Pt| {
            b.left = b.left.min(p.0);
            b.right = b.right.max(p.0);
            b.top = b.top.min(p.1);
            b.bottom = b.bottom.max(p.1);
        };
        for seg in segs {
            match *seg {
                Seg::M(p) | Seg::L(p) => include(p),
                Seg::Q(a, b) => {
                    include(a);
                    include(b);
                }
                Seg::C(a, b, c) => {
                    include(a);
                    include(b);
                    include(c);
                }
                Seg::Z => {}
            }
        }
        Self {
            left: b.left - pad,
            top: b.top - pad,
            right: b.right + pad,
            bottom: b.bottom + pad,
        }
    }
    pub(super) fn clipped(self, clip: Option<&Clip>) -> Self {
        let Some(clip) = clip else { return self };
        let b = clip.bounds;
        Self {
            left: self.left.max(b.left),
            right: self.right.min(b.right),
            top: self.top.max(b.top),
            bottom: self.bottom.min(b.bottom),
        }
    }
}

type Color = (u8, u8, u8, u8);
fn modulate((r, g, b, a): Color, mode: u64, v: u16) -> Color {
    let mul = |c| u8::try_from(u32::from(c).saturating_mul(u32::from(v)) / 65535).unwrap();
    if mode == 1 {
        (mul(r), mul(g), mul(b), a)
    } else {
        (r, g, b, mul(a))
    }
}

// Cairo modulates its premultiplied paint surface. Convert back to straight
// RGBA only at the PNG boundary, retaining the exact premultiplied bytes.
fn modulate_pixel((r, g, b, a): Color, mode: u64, field: u16) -> Rgba {
    let scale = |c: u32| c.saturating_mul(u32::from(field)) / 65535;
    let a = u32::from(a);
    let output_alpha = if mode == 2 { scale(a) } else { a };
    let channel = |c| {
        let straight = scale(u32::from(c))
            .saturating_mul(255)
            .saturating_add(output_alpha / 2)
            .checked_div(output_alpha)
            .unwrap_or(0);
        u8::try_from(straight.min(255)).unwrap()
    };
    [
        channel(r),
        channel(g),
        channel(b),
        u8::try_from(output_alpha).unwrap(),
    ]
}

fn fallback(base: Option<Paint>, mode: u64, row: &Value, alpha: f64) -> Paint {
    let field = u16::try_from(row["avg_v"].as_u64().unwrap()).unwrap();
    match base {
        Some(Paint::Solid(r, g, b, a)) => {
            let (r, g, b, a) = modulate((r, g, b, a), mode, field);
            Paint::Solid(r, g, b, a)
        }
        Some(mut grad @ (Paint::Lin { .. } | Paint::Rad { .. })) => {
            if let Paint::Lin { stops, .. } | Paint::Rad { stops, .. } = &mut grad {
                for (_, color) in stops {
                    *color = modulate(*color, mode, field);
                }
            }
            grad
        }
        _ => solid(texture::rgba(&row["avg_rgba"]), alpha),
    }
}
fn solid([r, g, b, a]: Rgba, alpha: f64) -> Paint {
    Paint::Solid(r, g, b, f64_u8((f64::from(a) * alpha / 255.0).round()))
}

fn premultiply(r: f64, g: f64, b: f64, a: f64) -> Color {
    let channel = |c: f64| f64_u8((c * a / 255.0).round());
    (channel(r), channel(g), channel(b), f64_u8(a.round()))
}
fn base_at(p: &Paint, x: f64, y: f64) -> Color {
    let solid = |(r, g, b, a): Color| premultiply(r.into(), g.into(), b.into(), a.into());
    let (t, stops) = match p {
        Paint::Solid(r, g, b, a) => return solid((*r, *g, *b, *a)),
        Paint::Lin { a, b, stops } => {
            let (dx, dy) = (b.0 - a.0, b.1 - a.1);
            let denom = dx * dx + dy * dy;
            (
                if denom == 0.0 {
                    1.0
                } else {
                    ((x - a.0) * dx + (y - a.1) * dy) / denom
                },
                stops,
            )
        }
        Paint::Rad { c, r, stops } => ((x - c.0).hypot(y - c.1) / r.max(0.01), stops),
        _ => unreachable!("base must be solid or gradient"),
    };
    let at = stops.partition_point(|(o, _)| *o <= t);
    let Some(&(hi, b)) = stops.get(at) else {
        return stops.last().map_or((0, 0, 0, 0), |s| solid(s.1));
    };
    let Some(&(lo, a)) = at.checked_sub(1).and_then(|i| stops.get(i)) else {
        return solid(b);
    };
    let t = (t - lo) / (hi - lo);
    let lerp = |a, b| f64::from(a) + (f64::from(b) - f64::from(a)) * t;
    premultiply(
        lerp(a.0, b.0),
        lerp(a.1, b.1),
        lerp(a.2, b.2),
        lerp(a.3, b.3),
    )
}

impl Interp {
    pub(super) fn define_texture(&mut self, op: &Value) {
        let slot = nu(&op[1]);
        let key = op_key(op);
        let mut budget = self.texture_budget.borrow_mut();
        if budget.ops.len() < 64 {
            budget.ops.insert(key);
        }
        let admitted =
            budget.ops.contains(&key) && (budget.slots.contains(&slot) || budget.slots.len() < 32);
        if admitted {
            budget.slots.insert(slot);
        }
        drop(budget);
        if !admitted {
            self.note_once(LIMIT_NOTE);
        }
        self.set_slot(
            slot,
            Slot::Texture {
                preset: nu(&op[2]),
                opts: Arc::new(op[3].clone()),
                admitted,
            },
        );
    }

    pub(super) fn paint_bounds(&self, segs: &[Seg], pad: f64) -> (i32, i32, i32, i32) {
        let bounds = Bounds::path(segs, pad).clipped(self.st.clips.as_deref());
        let left = f64_i32(bounds.left.floor().max(0.0));
        let top = f64_i32(bounds.top.floor().max(0.0));
        let right = f64_i32(bounds.right.ceil().min(self.w.ceil()));
        let bottom = f64_i32(bounds.bottom.ceil().min(self.h.ceil()));
        (left, top, right, bottom)
    }

    pub(super) fn shape_paint(&mut self, refer: u64, segs: &[Seg], pad: f64) -> Option<Paint> {
        let slot = refer.checked_sub(1)?;
        let alpha = self.st.alpha;
        let matrix = self.st.paint_matrix.unwrap_or(self.st.m);
        let pfx = self
            .st
            .pfx
            .get(&slot)
            .copied()
            .filter(|p| !p.is_identity(matrix));
        let coords = pfx.map(|p| p.coordinates(matrix));
        if let Some(paint) = self.pixel_paint(slot, alpha, pfx.is_some()) {
            return self.raster_paint(paint, coords, segs, pad);
        }
        let Some(Slot::Texture {
            preset,
            opts,
            admitted,
        }) = self.slots.get(&slot)
        else {
            if let Some(pfx) = pfx.filter(|_| {
                matches!(
                    self.slots.get(&slot),
                    Some(Slot::Pat { .. } | Slot::Lin { .. } | Slot::Rad { .. })
                )
            }) {
                return self
                    .paint(refer, IDENT, alpha)
                    .map(|p| Paint::Affine(Box::new(p), pfx.forward(matrix)));
            }
            return self.paint(refer, self.st.m, alpha);
        };
        let (preset, opts, admitted) = (*preset, Arc::clone(opts), *admitted);
        let opts = opts.as_ref();
        let colors: Vec<Rgba> = opts["colors"]
            .as_array()
            .into_iter()
            .flatten()
            .map(|p| {
                if nu(p) == 0 {
                    [0; 4]
                } else {
                    self.color_of(nu(p)).into()
                }
            })
            .collect();
        let Some(row) = texture::row(preset, opts) else {
            let avg = if colors.is_empty() {
                // Shade is theme role 11, starting at palette slot 16.
                match self.slots.get(&27) {
                    Some(Slot::C(r, g, b, a)) => [*r, *g, *b, *a],
                    _ => [128, 128, 128, 255],
                }
            } else {
                let count = u16::try_from(colors.len()).expect("one to three texture colors");
                std::array::from_fn(|i| {
                    let sum: u16 = colors
                        .iter()
                        .filter_map(|c| c.get(i))
                        .copied()
                        .map(u16::from)
                        .sum();
                    u8::try_from(sum.checked_div(count).unwrap()).unwrap()
                })
            };
            return Some(solid(avg, alpha));
        };
        let mode = opts["base"].get(0).and_then(Value::as_u64).unwrap_or(0);
        let base_ref = opts["base"].get(1).and_then(Value::as_u64).unwrap_or(0);
        let base_id = base_ref.checked_sub(1);
        let base_pfx = base_id.and_then(|s| self.st.pfx.get(&s)).copied();
        let base_slot = base_id.and_then(|s| self.slots.get(&s));
        let mut base = match base_slot {
            Some(Slot::Lin { stops, .. } | Slot::Rad { stops, .. }) => {
                if !self.spend(stops.len()) {
                    return None;
                }
                let base_matrix = if pfx.is_some() || base_pfx.is_some() {
                    IDENT
                } else {
                    self.st.m
                };
                self.paint(base_ref, base_matrix, alpha)
            }
            Some(Slot::C(..)) => self.paint(base_ref, self.st.m, alpha),
            _ => None,
        };
        let base_matrix = match (pfx, base_pfx) {
            (Some(p), Some(b)) => Some(mul(p.forward(matrix), b.forward(matrix))),
            (Some(p), None) | (None, Some(p)) => Some(p.forward(matrix)),
            _ => None,
        };
        let base_coords = base_matrix.map(paintfx::Coordinates::inverse_matrix);
        let flat = |base| {
            let paint = fallback(base, mode, row, alpha);
            match base_matrix {
                Some(m) if matches!(paint, Paint::Lin { .. } | Paint::Rad { .. }) => {
                    Paint::Affine(Box::new(paint), m)
                }
                _ => paint,
            }
        };
        let scale = opts["scale"].as_u64().or(row["scale"].as_u64()).unwrap();
        if !admitted || scale < 3 {
            return Some(flat(base));
        }
        let (left, top, right, bottom) = self.paint_bounds(segs, pad);
        if right <= left || bottom <= top {
            return Some(Paint::Solid(0, 0, 0, 0));
        }
        let w = u32::try_from(right.saturating_sub(left)).ok()?;
        let h = u32::try_from(bottom.saturating_sub(top)).ok()?;
        let mut budget = self.texture_budget.borrow_mut();
        let mut t_ms = budget.time_ms;
        if t_ms != 0 && opts["motion"].as_i64().unwrap_or(0) != 0 && row["flow"] == true {
            if budget.moving.len() < 4 {
                budget.moving.insert(slot);
            }
            if !budget.moving.contains(&slot) {
                t_ms = 0;
            }
        }
        let texture = Texture::new(row, opts, &colors, t_ms);
        let pixels = u64::from(w).saturating_mul(u64::from(h));
        let cost = pixels.saturating_mul(texture.cost());
        let Some(leftover) = budget.remaining.checked_sub(cost) else {
            budget.remaining = 0;
            drop(budget);
            self.note_once(LIMIT_NOTE);
            return Some(flat(base));
        };
        budget.remaining = leftover;
        drop(budget);
        if let Some(Paint::Lin { stops, .. } | Paint::Rad { stops, .. }) = &mut base {
            // Offsets outside ascending order clamp to the previous stop in SVG.
            let mut last = 0.0;
            for (o, _) in stops {
                *o = o.max(last);
                last = *o;
            }
        }
        let opacity = u32::from(f64_u8(alpha.round()));
        let mut bytes = Vec::with_capacity(usize::try_from(pixels.checked_mul(4)?).ok()?);
        for y in top..bottom {
            for x in left..right {
                let ([r, g, b, a], field) =
                    texture.pixel_at(x, y, |x, y| coords.map_or((x, y), |c| c.at(x, y)));
                let rgba = if let Some(base) = &base {
                    let (u, v) = if let Some(coords) = base_coords {
                        let (u, v) = coords.at(
                            (i64::from(x) << 16).wrapping_add(32768),
                            (i64::from(y) << 16).wrapping_add(32768),
                        );
                        (u as f64 / 65536.0, v as f64 / 65536.0)
                    } else {
                        (f64::from(x) + 0.5, f64::from(y) + 0.5)
                    };
                    let c = base_at(base, u, v);
                    modulate_pixel(c, mode, field)
                } else {
                    [
                        r,
                        g,
                        b,
                        u8::try_from(
                            u32::from(a).saturating_mul(opacity).saturating_add(127) / 255,
                        )
                        .unwrap(),
                    ]
                };
                bytes.extend_from_slice(&rgba);
            }
        }
        Self::png_paint(left, top, w, h, &bytes)
    }

    pub(super) fn png_paint(left: i32, top: i32, w: u32, h: u32, bytes: &[u8]) -> Option<Paint> {
        let mut png = Vec::new();
        {
            let mut enc = png::Encoder::new(&mut png, w, h);
            enc.set_color(png::ColorType::Rgba);
            enc.set_depth(png::BitDepth::Eight);
            let mut writer = enc.write_header().ok()?;
            writer.write_image_data(bytes).ok()?;
            writer.finish().ok()?;
        }
        Some(Paint::Texture {
            x: left,
            y: top,
            w,
            h,
            png: png.into(),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn copied_definitions_preserve_wire_identity() {
        let body = [json!([
            "REPEAT",
            1,
            0,
            0,
            0,
            [["TEXTURE", 16, 14, {}], ["TEXTURE", 16, 14, {}]]
        ])];
        let first = copy_body(&body);
        let second = copy_body(&first);
        let original = body[0][5].as_array().unwrap();
        for copy in [&first, &second] {
            let copied = copy[0][5].as_array().unwrap();
            for (op, copy) in original.iter().zip(copied) {
                assert_eq!(op_key(op), op_key(copy));
            }
            assert_ne!(op_key(&copied[0]), op_key(&copied[1]));
        }
    }

    #[test]
    fn gradient_base_rounds_after_premultiplication() {
        let base = Paint::Lin {
            a: Pt(0.0, 0.0),
            b: Pt(16.0, 0.0),
            stops: vec![(0.0, (16, 80, 20, 128)), (1.0, (240, 10, 100, 128))],
        };
        assert_eq!(base_at(&base, 3.5, 0.5), (33, 32, 19, 128));
        assert_eq!(
            modulate_pixel((33, 32, 19, 128), 2, 32768),
            [64, 64, 36, 64]
        );
    }

    #[test]
    fn unknown_and_subpixel_paints_preserve_their_fallbacks() {
        let mut it = Interp::new(0.0);
        it.begin_canvas(
            16.0,
            16.0,
            Some(0),
            &[
                json!(["COLOR", 27, 50, 100, 150]),
                json!(["TEXTURE",16,1,{"scale":2}]),
                json!(["TEXTURE",17,200,{"colors":[1,2]}]),
                json!(["TEXTURE", 18, 201, {}]),
            ],
        );
        for refer in [17, 18, 19] {
            it.exec(&[
                json!(["STROKE", 0]),
                json!(["FILL", refer]),
                json!(["RECT", [0, 0], 16, 16]),
            ]);
        }
        let avg = texture::rgba(&texture::row(1, &Value::Null).unwrap()["avg_rgba"]);
        for (cmd, want) in it
            .cmds
            .iter()
            .zip([avg, [127, 127, 127, 255], [50, 100, 150, 255]])
        {
            assert!(matches!(cmd.fill,Some(Paint::Solid(r,g,b,a)) if [r,g,b,a]==want));
        }
        assert_eq!(it.cmds.len(), 3);
        assert_eq!(it.texture_budget.borrow().remaining, 8_000_000);
    }

    #[test]
    fn tile_budget_is_shared_and_exhaustion_preserves_later_paint() {
        let mut it = Interp::new(0.0);
        it.begin_canvas(
            16.0,
            16.0,
            Some(0),
            &[
                json!(["TEXTURE", 16, 103, {}]),
                json!([
                    "PATTERN",
                    17,
                    8,
                    8,
                    [["STROKE", 0], ["FILL", 17], ["RECT", [0, 0], 8, 8]]
                ]),
            ],
        );
        it.texture_budget.borrow_mut().remaining = 8 * 8 * 16;
        it.exec(&[
            json!(["STROKE", 0]),
            json!(["FILL", 18]),
            json!(["RECT", [0, 0], 8, 8]),
            json!(["FILL", 17]),
            json!(["RECT", [8, 0], 8, 8]),
            json!(["RECT", [0, 8], 8, 8]),
        ]);
        let tile = &it.patterns[&17].2[0];
        assert!(matches!(tile.fill, Some(Paint::Texture { w: 8, h: 8, .. })));
        let flat = texture::rgba(&texture::row(103, &Value::Null).unwrap()["avg_rgba"]);
        for cmd in &it.cmds[1..] {
            assert!(matches!(cmd.fill,Some(Paint::Solid(r,g,b,a)) if [r,g,b,a]==flat));
        }
        assert_eq!(it.texture_budget.borrow().remaining, 0);
        assert_eq!(it.incomplete, vec![LIMIT_NOTE]);
    }
}
