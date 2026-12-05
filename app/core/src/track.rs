#![deny(clippy::arithmetic_side_effects, clippy::indexing_slicing)]

//! SGP4 ground track. Propagation is the `sgp4` crate; the TEME to geodetic step
//! matches `records.ground_track` (IAU-82 GMST, WGS84 iteration).

use serde_json::Value;
use sgp4::{Constants, Elements, MinutesSinceEpoch};

#[deny(clippy::arithmetic_side_effects)]
fn fmt_exp(m: i64, e: i64) -> Option<String> {
    // TLE's assumed decimal uses five mantissa digits and one exponent digit.
    // Check the magnitude without negating a signed value.
    let (mantissa, exponent) = (m.unsigned_abs(), e.unsigned_abs());
    if mantissa > 99_999 || exponent > 9 {
        return None;
    }
    let sign = if m < 0 { "-" } else { " " };
    Some(format!("{sign}{mantissa:05}{}{exponent}", if e < 0 { '-' } else { '+' }))
}

#[deny(clippy::arithmetic_side_effects)]
fn checksum(line: &str) -> Option<u32> {
    line.chars().take(68)
        .map(|c| c.to_digit(10).unwrap_or(u32::from(c == '-')))
        .try_fold(0u32, u32::checked_add)?
        .checked_rem(10)
}

/// Rebuild the two TLE lines the reference packs into an ORBIT record.
#[deny(clippy::arithmetic_side_effects)]
pub fn tle_lines(op: &Value) -> Option<(String, String, String)> {
    let a = op.as_array()?;
    if a.len() < 19 {
        return None;
    }
    let satnum = a.get(1)?.as_u64()?;
    let yy = a.get(2)?.as_u64()?;
    let day = a.get(3)?.as_u64()? as f64 / 1e8;
    let inc = a.get(4)?.as_u64()? as f64 / 1e4;
    let raan = a.get(5)?.as_u64()? as f64 / 1e4;
    let ecc = a.get(6)?.as_u64()?;
    let argp = a.get(7)?.as_u64()? as f64 / 1e4;
    let ma = a.get(8)?.as_u64()? as f64 / 1e4;
    let mm = a.get(9)?.as_u64()? as f64 / 1e8;
    let rev = a.get(10)?.as_u64()?;
    let ndot = a.get(11)?.as_i64()?;
    let ndm = a.get(12)?.as_i64()?;
    let nde = a.get(13)?.as_i64()?;
    let bm = a.get(14)?.as_i64()?;
    let be = a.get(15)?.as_i64()?;
    let elset = a.get(16)?.as_u64()?;
    let intl = a.get(17).and_then(Value::as_str).unwrap_or("");
    let name = a.get(18).and_then(Value::as_str).unwrap_or("");
    if !intl.is_ascii() || intl.len() > 8 || ndot.unsigned_abs() > 99_999_999 {
        return None;
    }
    let sign = if ndot < 0 { '-' } else { ' ' };
    let nd = format!("{sign}.{:08}", ndot.unsigned_abs());
    let mut l1 = format!(
        "1 {satnum:05}U {intl:<8} {yy:02}{day:012.8} {nd} {} {} 0 {elset:4}",
        fmt_exp(ndm, nde)?,
        fmt_exp(bm, be)?
    );
    l1.push_str(&checksum(&l1)?.to_string());
    let mut l2 = format!(
        "2 {satnum:05} {inc:8.4} {raan:8.4} {ecc:07} {argp:8.4} {ma:8.4} {mm:11.8}{rev:5}"
    );
    if l1.len() != 69 || l2.len() != 68 {
        return None; // Formatting widths above are minimum widths, not maximums.
    }
    l2.push_str(&checksum(&l2)?.to_string());
    Some((name.to_string(), l1, l2))
}

/// Exact point count shared by the renderer's budget and the propagator.
#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn point_count(dur_min: i64, step_s: i64) -> u64 {
    let minutes = u128::try_from(dur_min).unwrap_or_default();
    let step = u128::try_from(step_s).unwrap_or_default().max(1);
    minutes.checked_mul(60)
        .and_then(|seconds| seconds.checked_div(step))
        .and_then(|intervals| intervals.checked_add(1))
        .and_then(|points| u64::try_from(points).ok())
        .unwrap_or(u64::MAX)
}

// Implementation safety budget, not a wire limit. Pinned sgp4 2.2.0
// (deep_space.rs DELTA_T) restarts its 720-minute resonance integration
// at the TLE epoch for each propagate() call. Charge a conservative
// upper bound including the last iteration, across all tracks in a view.
pub(crate) const MAX_RESONANCE_WORK: u64 = 200_000;

#[deny(clippy::arithmetic_side_effects)]
fn resonance_work(first_minutes: f64, last_minutes: f64, n: u64) -> u64 {
    let furthest = first_minutes.abs().max(last_minutes.abs());
    let per_point = crate::casts::f64_u64((furthest / 720.0).ceil()).saturating_add(1);
    n.saturating_mul(per_point)
}

/// (lat, lon) degrees along the track. Times that SGP4 rejects are skipped.
#[deny(clippy::arithmetic_side_effects)]
pub fn ground_track(op: &Value, start_unix_min: i64, dur_min: i64, step_s: i64) -> Vec<(f64, f64)> {
    let mut remaining = MAX_RESONANCE_WORK;
    ground_track_metered(op, start_unix_min, dur_min, step_s, &mut remaining).unwrap_or_default()
}

#[deny(clippy::arithmetic_side_effects)]
pub(crate) fn ground_track_metered(
    op: &Value, start_unix_min: i64, dur_min: i64, step_s: i64, remaining: &mut u64,
) -> Option<Vec<(f64, f64)>> {
    let Some((_, l1, l2)) = tle_lines(op) else { return Some(vec![]) };
    let elements = match Elements::from_tle(None, l1.as_bytes(), l2.as_bytes()) {
        Ok(e) => e,
        Err(_) => return Some(vec![]),
    };
    let constants = match Constants::from_elements(&elements) {
        Ok(c) => c,
        Err(_) => return Some(vec![]),
    };
    // Use the same validated epoch as the propagator, including TLE dates
    // before the Unix epoch. Timestamp conversion is constant-time.
    let epoch = elements.datetime.and_utc().timestamp_micros() as f64 / 1_000_000.0;
    let start = start_unix_min as f64 * 60.0;
    let step = step_s.max(1) as f64;
    let n = point_count(dur_min, step_s).min(20_000);
    if constants.initial_state().is_some() {
        let first = (start - epoch) / 60.0;
        let last = (start + n.saturating_sub(1) as f64 * step - epoch) / 60.0;
        *remaining = remaining.checked_sub(resonance_work(first, last, n))?;
    }
    Some(propagate_points(&constants, start, epoch, step, n))
}

// Post-admission drawing math (#68): sample the budgeted orbit and project
// finite SGP4 positions to lat/lon; no wire fields are parsed here.
fn propagate_points(constants: &Constants, start: f64, epoch: f64, step: f64, n: u64) -> Vec<(f64, f64)> {
    let mut out = Vec::new();
    for k in 0..n {
        let unix = start + k as f64 * step;
        let minutes = (unix - epoch) / 60.0;
        let pred = match constants.propagate(MinutesSinceEpoch(minutes)) {
            Ok(p) => p,
            Err(_) => continue,
        };
        let [x, y, z] = pred.position;
        if ![x, y, z].into_iter().all(f64::is_finite) { continue; }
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn assumed_decimal_fits_fixed_tle_columns() {
        assert_eq!(fmt_exp(31_941, -3).as_deref(), Some(" 31941-3"));
        assert_eq!(fmt_exp(-99_999, 9).as_deref(), Some("-99999+9"));
        assert_eq!(fmt_exp(100_000, 0), None);
        assert_eq!(fmt_exp(0, -10), None);
    }

    #[test]
    fn resonance_bound_includes_each_full_step_and_last_iteration() {
        assert_eq!(resonance_work(-720.0, 0.0, 100), 200);
        assert_eq!(resonance_work(-721.0, 0.0, 100), 300);
        // A full week of discrepancy for a typical 500-point pass can fit.
        assert!(resonance_work(7.0 * 1440.0, 7.0 * 1440.0 + 100.0, 500) < MAX_RESONANCE_WORK);
    }

    #[test]
    fn ground_track_count_includes_both_ends_when_grid_aligns() {
        assert_eq!(point_count(2, 30), 5);
        assert_eq!(point_count(2, 31), 4);
        assert_eq!(point_count(0, 0), 1);
    }
}
