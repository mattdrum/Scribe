"""Constrained capacity of noncoherent M-FSK (CM and BICM), coherent BPSK, in AWGN and
ideally-interleaved Rayleigh; prints Eb/N0 thresholds per code rate. Monte Carlo, seed fixed."""
import numpy as np, json, sys
from scipy.special import i0e
rng = np.random.default_rng(1)
N = 40000

def mfsk_llr_samples(M, esn0, fading):
    """Return (sym, metric matrix log p(y|x=j)) for noncoherent M-FSK, unit noise per bin."""
    s = rng.integers(0, M, N)
    a = np.sqrt(esn0)
    h = (rng.normal(size=N) + 1j * rng.normal(size=N)) / np.sqrt(2) if fading else np.ones(N)
    y = (rng.normal(size=(N, M)) + 1j * rng.normal(size=(N, M))) / np.sqrt(2)
    y[np.arange(N), s] += a * h * np.exp(2j * np.pi * rng.random(N))
    r = np.abs(y)
    if fading:  # Rayleigh, energy detector is the exact metric: log p ~ |y|^2 * g/(1+g)
        met = r ** 2 * esn0 / (1 + esn0)
    else:       # log I0(2 a r)  (noise var 1 per complex bin)
        x = 2 * a * r
        met = np.log(i0e(x)) + x
    return s, met

def caps(M, esn0, fading):
    s, met = mfsk_llr_samples(M, esn0, fading)
    m = met - met.max(1, keepdims=True)
    lse = np.log(np.exp(m).sum(1))
    cm = np.log2(M) - np.mean(lse - m[np.arange(N), s]) / np.log(2)
    k = int(np.log2(M)); bicm = 0.0
    labels = np.arange(M)
    for b in range(k):
        bit = (labels >> b) & 1
        sb = (s >> b) & 1
        num = np.log(np.exp(m[:, bit == 0]).sum(1)); den = np.log(np.exp(m[:, bit == 1]).sum(1))
        llr = np.where(sb == 0, num - den, den - num)  # log p(true)/p(other)
        bicm += 1 - np.mean(np.logaddexp(0, -llr)) / np.log(2)
    return cm, bicm

def bpsk_cap(esn0, fading):
    h = np.abs((rng.normal(size=N) + 1j * rng.normal(size=N)) / np.sqrt(2)) if fading else np.ones(N)
    y = h * np.sqrt(2 * esn0) + rng.normal(size=N)
    llr = 2 * np.sqrt(2 * esn0) * h * y
    return 1 - np.mean(np.logaddexp(0, -llr)) / np.log(2)

def threshold(fun, rate_bits, lo=-10, hi=25):
    for _ in range(30):
        mid = (lo + hi) / 2
        if fun(10 ** (mid / 10)) < rate_bits: lo = mid
        else: hi = mid
    return (lo + hi) / 2

out = {}
for fading in (False, True):
    ch = "rayleigh" if fading else "awgn"
    for M in (8, 16, 32, 64):
        k = np.log2(M)
        for r in (1/4, 1/3, 1/2, 2/3):
            for kind, idx in (("CM", 0), ("BICM", 1)):
                es = threshold(lambda e: caps(M, e, fading)[idx], r * k)
                out[f"{ch} {M}FSK r{r:.2f} {kind}"] = es - 10 * np.log10(r * k)
    for r in (1/4, 1/3, 1/2):
        es = threshold(lambda e: bpsk_cap(e, fading), r)
        out[f"{ch} BPSK r{r:.2f}"] = es - 10 * np.log10(r)
for kk, v in out.items(): print(f"{kk:32s} Eb/N0_min = {v:5.2f} dB")
json.dump(out, open("capacity.json", "w"), indent=1)
