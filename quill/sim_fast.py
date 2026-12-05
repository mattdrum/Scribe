"""QUILL-HF FAST level candidates (<= 500 Hz, ~1 KB/min): message-error simulation.
F1  noncoherent 4-FSK 110 Bd, r=0.68            (reuses sim.run_mfsk)
F2  8-carrier coherent QPSK, 40 Bd/carrier, 1-in-5 pilots, r=0.275
F3  4-carrier coherent QPSK, 80 Bd/carrier, 1-in-8 pilots, r=0.25
Coherent receiver: per-carrier pilot-aided Wiener channel estimator (design Doppler 2 Hz,
mismatched on purpose), LLR scaled by the estimator MSE. Channel: AWGN or 2-path Rayleigh
(equal power, Gaussian Doppler PSD, delay tau) evaluated per carrier. ISI/ICI are not modelled:
at the Es/N0 where these modes operate (< ~5 dB per symbol) their power is >10 dB below noise.
K = 8096 bits (1000 B payload + 12 B overhead). Genie timing and carrier frequency."""
import numpy as np, json, sys, os, pickle, time
from ldpc import IRA, decode
from sim import doppler_proc, run_mfsk

K = 8096
def code_for(rate):
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"code_8096_{rate}.pkl")
    if os.path.exists(f): return pickle.load(open(f, "rb"))
    c = IRA(K, rate); pickle.dump(c, open(f, "wb")); return c

def run_coh(Nc, rs, P, rate, snrs, ch, nframes, spacing, fd_des=2.0, seed=3, label=""):
    code = code_for(rate); n = code.n
    nd = int(np.ceil(n / 2)); ndc = int(np.ceil(nd / Nc)); nd = ndc * Nc; npad = 2 * nd - n
    S = ndc + int(np.ceil(ndc / (P - 1))) + 1
    sl = np.arange(S); pil = sl[sl % P == 0]; dat = sl[sl % P != 0][:ndc]
    S = dat[-1] + 1; pil = pil[pil < S]
    rng = np.random.default_rng(seed)
    perm = rng.permutation(2 * nd)
    sig = fd_des / 2
    dt = (sl[:, None] - sl[None, :]) / rs
    Rfull = np.exp(-np.pi ** 2 * sig ** 2 * dt ** 2)
    Rpp = Rfull[np.ix_(pil, pil)]; Rdp = Rfull[np.ix_(dat, pil)]
    res = []; zeros = 0
    for snr in snrs:
        esn0 = 10 ** (snr / 10) * 2500 / (Nc * rs); a = np.sqrt(esn0)
        W = Rdp @ np.linalg.inv(Rpp + np.eye(len(pil)) / esn0)
        mse = max(1 - np.mean((W * Rdp).sum(1)), 0)
        scale = 1 / (1 + esn0 * mse)
        fails = 0
        for fr in range(nframes):
            u = rng.integers(0, 2, K).astype(np.uint8)
            c = np.concatenate([code.encode(u), np.zeros(npad, np.uint8)])
            ci = c[perm].reshape(Nc, ndc, 2)
            xd = ((1 - 2.0 * ci[..., 0]) + 1j * (1 - 2.0 * ci[..., 1])) / np.sqrt(2)
            X = np.ones((Nc, S), complex); X[:, dat] = xd
            if ch == "awgn":
                h = np.exp(2j * np.pi * rng.random((Nc, 1))) * np.ones((Nc, S))
            else:
                fd, tau = ch
                g1 = doppler_proc(S, rs, fd, rng); g2 = doppler_proc(S, rs, fd, rng)
                fk = np.arange(Nc) * spacing
                h = (g1[None, :] + g2[None, :] * np.exp(-2j * np.pi * fk * tau)[:, None]) / np.sqrt(2)
            Y = a * h * X + (rng.normal(size=(Nc, S)) + 1j * rng.normal(size=(Nc, S))) / np.sqrt(2)
            hp = Y[:, pil] / a
            hd = hp @ W.T
            z = np.conj(hd) * Y[:, dat]
            llr = np.empty((Nc, ndc, 2))
            llr[..., 0] = 4 * np.sqrt(esn0 / 2) * z.real * scale
            llr[..., 1] = 4 * np.sqrt(esn0 / 2) * z.imag * scale
            L = np.empty(2 * nd); L[perm] = llr.reshape(-1)
            hard, it, ok = decode(code.H, np.clip(L[:n], -30, 30), 60)
            if not ok or np.any(hard[:K] != u): fails += 1
        res.append((float(snr), fails / nframes, 0))
        print(f"  {label} ch={ch} SNR {snr:+.1f} dB  MER {fails/nframes:.3f}  (est. mse {mse:.3f})", flush=True)
        zeros = zeros + 1 if fails == 0 else 0
        if zeros >= 2: break
    return res

CH = {"awgn": "awgn", "0.5Hz": (0.5, 0.002), "1Hz": (1.0, 0.002), "2.5Hz": (2.5, 0.002)}
def job(name, chn, nf):
    ch = CH[chn]
    if name == "F1":
        rng_ = {"awgn": np.arange(-6.5, 0, 0.5), "0.5Hz": np.arange(-5, 3, 0.5), "1Hz": np.arange(-5, 3, 0.5), "2.5Hz": np.arange(-5, 4, 0.5)}[chn]
        return run_mfsk(4, 110.0, K, 0.68, 1 / 12, rng_, ch, nf)
    lo = {"awgn": -11, "0.5Hz": -10, "1Hz": -10, "2.5Hz": -9.5}[chn]
    if name == "F2": return run_coh(8, 40.0, 5, 0.275, np.arange(lo, lo + 9, 0.5), ch, nf, 50.0, label="F2")
    if name == "F3": return run_coh(4, 80.0, 8, 0.25, np.arange(lo, lo + 9, 0.5), ch, nf, 100.0, label="F3")

if __name__ == "__main__":
    name, chn, nf = sys.argv[1], sys.argv[2], int(sys.argv[3])
    t = time.time(); r = job(name, chn, nf)
    json.dump({f"{name} {chn} K8096": r}, open(f"sim_results_fast_{name}_{chn}.json", "w"))
    print("elapsed", time.time() - t)
