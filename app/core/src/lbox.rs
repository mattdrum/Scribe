//! LBOX label boxes (docs/adr/proposed-label-box.md). Alpha carrier: XOP extension 70.
//! The 0.2 native code 0xD1 is not decoded here (in the alpha grammar 0xD1 is IMAGE).

pub const EXT_ID: u64 = 70;
const LIMIT: i64 = 32767;

#[derive(Clone, Debug, Default, PartialEq)]
pub struct LBox {
    pub shape: u8,
    pub ink: bool,
    pub once: Option<u64>,
    pub pointer: u8,
    pub target: Option<(i64, i64)>,
    pub pad: Option<(u8, u8)>,
    pub radius: Option<u64>,
    pub minw: Option<u64>,
    pub icon: Option<u64>,
    pub anchor: u8,
    pub offset: Option<(i64, i64)>,
    pub nosym: bool,
    pub inkpaint: Option<u64>,
}

impl LBox {
    pub fn active(&self) -> bool {
        self.shape != 0
    }
}

struct R<'a> {
    b: &'a [u8],
    p: usize,
}

impl R<'_> {
    fn u8(&mut self) -> Option<u8> {
        let v = *self.b.get(self.p)?;
        self.p = self.p.saturating_add(1);
        Some(v)
    }
    fn u(&mut self) -> Option<u64> {
        let mut v: u64 = 0;
        for sh in (0..64).step_by(7) {
            let x = self.u8()?;
            if sh == 63 && x & 0xFE != 0 {
                return None;
            }
            v |= u64::from(x & 0x7F) << sh;
            if x & 0x80 == 0 {
                return Some(v);
            }
        }
        None
    }
    fn s(&mut self) -> Option<i64> {
        let u = self.u()?;
        let m = i64::try_from(u >> 1).ok()?;
        Some(if u & 1 != 0 { m.wrapping_neg().wrapping_sub(1) } else { m })
    }
}

fn clamp(v: u64) -> u64 {
    v.min(LIMIT as u64)
}

/// None: the op is ignored whole (truncated known fields, n outside 1..=16).
pub fn decode(data: &[u8]) -> Option<LBox> {
    let mut r = R { b: data, p: 0 };
    let head = r.u8()?;
    let mut opts = 0u8;
    let mut opts2 = 0u8;
    if head & 64 != 0 {
        opts = r.u8()?;
        if opts & 128 != 0 {
            opts2 = r.u8()?;
        }
    }
    let mut b = LBox { shape: head & 15, ink: head & 16 != 0, ..Default::default() };
    if head & 32 != 0 {
        let n = r.u()?;
        if !(1..=16).contains(&n) {
            return None;
        }
        b.once = Some(n);
    }
    if opts & 8 != 0 {
        let p = r.u8()?;
        b.pad = Some((p >> 4, p & 15));
    }
    if opts & 16 != 0 {
        b.radius = Some(clamp(r.u()?));
    }
    if opts & 32 != 0 {
        b.minw = Some(clamp(r.u()?));
    }
    if opts & 64 != 0 {
        b.icon = Some(r.u()?);
    }
    let mut target_announced = false;
    if opts & 4 != 0 {
        target_announced = true;
        let t = (r.s()?, r.s()?);
        if t.0.abs() <= LIMIT && t.1.abs() <= LIMIT {
            b.target = Some(t);
        }
    }
    b.pointer = if target_announced && b.target.is_none() { 0 } else { opts & 3 };
    let anchor = opts2 & 15;
    b.anchor = if anchor <= 9 { anchor } else { 0 };
    b.nosym = opts2 & 32 != 0;
    if opts2 & 16 != 0 {
        let o = (r.s()?, r.s()?);
        b.offset = Some((o.0.clamp(-LIMIT, LIMIT), o.1.clamp(-LIMIT, LIMIT)));
    }
    if opts2 & 64 != 0 {
        b.inkpaint = Some(r.u()?);
    }
    Some(b)
}

// ------------------------------------------------------------------ geometry (ADR section 6)
use crate::geom::{Pt, Seg};

#[derive(Clone, Debug)]
pub struct Geo {
    pub shape: u8,
    pub layout: (f64, f64, f64, f64),
    pub tip: f64,
    pub tipdir: f64,
    pub ell: (f64, f64, f64, f64),
    pub icon: Option<(f64, f64, f64, u64)>,
    pub box_: (f64, f64, f64, f64),
}

/// Extent of one run: (x0, top, x1, bottom). Baseline follows TALIGN.
pub fn text_extent(x: f64, y: f64, width: f64, size: f64, talign: u8) -> (f64, f64, f64, f64) {
    let ha = talign & 3;
    let va = (talign >> 2) & 3;
    let x0 = x - if ha == 1 { width / 2.0 } else if ha == 2 { width } else { 0.0 };
    let base = y + if va == 1 { size / 2.0 } else if va == 2 { size } else { 0.0 };
    (x0, base - size, x0 + width, base)
}

/// runs: (x0, top, x1, bottom, size, talign); the first gives s and alignment.
pub fn layout(runs: &[(f64, f64, f64, f64, f64, u8)], box_: &LBox, tag_dir: f64) -> Geo {
    let Some(first) = runs.first() else { return Geo { shape: 0, layout: (0.0, 0.0, 0.0, 0.0), tip: 0.0, tipdir: 1.0, ell: (0.0, 0.0, 0.0, 0.0), icon: None, box_: (0.0, 0.0, 0.0, 0.0) } };
    let s = first.4;
    let ha = first.5 & 3;
    let ax = if ha == 0 { 0.0 } else if ha == 1 { 0.5 } else { 1.0 };
    let mut tx0 = f64::INFINITY;
    let mut ty0 = f64::INFINITY;
    let mut tx1 = f64::NEG_INFINITY;
    let mut ty1 = f64::NEG_INFINITY;
    for r in runs {
        tx0 = tx0.min(r.0);
        ty0 = ty0.min(r.1);
        tx1 = tx1.max(r.2);
        ty1 = ty1.max(r.3);
    }
    let (nx, ny) = box_.pad.unwrap_or((4, 3));
    let (px, py) = (f64::from(nx) / 10.0 * s, f64::from(ny) / 10.0 * s);
    let (mut x0, mut y0, mut x1, y1) = (tx0 - px, ty0 - py, tx1 + px, ty1 + py);
    let trailing = box_.icon.is_some_and(|i| i & 1 != 0);
    if box_.icon.is_some() {
        if trailing { x1 += 1.5 * s } else { x0 -= 1.5 * s }
    }
    let h = y1 - y0;
    let shape = if box_.shape <= 6 { box_.shape } else { 1 };
    if shape == 3 {
        x0 -= h / 8.0;
        x1 += h / 8.0;
    }
    let tip = if shape == 6 { h / 2.0 } else { 0.0 };
    if let Some(mw) = box_.minw {
        let mw = mw as f64;
        let total = (x1 - x0) + tip;
        if total < mw {
            let extra = mw - total;
            x0 -= extra * ax;
            x1 += extra * (1.0 - ax);
        }
    }
    let mut g = Geo { shape, layout: (x0, y0, x1, y1), tip, tipdir: tag_dir, ell: (0.0, 0.0, 0.0, 0.0), icon: None, box_: (x0, y0, x1, y1) };
    if shape == 4 || shape == 5 {
        let (cx, cy) = ((x0 + x1) / 2.0, (y0 + y1) / 2.0);
        let (mut a, mut b) = (std::f64::consts::SQRT_2 * (x1 - x0) / 2.0, std::f64::consts::SQRT_2 * (y1 - y0) / 2.0);
        if shape == 5 {
            a = a.max(b);
            b = a;
        }
        g.ell = (cx, cy, a, b);
        x0 = cx - a; y0 = cy - b; x1 = cx + a;
        g.layout = (x0, y0, x1, cy + b);
    }
    let yy1 = g.layout.3;
    let yy0 = g.layout.1;
    let (mut bx0, mut bx1) = (x0, x1);
    if tip != 0.0 {
        if tag_dir > 0.0 { bx1 += tip } else { bx0 -= tip }
    }
    g.box_ = (bx0, yy0, bx1, yy1);
    if let Some(ic) = box_.icon {
        let icx = if trailing { x1 - px - 0.6 * s } else { x0 + px + 0.6 * s };
        g.icon = Some((icx, (yy0 + yy1) / 2.0, 1.2 * s, ic >> 1));
    }
    g
}

fn arc(cx: f64, cy: f64, r: f64, a0: f64, a1: f64) -> Seg {
    let d = a1 - a0;
    let k = 4.0 / 3.0 * (d / 4.0).tan();
    let c1 = Pt(cx + r * a0.cos() - k * r * a0.sin(), cy + r * a0.sin() + k * r * a0.cos());
    let c2 = Pt(cx + r * a1.cos() + k * r * a1.sin(), cy + r * a1.sin() - k * r * a1.cos());
    Seg::C(c1, c2, Pt(cx + r * a1.cos(), cy + r * a1.sin()))
}

pub fn outline(g: &Geo, box_: &LBox) -> Option<Vec<Seg>> {
    let shape = g.shape;
    let (x0, y0, x1, y1) = g.layout;
    if shape == 0 {
        return None;
    }
    if shape == 4 || shape == 5 {
        let (cx, cy, a, b) = g.ell;
        let (kx, ky) = (a * 0.5522847498307936, b * 0.5522847498307936);
        return Some(vec![
            Seg::M(Pt(cx + a, cy)),
            Seg::C(Pt(cx + a, cy + ky), Pt(cx + kx, cy + b), Pt(cx, cy + b)),
            Seg::C(Pt(cx - kx, cy + b), Pt(cx - a, cy + ky), Pt(cx - a, cy)),
            Seg::C(Pt(cx - a, cy - ky), Pt(cx - kx, cy - b), Pt(cx, cy - b)),
            Seg::C(Pt(cx + kx, cy - b), Pt(cx + a, cy - ky), Pt(cx + a, cy)),
            Seg::Z,
        ]);
    }
    let h = y1 - y0;
    let r = if shape == 2 {
        box_.radius.map_or(0.25 * h, |v| v as f64)
    } else if shape == 3 {
        h / 2.0
    } else {
        0.0
    };
    let r = r.max(0.0).min((x1 - x0) / 2.0).min(h / 2.0);
    let tip = g.tip;
    let d = g.tipdir;
    let cy = (y0 + y1) / 2.0;
    let hp = std::f64::consts::FRAC_PI_2;
    if r <= 0.0 {
        if tip != 0.0 && d > 0.0 {
            return Some(vec![Seg::M(Pt(x0, y0)), Seg::L(Pt(x1, y0)), Seg::L(Pt(x1 + tip, cy)), Seg::L(Pt(x1, y1)), Seg::L(Pt(x0, y1)), Seg::Z]);
        }
        if tip != 0.0 {
            return Some(vec![Seg::M(Pt(x1, y0)), Seg::L(Pt(x0, y0)), Seg::L(Pt(x0 - tip, cy)), Seg::L(Pt(x0, y1)), Seg::L(Pt(x1, y1)), Seg::Z]);
        }
        return Some(vec![Seg::M(Pt(x0, y0)), Seg::L(Pt(x1, y0)), Seg::L(Pt(x1, y1)), Seg::L(Pt(x0, y1)), Seg::Z]);
    }
    let mut s = vec![Seg::M(Pt(x0 + r, y0)), Seg::L(Pt(x1 - r, y0)), arc(x1 - r, y0 + r, r, -hp, 0.0)];
    if tip != 0.0 && d > 0.0 {
        s.extend([Seg::L(Pt(x1, cy)), Seg::L(Pt(x1 + tip, cy)), Seg::L(Pt(x1, cy)), Seg::L(Pt(x1, y1 - r))]);
    } else {
        s.push(Seg::L(Pt(x1, y1 - r)));
    }
    s.push(arc(x1 - r, y1 - r, r, 0.0, hp));
    s.push(Seg::L(Pt(x0 + r, y1)));
    s.push(arc(x0 + r, y1 - r, r, hp, 2.0 * hp));
    if tip != 0.0 && d < 0.0 {
        s.extend([Seg::L(Pt(x0, cy)), Seg::L(Pt(x0 - tip, cy)), Seg::L(Pt(x0, cy)), Seg::L(Pt(x0, y0 + r))]);
    } else {
        s.push(Seg::L(Pt(x0, y0 + r)));
    }
    s.push(arc(x0 + r, y0 + r, r, 2.0 * hp, 3.0 * hp));
    s.push(Seg::Z);
    Some(s)
}

pub enum Pointer {
    Tail(Vec<Pt>),
    Line(Vec<Pt>),
}

pub fn pointer(g: &Geo, box_: &LBox, target: Option<(f64, f64)>) -> Option<Pointer> {
    let (tx, ty) = target?;
    if box_.pointer == 0 {
        return None;
    }
    let (bx0, by0, bx1, by1) = g.box_;
    if bx0 <= tx && tx <= bx1 && by0 <= ty && ty <= by1 {
        return None;
    }
    let (w, h) = (bx1 - bx0, by1 - by0);
    let (cx, cy) = ((bx0 + bx1) / 2.0, (by0 + by1) / 2.0);
    let (dx, dy) = (tx - cx, ty - cy);
    let horiz = dx.abs() / (w / 2.0).max(1e-9) >= dy.abs() / (h / 2.0).max(1e-9);
    if box_.pointer == 1 {
        let base = 0.6 * h;
        let clear = 0.3 * h;
        if horiz {
            let ex = if dx > 0.0 { bx1 } else { bx0 };
            let (lo, hi) = (by0 + base / 2.0 + clear, by1 - base / 2.0 - clear);
            let ey = if lo > hi { cy } else { ty.clamp(lo, hi) };
            return Some(Pointer::Tail(vec![Pt(ex, ey - base / 2.0), Pt(ex, ey + base / 2.0), Pt(tx, ty)]));
        }
        let ey = if dy > 0.0 { by1 } else { by0 };
        let (lo, hi) = (bx0 + base / 2.0 + clear, bx1 - base / 2.0 - clear);
        let ex = if lo > hi { cx } else { tx.clamp(lo, hi) };
        return Some(Pointer::Tail(vec![Pt(ex - base / 2.0, ey), Pt(ex + base / 2.0, ey), Pt(tx, ty)]));
    }
    if horiz {
        let p0 = Pt(if dx > 0.0 { bx1 } else { bx0 }, cy);
        if box_.pointer == 2 {
            return Some(Pointer::Line(vec![p0, Pt(tx, ty)]));
        }
        return Some(Pointer::Line(vec![p0, Pt(tx, cy), Pt(tx, ty)]));
    }
    let p0 = Pt(cx, if dy > 0.0 { by1 } else { by0 });
    if box_.pointer == 2 {
        return Some(Pointer::Line(vec![p0, Pt(tx, ty)]));
    }
    Some(Pointer::Line(vec![p0, Pt(cx, ty), Pt(tx, ty)]))
}

pub fn ink_colour(c: (u8, u8, u8, u8)) -> Option<(u8, u8, u8)> {
    if c.3 < 128 {
        return None;
    }
    let lum = (299 * u32::from(c.0)).saturating_add(587 * u32::from(c.1)).saturating_add(114 * u32::from(c.2)) / 1000;
    Some(if lum >= 150 { (0, 0, 0) } else { (255, 255, 255) })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn h(s: &str) -> Vec<u8> {
        (0..s.len()).step_by(2).map(|i| u8::from_str_radix(&s[i..i + 2], 16).unwrap()).collect()
    }

    #[test]
    fn adr_payloads_decode() {
        let b = decode(&h("13")).unwrap();
        assert_eq!((b.shape, b.ink), (3, true));
        let b = decode(&h("6207027750")).unwrap();
        assert_eq!((b.shape, b.once, b.pointer, b.target), (2, Some(2), 3, Some((-60, 40))));
        let b = decode(&h("4340a408")).unwrap();
        assert_eq!(b.icon, Some(530 << 1));
        let b = decode(&h("538021")).unwrap();
        assert_eq!((b.anchor, b.nosym), (1, true));
        let b = decode(&h("4282103c2f")).unwrap();
        assert_eq!((b.pointer, b.offset), (2, Some((30, -24))));
    }

    #[test]
    fn malformed_payloads_are_ignored_whole() {
        assert!(decode(&[]).is_none());
        assert!(decode(&h("4218")).is_none());       // radius announced, missing
        assert!(decode(&h("2100")).is_none());       // n = 0
        assert!(decode(&h("2111")).is_none());       // n = 17
        assert!(decode(&h("13ff")).is_some());       // trailing unknown byte
    }

    #[test]
    fn auto_ink_boundaries() {
        assert_eq!(ink_colour((149, 149, 149, 255)), Some((255, 255, 255)));
        assert_eq!(ink_colour((150, 150, 150, 255)), Some((0, 0, 0)));
        assert_eq!(ink_colour((0, 0, 0, 127)), None);
    }
}
