"""FM voice-channel + acoustic-coupling simulator for SCRIBE-FM tests (8 kHz).

Chain: phone DAC -> [acoustic A: phone speaker + room + radio mic] -> TX radio: 750 us
pre-emphasis, deviation limiter (clip), 300-3000 Hz BPF -> FM link noise (triangular/parabolic
post-discriminator noise, modelled as white noise through the pre-emphasis shape) -> RX radio:
de-emphasis, 300-3000 Hz BPF, squelch (muted opening, noise-burst tail) -> [acoustic B: radio
speaker + room + phone mic] -> sample-clock offset (ppm) and audio frequency offset -> phone ADC.
SNR is defined after de-emphasis, in the 300-3000 Hz band, signal power vs noise power.
"""
import numpy as np
from scipy import signal as sps

FS = 8000
TAU = 750e-6

def _preemph():
    # H(s) = 1 + s*tau, realised with a pole at 3.4 kHz to keep it proper; bilinear
    p = 2 * np.pi * 3400
    b, a = sps.bilinear([TAU, 1], [1 / p, 1], FS)
    return b, a

PRE_B, PRE_A = _preemph()
VOICE_SOS = sps.butter(4, [300, 3000], "bandpass", fs=FS, output="sos")

def preemph(x): return sps.lfilter(PRE_B, PRE_A, x)
def deemph(x): return sps.lfilter(PRE_A, PRE_B, x)

def speaker(x, rng, cheap=True):
    """small loudspeaker: 2nd-order HPF ~450 Hz, resonant peak ~1 kHz, LPF ~3.5 kHz, mild nonlinearity."""
    y = sps.sosfilt(sps.butter(2, 450, "highpass", fs=FS, output="sos"), x)
    b, a = sps.iirpeak(1000, 1.5, fs=FS)
    y = y + 0.8 * sps.lfilter(b, a, y)          # ~ +5 dB bump around 1 kHz
    b, a = sps.iirnotch(1700, 4, fs=FS)          # cabinet dip
    y = 0.5 * y + 0.5 * sps.lfilter(b, a, y)     # ~ -6 dB dip at 1.7 kHz
    y = sps.sosfilt(sps.butter(2, 3500, "lowpass", fs=FS, output="sos"), y)
    pk = np.max(np.abs(y)) + 1e-12
    y = np.tanh(1.2 * y / pk) / np.tanh(1.2) * pk   # soft compression of the peaks
    return y

def room_ir(rng, rt60=0.3, drr_db=10.0, length=0.4):
    n = int(length * FS)
    h = np.zeros(n)
    h[0] = 1.0
    for d_ms, g in [(1.3, 0.35), (2.9, -0.25), (4.7, 0.2), (7.5, 0.15), (11.0, -0.1)]:
        h[int(d_ms * 1e-3 * FS)] += g
    t = np.arange(n) / FS
    tail = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)
    tail[: int(0.005 * FS)] = 0
    e_direct = np.sum(h ** 2)
    tail *= np.sqrt(e_direct / np.sum(tail ** 2) / 10 ** (drr_db / 10))
    return h + tail

def mic(x):
    return sps.sosfilt(sps.butter(1, 100, "highpass", fs=FS, output="sos"), x)

def acoustic(x, rng, drr_db=10.0, ambient_db=-35.0):
    y = mic(sps.fftconvolve(speaker(x, rng), room_ir(rng, drr_db=drr_db))[: len(x)])
    p = np.mean(y ** 2)
    return y + rng.standard_normal(len(y)) * np.sqrt(p * 10 ** (ambient_db / 10))

def resample_ppm(x, ppm):
    if ppm == 0: return x
    up = sps.resample_poly(x, 6, 1)
    r = 1 + ppm * 1e-6
    tn = np.arange(0, len(up) - 1, r)
    y = np.interp(tn, np.arange(len(up)), up)
    return sps.resample_poly(y, 1, 6)

def freq_shift(x, hz):
    if hz == 0: return x
    z = sps.hilbert(x)
    return np.real(z * np.exp(2j * np.pi * hz * np.arange(len(x)) / FS))

def fm_channel(x, snr_db, rng, acoustic_coupling=False, ppm=0.0, cfo_hz=0.0,
               limiter=3.0, squelch_open=0.25, squelch_tail=0.15, pad=0.5, drr_db=10.0):
    x = np.concatenate([np.zeros(int(pad * FS)), x, np.zeros(int(pad * FS))])
    if acoustic_coupling:
        x = acoustic(x, rng, drr_db)
    # TX radio
    s = preemph(x)
    rms = np.sqrt(np.mean(s[np.abs(s) > 1e-6] ** 2))
    s = np.clip(s, -limiter * rms, limiter * rms)          # deviation limiter
    s = sps.sosfilt(VOICE_SOS, s)
    # FM noise (pre-emphasis shaped => white after de-emphasis)
    nz = preemph(rng.standard_normal(len(s)))
    sig = sps.sosfilt(VOICE_SOS, deemph(s))
    noi = sps.sosfilt(VOICE_SOS, deemph(nz))
    act = np.abs(x) > 1e-6
    ps = np.mean(sig[act] ** 2) if act.any() else np.mean(sig ** 2)
    noi *= np.sqrt(ps / np.mean(noi ** 2) / 10 ** (snr_db / 10))
    y = sig + noi
    # squelch: carrier present only during the burst; first squelch_open s muted; tail burst
    on = np.flatnonzero(act)
    i0, i1 = on[0], on[-1]
    out = np.zeros_like(y)
    j0 = i0 + int(squelch_open * FS)
    out[j0:i1] = y[j0:i1]
    nt = int(squelch_tail * FS)
    out[i1:i1 + nt] = rng.standard_normal(min(nt, len(out) - i1)) * np.sqrt(ps) * 1.5  # squelch crash
    y = out
    if acoustic_coupling:
        y = acoustic(y, rng, drr_db)
    y = resample_ppm(y, ppm)
    y = freq_shift(y, cfo_hz)
    y += rng.standard_normal(len(y)) * 1e-4 * np.sqrt(ps)  # ADC floor
    return y / (np.max(np.abs(y)) + 1e-12) * 0.8
