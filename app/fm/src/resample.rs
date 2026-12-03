//! 48 kHz (and other rates) down to the modem's 8 kHz, and the reverse for playback.

pub struct Decimator {
    hist: Vec<f32>,
    taps: Vec<f32>,
    phase: usize,
    step: usize,
}

impl Decimator {
    pub fn new() -> Self {
        Self { hist: Vec::new(), taps: Vec::new(), phase: 0, step: 0 }
    }

    pub fn push(&mut self, samples: &[i16], rate: u32) -> Vec<i16> {
        if samples.is_empty() {
            return Vec::new();
        }
        match rate {
            0 | 8000 => samples.to_vec(),
            16000 => self.by(samples, 2, 3400.0 / 16000.0),
            32000 => self.by(samples, 4, 3400.0 / 32000.0),
            48000 => self.by(samples, 6, 3400.0 / 48000.0),
            other => linear(samples, other, 8000),
        }
    }

    fn by(&mut self, samples: &[i16], step: usize, fc: f64) -> Vec<i16> {
        if self.step != step {
            self.taps = lowpass(49, fc);
            self.hist.clear();
            self.phase = self.taps.len() / 2;
            self.step = step;
        }
        self.hist.extend(samples.iter().map(|s| *s as f32 / 32768.0));
        let radius = self.taps.len() / 2;
        let mut out = Vec::new();
        while self.phase + radius < self.hist.len() {
            let mut acc = 0.0f32;
            for (k, t) in self.taps.iter().enumerate() {
                acc += self.hist[self.phase + k - radius] * t;
            }
            out.push((acc * 32767.0).round().clamp(-32767.0, 32767.0) as i16);
            self.phase += step;
        }
        let drop = self.phase.saturating_sub(radius);
        if drop > 0 && drop < self.hist.len() {
            self.hist.drain(0..drop);
            self.phase -= drop;
        }
        out
    }
}

impl Default for Decimator {
    fn default() -> Self { Self::new() }
}

pub fn upsample(pcm: &[i16], from: u32, to: u32) -> Vec<f32> {
    if from == 0 || to == 0 || from == to {
        return pcm.iter().map(|s| *s as f32 / 32768.0).collect();
    }
    let ratio = to as f64 / from as f64;
    let n = (pcm.len() as f64 * ratio).round() as usize;
    let mut out = Vec::with_capacity(n);
    for i in 0..n {
        let t = i as f64 / ratio;
        let j = t.floor() as usize;
        let f = (t - j as f64) as f32;
        let a = pcm.get(j).copied().unwrap_or(0) as f32 / 32768.0;
        let b = pcm.get(j + 1).copied().unwrap_or(0) as f32 / 32768.0;
        out.push(a * (1.0 - f) + b * f);
    }
    out
}

fn linear(samples: &[i16], from: u32, to: u32) -> Vec<i16> {
    upsample(samples, from, to)
        .into_iter()
        .map(|s| (s * 32767.0).round().clamp(-32767.0, 32767.0) as i16)
        .collect()
}

fn lowpass(n: usize, fc: f64) -> Vec<f32> {
    let mid = (n / 2) as f64;
    let mut h = vec![0f32; n];
    for i in 0..n {
        let x = i as f64 - mid;
        let sinc = if x.abs() < 1e-9 {
            2.0 * fc
        } else {
            (2.0 * std::f64::consts::PI * fc * x).sin() / (std::f64::consts::PI * x)
        };
        let w = 0.54 - 0.46 * (2.0 * std::f64::consts::PI * i as f64 / (n as f64 - 1.0)).cos();
        h[i] = (sinc * w) as f32;
    }
    let s: f32 = h.iter().sum();
    if s.abs() > 1e-8 {
        for v in &mut h {
            *v /= s;
        }
    }
    h
}
