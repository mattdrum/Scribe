"""QUILL-HF fast-level sample-level PHY: waveforms, impairments, PA models. fs = 2000 Hz complex baseband."""
import numpy as np
from math import erfc, sqrt, log, pi

FS = 2000.0
COSTAS7 = [3, 1, 4, 0, 6, 5, 2]
PRE_BD, PRE_SPS, PRE_SPACING = 50.0, 40, 50.0          # 7 tones, 50 Hz apart: 350 Hz occupied
PRE_TONES = np.array([(c + r) % 7 for r in range(8) for c in COSTAS7])   # 56 symbols = 1.12 s
PRE_LEN = len(PRE_TONES) * PRE_SPS
HDR_S = 0.88                                           # header slot (repetition-coded, not simulated)

def rrc(alpha, sps, span):
    t = np.arange(-span * sps, span * sps + 1) / sps
    h = np.zeros_like(t)
    for i, x in enumerate(t):
        if abs(x) < 1e-9: h[i] = 1 - alpha + 4 * alpha / pi
        elif abs(abs(x) - 1 / (4 * alpha)) < 1e-9:
            h[i] = alpha / sqrt(2) * ((1 + 2 / pi) * np.sin(pi / (4 * alpha)) + (1 - 2 / pi) * np.cos(pi / (4 * alpha)))
        else:
            h[i] = (np.sin(pi * x * (1 - alpha)) + 4 * alpha * x * np.cos(pi * x * (1 + alpha))) / (pi * x * (1 - (4 * alpha * x) ** 2))
    return h / np.sqrt((h ** 2).sum())

def gen_preamble():
    f = (PRE_TONES - 3) * PRE_SPACING
    return np.exp(1j * 2 * np.pi * np.cumsum(np.repeat(f, PRE_SPS)) / FS)

# ---------------- multicarrier QPSK (F2/F3)
class MC:
    def __init__(s, Nc, rs, spacing, P, alpha=0.25):
        s.Nc, s.rs, s.spacing, s.P, s.alpha = Nc, rs, spacing, P, alpha
        s.sps = int(round(FS / rs)); s.h = rrc(alpha, s.sps, 8)
        s.fk = (np.arange(Nc) - (Nc - 1) / 2) * spacing
    def layout(s, ndc):
        S = ndc + int(np.ceil(ndc / (s.P - 1))) + 1
        sl = np.arange(S); dat = sl[sl % s.P != 0][:ndc]; S = dat[-1] + 1
        pil = sl[(sl % s.P == 0) & (sl < S)]
        return S, pil, dat
    def modulate(s, grid):
        Nc, S = grid.shape; n = S * s.sps; L = len(s.h); t = np.arange(n + L - 1) / FS
        out = np.zeros(n + L - 1, complex)
        for k in range(Nc):
            up = np.zeros(n, complex); up[::s.sps] = grid[k]
            out += np.convolve(up, s.h) * np.exp(2j * np.pi * s.fk[k] * (t - (L // 2) / FS))
        x = out[L // 2: L // 2 + n]
        return x / np.sqrt(Nc / s.sps)                    # unit average power

# ---------------- GMSK with pilot runs (constant envelope)
class GMSK:
    def __init__(s, rb=500.0, BT=0.3, blk=64, npil=8):
        s.rb, s.BT, s.blk, s.npil = rb, BT, blk, npil
        s.sps = int(round(FS / rb))
        tt = (np.arange(-3 * s.sps, 3 * s.sps + 1) + 0.5) / s.sps   # symbols
        k = 2 * pi * BT / sqrt(log(2))
        Q = lambda x: 0.5 * erfc(x / sqrt(2))
        g = np.array([Q(k * (x - 0.5)) - Q(k * (x + 0.5)) for x in tt])
        s.g = g / g.sum()                                  # integrates to 1 -> pi/2 per symbol
        rng = np.random.default_rng(99)
        s.pilot = 1 - 2.0 * rng.integers(0, 2, npil)       # fixed known pilot run
    def layout(s, nd):
        ndb = s.blk - s.npil; nb = int(np.ceil(nd / ndb)); N = nb * s.blk
        idx = np.arange(N); isp = (idx % s.blk) < s.npil
        return N, np.nonzero(isp)[0], np.nonzero(~isp)[0][:nd], nb
    def modulate(s, d):                                    # d: +-1 symbols (pilots included)
        alpha = d * np.concatenate([[1.0], d[:-1]])        # differential precoding -> a_k = j^k d_k
        up = np.zeros(len(d) * s.sps); up[::s.sps] = alpha
        fr = np.convolve(up, s.g)[len(s.g) // 2: len(s.g) // 2 + len(up)]
        return np.exp(1j * (pi / 2) * np.cumsum(fr))

# ---------------- noncoherent 4-FSK (F1) for spectra/PA only
def gen_fsk(syms, rs=110.0, M=4):
    sps = FS / rs; n = int(len(syms) * sps)
    f = (syms[(np.arange(n) / sps).astype(int)] - (M - 1) / 2) * rs
    return np.exp(1j * 2 * np.pi * np.cumsum(f) / FS)

# ---------------- PA models (input normalised to unit average power)
def pa(x, ibo_db, kind="rapp", p=2.0):
    asat = 10 ** (ibo_db / 20)
    a = np.abs(x)
    if kind == "clip": g = np.minimum(a, asat)
    elif kind == "rapp": g = a / (1 + (a / asat) ** (2 * p)) ** (1 / (2 * p))
    else: return x, 1.0
    return x * np.where(a > 0, g / np.maximum(a, 1e-12), 0), asat ** 2   # output, PEP (saturation power)

# ---------------- channel: fading, offset, drift, phase noise, sample clock, AWGN
def doppler_proc(n, rate, fd, rng):
    nfft = 1 << int(np.ceil(np.log2(n * 2 + 64)))
    f = np.fft.fftfreq(nfft, 1 / rate); sig = max(fd / 2, 1e-6)
    H = np.exp(-f ** 2 / (2 * sig ** 2)); H /= np.sqrt((H ** 2).sum())
    w = (rng.normal(size=nfft) + 1j * rng.normal(size=nfft)) / np.sqrt(2)
    return (np.fft.ifft(np.fft.fft(w) * H) * np.sqrt(nfft))[:n]

def channel(x, snr_db, rng, ref_power=1.0, fd=None, tau=0.002, f0=0.0, drift=0.0, pn=False, ppm=0.0,
            lead=1.5, tail=0.5):
    """x at unit-ish power; SNR referenced to ref_power in 2500 Hz. Returns y and the true
    preamble start sample."""
    n0 = int(lead * FS)
    x = np.concatenate([np.zeros(n0, complex), x, np.zeros(int(tail * FS), complex)])
    n = len(x); t = np.arange(n) / FS
    if ppm:   # combined TX/RX sample-clock error: receiver samples at t*(1+ppm)
        tt = t * (1 + ppm * 1e-6)
        x = np.interp(tt, t, x.real) + 1j * np.interp(tt, t, x.imag)
    if fd:
        L = int(n / FS * 50) + 8; tl = np.arange(L) / 50.0
        g1 = doppler_proc(L, 50.0, fd, rng); g2 = doppler_proc(L, 50.0, fd, rng)
        G1 = np.interp(t, tl, g1.real) + 1j * np.interp(t, tl, g1.imag)
        G2 = np.interp(t, tl, g2.real) + 1j * np.interp(t, tl, g2.imag)
        d = int(round(tau * FS)); xd = np.concatenate([np.zeros(d, complex), x[:-d]])
        x = (G1 * x + G2 * xd) / np.sqrt(2)
    th = 2 * np.pi * (f0 * t + 0.5 * drift * t ** 2)
    if pn:   # TCXO-less rig model (pessimistic): Wiener phase L(10 Hz) = -60 dBc/Hz
             # plus random-walk frequency wander 0.02 Hz/sqrt(s)
        beta = pi * 100 * 1e-6
        th += np.cumsum(rng.normal(scale=np.sqrt(2 * pi * beta / FS), size=n))
        fw = np.cumsum(rng.normal(scale=0.02 / np.sqrt(FS), size=n))
        th += 2 * np.pi * np.cumsum(fw) / FS
    x = x * np.exp(1j * th)
    sig2 = ref_power * FS / (10 ** (snr_db / 10) * 2500)
    y = x + np.sqrt(sig2 / 2) * (rng.normal(size=n) + 1j * rng.normal(size=n))
    return y, n0
