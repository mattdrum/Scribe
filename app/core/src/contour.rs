//! SRTM contour lines for MLAYER id 5. The crop is the public-domain elevation
//! tile credited on the About page, smoothed with the same 3×3 binomial kernel.
//! Lines are marching squares at the requested interval.
#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

use crate::casts::{f64_i64, f64_usize};

struct Dem {
    rows: usize,
    cols: usize,
    lat_n: f64,
    lon_w: f64,
    step: f64,
    z: Vec<i16>,
}

fn dem() -> Option<&'static Dem> {
    use std::sync::OnceLock;
    static D: OnceLock<Option<Dem>> = OnceLock::new();
    D.get_or_init(|| {
        let b = include_bytes!("../assets/dem_crop.bin");
        let rows = usize::try_from(u32::from_le_bytes(b.get(4..8)?.try_into().ok()?)).ok()?;
        let cols = usize::try_from(u32::from_le_bytes(b.get(8..12)?.try_into().ok()?)).ok()?;
        let lat_n = f64::from_le_bytes(b.get(12..20)?.try_into().ok()?);
        let lon_w = f64::from_le_bytes(b.get(20..28)?.try_into().ok()?);
        let step = f64::from_le_bytes(b.get(28..36)?.try_into().ok()?);
        let sl = usize::from(u16::from_le_bytes(b.get(36..38)?.try_into().ok()?));
        let data = b.get(38usize.checked_add(sl)?..)?;
        let cells = rows.checked_mul(cols)?;
        if rows == 0 || cols == 0 || !step.is_finite() || step <= 0.0
            || data.len() != cells.checked_mul(2)? {
            return None;
        }
        let z = data.as_chunks::<2>().0.iter().copied().map(i16::from_le_bytes).collect();
        Some(Dem { rows, cols, lat_n, lon_w, step, z })
    }).as_ref()
}

fn at<T: Copy>(z: &[T], cols: usize, r: usize, c: usize) -> Option<T> {
    if c >= cols {
        return None;
    }
    z.get(r.checked_mul(cols)?.checked_add(c)?).copied()
}

fn covers(d: &Dem, lat_lo: f64, lat_hi: f64, lon_lo: f64, lon_hi: f64) -> bool {
    let lat_s = d.lat_n - (d.rows.saturating_sub(1)) as f64 * d.step;
    let lon_e = d.lon_w + (d.cols.saturating_sub(1)) as f64 * d.step;
    let la = (lat_hi.min(d.lat_n) - lat_lo.max(lat_s)).max(0.0);
    let lo = (lon_hi.min(lon_e) - lon_lo.max(d.lon_w)).max(0.0);
    let want = ((lat_hi - lat_lo) * (lon_hi - lon_lo)).max(1e-9);
    la * lo / want >= 0.6
}

fn smooth(z: &[f64], rows: usize, cols: usize) -> Option<Vec<f64>> {
    let get = |r: usize, c: usize| at(z, cols, r.min(rows.saturating_sub(1)), c.min(cols.saturating_sub(1)));
    let mut out = Vec::with_capacity(rows.checked_mul(cols)?);
    for r in 0..rows {
        for c in 0..cols {
            let (rp, cp) = (r.saturating_sub(1), c.saturating_sub(1));
            let (rn, cn) = (r.saturating_add(1), c.saturating_add(1));
            let s = get(rp, cp)? + 2.0 * get(rp, c)? + get(rp, cn)?
                + 2.0 * get(r, cp)? + 4.0 * get(r, c)? + 2.0 * get(r, cn)?
                + get(rn, cp)? + 2.0 * get(rn, c)? + get(rn, cn)?;
            out.push(s / 16.0);
        }
    }
    Some(out)
}

/// (level metres, polylines of (lat, lon)).
pub fn lines(lat_lo: f64, lat_hi: f64, lon_lo: f64, lon_hi: f64, interval_m: f64) -> Option<Vec<(f64, Vec<Vec<(f64, f64)>>)>> {
    let _fuel = crate::fuel::Scope::enter();
    let d = dem()?;
    let (lat_lo, lat_hi) = (lat_lo.min(lat_hi), lat_lo.max(lat_hi));
    let (lon_lo, lon_hi) = (lon_lo.min(lon_hi), lon_lo.max(lon_hi));
    if !covers(d, lat_lo, lat_hi, lon_lo, lon_hi) {
        return None;
    }
    let r0 = f64_usize(((d.lat_n - lat_hi) / d.step).floor().max(0.0));
    let r1 = f64_usize(((d.lat_n - lat_lo) / d.step).ceil()).min(d.rows.saturating_sub(1));
    let c0 = f64_usize(((lon_lo - d.lon_w) / d.step).floor().max(0.0));
    let c1 = f64_usize(((lon_hi - d.lon_w) / d.step).ceil()).min(d.cols.saturating_sub(1));
    if r1 <= r0 || c1 <= c0 {
        return Some(vec![]);
    }
    let rows = r1.checked_sub(r0)?.checked_add(1)?;
    let cols = c1.checked_sub(c0)?.checked_add(1)?;
    let cells = rows.checked_mul(cols)?;
    if !crate::fuel::charge(cells.saturating_mul(2)) { return None; }
    let mut z = Vec::with_capacity(cells);
    for r in r0..=r1 {
        for c in c0..=c1 {
            z.push(f64::from(at(&d.z, d.cols, r, c)?));
        }
    }
    let z = smooth(&z, rows, cols)?;
    let mut lo = f64::MAX;
    let mut hi = f64::MIN;
    for v in &z {
        lo = lo.min(*v);
        hi = hi.max(*v);
    }
    let interval = interval_m.max(1.0);
    let mut out = Vec::new();
    let mut k = f64_i64((lo / interval).ceil());
    while k as f64 * interval <= hi + 1e-6 {
        let level = k as f64 * interval;
        let Some(polys) = march(&z, rows, cols, level, d.lat_n - (r0 as f64) * d.step, d.lon_w + (c0 as f64) * d.step, d.step) else {
            // Retain complete prior levels when the active receive budget is drained.
            break;
        };
        if !polys.is_empty() {
            out.push((level, polys));
        }
        k = k.checked_add(1)?;
        if out.len() > 400 {
            break;
        }
    }
    Some(out)
}

fn march(z: &[f64], rows: usize, cols: usize, level: f64, lat0: f64, lon0: f64, step: f64) -> Option<Vec<Vec<(f64, f64)>>> {
    // Collect edge crossings as segments, then stitch.
    let mut segs: Vec<((f64, f64), (f64, f64))> = Vec::new();
    let row_cells = rows.saturating_sub(1);
    let col_cells = cols.saturating_sub(1);
    if !crate::fuel::charge(row_cells.checked_mul(col_cells)?) { return None; }
    let v = |r: usize, c: usize| at(z, cols, r, c);
    let pt = |r: f64, c: f64| (lat0 - r * step, lon0 + c * step);
    let lerp = |a: f64, b: f64| {
        let d = b - a;
        if d.abs() < 1e-9 { 0.5 } else { ((level - a) / d).clamp(0.0, 1.0) }
    };
    for r in 0..row_cells {
        for c in 0..col_cells {
            let (rn, cn) = (r.saturating_add(1), c.saturating_add(1));
            let z00 = v(r, c)?;
            let z10 = v(r, cn)?;
            let z11 = v(rn, cn)?;
            let z01 = v(rn, c)?;
            let mut mask = 0u8;
            if z00 >= level { mask |= 1; }
            if z10 >= level { mask |= 2; }
            if z11 >= level { mask |= 4; }
            if z01 >= level { mask |= 8; }
            if mask == 0 || mask == 15 {
                continue;
            }
            let top = pt(r as f64, c as f64 + lerp(z00, z10));
            let right = pt(r as f64 + lerp(z10, z11), c as f64 + 1.0);
            let bot = pt(r as f64 + 1.0, c as f64 + lerp(z01, z11));
            let left = pt(r as f64 + lerp(z00, z01), c as f64);
            let mut pair = |a, b| segs.push((a, b));
            match mask {
                1 | 14 => pair(left, top),
                2 | 13 => pair(top, right),
                4 | 11 => pair(right, bot),
                8 | 7 => pair(bot, left),
                3 | 12 => pair(left, right),
                6 | 9 => pair(top, bot),
                5 => { pair(left, top); pair(right, bot); }
                10 => { pair(top, right); pair(bot, left); }
                _ => {}
            }
        }
    }
    stitch(segs)
}

fn stitch(mut segs: Vec<((f64, f64), (f64, f64))>) -> Option<Vec<Vec<(f64, f64)>>> {
    let key = |p: (f64, f64)| (f64_i64((p.0 * 1e6).round()), f64_i64((p.1 * 1e6).round()));
    let mut out = Vec::new();
    while let Some((a, b)) = segs.pop() {
        let mut line = vec![a, b];
        loop {
            let end = *line.last()?;
            let ke = key(end);
            let mut found = None;
            for (i, (p, q)) in segs.iter().enumerate() {
                if !crate::fuel::charge(1) { return None; }
                if key(*p) == ke {
                    found = Some((i, *q));
                    break;
                }
                if key(*q) == ke {
                    found = Some((i, *p));
                    break;
                }
            }
            if let Some((i, nxt)) = found {
                segs.swap_remove(i);
                line.push(nxt);
            } else {
                break;
            }
        }
        if line.len() >= 2 {
            out.push(line);
        }
    }
    Some(out)
}
