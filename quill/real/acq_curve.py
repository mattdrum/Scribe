"""Preamble acquisition: false-alarm threshold from noise-only windows, then Pd (detected AND
timing within +-8 samples AND frequency within 2 Hz) vs SNR for AWGN/fading with rig impairments."""
import numpy as np, sys, os, json
from quill_phy import FS, PRE_LEN, gen_preamble, channel
import quill_rx as R
PRE = gen_preamble()
def noise_metrics(n, seed):
    rng = np.random.default_rng(seed); out = []
    N = int(3 * FS) + PRE_LEN + 200
    for _ in range(n):
        out.append(R.acquire((rng.normal(size=N) + 1j * rng.normal(size=N)) / np.sqrt(2))[0])
    return out
def pd_run(snr, fd, n, seed, rig=True):
    rng = np.random.default_rng(seed); res = []
    for _ in range(n):
        f0 = rng.uniform(-25, 25) if rig else 0.0
        # preamble followed by unit-power noise-like data (stand-in for header/data)
        tail = (rng.normal(size=6000) + 1j * rng.normal(size=6000)) / np.sqrt(2)
        x = np.concatenate([PRE, tail])
        y, n0 = channel(x, snr, rng, fd=fd, f0=f0, drift=0.1 if rig else 0, pn=rig, ppm=50 if rig else 0)
        met, tau, fh = R.acquire(y)
        ok = abs(tau - n0) <= 8 and abs(fh - f0 - 0.1 * (n0 / FS + 0.56) * rig) < 2.0
        res.append((float(met), bool(ok)))
    return res
if __name__ == "__main__":
    what = sys.argv[1]; os.makedirs("results", exist_ok=True)
    if what == "noise":
        k = int(sys.argv[2]); m = noise_metrics(int(sys.argv[3]), 1000 + k)
        json.dump(m, open(f"results/acq_noise_{k}.json", "w"))
    else:
        fd = None if what == "awgn" else float(what)
        out = {}
        for snr in np.arange(-19, -8.9, 1.0):
            out[float(snr)] = pd_run(snr, fd, int(sys.argv[2]), int(abs(snr) * 100 + (fd or 0) * 10))
            print(what, snr, np.mean([o[1] for o in out[float(snr)]]), flush=True)
        json.dump(out, open(f"results/acq_pd_{what}.json", "w"))
