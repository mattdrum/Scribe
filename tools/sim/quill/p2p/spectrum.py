"""Measure the occupied spectrum of the planning candidates at unit peak."""

import csv
import sys
import numpy as np
from scipy.signal import welch
from study import compare, modem, packet_for
from object_phy import synthesize


def widths(wave, fs):
    f, p = welch(
        wave,
        fs,
        nperseg=512,
        noverlap=384,
        nfft=4096,
        return_onesided=False,
        detrend=False,
    )
    f, p = np.fft.fftshift(f), np.fft.fftshift(p)
    delta = f[1] - f[0]
    bounds = np.interp([0.005, 0.995], np.cumsum(p) / sum(p), f + delta / 2)
    a = b = np.argmax(p)
    while True:
        i = np.flatnonzero(p >= np.mean(p[a : b + 1]) * 10 ** (-2.6))
        if (a, b) == (i[0], i[-1]):
            return bounds[1] - bounds[0], f[a] - delta / 2, f[b] + delta / 2
        a, b = i[0], i[-1]


def main():
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("level draw obw99_hz low26_hz high26_hz width26_hz backoff_db".split())
    for n in range(32):
        rng = np.random.default_rng([468055, n])
        for level in ("robust", "middle", "wide"):
            if level == "robust":
                raw = packet_for("HF250", rng)
                wave = synthesize("HF250", raw)
                fs = 2000
            else:
                p, code, perm = modem(level)
                wave = p.frame(code.encode(compare.make_bits(rng))[perm])
                fs = compare.FS
            obw, lo, hi = widths(wave, fs)
            backoff = 10 * np.log10(np.max(abs(wave) ** 2) / np.mean(abs(wave) ** 2))
            w.writerow([level, n, *np.round([obw, lo, hi, hi - lo, backoff], 3)])


if __name__ == "__main__":
    main()
