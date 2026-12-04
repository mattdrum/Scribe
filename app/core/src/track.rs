//! SGP4 ground track. Propagation is the `sgp4` crate; the TEME to geodetic step
//! matches `records.ground_track` (IAU-82 GMST, WGS84 iteration).

use serde_json::Value;
use sgp4::{Constants, Elements, MinutesSinceEpoch};

fn ni(v: &Value) -> i64 {
    v.as_i64().unwrap_or_else(|| crate::casts::f64_i64(v.as_f64().unwrap_or(0.0)))
}
fn nu(v: &Value) -> u64 {
    v.as_u64().unwrap_or_else(|| u64::try_from(ni(v)).unwrap_or_default())
}

fn fmt_exp(m: i64, e: i64) -> String {
    let sign = if m < 0 { "-" } else { " " };
    format!("{sign}{:05}{}{}", m.abs(), if e < 0 { '-' } else { '+' }, e.abs())
}

fn checksum(line: &str) -> u32 {
    line.chars().take(68).map(|c| {
        if c.is_ascii_digit() { c.to_digit(10).unwrap() } else if c == '-' { 1 } else { 0 }
    }).sum::<u32>() % 10
}

/// Rebuild the two TLE lines the reference packs into an ORBIT record.
pub fn tle_lines(op: &Value) -> Option<(String, String, String)> {
    let a = op.as_array()?;
    if a.len() < 19 {
        return None;
    }
    let satnum = nu(&a[1]);
    let yy = nu(&a[2]);
    let day = nu(&a[3]) as f64 / 1e8;
    let inc = nu(&a[4]) as f64 / 1e4;
    let raan = nu(&a[5]) as f64 / 1e4;
    let ecc = nu(&a[6]);
    let argp = nu(&a[7]) as f64 / 1e4;
    let ma = nu(&a[8]) as f64 / 1e4;
    let mm = nu(&a[9]) as f64 / 1e8;
    let rev = nu(&a[10]);
    let ndot = ni(&a[11]);
    let ndm = ni(&a[12]);
    let nde = ni(&a[13]);
    let bm = ni(&a[14]);
    let be = ni(&a[15]);
    let elset = nu(&a[16]);
    let intl = a[17].as_str().unwrap_or("");
    let name = a[18].as_str().unwrap_or("").to_string();
    let nd = format!("{:.8}", ndot as f64 / 1e8);
    let nd = format!("{}{}", if ndot < 0 { "-" } else { " " }, nd.trim_start_matches('-').chars().skip(1).collect::<String>());
    let mut l1 = format!(
        "1 {satnum:05}U {intl:<8} {yy:02}{day:012.8} {nd} {} {} 0 {elset:4}",
        fmt_exp(ndm, nde),
        fmt_exp(bm, be)
    );
    l1.push_str(&checksum(&l1).to_string());
    let mut l2 = format!(
        "2 {satnum:05} {inc:8.4} {raan:8.4} {ecc:07} {argp:8.4} {ma:8.4} {mm:11.8}{rev:5}"
    );
    l2.push_str(&checksum(&l2).to_string());
    Some((name, l1, l2))
}

fn epoch_unix(yy: u64, day_1e8: u64) -> f64 {
    let year = if yy < 57 { 2000u64.saturating_add(yy) } else { 1900u64.saturating_add(yy) };
    let year = year.min(9999); // a damaged year must not turn into billions of loop turns
    let day = day_1e8 as f64 / 1e8;
    // 1 Jan of `year` at 00:00 UTC, plus (day - 1) days. Day 1.0 is 1 Jan 00:00.
    let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    let mut days = 0i64;
    for y in 1970..year {
        days += if y % 4 == 0 && (y % 100 != 0 || y % 400 == 0) { 366 } else { 365 };
    }
    let _ = leap;
    (days as f64 + (day - 1.0)) * 86400.0
}

/// (lat, lon) degrees along the track. Times that SGP4 rejects are skipped.
pub fn ground_track(op: &Value, start_unix_min: i64, dur_min: i64, step_s: i64) -> Vec<(f64, f64)> {
    let Some((_, l1, l2)) = tle_lines(op) else { return vec![] };
    let elements = match Elements::from_tle(None, l1.as_bytes(), l2.as_bytes()) {
        Ok(e) => e,
        Err(_) => return vec![],
    };
    let constants = match Constants::from_elements(&elements) {
        Ok(c) => c,
        Err(_) => return vec![],
    };
    let a = op.as_array().unwrap();
    let epoch = epoch_unix(nu(&a[2]), nu(&a[3]));
    let step = step_s.max(1) as f64;
    let n = crate::casts::f64_i64(dur_min as f64 * 60.0 / step).saturating_add(1).min(20_000);
    let mut out = Vec::new();
    for k in 0..n {
        let unix = start_unix_min as f64 * 60.0 + k as f64 * step;
        let minutes = (unix - epoch) / 60.0;
        let pred = match constants.propagate(MinutesSinceEpoch(minutes)) {
            Ok(p) => p,
            Err(_) => continue,
        };
        let [x, y, z] = pred.position;
        let jd = unix / 86400.0 + 2440587.5;
        let t = (jd - 2451545.0) / 36525.0;
        let gmst = (67310.54841 + (876600.0 * 3600.0 + 8640184.812866) * t + 0.093104 * t * t).rem_euclid(86400.0) / 240.0;
        let th = gmst.to_radians();
        let xe = x * th.cos() + y * th.sin();
        let ye = -x * th.sin() + y * th.cos();
        let ze = z;
        let lon = ye.atan2(xe).to_degrees();
        let a_e = 6378.137;
        let f = 1.0 / 298.257223563;
        let e2 = f * (2.0 - f);
        let p = xe.hypot(ye);
        let mut lat = (ze).atan2(p * (1.0 - e2));
        for _ in 0..5 {
            let n = a_e / (1.0 - e2 * lat.sin().powi(2)).sqrt();
            lat = (ze + e2 * n * lat.sin()).atan2(p);
        }
        out.push((lat.to_degrees(), lon));
    }
    out
}
