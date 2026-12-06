use crate::{
    cis,
    tables::{Code, POST, PRE, TONES},
    C,
};
use rustfft::FftPlanner;

pub fn acquire(y: &[C]) -> Option<(usize, f64)> {
    let search = 6000.min(y.len().checked_sub(PRE.len() + 100)?);
    let starts = search / 10;
    let nframes = (search + PRE.len() - 40) / 10 + 1;
    if starts < 50 {
        return None;
    }
    let fft = FftPlanner::<f64>::new().plan_fft_forward(800);
    let mut energy = vec![[0.; 145]; nframes];
    let mut bins = vec![C::default(); 800];
    // Only integer bins -72..72 can enter the seven-tone acquisition metric.
    for (i, frame) in energy.iter_mut().enumerate() {
        bins.fill(C::default());
        bins[..40].copy_from_slice(&y[i * 10..i * 10 + 40]);
        fft.process(&mut bins);
        for (j, x) in frame.iter_mut().enumerate() {
            *x = bins[(j + 728) % 800].norm_sqr()
        }
    }
    let mut best = (-1., 0, 0);
    for b in 0..25 {
        let mut all = vec![0.; nframes];
        for (a, row) in all.iter_mut().zip(&energy) {
            *a = (0..7).map(|tone| row[b + 20 * tone]).sum()
        }
        for start in 0..starts {
            let (mut selected, mut total) = (0., 0.);
            for (k, &tone) in TONES.iter().enumerate() {
                let frame = start + k * 4;
                selected += energy[frame][b + 20 * usize::from(tone)];
                total += all[frame];
            }
            let metric = selected / ((total - selected) / 6. + 1e-30);
            if metric > best.0 {
                best = (metric, start * 10, b as i32 - 12)
            }
        }
    }
    if best.0 < 2.15 {
        return None;
    }
    let mut best_f = (-1., 0usize, 0.);
    // Each of the four segments has an unknown phase. The local time origin
    // therefore changes neither the segment power nor the selected frequency.
    let segment = PRE.len() / 4;
    let mut stripped = vec![C::default(); PRE.len()];
    for t in best.1.saturating_sub(6)..=best.1 + 6 {
        for (k, v) in stripped.iter_mut().enumerate() {
            *v = y[t + k] * PRE[k].conj()
        }
        for j in 0..61 {
            let f = best.2 as f64 * 2.5 - 3. + j as f64 * 0.1;
            let inc = cis(-f / 2000.);
            let mut power = 0.;
            for block in stripped.chunks_exact(segment) {
                let (mut sum, mut rot) = (C::default(), C::new(1., 0.));
                for &v in block {
                    sum += v * rot;
                    rot *= inc
                }
                power += sum.norm_sqr();
            }
            if power > best_f.0 {
                best_f = (power, t, f)
            }
        }
    }
    let t = best_f.1;
    if t <= 400 {
        return None;
    }
    for (k, v) in stripped.iter_mut().enumerate() {
        *v = y[t + k] * PRE[k].conj()
    }
    let mut peaks = [0.; 41];
    for (j, p) in peaks.iter_mut().enumerate() {
        let inc = cis(-(best_f.2 - 0.4 + j as f64 * 0.02) / 2000.);
        let (mut sum, mut rot) = (C::default(), C::new(1., 0.));
        for &v in &stripped {
            sum += v * rot;
            rot *= inc
        }
        *p = sum.norm();
    }
    let j = crate::argmax(&peaks);
    let frac = if j > 0 && j < 40 {
        0.5 * (peaks[j - 1] - peaks[j + 1]) / (peaks[j - 1] - 2. * peaks[j] + peaks[j + 1] + 1e-30)
    } else {
        0.
    };
    Some((t, best_f.2 - 0.4 + (j as f64 + frac) * 0.02))
}

fn marker_frequency(y: &[C], template: &[C], start: usize, center: f64, radius: f64) -> f64 {
    if start < 3 || start + template.len() + 3 > y.len() {
        return center;
    }
    let fft = FftPlanner::<f64>::new().plan_fft_forward(4096);
    let mut bins = vec![C::default(); 4096];
    let win: Vec<_> = (0..template.len())
        .map(|k| 0.5 - 0.5 * cis(k as f64 / (template.len() - 1) as f64).re)
        .collect();
    let mut best = (-1., center);
    for t in start - 3..=start + 3 {
        bins.fill(C::default());
        for (k, &s) in template.iter().enumerate() {
            bins[k] = y[t + k] * s.conj() * win[k]
        }
        fft.process(&mut bins);
        for (j, v) in bins.iter().enumerate() {
            let f = if j < 2048 { j as f64 } else { j as f64 - 4096. } * 1000. / 4096.;
            if (f - center).abs() <= radius && v.norm_sqr() > best.0 {
                best = (v.norm_sqr(), f)
            }
        }
    }
    best.1
}
pub fn marker(y: &[C], t: usize, carrier: f64, code: &Code) -> Vec<C> {
    let cut = PRE.len() / 2;
    let first = marker_frequency(y, &PRE[cut..], t + cut, carrier / 2., 3.);
    let last = marker_frequency(y, &POST, t + code.post_at(), first, 27.);
    let elapsed =
        (code.post_at() as f64 + POST.len() as f64 / 2. - (cut + PRE.len()) as f64 / 2.) / 1000.;
    let slope = ((last - first) / elapsed).clamp(-1.25, 1.25);
    y.iter()
        .enumerate()
        .map(|(i, &v)| {
            let dt = (i as f64 - t as f64 - cut as f64) / 1000.;
            v * cis(-0.5 * slope * dt * dt)
        })
        .collect()
}
