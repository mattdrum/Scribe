use super::*;
use crate::casts::{f64_usize, render_grid};

pub fn fitted_period(length: f64, period: f64, closed: bool, nofit: bool) -> f64 {
    if period <= 0.0 || length <= 0.0 {
        0.0
    } else if closed && !nofit {
        length / (length / period + 0.5).floor().max(1.0)
    } else {
        period
    }
}

// Python's float divmod derives the quotient from the remainder. Simply
// flooring mv / period can advance one cycle at a rounded integer boundary.
fn divmod(mv: f64, period: f64) -> (f64, f64) {
    let mut rem = mv % period;
    let mut div = (mv - rem) / period;
    if rem < 0.0 {
        rem += period;
        div -= 1.0;
    }
    let q = div.floor();
    (if div - q > 0.5 { q + 1.0 } else { q }, rem)
}

fn unit_index(first: f64, whole: f64, i: usize) -> StyleResult<i64> {
    let range_error = || StyleLimit("Line style unit index exceeds signed 64-bit range.".into());
    let first = render_grid(first).ok_or_else(range_error)?;
    let whole = render_grid(whole).ok_or_else(range_error)?;
    first
        .checked_sub(whole)
        .and_then(|k| k.checked_add(i64::try_from(i).ok()?))
        .ok_or_else(range_error)
}

/// Absolute cycle index, origin, clipped start and clipped end.
pub type CycleSpan = (i64, f64, f64, f64);
pub fn cycle_spans(length: f64, period: f64, phase: f64, mv: f64) -> StyleResult<Vec<CycleSpan>> {
    let mut spans = Vec::new();
    if period <= 0.0 || length <= 0.0 {
        return Ok(spans);
    }
    limit(
        "cycles per path",
        f64_usize((length / period).ceil()),
        MAX_CYCLES,
    )?;
    let (whole, rem) = divmod(mv, period);
    let local = phase - rem / period;
    let first = local.floor();
    let origin = (first - local) * period;
    for i in 0..f64_usize(((length - origin) / period).ceil()) {
        let s = origin + i as f64 * period;
        let (a, b) = (
            0.0_f64.max(s),
            length.min(origin + (i.saturating_add(1) as f64) * period),
        );
        if a < b {
            spans.push((unit_index(first, whole, i)?, s, a, b));
        }
    }
    Ok(spans)
}

fn snap(spine: &Spine, s: f64, half: f64) -> Option<f64> {
    if half <= 0.0 || spine.corners().is_empty() {
        return Some(s);
    }
    let length = spine.length();
    let wrapped;
    let mut corners = spine.corners();
    if spine.closed() {
        if 2.0 * half > length {
            return None;
        }
        wrapped = [-length, 0.0, length]
            .into_iter()
            .flat_map(|shift| spine.corners().iter().map(move |c| c + shift))
            .collect::<Vec<_>>();
        corners = &wrapped;
    }
    let (mut lo, mut hi) = (s, s);
    for &c in corners.iter().rev() {
        if c - half < lo && lo < c + half {
            lo = c - half;
        }
    }
    for &c in corners {
        if c - half < hi && hi < c + half {
            hi = c + half;
        }
    }
    let candidates = if (hi - s).abs() <= (lo - s).abs() {
        [hi, lo]
    } else {
        [lo, hi]
    };
    candidates
        .into_iter()
        .map(|p| {
            if spine.closed() {
                p.rem_euclid(length)
            } else {
                p
            }
        })
        .find(|p| (0.0..=length).contains(p) && corners.iter().all(|c| (p - c).abs() >= half))
}

#[derive(Clone, Copy, Debug, Default)]
pub struct PlacementOptions {
    pub phase: f64,
    pub mv: f64,
    pub centered: Option<bool>,
    pub size: f64,
    pub nofit: bool,
    pub snap: bool,
}

/// Assign absolute k before optional corner snapping.
pub fn placements(
    spine: &Spine,
    period: f64,
    opts: PlacementOptions,
    budget: Option<&mut PictureBudget>,
) -> StyleResult<Vec<(i64, f64)>> {
    let length = spine.length();
    let pp = fitted_period(length, period, spine.closed(), opts.nofit);
    let centered = opts.centered.unwrap_or(spine.closed());
    let mut out = Vec::new();
    if pp == 0.0 || (centered && !spine.closed() && length < period && length < opts.size) {
        return Ok(out);
    }
    let mut phase = opts.phase;
    if centered {
        let n = (length / pp).floor().max(1.0);
        phase += if spine.closed() {
            0.5
        } else {
            (length - (n - 1.0) * pp) / (2.0 * pp)
        };
    }
    let (whole, rem) = divmod(opts.mv, pp);
    let first = (-phase - rem / pp).ceil();
    let s0 = (first + phase) * pp + rem;
    let count = if spine.closed() && !opts.nofit {
        (length / period + 0.5).floor().max(1.0)
    } else if spine.closed() {
        ((length - s0) / pp).ceil()
    } else {
        ((length - s0) / pp).floor() + 1.0
    };
    let count = f64_usize(count);
    limit("units per path", count, MAX_UNITS)?;
    for i in 0..count {
        let s = s0 + i as f64 * pp;
        if s < 0.0 || s > length || (spine.closed() && s == length) {
            continue;
        }
        let anchor = if opts.snap {
            snap(spine, s, opts.size * 0.5)
        } else {
            Some(s)
        };
        if let Some(anchor) = anchor {
            out.push((unit_index(first, whole, i)?, anchor));
        }
    }
    if let Some(budget) = budget {
        budget.add_units(out.len(), 0)?;
    }
    Ok(out)
}

pub fn waveform_samples(cycles: f64, count: usize) -> StyleResult<usize> {
    limit("cycles per path", f64_usize(cycles.ceil()), MAX_CYCLES)?;
    let count = count.max(f64_usize((cycles * 8.0).ceil()));
    limit("waveform samples", count, MAX_SAMPLES)?;
    Ok(count)
}
pub fn frame_time(seconds: f64) -> f64 {
    (seconds.max(0.0) * 30.0).floor() / 30.0
}

#[derive(Clone, Copy, Debug)]
pub struct Motion {
    pub mv: f64,
    pub direction: i8,
    pub both_markers: bool,
}

/// Speed and TRACK 9 position are wire eighths. AC half-periods are 10 ms.
pub fn motion(
    speed: i32,
    seconds: f64,
    animate: bool,
    period: f64,
    cycles: bool,
    ac: u32,
    track: Option<f64>,
) -> StyleResult<Motion> {
    motion_with_ac(
        speed,
        seconds,
        animate,
        period,
        cycles,
        u64::from(ac),
        track,
    )
}

pub(crate) fn motion_with_ac(
    speed: i32,
    seconds: f64,
    animate: bool,
    period: f64,
    cycles: bool,
    ac: u64,
    track: Option<f64>,
) -> StyleResult<Motion> {
    limit(
        "absolute speed",
        usize::try_from(speed.unsigned_abs()).unwrap_or(usize::MAX),
        2047,
    )?;
    if !animate || (track.is_none() && speed == 0) {
        return Ok(Motion {
            mv: 0.0,
            direction: 0,
            both_markers: ac != 0,
        });
    }
    let mut direction: i8 = if speed >= 0 { 1 } else { -1 };
    let displacement = if let Some(track) = track {
        direction = 0;
        track / 8.0
    } else {
        let mut elapsed = seconds.max(0.0);
        if ac != 0 {
            let ac = ac as f64;
            let mut ticks = (elapsed * 100.0) % (2.0 * ac);
            if ticks >= ac {
                direction = direction.saturating_neg();
                ticks = 2.0 * ac - ticks;
            }
            elapsed = ticks / 100.0;
        }
        (f64::from(speed) / 8.0) * elapsed
    };
    Ok(Motion {
        mv: if cycles {
            displacement * period
        } else {
            displacement
        },
        direction,
        both_markers: false,
    })
}

pub fn xorshift32(mut x: u32) -> u32 {
    if x == 0 {
        x = 1;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^ (x << 5)
}
pub fn unit_stream(seed: u32, kind: u32, k: i64) -> impl Iterator<Item = u32> {
    let k = u32::try_from(k & 0xffff_ffff).expect("low word");
    let mut x = seed
        .wrapping_mul(0x9e3779b1)
        .wrapping_add(kind.wrapping_mul(0x85ebca6b))
        .wrapping_add(k.wrapping_add(1).wrapping_mul(0xc2b2ae35));
    for _ in 0..3 {
        x = xorshift32(x);
    }
    std::iter::from_fn(move || {
        x = xorshift32(x);
        Some(x)
    })
}
pub fn value_noise(seed: u32, kind: u32, s: f64, wavelength: f64) -> f64 {
    let u = s / wavelength;
    let j = u.floor();
    let f = u - j;
    let f = f * f * (3.0 - 2.0 * f);
    let draw = |k| {
        f64::from(unit_stream(seed, kind, k).next().expect("infinite stream")) / 2147483648.0 - 1.0
    };
    let j = f64_i64(j % 4294967296.0);
    let (a, b) = (draw(j), draw(j.saturating_add(1)));
    a * (1.0 - f) + b * f
}
pub fn noise_knots(mut seed: u32, count: usize) -> StyleResult<Vec<f64>> {
    limit("noise knots", count, MAX_KNOTS)?;
    Ok((0..count)
        .map(|_| {
            seed = xorshift32(seed);
            (f64::from(seed >> 24) - 127.5) / 127.5
        })
        .collect())
}
pub fn lattice_noise(knots: &[f64], s: f64, wavelength: f64) -> f64 {
    let Some(&last) = knots.last() else {
        return 0.0;
    };
    let u = (2.0 * s / wavelength).clamp(0.0, knots.len().saturating_sub(1) as f64);
    let i = f64_usize(u.floor());
    let a = *knots.get(i).expect("clamped knot");
    let b = knots.get(i.saturating_add(1)).copied().unwrap_or(last);
    a + (b - a) * (u - i as f64)
}
