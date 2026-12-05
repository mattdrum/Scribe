"""PA nonlinearity: Rapp (p=2) and hard clip vs input backoff (IBO, relative to RMS).
Metrics: output average power vs PEP, OBW99, power in adjacent 500 Hz slot (ACPR) and the
worst-case PSD excess above a 500 Hz slot mask."""
import numpy as np, json, sys, os
from scipy.signal import welch
from quill_phy import FS, MC, GMSK, gen_fsk, gen_preamble, pa
rng = np.random.default_rng(3)
def mc_sig(Nc, rs, sp, S=6000):
    m = MC(Nc, rs, sp, 8)
    g = (np.sign(rng.normal(size=(Nc, S))) + 1j * np.sign(rng.normal(size=(Nc, S)))) / np.sqrt(2)
    return m.modulate(g)
SIG = {"F3": mc_sig(4, 80.0, 100.0), "F2": mc_sig(8, 40.0, 50.0, 3000),
       "GM30": GMSK(BT=0.3).modulate(1 - 2.0 * rng.integers(0, 2, 30000)),
       "GM25": GMSK(BT=0.25).modulate(1 - 2.0 * rng.integers(0, 2, 30000)),
       "GM20": GMSK(BT=0.2).modulate(1 - 2.0 * rng.integers(0, 2, 30000)),
       "F1": gen_fsk(rng.integers(0, 4, 6600)), "PRE": np.tile(gen_preamble(), 50)}
# Proposed QUILL fast-slot mask (500 Hz channel grid), PSD relative to the in-band peak (1 Hz RBW):
# 0 dB inside +-250 Hz, -20 dB for 250-300 Hz, -30 dB for 300-450 Hz, -40 dB beyond 450 Hz
def mask(f):
    a = np.abs(f)
    return np.where(a <= 250, 0, np.where(a <= 300, -20, np.where(a <= 450, -30, -40)))
def metrics(x):
    f, P = welch(x, FS, nperseg=2000, return_onesided=False, detrend=False)
    o = np.argsort(f); f, P = f[o], P[o]
    tot = P.sum(); c = np.cumsum(P) / tot
    obw = f[np.searchsorted(c, 0.995)] - f[np.searchsorted(c, 0.005)]
    inb = P[np.abs(f) <= 250].sum()
    adj = max(P[(f > 250) & (f <= 750)].sum(), P[(f < -250) & (f >= -750)].sum())
    Pref = P[np.abs(f) <= 250].max()   # mask relative to in-band PSD peak
    Pd = 10 * np.log10(P / Pref + 1e-30)
    excess = float(np.max(Pd - mask(f)))
    return float(obw), float(10 * np.log10(adj / inb)), excess, f, Pd
if __name__ == "__main__":
    out = {}; spectra = {}
    for name, x in SIG.items():
        x = x / np.sqrt(np.mean(np.abs(x) ** 2))
        for kind in ("rapp", "clip"):
            for ibo in [0, 1, 2, 3, 4, 5, 6, 8, 10, None]:
                if ibo is None: y, pep = x, np.max(np.abs(x)) ** 2; ib = "lin"
                else: y, pep = pa(x, ibo, kind); ib = ibo
                pavg = np.mean(np.abs(y) ** 2)
                obw, acpr, exc, f, Pd = metrics(y)
                out[f"{name}|{kind}|{ib}"] = dict(pavg_pep_db=float(10 * np.log10(pavg / pep)), obw99=obw,
                                                 acpr_db=acpr, mask_excess_db=exc)
                if ib in (2, 4, 6, "lin") and kind == "rapp" or (kind == "clip" and ib in (2, 4)):
                    spectra[f"{name}|{kind}|{ib}"] = (f[::2].tolist(), Pd[::2].tolist())
    os.makedirs("results", exist_ok=True)
    json.dump(out, open("results/pa_metrics.json", "w"), indent=1)
    json.dump(spectra, open("results/pa_spectra.json", "w"))
    for k, v in out.items():
        print(f"{k:22s} Pavg/PEP {v['pavg_pep_db']:6.2f} dB  OBW99 {v['obw99']:5.0f}  ACPR {v['acpr_db']:6.1f}  mask {v['mask_excess_db']:+5.1f}")
