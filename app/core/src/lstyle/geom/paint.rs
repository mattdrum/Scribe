use super::*;
use crate::casts::f64_u8;
pub type Rgba = [u8; 4];

pub fn tone<T: Clone>(tones: &[T], index: i64, stroke: T, gap: bool) -> StyleResult<Option<T>> {
    limit("tone paints", tones.len(), 8)?;
    Ok(match tones {
        [] => {
            if gap {
                None
            } else {
                Some(stroke)
            }
        }
        [only] => Some(if gap { only.clone() } else { stroke }),
        _ => {
            let n = i64::try_from(tones.len()).expect("bounded tone count");
            let i = usize::try_from(index.checked_rem_euclid(n).expect("positive tone count"))
                .expect("unsigned tone index");
            tones.get(i).cloned()
        }
    })
}

/// Stable ordering makes the last stop at a repeated offset win.
fn stops<T: Copy>(stops: &[(u8, T)], s: f64, length: f64) -> StyleResult<Option<(T, T, f64)>> {
    limit("paint/profile stops", stops.len(), 16)?;
    let offset = if length != 0.0 {
        255.0 * (s / length).clamp(0.0, 1.0)
    } else {
        0.0
    };
    let mut ordered = stops.to_vec();
    ordered.sort_by_key(|p| p.0);
    let i = ordered.partition_point(|p| f64::from(p.0) <= offset);
    let (left, right) = ordered.split_at(i);
    Ok(match (left.last(), right.first()) {
        (Some(&(a, v)), Some(&(b, w))) => Some((
            v,
            w,
            (offset - f64::from(a)) / (f64::from(b) - f64::from(a)),
        )),
        (Some(&(_, v)), None) | (None, Some(&(_, v))) => Some((v, v, 0.0)),
        (None, None) => None,
    })
}

pub fn pathgrad(gradient: &[(u8, Rgba)], s: f64, length: f64, stroke: Rgba) -> StyleResult<Rgba> {
    let Some((a, b, t)) = stops(gradient, s, length)? else {
        return Ok(stroke);
    };
    let mut color = [0; 4];
    for ((x, y), out) in a.into_iter().zip(b).zip(&mut color) {
        let x = f64::from(x);
        *out = f64_u8((x + (f64::from(y) - x) * t + 0.5).floor());
    }
    Ok(color)
}
pub fn width_profile(profile: &[(u8, f64)], s: f64, length: f64, width: f64) -> StyleResult<f64> {
    Ok(stops(profile, s, length)?.map_or(width, |(a, b, t)| (a + (b - a) * t) / 2.0))
}
pub fn capjoin(packed: u8) -> (u8, u8) {
    ((packed & 3).min(2), ((packed >> 2) & 3).min(2))
}
pub fn glow(
    width: f64,
    radius: u8,
    stroke: Rgba,
    paint: Option<Rgba>,
) -> StyleResult<Vec<(f64, Rgba)>> {
    limit("glow radius", usize::from(radius), 64)?;
    if radius == 0 {
        return Ok(Vec::new());
    }
    let [r, g, b, _] = stroke;
    let [r, g, b, alpha] = paint.unwrap_or([r, g, b, 80]);
    let radius = f64::from(radius);
    Ok(vec![
        (width + radius, [r, g, b, alpha / 2]),
        (width + radius * 0.5, [r, g, b, alpha]),
    ])
}
