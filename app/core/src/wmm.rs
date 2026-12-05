#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! World Magnetic Model 2025. The evaluation is the same spherical-harmonic recurrence
//! pygeomag uses (NOAA's geomag), checked against the official test rows.

#[path = "wmm_cof.rs"]
mod wmm_cof;

const MAXORD: usize = 12;
const SIZE: usize = MAXORD + 1;

struct Model {
    c: [[f64; SIZE]; SIZE],
    cd: [[f64; SIZE]; SIZE],
    k: [[f64; SIZE]; SIZE],
    snorm: [f64; SIZE * SIZE],
    fn_: [f64; SIZE],
    fm: [f64; SIZE],
}

fn model() -> Option<&'static Model> {
    use std::sync::OnceLock;
    static M: OnceLock<Option<Model>> = OnceLock::new();
    M.get_or_init(load).as_ref()
}

fn load() -> Option<Model> {
    let mut c = [[0.0; SIZE]; SIZE];
    let mut cd = [[0.0; SIZE]; SIZE];
    let mut k = [[0.0; SIZE]; SIZE];
    let mut snorm = [0.0; SIZE * SIZE];
    let mut fn_ = [0.0; SIZE];
    let mut fm = [0.0; SIZE];
    for &(n, m, g, h, dg, dh) in wmm_cof::COEFFS {
        let (Ok(n), Ok(m)) = (usize::try_from(n), usize::try_from(m)) else { continue };
        if n > MAXORD || m > n {
            continue;
        }
        *c.get_mut(m)?.get_mut(n)? = g;
        *cd.get_mut(m)?.get_mut(n)? = dg;
        if m != 0 {
            *c.get_mut(n)?.get_mut(m.checked_sub(1)?)? = h;
            *cd.get_mut(n)?.get_mut(m.checked_sub(1)?)? = dh;
        }
    }
    *snorm.get_mut(0)? = 1.0;
    for n in 1..=MAXORD {
        *snorm.get_mut(n)? = *snorm.get(n.checked_sub(1)?)? * (2.0 * n as f64 - 1.0) / n as f64;
        let mut j = 2.0;
        for m in 0..=n {
            // These fixed-order terms are integers no larger than 12, so
            // the products remain exact in f64.
            let (ni, mi) = (n as f64, m as f64);
            *k.get_mut(m)?.get_mut(n)? = ((ni - 1.0) * (ni - 1.0) - mi * mi) / ((2.0 * ni - 1.0) * (2.0 * ni - 3.0));
            if m > 0 {
                let flnmj = ((n as f64 - m as f64 + 1.0) * j) / (n as f64 + m as f64);
                *snorm.get_mut(n.checked_add(m.checked_mul(SIZE)?)?)? = *snorm.get(n.checked_add(m.checked_sub(1)?.checked_mul(SIZE)?)?)? * flnmj.sqrt();
                j = 1.0;
                *c.get_mut(n)?.get_mut(m.checked_sub(1)?)? *= *snorm.get(n.checked_add(m.checked_mul(SIZE)?)?)?;
                *cd.get_mut(n)?.get_mut(m.checked_sub(1)?)? *= *snorm.get(n.checked_add(m.checked_mul(SIZE)?)?)?;
            }
            *c.get_mut(m)?.get_mut(n)? *= *snorm.get(n.checked_add(m.checked_mul(SIZE)?)?)?;
            *cd.get_mut(m)?.get_mut(n)? *= *snorm.get(n.checked_add(m.checked_mul(SIZE)?)?)?;
        }
        *fn_.get_mut(n)? = n as f64 + 1.0;
        *fm.get_mut(n)? = n as f64;
    }
    *k.get_mut(1)?.get_mut(1)? = 0.0;
    Some(Model { c, cd, k, snorm, fn_, fm })
}

/// Declination (degrees, east positive), inclination, horizontal intensity, total intensity.
pub fn components(lat_deg: f64, lon_deg: f64, alt_km: f64, year: f64) -> (f64, f64, f64, f64) {
    try_components(lat_deg, lon_deg, alt_km, year).unwrap_or((f64::NAN, f64::NAN, f64::NAN, f64::NAN))
}

fn try_components(lat_deg: f64, lon_deg: f64, alt_km: f64, year: f64) -> Option<(f64, f64, f64, f64)> {
    let model = model()?;
    let mut tc = [[0.0; SIZE]; SIZE];
    let mut dp = [[0.0; SIZE]; SIZE];
    let mut sp = [0.0; SIZE];
    let mut cp = [0.0; SIZE];
    let mut pp = [0.0; SIZE];
    let mut p = model.snorm;
    *sp.get_mut(0)? = 0.0;
    *cp.get_mut(0)? = 1.0;
    *pp.get_mut(0)? = 1.0;
    let a = 6378.137;
    let b = 6356.7523142;
    let re = 6371.2;
    let a2 = a * a;
    let b2 = b * b;
    let c2 = a2 - b2;
    let a4 = a2 * a2;
    let b4 = b2 * b2;
    let c4 = a4 - b4;
    let dt = year - wmm_cof::EPOCH;
    let rlon = lon_deg.to_radians();
    let rlat = lat_deg.to_radians();
    let srlon = rlon.sin();
    let srlat = rlat.sin();
    let crlon = rlon.cos();
    let crlat = rlat.cos();
    let srlat2 = srlat * srlat;
    let crlat2 = crlat * crlat;
    *sp.get_mut(1)? = srlon;
    *cp.get_mut(1)? = crlon;
    let q = (a2 - c2 * srlat2).sqrt();
    let q1 = alt_km * q;
    let q2 = ((q1 + a2) / (q1 + b2)).powi(2);
    let ct = srlat / (q2 * crlat2 + srlat2).sqrt();
    let st = (1.0 - ct * ct).sqrt();
    let r2 = alt_km * alt_km + 2.0 * q1 + (a4 - c4 * srlat2) / (q * q);
    let r = r2.sqrt();
    let d = (a2 * crlat2 + b2 * srlat2).sqrt();
    let ca = (alt_km + d) / r;
    let sa = c2 * crlat * srlat / (r * d);
    for m in 2..=MAXORD {
        *sp.get_mut(m)? = *sp.get(1)? * *cp.get(m.checked_sub(1)?)? + *cp.get(1)? * *sp.get(m.checked_sub(1)?)?;
        *cp.get_mut(m)? = *cp.get(1)? * *cp.get(m.checked_sub(1)?)? - *sp.get(1)? * *sp.get(m.checked_sub(1)?)?;
    }
    let aor = re / r;
    let mut ar = aor * aor;
    let mut br = 0.0;
    let mut bt = 0.0;
    let mut bp = 0.0;
    let mut bpp = 0.0;
    for n in 1..=MAXORD {
        ar *= aor;
        for m in 0..=n {
            if n == m {
                *p.get_mut(n.checked_add(m.checked_mul(SIZE)?)?)? = st * *p.get(n.checked_sub(1)?.checked_add(m.checked_sub(1)?.checked_mul(SIZE)?)?)?;
                *dp.get_mut(m)?.get_mut(n)? = st * *dp.get(m.checked_sub(1)?)?.get(n.checked_sub(1)?)? + ct * *p.get(n.checked_sub(1)?.checked_add(m.checked_sub(1)?.checked_mul(SIZE)?)?)?;
            } else if n == 1 && m == 0 {
                *p.get_mut(n.checked_add(m.checked_mul(SIZE)?)?)? = ct * *p.get(n.checked_sub(1)?.checked_add(m.checked_mul(SIZE)?)?)?;
                *dp.get_mut(m)?.get_mut(n)? = ct * *dp.get(m)?.get(n.checked_sub(1)?)? - st * *p.get(n.checked_sub(1)?.checked_add(m.checked_mul(SIZE)?)?)?;
            } else if n > 1 && n != m {
                if m > n.saturating_sub(2) {
                    *p.get_mut(n.checked_sub(2)?.checked_add(m.checked_mul(SIZE)?)?)? = 0.0;
                    *dp.get_mut(m)?.get_mut(n.checked_sub(2)?)? = 0.0;
                }
                *p.get_mut(n.checked_add(m.checked_mul(SIZE)?)?)? = ct * *p.get(n.checked_sub(1)?.checked_add(m.checked_mul(SIZE)?)?)? - *model.k.get(m)?.get(n)? * *p.get(n.checked_sub(2)?.checked_add(m.checked_mul(SIZE)?)?)?;
                *dp.get_mut(m)?.get_mut(n)? = ct * *dp.get(m)?.get(n.checked_sub(1)?)? - st * *p.get(n.checked_sub(1)?.checked_add(m.checked_mul(SIZE)?)?)? - *model.k.get(m)?.get(n)? * *dp.get(m)?.get(n.checked_sub(2)?)?;
            }
            *tc.get_mut(m)?.get_mut(n)? = *model.c.get(m)?.get(n)? + dt * *model.cd.get(m)?.get(n)?;
            if m != 0 {
                *tc.get_mut(n)?.get_mut(m.checked_sub(1)?)? = *model.c.get(n)?.get(m.checked_sub(1)?)? + dt * *model.cd.get(n)?.get(m.checked_sub(1)?)?;
            }
            let par = ar * *p.get(n.checked_add(m.checked_mul(SIZE)?)?)?;
            let (temp1, temp2) = if m == 0 {
                (*tc.get(m)?.get(n)? * *cp.get(m)?, *tc.get(m)?.get(n)? * *sp.get(m)?)
            } else {
                (*tc.get(m)?.get(n)? * *cp.get(m)? + *tc.get(n)?.get(m.checked_sub(1)?)? * *sp.get(m)?, *tc.get(m)?.get(n)? * *sp.get(m)? - *tc.get(n)?.get(m.checked_sub(1)?)? * *cp.get(m)?)
            };
            bt -= ar * temp1 * *dp.get(m)?.get(n)?;
            bp += *model.fm.get(m)? * temp2 * par;
            br += *model.fn_.get(n)? * temp1 * par;
            if st == 0.0 && m == 1 {
                if n == 1 {
                    *pp.get_mut(n)? = *pp.get(n.checked_sub(1)?)?;
                } else {
                    *pp.get_mut(n)? = ct * *pp.get(n.checked_sub(1)?)? - *model.k.get(m)?.get(n)? * *pp.get(n.checked_sub(2)?)?;
                }
                bpp += *model.fm.get(m)? * temp2 * ar * *pp.get(n)?;
            }
        }
    }
    if st == 0.0 {
        bp = bpp;
    } else {
        bp /= st;
    }
    let bx = -bt * ca - br * sa;
    let by = bp;
    let bz = bt * sa - br * ca;
    let bh = (bx * bx + by * by).sqrt();
    let bf = (bh * bh + bz * bz).sqrt();
    let decl = by.atan2(bx).to_degrees();
    let incl = bz.atan2(bh).to_degrees();
    Some((decl, incl, bh, bf))
}

pub fn declination(lat: f64, lon: f64, year: f64) -> f64 {
    components(lat, lon, 0.0, year).0
}

/// Change in declination, degrees per year, from a half-year step either side.
pub fn annual_change(lat: f64, lon: f64, year: f64) -> f64 {
    let d2 = declination(lat, lon, year + 0.5);
    let d1 = declination(lat, lon, year - 0.5);
    (d2 - d1 + 540.0).rem_euclid(360.0) - 180.0
}

pub fn utm_convergence(lat: f64, lon: f64) -> f64 {
    let zone = crate::casts::f64_i32(((lon + 180.0) / 6.0).floor()).saturating_add(1);
    let lon0 = zone.saturating_sub(1) as f64 * 6.0 - 180.0 + 3.0;
    ((lon - lon0).to_radians().tan() * lat.to_radians().sin()).atan().to_degrees()
}

pub fn fmt_decl(d: f64) -> String {
    format!("{:.1}° {}", d.abs(), if d >= 0.0 { "E" } else { "W" })
}

/// Decimal year for a civil date.
pub fn decimal_year(year: i32, month: u32, day: u32) -> f64 {
    const MONTH_START: [u32; 12] = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
    let month_idx = usize::try_from(month.clamp(1, 12).saturating_sub(1)).unwrap_or_default();
    let yday = MONTH_START.get(month_idx).copied().unwrap_or_default()
        .saturating_add(day.max(1).saturating_sub(1));
    let leap = month > 2 && (year.rem_euclid(4) == 0 &&
        (year.rem_euclid(100) != 0 || year.rem_euclid(400) == 0));
    let doy = yday.saturating_add(u32::from(leap));
    let len = if year.rem_euclid(4) == 0 && (year.rem_euclid(100) != 0 || year.rem_euclid(400) == 0) { 366.0 } else { 365.0 };
    year as f64 + doy as f64 / len
}

/// Days since 2025-01-01 to a decimal year (the MOPT / MDECL date field).
pub fn year_from_days(days: i64) -> f64 {
    // 2025-01-01 plus `days`. Enough for the model window.
    let mut y = 2025i32;
    let mut left = days;
    loop {
        let len = if y.rem_euclid(4) == 0 { 366 } else { 365 };
        if left < len {
            return y as f64 + left as f64 / len as f64;
        }
        left = left.saturating_sub(len);
        y = y.saturating_add(1);
        if y > 2100 {
            return y as f64;
        }
    }
}
