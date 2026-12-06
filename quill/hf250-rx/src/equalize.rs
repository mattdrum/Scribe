use crate::{
    argmax, cis, codes, rot,
    tables::{Code, COV, LS, MF, PIL, PRE, UP},
    C,
};
use std::f64::consts::PI;

/// Centered FIR, identical zero padding at both ends to the reference.
pub fn filter(x: &[C], h: &[f64], stride: usize) -> Vec<C> {
    let half = h.len() / 2;
    (0..x.len())
        .step_by(stride)
        .map(|i| {
            let lo = i.saturating_sub(half);
            let hi = (i + half + 1).min(x.len());
            x[lo..hi]
                .iter()
                .zip(&h[(lo + half - i)..])
                .map(|(&v, &a)| v * a)
                .sum()
        })
        .collect()
}
fn upsample(x: &[C]) -> Vec<C> {
    (0..4 * x.len())
        .map(|j| {
            let lo = j.saturating_sub(40).div_ceil(4);
            let hi = ((j + 40) / 4 + 1).min(x.len());
            (lo..hi).map(|i| x[i] * UP[j + 40 - 4 * i]).sum()
        })
        .collect()
}
fn sample(x: &[C], p: f64) -> C {
    let q = (4. * p).clamp(0., (x.len() - 1) as f64);
    let i = q as usize;
    x[i] + (x[(i + 1).min(x.len() - 1)] - x[i]) * (q - i as f64)
}
fn centroid(mut profile: [f64; 25], iterations: usize) -> f64 {
    let mut sorted = profile;
    sorted.sort_by(f64::total_cmp);
    for p in &mut profile {
        *p = (*p - sorted[6]).max(0.)
    }
    let window: Vec<f64> = (0usize..25)
        .map(|i| profile[i.saturating_sub(2)..(i + 3).min(25)].iter().sum())
        .collect();
    let mut center = argmax(&window) as f64 - 12.;
    for _ in 0..iterations {
        let (mut s, mut w) = (0., 0.);
        for (i, &p) in profile.iter().enumerate() {
            let t = i as f64 - 12.;
            if (t - center).abs() <= 6. {
                w += p;
                s += p * t
            }
        }
        if w > 0. {
            center = s / w
        }
    }
    center
}
fn fit(t: &[f64], y: &[f64], indices: &[usize]) -> (f64, f64) {
    if indices.len() == 1 {
        let i = indices[0];
        let k = y[i] / (1. + t[i] * t[i]);
        return (k, t[i] * k);
    }
    let n = indices.len() as f64;
    let avg_t = indices.iter().map(|&i| t[i]).sum::<f64>() / n;
    let avg_y = indices.iter().map(|&i| y[i]).sum::<f64>() / n;
    let slope = indices
        .iter()
        .map(|&i| (t[i] - avg_t) * (y[i] - avg_y))
        .sum::<f64>()
        / indices.iter().map(|&i| (t[i] - avg_t).powi(2)).sum::<f64>();
    (avg_y - avg_t * slope, slope)
}
fn timing(z: &[C], base: usize, header: bool, pilots: &[usize]) -> (f64, f64) {
    let mut centers = Vec::new();
    let mut times = Vec::new();
    let group = if header { 10 } else { 15 };
    for runs in pilots.chunks(group) {
        let mut power = [0.; 25];
        for (d, p) in power.iter_mut().enumerate() {
            for &start in runs {
                let mut v = C::default();
                for k in 2..6 {
                    let t = start + k;
                    v += sample(z, (base + 4 * t + d) as f64 - 12.) * rot(t) * PIL[k];
                }
                *p += v.norm_sqr() / runs.len() as f64;
            }
        }
        centers.push(centroid(power, if header { 1 } else { 2 }));
        times.push(runs.iter().sum::<usize>() as f64 / runs.len() as f64);
    }
    if header {
        return (centers[0] - 2., 0.);
    }
    let all: Vec<_> = (0..times.len()).collect();
    let (mut a, mut b) = fit(&times, &centers, &all);
    for _ in 0..2 {
        let residual: Vec<_> = all
            .iter()
            .map(|&i| centers[i] - (a + b * times[i]))
            .collect();
        let avg = residual.iter().sum::<f64>() / all.len() as f64;
        let sigma =
            (residual.iter().map(|x| (x - avg).powi(2)).sum::<f64>() / all.len() as f64).sqrt();
        let keep: Vec<_> = all
            .iter()
            .copied()
            .filter(|&i| residual[i].abs() < (2.5 * sigma).max(0.5))
            .collect();
        if keep.len() > 3 {
            (a, b) = fit(&times, &centers, &keep)
        }
    }
    (a - 2., b)
}
fn kernel(dt: f64) -> f64 {
    (-(PI * dt).powi(2)).exp()
}
fn solve(t: &[f64], mut v: Vec<C>, noise: f64) -> Vec<C> {
    let n = t.len();
    let mut l = vec![0.; n * n];
    for i in 0..n {
        for j in 0..=i {
            let mut a = kernel(t[i] - t[j]);
            if i == j {
                a += noise
            }
            for k in 0..j {
                a -= l[i * n + k] * l[j * n + k]
            }
            l[i * n + j] = if i == j { a.sqrt() } else { a / l[j * n + j] };
        }
    }
    for i in 0..n {
        let mut a = v[i];
        for k in 0..i {
            a -= v[k] * l[i * n + k]
        }
        v[i] = a / l[i * n + i]
    }
    for i in (0..n).rev() {
        let mut a = v[i];
        for k in i + 1..n {
            a -= v[k] * l[k * n + i]
        }
        v[i] = a / l[i * n + i]
    }
    v
}
fn estimate(r: &[C], symbol_times: &[f64], pilots: &[usize], header: bool) -> Vec<[C; 4]> {
    let t: Vec<_> = pilots.iter().map(|&p| symbol_times[p + 4]).collect();
    let mut g = vec![[C::default(); 4]; r.len()];
    let mut weights: Vec<[C; 4]> = vec![[C::default(); 4]; t.len()];
    for tap in 0..4 {
        let obs: Vec<C> = pilots
            .iter()
            .map(|&p| (0..5).map(|j| r[p + j + 2] * LS[tap * 5 + j]).sum())
            .collect();
        let power =
            (obs.iter().map(|x| x.norm_sqr()).sum::<f64>() / obs.len() as f64 - COV[tap]).max(1e-4);
        for (dst, val) in weights.iter_mut().zip(solve(&t, obs, COV[tap] / power)) {
            dst[tap] = val
        }
    }
    let predict = |x: f64| {
        let mut v = [C::default(); 4];
        for (&p, w) in t.iter().zip(&weights) {
            let k = kernel(x - p);
            for i in 0..4 {
                v[i] += k * w[i]
            }
        }
        v
    };
    if header {
        for (dst, &x) in g.iter_mut().zip(symbol_times) {
            *dst = predict(x)
        }
    } else {
        let sm: Vec<_> = t.iter().map(|&x| predict(x)).collect();
        for (dst, &x) in g.iter_mut().zip(symbol_times) {
            let i = t.partition_point(|&v| v <= x);
            if i == 0 {
                *dst = sm[0]
            } else if i == t.len() {
                *dst = sm[i - 1]
            } else {
                let f = (x - t[i - 1]) / (t[i] - t[i - 1]);
                for j in 0..4 {
                    dst[j] = sm[i - 1][j] + f * (sm[i][j] - sm[i - 1][j])
                }
            }
        }
    }
    g
}
fn soft(
    z: &[C],
    base: usize,
    total: usize,
    pilots: &[usize],
    noise: f64,
    header: bool,
) -> Vec<f64> {
    let (a, b) = timing(z, base, header, pilots);
    let mut r = Vec::with_capacity(total);
    let mut ts = Vec::with_capacity(total);
    for k in 0..total {
        let pos = (base + 4 * k) as f64 + a + b * k as f64;
        r.push(sample(z, pos) * rot(k) / noise.sqrt());
        ts.push(if header { k as f64 / 500. } else { pos / 2000. });
    }
    let g = estimate(&r, &ts, pilots, header);
    let mut priors = vec![0.; total];
    for &k in pilots {
        for j in 0..8 {
            priors[k + j] = 30. * PIL[j]
        }
    }
    codes::bcjr(&r, &g, &priors)
}
pub fn attempt(
    y: &[C],
    tau: usize,
    carrier: f64,
    code: &Code,
    binding: [u16; 2],
) -> Option<Vec<u8>> {
    if tau + code.post_at() > y.len() {
        return None;
    }
    let residual: Vec<_> = y
        .iter()
        .enumerate()
        .map(|(i, &v)| v * cis(-carrier * (i as f64 - tau as f64) / 2000.))
        .collect();
    let mf = filter(&residual, &MF, 1);
    let noise =
        |end: usize| mf[200..end].iter().map(|v| v.norm_sqr()).sum::<f64>() / (end - 200) as f64;
    let z = upsample(&mf);
    let base = tau + PRE.len() + 1;
    let hdr: Vec<_> = (0..10).map(|k| 44 * k).collect();
    let header = soft(&z, base, 440, &hdr, noise(tau - 200).max(1e-12), true);
    if codes::header(&header) != Some(code.wire) {
        return None;
    }
    let pilots: Vec<_> = (0..code.blocks()).map(|k| 440 + 64 * k).collect();
    let s2 = noise(400);
    if s2 <= 0. || !s2.is_finite() {
        return None;
    }
    let llr = soft(&z, base, code.symbols(), &pilots, s2, false);
    let bits: Vec<_> = llr[440..]
        .chunks_exact(64)
        .flat_map(|row| row[8..].iter().copied())
        .take(code.perm.len())
        .collect();
    codes::information(&bits, code).filter(|raw| codes::valid(raw, binding))
}
