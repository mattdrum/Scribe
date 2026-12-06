use crate::{
    tables::{Code, RMAP},
    C,
};
fn logadd(a: f64, b: f64) -> f64 {
    a.max(b) + (-(a - b).abs()).exp().ln_1p()
}

/// Log-domain BCJR on the eight-state, four-tap GMSK equalizer.
pub fn bcjr(r: &[C], g: &[[C; 4]], prior: &[f64]) -> Vec<f64> {
    let n = r.len();
    let mut metrics = vec![[0.; 16]; n];
    let zero = C::default();
    for (k, row) in metrics.iter_mut().enumerate() {
        let obs = if k == 0 { zero } else { r[k - 1] };
        let taps = &g[k.saturating_sub(1)];
        for s in 0..8 {
            let mut tail = zero;
            for h in 0..3 {
                tail += taps[h + 1] * if s & (1 << h) == 0 { 1. } else { -1. }
            }
            for u in 0..2 {
                let d = if u == 0 { 1. } else { -1. };
                row[2 * s + u] = -(obs - (taps[0] * d + tail)).norm_sqr() + 0.5 * d * prior[k];
            }
        }
    }
    let mut alpha = vec![[-1e30; 8]; n + 1];
    alpha[0] = [0.; 8];
    for k in 0..n {
        for s in 0..8 {
            for u in 0..2 {
                let next = (2 * s + u) & 7;
                alpha[k + 1][next] =
                    logadd(alpha[k + 1][next], alpha[k][s] + metrics[k][2 * s + u]);
            }
        }
        let top = alpha[k + 1]
            .iter()
            .copied()
            .fold(f64::NEG_INFINITY, f64::max);
        for x in &mut alpha[k + 1] {
            *x -= top
        }
    }
    let mut beta = [0.; 8];
    let mut llr = vec![0.; n];
    for k in (0..n).rev() {
        let mut next = [-1e30; 8];
        let mut totals = [-1e30; 2];
        for s in 0..8 {
            for u in 0..2 {
                let x = metrics[k][2 * s + u] + beta[(2 * s + u) & 7];
                next[s] = logadd(next[s], x);
                totals[u] = logadd(totals[u], alpha[k][s] + x);
            }
        }
        llr[k] = totals[0] - totals[1];
        let top = next.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        beta = next.map(|x| x - top);
    }
    llr
}
pub fn header(llr: &[f64]) -> Option<usize> {
    let mut agg = [0.; 76];
    let data = llr.chunks_exact(44).flat_map(|r| r[8..].iter());
    for (&v, &i) in data.zip(RMAP) {
        agg[usize::from(i)] += v
    }
    let mut score = [f64::NEG_INFINITY; 64];
    score[0] = 0.;
    let mut hist = [[0usize; 64]; 38];
    for (k, pair) in agg.chunks_exact(2).enumerate() {
        let prev = score;
        for state in 0..64 {
            let mut best = (f64::NEG_INFINITY, 0);
            for s in [state / 2, state / 2 + 32] {
                let reg = (s << 1) | (state & 1);
                let parity = |mask: usize| {
                    if (reg & mask).count_ones() % 2 == 0 {
                        1.
                    } else {
                        -1.
                    }
                };
                let merit = prev[s] + (parity(0o171) * pair[0] + parity(0o133) * pair[1]);
                if merit > best.0 {
                    best = (merit, s)
                }
            }
            score[state] = best.0;
            hist[k][state] = best.1
        }
    }
    let mut st = 0;
    let mut word = 0u32;
    for k in (0..38).rev() {
        if k < 32 {
            word |= ((st & 1) as u32) << (31 - k)
        }
        st = hist[k][st]
    }
    let bytes = word.to_be_bytes();
    let mut sum = 0xffffu16;
    for b in &bytes[..2] {
        sum ^= u16::from(*b) << 8;
        for _ in 0..8 {
            sum = if sum & 0x8000 != 0 {
                (sum << 1) ^ 0x1021
            } else {
                sum << 1
            }
        }
    }
    (sum == u16::from_be_bytes([bytes[2], bytes[3]]))
        .then(|| usize::from(u16::from_be_bytes([bytes[0], bytes[1]])))
}

const SCALE: i32 = 2048;
static CORRECTION: std::sync::LazyLock<Vec<i32>> = std::sync::LazyLock::new(|| {
    (0..=16 * SCALE)
        .map(|n| {
            (f64::from(SCALE) * (-f64::from(n) / f64::from(SCALE)).exp().ln_1p()).round_ties_even()
                as i32
        })
        .collect()
});
fn boxplus(a: i32, b: i32) -> i32 {
    let m = a.abs().min(b.abs());
    let lut = |x: i32| CORRECTION[x.unsigned_abs().min(32768) as usize];
    (if (a < 0) == (b < 0) { m } else { -m }) + lut(a + b) - lut(a - b)
}
pub fn information(soft: &[f64], code: &Code) -> Option<Vec<u8>> {
    let mut l = vec![0i32; code.perm.len()];
    for (&i, &s) in code.perm.iter().zip(soft) {
        l[i] = (s.clamp(-30., 30.) * f64::from(SCALE)).round_ties_even() as i32
    }
    let mut messages = vec![[0i32; 5]; code.checks.len()];
    for _ in 0..60 {
        for (row, msg) in code.checks.iter().zip(&mut messages) {
            let last = row.len() - 1;
            let (mut q, mut fw, mut bw) = ([0i32; 5], [0i32; 5], [0i32; 5]);
            for (j, &v) in row.iter().enumerate() {
                q[j] = l[v] - msg[j]
            }
            fw[0] = q[0];
            bw[last] = q[last];
            for j in 1..=last {
                fw[j] = boxplus(fw[j - 1], q[j]);
                bw[last - j] = boxplus(bw[last - j + 1], q[last - j]);
            }
            for (j, &v) in row.iter().enumerate() {
                let extr = if j == 0 {
                    bw[1]
                } else if j == last {
                    fw[j - 1]
                } else {
                    boxplus(fw[j - 1], bw[j + 1])
                };
                msg[j] = extr.clamp(-25 * SCALE, 25 * SCALE);
                l[v] = q[j] + msg[j];
            }
        }
        if code
            .checks
            .iter()
            .all(|row| !row.iter().fold(false, |p, &v| p ^ (l[v] < 0)))
        {
            return Some(
                l[..8 * code.wire]
                    .chunks_exact(8)
                    .map(|bits| bits.iter().fold(0, |b, x| b * 2 + u8::from(*x < 0)))
                    .collect(),
            );
        }
    }
    None
}
pub fn crc32(bytes: impl IntoIterator<Item = u8>) -> u32 {
    let mut crc = u32::MAX;
    for b in bytes {
        crc ^= u32::from(b);
        for _ in 0..8 {
            crc = (crc >> 1) ^ if crc & 1 != 0 { 0xedb88320 } else { 0 }
        }
    }
    !crc
}
pub fn valid(raw: &[u8], binding: [u16; 2]) -> bool {
    let (used, context) = match raw.len() {
        15 if raw[0] == 0x11 => (11, Vec::new()),
        124 => {
            let (index, last) = (raw[2] >> 4, raw[2] & 15);
            let size = usize::from(raw[3]);
            if index > last || size > 112 || (last > 0 && size == 0) {
                return false;
            }
            let used = 8 + if index == last { size } else { 112 };
            if raw[used + 4..].iter().any(|&b| b != 0) {
                return false;
            }
            (used, binding.iter().flat_map(|v| v.to_be_bytes()).collect())
        }
        _ => return false,
    };
    let check = crc32(context.into_iter().chain(raw[..used].iter().copied()));
    check.to_be_bytes() == raw[used..used + 4]
}
