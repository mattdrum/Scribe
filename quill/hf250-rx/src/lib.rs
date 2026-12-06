//! Bounded, receive-only, single-lane HF250 compact DATA and ACK demodulation.
mod acquire;
mod codes;
mod equalize;
mod tables;

pub use rustfft::num_complex::Complex64 as C;
use std::f64::consts::TAU;
use tables::{Code, ACK, DATA, DEC, MF, PIL, PRE};

pub const MAX_SAMPLES: usize = 52_000;
pub const MAX_ATTEMPTS: u8 = 3;
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Policy {
    Stock,
    Marker,
    Tracking,
    Cascade,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Stage {
    Window,
    Acquisition,
    Stock,
    Marker,
    Tracking,
    Rejected,
}
#[derive(Debug, PartialEq)]
pub struct Outcome {
    pub bytes: Option<Vec<u8>>,
    pub onset: Option<usize>,
    pub attempts: u8,
    pub stage: Stage,
}

fn cis(cycles: f64) -> C {
    C::from_polar(1., TAU * cycles)
}
fn rot(k: usize) -> C {
    match k % 4 {
        0 => C::new(1., 0.),
        1 => C::new(0., -1.),
        2 => C::new(-1., 0.),
        _ => C::new(0., 1.),
    }
}
fn argmax(v: &[f64]) -> usize {
    let mut j = 0;
    for i in 1..v.len() {
        if v[i] > v[j] {
            j = i
        }
    }
    j
}
fn tracking(y: &[C], tau: usize, carrier: f64, code: &Code) -> Option<Vec<C>> {
    let base = tau + PRE.len() + 1;
    let count = code.symbols();
    if base + 4 * count >= y.len() {
        return None;
    }
    let residual: Vec<_> = y
        .iter()
        .enumerate()
        .map(|(i, &v)| v * cis(-carrier * (i as f64 - tau as f64) / 1000.))
        .collect();
    let mf = equalize::filter(&residual, &MF, 1);
    let strength: Vec<f64> = (0..9)
        .map(|d| {
            (0..10)
                .map(|block| {
                    (2..6)
                        .map(|j| {
                            let k = block * 44 + j;
                            mf[base + 4 * k + d - 4] * rot(k) * code.header[k]
                        })
                        .sum::<C>()
                        .norm_sqr()
                })
                .sum()
        })
        .collect();
    let shift = argmax(&strength);
    let symbols: Vec<_> = (0..count)
        .map(|k| mf[base + 4 * k + shift - 4] * rot(k))
        .collect();
    let mut phase = (symbols[0] * code.header[0]).arg();
    let mut freq = 0.;
    let mut trace = Vec::with_capacity(count);
    for (k, &v) in symbols.iter().enumerate() {
        let predicted = phase + freq;
        let observed = v * C::from_polar(1., -predicted);
        let d = if k < 440 {
            code.header[k]
        } else if (k - 440) % 64 < 8 {
            PIL[(k - 440) % 64]
        } else if observed.re >= 0. {
            1.
        } else {
            -1.
        };
        let error = (observed * d).arg();
        freq = (freq + 0.0025 * error).clamp(-0.55, 0.55);
        phase = predicted + 0.11 * error;
        trace.push(freq);
    }
    let mut smooth = Vec::with_capacity(count);
    for k in 0..count {
        let mut window = [0.; 63];
        for (j, v) in window.iter_mut().enumerate() {
            *v = trace[(k + j).saturating_sub(31).min(count - 1)]
        }
        let (_, m, _) = window.select_nth_unstable_by(31, f64::total_cmp);
        smooth.push(*m * 250. / TAU)
    }
    let mut cycles = 0.;
    Some(
        y.iter()
            .enumerate()
            .map(|(i, &v)| {
                if i >= base {
                    let k = (i - base) / 4;
                    let frac = ((i - base) % 4) as f64 / 4.;
                    let f = smooth[k.min(count - 1)] * (1. - frac)
                        + smooth[(k + 1).min(count - 1)] * frac;
                    cycles += f / 1000.;
                }
                v * cis(-cycles)
            })
            .collect(),
    )
}
/// An upstream scheduled grant supplies the existing information length and DATA binding.
/// A successful CRC and frame grammar terminate the chain immediately.
pub fn receive(iq: &[C], wire: usize, binding: [u16; 2], policy: Policy) -> Outcome {
    let empty = |stage| Outcome {
        bytes: None,
        onset: None,
        attempts: 0,
        stage,
    };
    let code = match wire {
        124 => &*DATA,
        15 => &*ACK,
        _ => return empty(Stage::Window),
    };
    if !(5680..=MAX_SAMPLES).contains(&iq.len())
        || iq.iter().any(|s| !s.re.is_finite() || !s.im.is_finite())
    {
        return empty(Stage::Window);
    }
    let y = equalize::filter(iq, &DEC, 2);
    let Some((tau, carrier)) = acquire::acquire(&y) else {
        return empty(Stage::Acquisition);
    };
    let finish = |bytes, attempts, stage| Outcome {
        bytes,
        onset: Some(2 * tau),
        attempts,
        stage,
    };
    let raw = equalize::attempt(&y, tau, carrier, code, binding);
    if raw.is_some() {
        return finish(raw, 1, Stage::Stock);
    }
    if policy == Policy::Stock {
        return finish(None, 1, Stage::Rejected);
    }
    let mut attempts = 1;
    if policy != Policy::Tracking {
        attempts += 1;
        let corrected = acquire::marker(&y, tau, carrier, code);
        let raw = equalize::attempt(&corrected, tau, carrier, code, binding);
        if raw.is_some() {
            return finish(raw, attempts, Stage::Marker);
        }
        if policy == Policy::Marker {
            return finish(None, attempts, Stage::Rejected);
        }
    }
    attempts += 1;
    debug_assert!(attempts <= MAX_ATTEMPTS);
    let raw = tracking(&y, tau, carrier / 2., code)
        .and_then(|corrected| equalize::attempt(&corrected, tau, carrier, code, binding));
    let stage = if raw.is_some() {
        Stage::Tracking
    } else {
        Stage::Rejected
    };
    finish(raw, attempts, stage)
}

/// Receive a little-endian PCM16 I/Q window as used by the file modem.
pub fn receive_pcm16(iq: &[u8], wire: usize, binding: [u16; 2]) -> Outcome {
    if iq.len() % 4 != 0 || iq.len() > 4 * MAX_SAMPLES {
        return Outcome {
            bytes: None,
            onset: None,
            attempts: 0,
            stage: Stage::Window,
        };
    }
    let samples: Vec<_> = iq
        .chunks_exact(4)
        .map(|s| {
            C::new(
                f64::from(i16::from_le_bytes([s[0], s[1]])) / 32768.,
                f64::from(i16::from_le_bytes([s[2], s[3]])) / 32768.,
            )
        })
        .collect();
    receive(&samples, wire, binding, Policy::Cascade)
}
