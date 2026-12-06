"""QUILL-HF fast-level receivers: preamble acquisition, timing, pilot-aided Kalman (RTS)
frequency tracking, Wiener channel estimation, MC-QPSK demapper and GMSK BCJR equaliser."""
import numpy as np
from numba import njit
from scipy.interpolate import CubicSpline
from quill_phy import FS, PRE_TONES, PRE_SPS, PRE_SPACING, PRE_LEN, gen_preamble, rrc

PRE = gen_preamble()
NF, HOP = 800, 10                       # 2.5 Hz STFT bins, 5 ms hop
TB = np.round((PRE_TONES - 3) * PRE_SPACING / 2.5).astype(int)
TB7 = np.round((np.arange(7) - 3) * PRE_SPACING / 2.5).astype(int)

# ------------------------------------------------------------------ acquisition
def acquire(y, search_s=3.0, fmax=30.0, *, template=None):
    template = PRE if template is None else template
    if np.shape(template) != (PRE_LEN,):
        raise ValueError("unexpected acquisition template length")
    nseg = int(search_s * FS) + PRE_LEN
    seg = y[:nseg]
    nfr = (len(seg) - PRE_SPS) // HOP + 1
    idx = np.arange(nfr)[:, None] * HOP + np.arange(PRE_SPS)[None, :]
    E = np.abs(np.fft.fft(seg[idx], NF, axis=1)) ** 2            # (frames, NF)
    nstart = int(search_s * FS) // HOP
    best = (-1, 0, 0)
    ob = np.arange(-int(fmax / 2.5), int(fmax / 2.5) + 1)
    K = len(PRE_TONES); step = PRE_SPS // HOP
    for b in ob:
        E7 = E[:, (TB7 + b) % NF]                                   # (frames, 7)
        es = np.zeros(nstart); ea = np.zeros(nstart)
        for k in range(K):
            sl = slice(k * step, k * step + nstart)
            es += E7[sl, PRE_TONES[k]]; ea += E7[sl].sum(1)
        m = es / ((ea - es) / 6 + 1e-30)
        i = int(np.argmax(m))
        if m[i] > best[0]: best = (m[i], i, b)
    return refine_acquisition(y, template, *best)


def refine_acquisition(y, template, metric, i0, b0):
    # fine timing/frequency: semi-coherent (4 x 0.28 s segments) correlation with the known
    # phase-continuous preamble, then full coherent refinement (parabolic interpolation)
    nseg4 = 4; Ls = PRE_LEN // nseg4
    tl = np.arange(Ls) / FS
    fg = np.arange(b0 * 2.5 - 3.0, b0 * 2.5 + 3.001, 0.1)
    Eg = np.exp(-2j * np.pi * fg[:, None] * tl[None, :])
    bestf = (-1, 0, 0)
    for tau in range(max(0, i0 * HOP - 6), i0 * HOP + 7):
        seg = (y[tau: tau + PRE_LEN] * np.conj(template)).reshape(nseg4, Ls)
        v = np.sum(np.abs(Eg @ seg.T) ** 2, 1)
        j = int(np.argmax(v))
        if v[j] > bestf[0]: bestf = (v[j], tau, fg[j])
    _, tau, f = bestf
    seg = y[tau: tau + PRE_LEN] * np.conj(template)
    t = np.arange(PRE_LEN) / FS
    fg = np.arange(f - 0.4, f + 0.4001, 0.02)
    C = np.abs(np.exp(-2j * np.pi * fg[:, None] * t[None, :]) @ seg)
    j = int(np.argmax(C))
    if 0 < j < len(fg) - 1:
        a, b, c = C[j - 1], C[j], C[j + 1]; d = 0.5 * (a - c) / (a - 2 * b + c + 1e-30)
        fhat = fg[j] + d * 0.02
    else: fhat = fg[j]
    return metric, tau, fhat

# ------------------------------------------------------------------ Kalman/RTS frequency smoother
def track_freq(P, tp, nvar_meas, q_f=0.01, q_a=1e-4, f_init_var=1.0, a_init_var=0.25):
    """P: (M, C) complex pilot observations (C = carriers or taps) at times tp (M,).
    Returns smoothed frequency (Hz) and phase (rad) at tp. Measurement = phase increment of
    sum_c conj(P[m-1]) P[m], unwrapped about the prediction (PLL-like forward pass)."""
    M = len(tp); x = np.zeros(2); Pc = np.diag([f_init_var, a_init_var])
    xs = np.zeros((M, 2)); Ps = np.zeros((M, 2, 2)); xp_ = np.zeros((M, 2)); Pp_ = np.zeros((M, 2, 2))
    xs[0] = x; Ps[0] = Pc; xp_[0] = x; Pp_[0] = Pc
    for m in range(1, M):
        dt = tp[m] - tp[m - 1]
        F = np.array([[1, dt], [0, 1]])
        Q = q_a * np.array([[dt ** 3 / 3, dt ** 2 / 2], [dt ** 2 / 2, dt]]) + q_f * np.array([[dt, 0], [0, 0]])
        xp = F @ x; Pp = F @ Pc @ F.T + Q
        D = np.sum(np.conj(P[m - 1]) * P[m]) * np.exp(-2j * np.pi * xp[0] * dt)
        z = xp[0] + np.angle(D) / (2 * np.pi * dt)
        R = nvar_meas / (2 * np.pi * dt) ** 2
        S = Pp[0, 0] + R; Kg = Pp[:, 0] / S
        x = xp + Kg * (z - xp[0]); Pc = Pp - np.outer(Kg, Pp[0])
        xs[m] = x; Ps[m] = Pc; xp_[m] = xp; Pp_[m] = Pp
    for m in range(M - 2, -1, -1):          # RTS
        dt = tp[m + 1] - tp[m]; F = np.array([[1, dt], [0, 1]])
        G = Ps[m] @ F.T @ np.linalg.inv(Pp_[m + 1])
        xs[m] = xs[m] + G @ (xs[m + 1] - xp_[m + 1]); Ps[m] = Ps[m] + G @ (Ps[m + 1] - Pp_[m + 1]) @ G.T
    f = xs[:, 0]
    ph = np.concatenate([[0], np.cumsum(np.pi * (f[1:] + f[:-1]) * np.diff(tp))])
    return f, ph

def wiener_matrix(t_out, t_in, nvar, fd_des=2.0):
    sig = fd_des / 2
    R = lambda a, b: np.exp(-np.pi ** 2 * sig ** 2 * (a[:, None] - b[None, :]) ** 2)
    Rii = R(t_in, t_in); Roi = R(t_out, t_in)
    W = Roi @ np.linalg.inv(Rii + nvar * np.eye(len(t_in)))
    mse = np.maximum(1 - np.sum(W * Roi, 1), 0)
    return W, mse

def noise_var(z_lead):
    return np.mean(np.abs(z_lead) ** 2)

def energy_timing(Z, base, sps, nsym, seg=160, rng_s=None):
    """Z: list of oversampled MF outputs; returns fractional timing offset per symbol (linear fit)."""
    rng_s = rng_s or sps // 2
    shifts = np.arange(-rng_s, rng_s + 1)
    cs, ts = [], []
    for s0 in range(0, nsym - seg // 2, seg):
        k = np.arange(s0, min(nsym, s0 + seg))
        e = np.array([sum(np.sum(np.abs(z[base + k * sps + s]) ** 2) for z in Z) for s in shifts])
        j = int(np.argmax(e))
        d = 0.0
        if 0 < j < len(e) - 1:
            a, b, c = e[j - 1], e[j], e[j + 1]; d = 0.5 * (a - c) / (a - 2 * b + c + 1e-30)
        cs.append(shifts[j] + d); ts.append(k.mean())
    ts, cs = np.array(ts), np.array(cs)
    A = np.stack([np.ones_like(ts), ts], 1)
    coef = np.linalg.lstsq(A, cs, rcond=None)[0]
    for _ in range(2):  # robust re-fit
        r = cs - A @ coef; keep = np.abs(r) < max(2.5 * np.std(r), 1.0)
        if keep.sum() > 3: coef = np.linalg.lstsq(A[keep], cs[keep], rcond=None)[0]
    return coef[0] + coef[1] * np.arange(nsym)

def sample_at(z, pos):
    return np.interp(pos, np.arange(len(z)), z.real) + 1j * np.interp(pos, np.arange(len(z)), z.imag)

# ------------------------------------------------------------------ MC-QPSK receiver (F2/F3)
def rx_mc(y, mc, layout, tau, fhat, n_lead_noise, data_off, track=True, passes=2):
    """Two passes: pass 1 estimates the frequency trajectory from pilots, which is then removed
    at sample level (before the matched filters) so large drifts cause no MF mismatch/ICI;
    pass 2 re-estimates timing and the residual phase, then Wiener channel estimation."""
    S, pil, dat = layout
    t = np.arange(len(y)) / FS
    y = y * np.exp(-2j * np.pi * fhat * (t - tau / FS))
    L = len(mc.h); base = tau + data_off
    for ps in range(passes if track else 1):
        Z = [np.convolve(y * np.exp(-2j * np.pi * mc.fk[k] * t), mc.h)[L // 2: L // 2 + len(y)] for k in range(mc.Nc)]
        s2 = np.mean([noise_var(z[200: n_lead_noise - 200]) for z in Z])
        toff = energy_timing(Z, base, mc.sps, S)
        pos = base + np.arange(S) * mc.sps + toff
        Ys = np.stack([sample_at(z, pos) for z in Z]) / np.sqrt(s2)   # unit noise
        tsym = pos / FS
        Pm = Ys[:, pil].T
        esn0 = max(np.mean(np.abs(Pm) ** 2) - 1, 1e-3)
        if not track: break
        nv = 1 / (mc.Nc * esn0) + 1 / (2 * mc.Nc * esn0 ** 2) + 0.05
        f, ph = track_freq(Pm, tsym[pil], nv)
        if ps < passes - 1:
            # remove trajectory at sample level; extrapolate linearly in frequency outside the data
            tp = tsym[pil]
            fs_ = np.interp(t, tp, f)
            phs = 2 * np.pi * np.cumsum(fs_) / FS
            phs -= np.interp(tp[0], t, phs)
            y = y * np.exp(-1j * phs)
        else:
            Ys = Ys * np.exp(-1j * np.interp(tsym, tsym[pil], ph))[None, :]
    W, mse = wiener_matrix(tsym[dat], tsym[pil], 1 / esn0)
    hd = (Ys[:, pil] / np.sqrt(esn0)) @ W.T
    z = np.conj(hd) * Ys[:, dat]
    scale = 1 / (1 + esn0 * mse)[None, :]
    llr = np.empty((mc.Nc, len(dat), 2))
    llr[..., 0] = 4 * np.sqrt(esn0 / 2) * z.real * scale
    llr[..., 1] = 4 * np.sqrt(esn0 / 2) * z.imag * scale
    return llr, dict(esn0=esn0, toff=toff)

# ------------------------------------------------------------------ GMSK receiver
@njit(cache=True)
def bcjr4(o, g, s2, la):
    """o[k] depends on d_k (g[k,0]), d_{k-1}, d_{k-2}, d_{k-3}. 8 states (d_{k-1},d_{k-2},d_{k-3}).
    Returns APP LLR (log P(+1)/P(-1)). la: a-priori LLRs."""
    N = len(o); NS = 8
    alpha = np.full((N + 1, NS), -1e30); alpha[0, :] = 0.0
    beta = np.full((N + 1, NS), 0.0)
    sv = np.empty((NS, 3))
    for s in range(NS):
        for b in range(3): sv[s, b] = 1.0 - 2.0 * ((s >> b) & 1)
    gam = np.empty((N, NS, 2))
    for k in range(N):
        for s in range(NS):
            for u in range(2):
                du = 1.0 - 2.0 * u
                m = g[k, 0] * du + g[k, 1] * sv[s, 0] + g[k, 2] * sv[s, 1] + g[k, 3] * sv[s, 2]
                e = o[k] - m
                gam[k, s, u] = -(e.real * e.real + e.imag * e.imag) / s2 + 0.5 * du * la[k]
    for k in range(N):
        mx = -1e30
        for s in range(NS):
            for u in range(2):
                ns = ((s << 1) | u) & 7
                v = alpha[k, s] + gam[k, s, u]
                a = alpha[k + 1, ns]
                alpha[k + 1, ns] = max(a, v) + np.log1p(np.exp(-abs(a - v)))
        for s in range(NS):
            if alpha[k + 1, s] > mx: mx = alpha[k + 1, s]
        for s in range(NS): alpha[k + 1, s] -= mx
    for k in range(N - 1, -1, -1):
        tmp = np.full(NS, -1e30)
        for s in range(NS):
            for u in range(2):
                ns = ((s << 1) | u) & 7
                v = beta[k + 1, ns] + gam[k, s, u]
                tmp[s] = max(tmp[s], v) + np.log1p(np.exp(-abs(tmp[s] - v)))
        mx = tmp.max()
        for s in range(NS): beta[k, s] = tmp[s] - mx
    llr = np.empty(N)
    for k in range(N):
        p = np.full(2, -1e30)
        for s in range(NS):
            for u in range(2):
                ns = ((s << 1) | u) & 7
                v = alpha[k, s] + gam[k, s, u] + beta[k + 1, ns]
                p[u] = max(p[u], v) + np.log1p(np.exp(-abs(p[u] - v)))
        llr[k] = p[0] - p[1]
    return llr

def rx_gmsk(y, gm, layout, tau, fhat, n_lead_noise, data_off, nhdr, track=True, up=4):
    N, pil, dat, nb = layout
    sps = gm.sps
    t = np.arange(len(y)) / FS
    y = y * np.exp(-2j * np.pi * fhat * (t - tau / FS))
    h = rrc(0.5, sps, 6); L = len(h)
    z = np.convolve(y, h)[L // 2: L // 2 + len(y)]
    s2 = noise_var(z[200: n_lead_noise - 200])
    if s2 == 0:
        # A file can contain exact digital silence ahead of a noiseless burst.
        # Give the soft decoder a finite high-SNR reference in that case.
        s2 = max(float(np.max(abs(z)) ** 2) * 1e-6, np.finfo(float).tiny)
    if up > 1:   # band-limited interpolation: upsample the MF output, then linear interpolation is accurate
        from scipy.signal import resample_poly
        zu = resample_poly(z, up, 1)
        gi = np.arange(len(zu)) / up
        sample_at = lambda _z, pos: np.interp(pos, gi, zu.real) + 1j * np.interp(pos, gi, zu.imag)
    else:
        sample_at = globals()["sample_at"]
    base = tau + data_off + 1                                        # +1: GMSK/MF pulse centre
    Ntot = nhdr + N
    kabs = np.arange(Ntot)
    rot = (1j) ** (-(kabs % 4))
    pst = np.arange(nb) * gm.blk                                     # pilot-run starts (data index)
    a_p = gm.pilot
    # timing: composite (pulse x channel) delay profile from pilot correlations on a 1-sample grid,
    # noise floor removed; the energy centroid per 2 s segment, then a robust linear fit (clock ppm).
    # Sampling is set half a symbol before the centroid so the 4-tap window (-1..2) is centred on it.
    shifts = np.arange(-3 * sps, 3 * sps + 1)
    core = np.arange(2, gm.npil - 2)                                   # pilots with known neighbours
    kk = nhdr + pst[:, None] + core[None, :]
    rotk = (1j) ** (-(kk % 4))
    prof = np.empty((nb, len(shifts)))
    for i, sh in enumerate(shifts):
        rv = sample_at(z, base + kk * sps + sh) * rotk
        prof[:, i] = np.abs((rv * a_p[core][None, :]).sum(1)) ** 2
    segb = max(4, int(2.0 * gm.rb / gm.blk))
    sm = np.ones(sps + 1)                                             # ~1-symbol energy window
    cs, ts = [], []
    for b0 in range(0, nb, segb):
        bb = np.arange(b0, min(nb, b0 + segb))
        p = prof[bb].mean(0)
        p = np.maximum(p - np.percentile(p, 25), 0)                   # floor: noise + data leakage
        c0 = shifts[int(np.argmax(np.convolve(p, sm, "same")))]
        for _ in range(2):                                            # local centroid, +-1.5 symbols
            w = np.abs(shifts - c0) <= 1.5 * sps
            if p[w].sum() <= 0: break
            c0 = np.sum(shifts[w] * p[w]) / p[w].sum()
        cs.append(c0); ts.append(nhdr + pst[bb].mean())
    ts, cs = np.array(ts), np.array(cs)
    A = np.stack([np.ones_like(ts), ts], 1)
    coef = np.linalg.lstsq(A, cs, rcond=None)[0]
    for _ in range(2):
        rres = cs - A @ coef; keep = np.abs(rres) < max(2.5 * np.std(rres), 0.5)
        if keep.sum() > 3: coef = np.linalg.lstsq(A[keep], cs[keep], rcond=None)[0]
    coef[0] -= sps / 2
    toff = coef[0] + coef[1] * kabs
    r = sample_at(z, base + kabs * sps + toff) * rot / np.sqrt(s2)  # unit noise, derotated
    tk = (base + kabs * sps + toff) / FS
    # LS taps per pilot run: model r_n = sum_{m=-1..2} g_m d_{n-m}; equations n = p+2..p+6
    nE = np.arange(2, gm.npil - 1)
    Am = np.stack([a_p[nE + 1], a_p[nE], a_p[nE - 1], a_p[nE - 2]], 1)      # (5, 4)
    pinv = np.linalg.pinv(Am); covd = np.real(np.diag(np.linalg.inv(Am.T @ Am)))
    def taps_ls(rv):
        obs = rv[nhdr + pst[:, None] + nE[None, :]]                       # (nb, 5)
        return obs @ pinv.T                                              # (nb, 4)
    tp = tk[nhdr + pst + gm.npil // 2]
    G = taps_ls(r)
    if track:
        gpow = max(np.mean(np.sum(np.abs(G) ** 2, 1)) - covd.sum(), 1e-3)
        nv = (covd.sum() / gpow) * 2 + 0.05
        f, ph = track_freq(G, tp, nv)
        r = r * np.exp(-1j * np.interp(tk, tp, ph))
        G = taps_ls(r)
    # Wiener smoothing of each tap over blocks, then linear interpolation to every symbol
    gpow = np.maximum(np.mean(np.abs(G) ** 2, 0) - covd, 1e-4)
    Gs = np.zeros_like(G)
    for m in range(4):
        W, _ = wiener_matrix(tp, tp, covd[m] / gpow[m])
        Gs[:, m] = W @ G[:, m]
    gk = np.stack([np.interp(tk, tp, Gs[:, m].real) + 1j * np.interp(tk, tp, Gs[:, m].imag) for m in range(4)], 1)
    # BCJR observation: r_n depends on d_{n+1} (tap -1) .. d_{n-2}; so o_k = r_{k-1} depends on d_k..d_{k-3}
    o = np.concatenate([[0], r[:-1]])
    gk2 = np.concatenate([gk[:1], gk[:-1]])
    la = np.zeros(Ntot)
    pidx = nhdr + pst[:, None] + np.arange(gm.npil)[None, :]
    la[pidx.ravel()] = 30 * np.tile(a_p, nb)
    app = bcjr4(o.astype(np.complex128), gk2.astype(np.complex128), 1.0, la)
    return app[nhdr + dat], dict(toff=toff)
