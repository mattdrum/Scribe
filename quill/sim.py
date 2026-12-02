"""Message-error-rate simulation for the VR1 HF single-block mode candidates.
Channel: AWGN, or 2-path Rayleigh (Watterson-like, Gaussian Doppler spectrum, equal paths)
evaluated at tone level (delay << symbol, Doppler << tone spacing). Genie timing/frequency;
sync/pilot energy is charged in the SNR. SNR is referenced to 2500 Hz."""
import numpy as np, json, sys, time
from ldpc import IRA, decode

def doppler_proc(nsym, rs, fd, rng):
    """Complex Gaussian fading process sampled at rs, Gaussian Doppler PSD with 2-sigma = fd."""
    nfft = 1 << int(np.ceil(np.log2(nsym * 2 + 64)))
    f = np.fft.fftfreq(nfft, 1 / rs)
    sig = max(fd / 2, 1e-6)
    H = np.exp(-f ** 2 / (2 * sig ** 2)); H /= np.sqrt((H ** 2).sum())
    w = (rng.normal(size=nfft) + 1j * rng.normal(size=nfft)) / np.sqrt(2)
    x = np.fft.ifft(np.fft.fft(w) * H) * np.sqrt(nfft)
    return x[:nsym]

def run_mfsk(M, rs, k_bits, rate, sync_frac, snrs, ch, nframes, seed=0, maxit=60):
    code = IRA(k_bits, rate, seed=seed)
    bps = int(np.log2(M)); n = code.n
    nsym = int(np.ceil(n / bps)); npad = nsym * bps - n
    rng = np.random.default_rng(seed + 1)
    perm = rng.permutation(nsym * bps)  # block bit interleaver over the whole message
    gray = np.arange(M) ^ (np.arange(M) >> 1)
    labels = np.zeros((M, bps), np.uint8)
    for s in range(M):
        for b in range(bps): labels[gray[s], b] = (s >> b) & 1  # tone index -> bits
    tone_of = np.zeros(M, np.int64)
    for t in range(M): tone_of[int("".join(str(x) for x in labels[t][::-1]), 2)] = t
    res = []
    for snr in snrs:
        esn0 = 10 ** (snr / 10) * 2500 / rs * (1 - sync_frac)  # energy left for data symbols
        a = np.sqrt(esn0); fails = 0; its = 0
        for fr in range(nframes):
            u = rng.integers(0, 2, k_bits).astype(np.uint8)
            c = np.concatenate([code.encode(u), np.zeros(npad, np.uint8)])
            ci = c[perm].reshape(nsym, bps)
            sym_val = (ci * (1 << np.arange(bps))).sum(1)
            tones = tone_of[sym_val]
            y = (rng.normal(size=(nsym, M)) + 1j * rng.normal(size=(nsym, M))) / np.sqrt(2)
            if ch == "awgn":
                h = np.ones(nsym)
            else:
                fd, tau = ch
                S = 8  # fading sampled 8x per symbol -> within-symbol variation and ICI
                tsym = int(nsym / (1 - sync_frac)) + 2  # fading evolves through sync symbols too
                g1 = doppler_proc(tsym * S, rs * S, fd, rng).reshape(tsym, S)
                g2 = doppler_proc(tsym * S, rs * S, fd, rng).reshape(tsym, S)
                idx = (np.arange(nsym) / (1 - sync_frac)).astype(int)
                fk = tones * rs  # tone frequency offset within the channel
                hs = (g1[idx] + g2[idx] * np.exp(-2j * np.pi * fk * tau)[:, None]) / np.sqrt(2)
                ph = np.exp(2j * np.pi * rng.random(nsym))
                for dlt in range(-2, 3):
                    D = (hs * np.exp(-2j * np.pi * dlt * np.arange(S) / S)).mean(1)
                    j = tones + dlt; ok_ = (j >= 0) & (j < M)
                    y[np.nonzero(ok_)[0], j[ok_]] += a * D[ok_] * ph[ok_]
                h = None
            if h is not None:
                y[np.arange(nsym), tones] += a * h * np.exp(2j * np.pi * rng.random(nsym))
            e = np.abs(y) ** 2
            if ch == "awgn":
                from scipy.special import i0e
                r = np.sqrt(e); x = 2 * a * r; met = np.log(i0e(x)) + x
            else:
                met = e * esn0 / (1 + esn0)
            mm = met - met.max(1, keepdims=True)
            llr = np.empty((nsym, bps))
            for b in range(bps):
                b0 = labels[:, b] == 0
                llr[:, b] = np.log(np.exp(mm[:, b0]).sum(1)) - np.log(np.exp(mm[:, ~b0]).sum(1))
            L = np.empty(nsym * bps); L[perm] = llr.reshape(-1)
            L = np.clip(L[:n], -30, 30)
            hard, it, ok = decode(code.H, L, maxit)
            its += it
            if not ok or np.any(hard[:k_bits] != u): fails += 1
        res.append((snr, fails / nframes, its / nframes))
        print(f"  M={M} rs={rs} K={k_bits} r={rate:.2f} ch={ch} SNR {snr:+.1f} dB  MER {fails/nframes:.3f}  it {its/nframes:.1f}", flush=True)
        if fails == 0 and len(res) >= 2 and res[-2][1] < 0.02: break
    return res

def run_bpsk(rs, k_bits, rate, pilot_every, win, snrs, ch, nframes, seed=0, maxit=60):
    """Coherent BPSK, one pilot after every (pilot_every-1) data symbols; channel estimate =
    moving average of the nearest `win` pilots (time-varying flat fading)."""
    code = IRA(k_bits, rate, seed=seed); n = code.n
    rng = np.random.default_rng(seed + 7)
    perm = rng.permutation(n)
    ndata = n; npil = int(np.ceil(ndata / (pilot_every - 1))) + 1
    ntot = ndata + npil
    pil_pos = np.arange(npil) * pilot_every; pil_pos = pil_pos[pil_pos < ntot]
    mask = np.ones(ntot, bool); mask[pil_pos] = False
    data_pos = np.nonzero(mask)[0][:ndata]
    res = []
    for snr in snrs:
        esn0 = 10 ** (snr / 10) * 2500 / rs
        fails = 0
        for fr in range(nframes):
            u = rng.integers(0, 2, k_bits).astype(np.uint8)
            c = code.encode(u)[perm]
            x = np.ones(ntot); x[data_pos] = 1 - 2.0 * c
            if ch == "awgn":
                h = np.ones(ntot) * np.exp(2j * np.pi * rng.random())
            else:
                fd, tau = ch  # 40 Hz wide: 2 paths combine to flat fading
                h = (doppler_proc(ntot, rs, fd, rng) + doppler_proc(ntot, rs, fd, rng)) / np.sqrt(2)
            y = np.sqrt(esn0) * h * x + (rng.normal(size=ntot) + 1j * rng.normal(size=ntot)) / np.sqrt(2)
            yp = y[pil_pos] / np.sqrt(esn0)
            # smoothed pilot estimate, interpolated to every symbol
            ker = np.ones(win) / win
            hp = np.convolve(yp, ker, mode="same")
            hi = np.interp(np.arange(ntot), pil_pos, hp.real) + 1j * np.interp(np.arange(ntot), pil_pos, hp.imag)
            llr_full = 4 * np.sqrt(esn0) * np.real(np.conj(hi) * y)
            L = np.empty(n); L[perm] = llr_full[data_pos]
            hard, it, ok = decode(code.H, np.clip(L, -30, 30), maxit)
            if not ok or np.any(hard[:k_bits] != u): fails += 1
        res.append((snr, fails / nframes, 0))
        print(f"  BPSK rs={rs} K={k_bits} r={rate:.2f} ch={ch} SNR {snr:+.1f} MER {fails/nframes:.3f}", flush=True)
        if fails == 0 and len(res) >= 2 and res[-2][1] < 0.02: break
    return res

if __name__ == "__main__":
    nf = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    POOR = (1.0, 0.002)   # ITU-R F.1487 mid-latitude disturbed / CCIR Poor: 1 Hz, 2 ms
    MOD = (0.5, 0.001)    # CCIR Moderate: 0.5 Hz, 1 ms
    out = {}
    t0 = time.time()
    jobs = [
        ("H2 16FSK r1/3 K2048 AWGN", lambda: run_mfsk(16, 6.25, 2048, 1/3, 1/12, np.arange(-22, -16, 0.5), "awgn", nf)),
        ("H2 16FSK r1/3 K2048 2-path 1Hz/2ms", lambda: run_mfsk(16, 6.25, 2048, 1/3, 1/12, np.arange(-21, -13, 0.5), POOR, nf)),
        ("H2 16FSK r1/3 K512 AWGN", lambda: run_mfsk(16, 6.25, 512, 1/3, 1/12, np.arange(-22, -15, 0.5), "awgn", nf)),
        ("H2 16FSK r1/2 K2048 AWGN", lambda: run_mfsk(16, 6.25, 2048, 1/2, 1/12, np.arange(-21, -15, 0.5), "awgn", nf)),
        ("H3 32FSK r1/2 K2048 AWGN", lambda: run_mfsk(32, 7.8125, 2048, 1/2, 1/12, np.arange(-19, -13, 0.5), "awgn", nf)),
        ("H3 32FSK r1/2 K2048 2-path 1Hz/2ms", lambda: run_mfsk(32, 7.8125, 2048, 1/2, 1/12, np.arange(-18, -10, 0.5), POOR, nf)),
        ("H5 BPSK r1/4 K2048 AWGN", lambda: run_bpsk(31.25, 2048, 1/4, 5, 9, np.arange(-26, -19, 0.5), "awgn", nf)),
        ("H5 BPSK r1/4 K2048 2-path 1Hz/2ms", lambda: run_bpsk(31.25, 2048, 1/4, 5, 9, np.arange(-24, -14, 0.5), POOR, nf)),
        ("H2 16FSK r1/3 K8192 AWGN", lambda: run_mfsk(16, 6.25, 8192, 1/3, 1/12, np.arange(-21.5, -18, 0.25), "awgn", max(60, nf // 3))),
        ("H2 16FSK r1/3 K2048 2-path 2.5Hz/2ms", lambda: run_mfsk(16, 6.25, 2048, 1/3, 1/12, np.arange(-20, -10, 0.5), (2.5, 0.002), nf)),
        ("H5 BPSK r1/4 K2048 2-path 2.5Hz/2ms", lambda: run_bpsk(31.25, 2048, 1/4, 5, 5, np.arange(-22, -10, 0.5), (2.5, 0.002), nf)),
        ("H2 16FSK r1/3 K512 2-path 1Hz/2ms", lambda: run_mfsk(16, 6.25, 512, 1/3, 1/12, np.arange(-21, -12, 0.5), POOR, nf)),
        ("H2 16FSK r1/3 K2048 2-path 0.5Hz/1ms", lambda: run_mfsk(16, 6.25, 2048, 1/3, 1/12, np.arange(-21, -14, 0.5), MOD, nf)),
        ("H1 8FSK r1/2 K2048 AWGN", lambda: run_mfsk(8, 6.25, 2048, 1/2, 1/12, np.arange(-21, -16, 0.5), "awgn", nf)),
        ("H1 8FSK r1/2 K2048 2-path 1Hz/2ms", lambda: run_mfsk(8, 6.25, 2048, 1/2, 1/12, np.arange(-19, -11, 0.5), POOR, nf)),
    ]
    sel = sys.argv[2].split(",") if len(sys.argv) > 2 else None
    for i, (name, fn) in enumerate(jobs):
        if sel and str(i) not in sel: continue
        print(name, flush=True)
        out[name] = fn()
        json.dump(out, open(f"sim_results_{sys.argv[2] if sel else 'all'}.json".replace(",", "_"), "w"), indent=1)
    print("elapsed", time.time() - t0)
