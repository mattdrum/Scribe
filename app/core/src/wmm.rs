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

fn model() -> &'static Model {
    use std::sync::OnceLock;
    static M: OnceLock<Model> = OnceLock::new();
    M.get_or_init(load)
}

fn load() -> Model {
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
        c[m][n] = g;
        cd[m][n] = dg;
        if m != 0 {
            c[n][m - 1] = h;
            cd[n][m - 1] = dh;
        }
    }
    snorm[0] = 1.0;
    for n in 1..=MAXORD {
        snorm[n] = snorm[n - 1] * (2 * n - 1) as f64 / n as f64;
        let mut m = 0usize;
        let mut d2 = n - m + 1;
        let mut j = 2.0;
        while d2 > 0 {
            let (ni, mi) = (i32::try_from(n).expect("WMM degree is at most 12"), i32::try_from(m).expect("WMM order is at most 12"));
            k[m][n] = ((ni - 1) * (ni - 1) - mi * mi) as f64 / ((2 * ni - 1) * (2 * ni - 3)) as f64;
            if m > 0 {
                let flnmj = ((n - m + 1) as f64 * j) / (n + m) as f64;
                snorm[n + m * SIZE] = snorm[n + (m - 1) * SIZE] * flnmj.sqrt();
                j = 1.0;
                c[n][m - 1] *= snorm[n + m * SIZE];
                cd[n][m - 1] *= snorm[n + m * SIZE];
            }
            c[m][n] *= snorm[n + m * SIZE];
            cd[m][n] *= snorm[n + m * SIZE];
            d2 -= 1;
            m += 1;
        }
        fn_[n] = (n + 1) as f64;
        fm[n] = n as f64;
    }
    k[1][1] = 0.0;
    Model { c, cd, k, snorm, fn_, fm }
}

/// Declination (degrees, east positive), inclination, horizontal intensity, total intensity.
pub fn components(lat_deg: f64, lon_deg: f64, alt_km: f64, year: f64) -> (f64, f64, f64, f64) {
    let model = model();
    let mut tc = [[0.0; SIZE]; SIZE];
    let mut dp = [[0.0; SIZE]; SIZE];
    let mut sp = [0.0; SIZE];
    let mut cp = [0.0; SIZE];
    let mut pp = [0.0; SIZE];
    let mut p = model.snorm;
    sp[0] = 0.0;
    cp[0] = 1.0;
    pp[0] = 1.0;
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
    sp[1] = srlon;
    cp[1] = crlon;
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
        sp[m] = sp[1] * cp[m - 1] + cp[1] * sp[m - 1];
        cp[m] = cp[1] * cp[m - 1] - sp[1] * sp[m - 1];
    }
    let aor = re / r;
    let mut ar = aor * aor;
    let mut br = 0.0;
    let mut bt = 0.0;
    let mut bp = 0.0;
    let mut bpp = 0.0;
    for n in 1..=MAXORD {
        ar *= aor;
        let mut m = 0usize;
        let mut d4 = n + m + 1;
        while d4 > 0 {
            if n == m {
                p[n + m * SIZE] = st * p[n - 1 + (m - 1) * SIZE];
                dp[m][n] = st * dp[m - 1][n - 1] + ct * p[n - 1 + (m - 1) * SIZE];
            } else if n == 1 && m == 0 {
                p[n + m * SIZE] = ct * p[n - 1 + m * SIZE];
                dp[m][n] = ct * dp[m][n - 1] - st * p[n - 1 + m * SIZE];
            } else if n > 1 && n != m {
                if m > n - 2 {
                    p[n - 2 + m * SIZE] = 0.0;
                    dp[m][n - 2] = 0.0;
                }
                p[n + m * SIZE] = ct * p[n - 1 + m * SIZE] - model.k[m][n] * p[n - 2 + m * SIZE];
                dp[m][n] = ct * dp[m][n - 1] - st * p[n - 1 + m * SIZE] - model.k[m][n] * dp[m][n - 2];
            }
            tc[m][n] = model.c[m][n] + dt * model.cd[m][n];
            if m != 0 {
                tc[n][m - 1] = model.c[n][m - 1] + dt * model.cd[n][m - 1];
            }
            let par = ar * p[n + m * SIZE];
            let (temp1, temp2) = if m == 0 {
                (tc[m][n] * cp[m], tc[m][n] * sp[m])
            } else {
                (tc[m][n] * cp[m] + tc[n][m - 1] * sp[m], tc[m][n] * sp[m] - tc[n][m - 1] * cp[m])
            };
            bt -= ar * temp1 * dp[m][n];
            bp += model.fm[m] * temp2 * par;
            br += model.fn_[n] * temp1 * par;
            if st == 0.0 && m == 1 {
                if n == 1 {
                    pp[n] = pp[n - 1];
                } else {
                    pp[n] = ct * pp[n - 1] - model.k[m][n] * pp[n - 2];
                }
                bpp += model.fm[m] * temp2 * ar * pp[n];
            }
            d4 -= 1;
            m += 1;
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
    (decl, incl, bh, bf)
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
    let lon0 = (zone - 1) as f64 * 6.0 - 180.0 + 3.0;
    ((lon - lon0).to_radians().tan() * lat.to_radians().sin()).atan().to_degrees()
}

pub fn fmt_decl(d: f64) -> String {
    format!("{:.1}° {}", d.abs(), if d >= 0.0 { "E" } else { "W" })
}

/// Decimal year for a civil date.
pub fn decimal_year(year: i32, month: u32, day: u32) -> f64 {
    let yday = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334][usize::try_from(month.clamp(1, 12) - 1).expect("civil month index")] + day.max(1) - 1;
    let leap = month > 2 && (year % 4 == 0 && (year % 100 != 0 || year % 400 == 0));
    let doy = yday + if leap { 1 } else { 0 };
    let len = if year % 4 == 0 && (year % 100 != 0 || year % 400 == 0) { 366.0 } else { 365.0 };
    year as f64 + doy as f64 / len
}

/// Days since 2025-01-01 to a decimal year (the MOPT / MDECL date field).
pub fn year_from_days(days: i64) -> f64 {
    // 2025-01-01 plus `days`. Enough for the model window.
    let mut y = 2025i32;
    let mut left = days;
    loop {
        let len = if y % 4 == 0 { 366 } else { 365 };
        if left < len {
            return y as f64 + left as f64 / len as f64;
        }
        left -= len;
        y += 1;
        if y > 2100 {
            return y as f64;
        }
    }
}
