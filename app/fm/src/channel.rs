//! FM voice channel and a short acoustic-coupling path, at 8 kHz.
//!
//! Same chain as `research/fm/proto/channel.py`: pre-emphasis, deviation clip,
//! 300–3000 Hz, noise shaped so it is white after de-emphasis, squelch, then an
//! optional second acoustic hop, sample-clock offset and a small frequency offset.
//! The room tail is shorter than the research script so a test stays practical.
//! SNR is signal against noise in the voice band, on the active part of the burst.

const FS: f64 = 8000.0;

#[derive(Clone, Debug)]
pub struct ChannelCfg {
    pub snr_db: f64,
    pub acoustic: bool,
    pub ppm: f64,
    pub cfo_hz: f64,
    pub seed: u64,
    pub squelch_open: f64,
    pub squelch_tail: f64,
    pub drr_db: f64,
}

impl Default for ChannelCfg {
    fn default() -> Self {
        Self {
            snr_db: 20.0,
            acoustic: false,
            ppm: 0.0,
            cfo_hz: 0.0,
            seed: 1,
            squelch_open: 0.25,
            squelch_tail: 0.15,
            drr_db: 10.0,
        }
    }
}

pub fn fm_channel(input: &[f64], cfg: &ChannelCfg) -> Vec<f64> {
    let mut rng = Rng(cfg.seed | 1);
    let pad = (0.5 * FS) as usize;
    let mut x = vec![0.0; pad];
    x.extend_from_slice(input);
    x.extend(std::iter::repeat(0.0).take(pad));
    if cfg.acoustic {
        x = acoustic(&x, &mut rng, cfg.drr_db);
    }
    let voice = voice_chain();
    let mut s = preemph(&x);
    let rms = rms_active(&s);
    let lim = 3.0 * rms;
    for v in &mut s {
        *v = v.clamp(-lim, lim);
    }
    s = voice.apply(&s);
    let sig = deemph(&s);
    let sig = voice.apply(&sig);
    let mut nz: Vec<f64> = (0..x.len()).map(|_| rng.gauss()).collect();
    nz = preemph(&nz);
    nz = deemph(&nz);
    nz = voice.apply(&nz);
    let act: Vec<bool> = x.iter().map(|v| v.abs() > 1e-6).collect();
    let ps = mean_pow_mask(&sig, &act);
    let pn = mean_pow(&nz).max(1e-18);
    let scale = (ps / pn / 10f64.powf(cfg.snr_db / 10.0)).sqrt();
    for (n, s) in nz.iter_mut().zip(&sig) {
        *n = *s + *n * scale;
    }
    let mut y = vec![0.0; nz.len()];
    if let Some(i0) = act.iter().position(|a| *a) {
        let i1 = act.iter().rposition(|a| *a).unwrap_or(i0);
        let j0 = (i0 + (cfg.squelch_open * FS) as usize).min(y.len());
        let j1 = i1.min(y.len());
        if j0 < j1 {
            y[j0..j1].copy_from_slice(&nz[j0..j1]);
        }
        let nt = (cfg.squelch_tail * FS) as usize;
        let end = (i1 + nt).min(y.len());
        let crash = ps.sqrt() * 1.5;
        for slot in y.iter_mut().take(end).skip(i1) {
            *slot = rng.gauss() * crash;
        }
    }
    if cfg.acoustic {
        y = acoustic(&y, &mut rng, cfg.drr_db);
    }
    y = resample_ppm(&y, cfg.ppm);
    y = freq_shift(&y, cfg.cfo_hz);
    let floor = 1e-4 * ps.sqrt();
    for v in &mut y {
        *v += rng.gauss() * floor;
    }
    let peak = y.iter().map(|v| v.abs()).fold(0.0, f64::max).max(1e-12);
    for v in &mut y {
        *v = *v / peak * 0.8;
    }
    y
}

fn preemph(x: &[f64]) -> Vec<f64> {
    // H(s) = (1 + s*tau) / (1 + s/p), bilinear, tau = 750 us, pole at 3.4 kHz.
    let b = [7.432969886040086, -6.289436057418534];
    let a = [1.0, 0.14353382862155167];
    lfilter(&b, &a, x)
}

fn deemph(x: &[f64]) -> Vec<f64> {
    let b = [1.0, 0.14353382862155167];
    let a = [7.432969886040086, -6.289436057418534];
    // The Python swaps the pre-emphasis coefficients. Renormalise so a[0] is 1.
    let a0 = a[0];
    lfilter(&[b[0] / a0, b[1] / a0], &[1.0, a[1] / a0], x)
}

struct Chain {
    secs: Vec<Biquad>,
}

impl Chain {
    fn apply(&self, x: &[f64]) -> Vec<f64> {
        let mut y = x.to_vec();
        for s in &self.secs {
            y = s.apply(&y);
        }
        y
    }
}

fn voice_chain() -> Chain {
    Chain {
        secs: vec![
            Biquad::highpass(300.0, 0.7071),
            Biquad::highpass(300.0, 0.7071),
            Biquad::lowpass(3000.0, 0.7071),
            Biquad::lowpass(3000.0, 0.7071),
        ],
    }
}

fn acoustic(x: &[f64], rng: &mut Rng, drr_db: f64) -> Vec<f64> {
    let mut y = Biquad::highpass(450.0, 0.7071).apply(x);
    let peaked = Biquad::peak(1000.0, 1.5, 5.0).apply(&y);
    for (o, p) in y.iter_mut().zip(&peaked) {
        *o += 0.8 * p;
    }
    let notched = Biquad::notch(1700.0, 4.0).apply(&y);
    for (o, n) in y.iter_mut().zip(&notched) {
        *o = 0.5 * *o + 0.5 * n;
    }
    y = Biquad::lowpass(3500.0, 0.7071).apply(&y);
    let pk = y.iter().map(|v| v.abs()).fold(0.0, f64::max).max(1e-12);
    let th = (1.2f64).tanh();
    for v in &mut y {
        *v = (1.2 * *v / pk).tanh() / th * pk;
    }
    let ir = room_ir(rng, drr_db);
    y = convolve_same(&y, &ir);
    y = Biquad::highpass(100.0, 0.7071).apply(&y);
    let p = mean_pow(&y).max(1e-18);
    let amb = (p * 10f64.powf(-35.0 / 10.0)).sqrt();
    for v in &mut y {
        *v += rng.gauss() * amb;
    }
    y
}

fn room_ir(rng: &mut Rng, drr_db: f64) -> Vec<f64> {
    let n = (0.08 * FS) as usize;
    let mut h = vec![0.0; n];
    h[0] = 1.0;
    for (ms, g) in [(1.3, 0.35), (2.9, -0.25), (4.7, 0.2), (7.5, 0.15), (11.0, -0.1)] {
        let i = (ms * 1e-3 * FS) as usize;
        if i < n {
            h[i] += g;
        }
    }
    let mut tail = vec![0.0; n];
    for (i, t) in tail.iter_mut().enumerate() {
        let sec = i as f64 / FS;
        if sec >= 0.005 {
            *t = rng.gauss() * (-6.9 * sec / 0.3).exp();
        }
    }
    let e_d = h.iter().map(|v| v * v).sum::<f64>().max(1e-18);
    let e_t = tail.iter().map(|v| v * v).sum::<f64>().max(1e-18);
    let g = (e_d / e_t / 10f64.powf(drr_db / 10.0)).sqrt();
    for (h, t) in h.iter_mut().zip(&tail) {
        *h += t * g;
    }
    h
}

fn convolve_same(x: &[f64], h: &[f64]) -> Vec<f64> {
    let mut y = vec![0.0; x.len()];
    for (i, out) in y.iter_mut().enumerate() {
        let mut acc = 0.0;
        let j0 = i.saturating_sub(h.len() - 1);
        for j in j0..=i {
            acc += x[j] * h[i - j];
        }
        *out = acc;
    }
    y
}

fn resample_ppm(x: &[f64], ppm: f64) -> Vec<f64> {
    if ppm.abs() < 1e-6 {
        return x.to_vec();
    }
    let r = 1.0 + ppm * 1e-6;
    let mut y = Vec::new();
    let mut t = 0.0;
    while t < (x.len() - 1) as f64 {
        let i = t.floor() as usize;
        let f = t - i as f64;
        y.push(x[i] * (1.0 - f) + x[i + 1] * f);
        t += r;
    }
    y
}

fn freq_shift(x: &[f64], hz: f64) -> Vec<f64> {
    if hz.abs() < 1e-6 {
        return x.to_vec();
    }
    let q = hilbert(x);
    let mut y = vec![0.0; x.len()];
    for i in 0..x.len() {
        let p = 2.0 * std::f64::consts::PI * hz * i as f64 / FS;
        y[i] = x[i] * p.cos() - q[i] * p.sin();
    }
    y
}

fn hilbert(x: &[f64]) -> Vec<f64> {
    // Odd-length windowed Hilbert transformer, zero delay at the centre tap.
    let n = 31isize;
    let mid = n / 2;
    let mut h = vec![0.0; n as usize];
    for i in 0..n {
        let k = i - mid;
        if k % 2 != 0 {
            let ideal = 2.0 / (std::f64::consts::PI * k as f64);
            let w = 0.54 - 0.46 * (2.0 * std::f64::consts::PI * i as f64 / (n as f64 - 1.0)).cos();
            h[i as usize] = ideal * w;
        }
    }
    let mut y = vec![0.0; x.len()];
    for i in 0..x.len() {
        let mut acc = 0.0;
        for (k, hk) in h.iter().enumerate() {
            let j = i as isize - mid + k as isize;
            if j >= 0 && (j as usize) < x.len() {
                acc += x[j as usize] * hk;
            }
        }
        y[i] = acc;
    }
    y
}

#[derive(Clone, Copy)]
struct Biquad {
    b0: f64,
    b1: f64,
    b2: f64,
    a1: f64,
    a2: f64,
}

impl Biquad {
    fn highpass(f: f64, q: f64) -> Self {
        let (b0, b1, b2, a0, a1, a2) = analogish(f, q, Kind::Hp);
        Self::norm(b0, b1, b2, a0, a1, a2)
    }
    fn lowpass(f: f64, q: f64) -> Self {
        let (b0, b1, b2, a0, a1, a2) = analogish(f, q, Kind::Lp);
        Self::norm(b0, b1, b2, a0, a1, a2)
    }
    fn peak(f: f64, q: f64, db: f64) -> Self {
        let w = 2.0 * std::f64::consts::PI * f / FS;
        let alpha = w.sin() / (2.0 * q);
        let a = 10f64.powf(db / 40.0);
        let cs = w.cos();
        Self::norm(1.0 + alpha * a, -2.0 * cs, 1.0 - alpha * a, 1.0 + alpha / a, -2.0 * cs, 1.0 - alpha / a)
    }
    fn notch(f: f64, q: f64) -> Self {
        let w = 2.0 * std::f64::consts::PI * f / FS;
        let alpha = w.sin() / (2.0 * q);
        let cs = w.cos();
        Self::norm(1.0, -2.0 * cs, 1.0, 1.0 + alpha, -2.0 * cs, 1.0 - alpha)
    }
    fn norm(b0: f64, b1: f64, b2: f64, a0: f64, a1: f64, a2: f64) -> Self {
        Self { b0: b0 / a0, b1: b1 / a0, b2: b2 / a0, a1: a1 / a0, a2: a2 / a0 }
    }
    fn apply(&self, x: &[f64]) -> Vec<f64> {
        let mut y = vec![0.0; x.len()];
        let mut z1 = 0.0;
        let mut z2 = 0.0;
        for (i, xv) in x.iter().enumerate() {
            let o = self.b0 * xv + z1;
            z1 = self.b1 * xv - self.a1 * o + z2;
            z2 = self.b2 * xv - self.a2 * o;
            y[i] = o;
        }
        y
    }
}

enum Kind { Hp, Lp }

fn analogish(f: f64, q: f64, kind: Kind) -> (f64, f64, f64, f64, f64, f64) {
    let w = 2.0 * std::f64::consts::PI * f / FS;
    let alpha = w.sin() / (2.0 * q);
    let cs = w.cos();
    match kind {
        Kind::Hp => {
            let b0 = (1.0 + cs) / 2.0;
            (b0, -(1.0 + cs), b0, 1.0 + alpha, -2.0 * cs, 1.0 - alpha)
        }
        Kind::Lp => {
            let b0 = (1.0 - cs) / 2.0;
            (b0, 1.0 - cs, b0, 1.0 + alpha, -2.0 * cs, 1.0 - alpha)
        }
    }
}

fn lfilter(b: &[f64], a: &[f64], x: &[f64]) -> Vec<f64> {
    let mut y = vec![0.0; x.len()];
    let mut z = 0.0;
    for i in 0..x.len() {
        let o = b[0] * x[i] + z;
        z = b[1] * x[i] - a[1] * o;
        y[i] = o;
    }
    y
}

fn mean_pow(x: &[f64]) -> f64 {
    if x.is_empty() { return 0.0; }
    x.iter().map(|v| v * v).sum::<f64>() / x.len() as f64
}

fn mean_pow_mask(x: &[f64], m: &[bool]) -> f64 {
    let mut s = 0.0;
    let mut n = 0.0;
    for (v, on) in x.iter().zip(m) {
        if *on {
            s += v * v;
            n += 1.0;
        }
    }
    if n == 0.0 { mean_pow(x) } else { s / n }
}

fn rms_active(x: &[f64]) -> f64 {
    let mut s = 0.0;
    let mut n = 0.0;
    for v in x {
        if v.abs() > 1e-6 {
            s += v * v;
            n += 1.0;
        }
    }
    if n == 0.0 { 1e-3 } else { (s / n).sqrt() }
}

struct Rng(u64);
impl Rng {
    fn next(&mut self) -> u64 {
        let mut x = self.0;
        x ^= x << 13;
        x ^= x >> 7;
        x ^= x << 17;
        self.0 = x;
        x
    }
    fn uniform(&mut self) -> f64 {
        (self.next() >> 11) as f64 / ((1u64 << 53) as f64)
    }
    fn gauss(&mut self) -> f64 {
        let u1 = self.uniform().clamp(1e-12, 1.0);
        let u2 = self.uniform();
        (-2.0 * u1.ln()).sqrt() * (2.0 * std::f64::consts::PI * u2).cos()
    }
}
