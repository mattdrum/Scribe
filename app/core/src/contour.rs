//! SRTM contour lines for MLAYER id 5. The crop is the same EM86 tile the reference
//! receiver ships, smoothed with the same 3×3 binomial kernel. Lines are marching
//! squares at the requested interval.

use crate::casts::{f64_i64, f64_usize};

struct Dem {
    rows: usize,
    cols: usize,
    lat_n: f64,
    lon_w: f64,
    step: f64,
    z: Vec<i16>,
}

fn dem() -> &'static Dem {
    use std::sync::OnceLock;
    static D: OnceLock<Dem> = OnceLock::new();
    D.get_or_init(|| {
        let b = include_bytes!("../assets/dem_em86.bin");
        let rows = usize::try_from(u32::from_le_bytes(b[4..8].try_into().unwrap())).expect("bundled DEM dimension fits usize");
        let cols = usize::try_from(u32::from_le_bytes(b[8..12].try_into().unwrap())).expect("bundled DEM dimension fits usize");
        let lat_n = f64::from_le_bytes(b[12..20].try_into().unwrap());
        let lon_w = f64::from_le_bytes(b[20..28].try_into().unwrap());
        let step = f64::from_le_bytes(b[28..36].try_into().unwrap());
        let sl = u16::from_le_bytes(b[36..38].try_into().unwrap()) as usize;
        let data = &b[38 + sl..];
        let mut z = Vec::with_capacity(crate::read::cap(rows * cols));
        for i in 0..rows * cols {
            z.push(i16::from_le_bytes([data[i * 2], data[i * 2 + 1]]));
        }
        Dem { rows, cols, lat_n, lon_w, step, z }
    })
}

fn covers(d: &Dem, lat_lo: f64, lat_hi: f64, lon_lo: f64, lon_hi: f64) -> bool {
    let lat_s = d.lat_n - (d.rows - 1) as f64 * d.step;
    let lon_e = d.lon_w + (d.cols - 1) as f64 * d.step;
    let la = (lat_hi.min(d.lat_n) - lat_lo.max(lat_s)).max(0.0);
    let lo = (lon_hi.min(lon_e) - lon_lo.max(d.lon_w)).max(0.0);
    let want = ((lat_hi - lat_lo) * (lon_hi - lon_lo)).max(1e-9);
    la * lo / want >= 0.6
}

fn smooth(z: &[f64], rows: usize, cols: usize) -> Vec<f64> {
    let at = |r: usize, c: usize| z[r.min(rows - 1) * cols + c.min(cols - 1)];
    let mut o = vec![0.0; rows * cols];
    for r in 0..rows {
        for c in 0..cols {
            let (rp, cp) = (r.saturating_sub(1), c.saturating_sub(1));
            let s = at(rp, cp) + 2.0 * at(rp, c) + at(rp, c + 1)
                + 2.0 * at(r, cp) + 4.0 * at(r, c) + 2.0 * at(r, c + 1)
                + at(r + 1, cp) + 2.0 * at(r + 1, c) + at(r + 1, c + 1);
            o[r * cols + c] = s / 16.0;
        }
    }
    o
}

/// (level metres, polylines of (lat, lon)).
pub fn lines(lat_lo: f64, lat_hi: f64, lon_lo: f64, lon_hi: f64, interval_m: f64) -> Option<Vec<(f64, Vec<Vec<(f64, f64)>>)>> {
    let d = dem();
    let (lat_lo, lat_hi) = (lat_lo.min(lat_hi), lat_lo.max(lat_hi));
    let (lon_lo, lon_hi) = (lon_lo.min(lon_hi), lon_lo.max(lon_hi));
    if !covers(d, lat_lo, lat_hi, lon_lo, lon_hi) {
        return None;
    }
    let r0 = f64_usize(((d.lat_n - lat_hi) / d.step).floor().max(0.0));
    let r1 = f64_usize(((d.lat_n - lat_lo) / d.step).ceil()).min(d.rows - 1);
    let c0 = f64_usize(((lon_lo - d.lon_w) / d.step).floor().max(0.0));
    let c1 = f64_usize(((lon_hi - d.lon_w) / d.step).ceil()).min(d.cols - 1);
    if r1 <= r0 || c1 <= c0 {
        return Some(vec![]);
    }
    let rows = r1 - r0 + 1;
    let cols = c1 - c0 + 1;
    let mut z = vec![0.0; rows * cols];
    for r in 0..rows {
        for c in 0..cols {
            z[r * cols + c] = d.z[(r0 + r) * d.cols + c0 + c] as f64;
        }
    }
    let z = smooth(&z, rows, cols);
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
        let polys = march(&z, rows, cols, level, d.lat_n - (r0 as f64) * d.step, d.lon_w + (c0 as f64) * d.step, d.step);
        if !polys.is_empty() {
            out.push((level, polys));
        }
        k += 1;
        if out.len() > 400 {
            break;
        }
    }
    Some(out)
}

fn march(z: &[f64], rows: usize, cols: usize, level: f64, lat0: f64, lon0: f64, step: f64) -> Vec<Vec<(f64, f64)>> {
    // Collect edge crossings as segments, then stitch.
    let mut segs: Vec<((f64, f64), (f64, f64))> = Vec::new();
    let v = |r: usize, c: usize| z[r * cols + c];
    let pt = |r: f64, c: f64| (lat0 - r * step, lon0 + c * step);
    let lerp = |a: f64, b: f64| {
        let d = b - a;
        if d.abs() < 1e-9 { 0.5 } else { ((level - a) / d).clamp(0.0, 1.0) }
    };
    for r in 0..rows - 1 {
        for c in 0..cols - 1 {
            let z00 = v(r, c);
            let z10 = v(r, c + 1);
            let z11 = v(r + 1, c + 1);
            let z01 = v(r + 1, c);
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

fn stitch(mut segs: Vec<((f64, f64), (f64, f64))>) -> Vec<Vec<(f64, f64)>> {
    let key = |p: (f64, f64)| (f64_i64((p.0 * 1e6).round()), f64_i64((p.1 * 1e6).round()));
    let mut out = Vec::new();
    while let Some((a, b)) = segs.pop() {
        let mut line = vec![a, b];
        loop {
            let end = *line.last().unwrap();
            let ke = key(end);
            let mut found = None;
            for (i, (p, q)) in segs.iter().enumerate() {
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
    out
}
