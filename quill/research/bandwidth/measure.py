"""Offline, two-sided spectrum of the framed F4 burst and time-scaled candidates."""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from scipy.signal import resample_poly, windows

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "drift"))
from joint_frame import K, Mode, checksum, connect, header_symbols, post, pre, PRE_LEN, FS

NFFT = 2048
FREQ = np.fft.fftshift(np.fft.fftfreq(NFFT, 1/FS))
DF = FS/NFFT
RATIO = 10**(-26/10)
BAND = abs(FREQ) <= 250
HEAD = ("seed", "frame", "content", "rate", "window", "segment", "duration_s",
        "obw99_hz", "peak26_hz", "mean26_lo_hz", "mean26_hi_hz",
        "mean26_hz", "outside500_db", "worst_slice_outside500_db")
PROFILES = ((500, 1, 1), (300, 5, 3), (250, 2, 1))


def packet(mode, seed, frame, nrandom):
    rng = np.random.default_rng([seed, frame])
    word = int(rng.integers(65536))
    length = K//8 - 4
    if frame < nrandom:
        content, body = "random", rng.bytes(length)
    else:
        byte = (0, 255, 170)[frame-nrandom]
        content, body = f"{byte:02x}", bytes([byte])*length
    bits = np.unpackbits(np.frombuffer(body + checksum(body), dtype=np.uint8))
    mod = mode.tx_bits(bits, rng, gmsk_header=header_symbols(word, True))
    burst = connect(connect(pre(True), mod[PRE_LEN:]), post(True))
    edges = np.array([PRE_LEN, PRE_LEN+mode.nhdr*mode.gm.sps, len(mod)])
    return content, burst, edges


def spectral_sections(signal, edges, width):
    hop = width//4
    # Zero padding preserves turn-on and turn-off under the analysis window.
    pad = np.pad(signal, (width//2, width//2))
    frames = np.lib.stride_tricks.sliding_window_view(pad, width)[::hop]
    window = windows.hann(width, sym=False)
    powers = abs(np.fft.fft(frames*window, n=NFFT, axis=1))**2 / (FS*sum(window**2))
    powers = np.fft.fftshift(powers, axes=1)
    centers = np.arange(len(frames))*hop
    groups = np.searchsorted(edges, centers, side="right")
    for i, section in enumerate(("preamble", "header", "body", "postamble", "full")):
        selection = powers if section == "full" else powers[groups == i]
        means = selection[:, BAND].mean(axis=1)
        leakage = np.max(selection[:, ~BAND], axis=1)/means
        yield section, selection.mean(axis=0), 10*np.log10(leakage.max())


def edges_above(power, threshold):
    hits = np.flatnonzero(power >= threshold)
    return int(hits[0]), int(hits[-1])


def widths(power):
    cdf = np.cumsum(power)/power.sum()
    positions = np.interp([.005, .995], cdf, FREQ+DF/2)
    p0, p1 = edges_above(power, power.max()*RATIO)
    # Start at the peak-referenced interval. Including bins down to a lower
    # threshold can only decrease the in-band mean and expand the interval.
    lo, hi = p0, p1
    while True:
        new = edges_above(power, power[lo:hi+1].mean()*RATIO)
        if new == (lo, hi):
            break
        lo, hi = new
    return (positions[1]-positions[0], (p1-p0+1)*DF, FREQ[lo]-DF/2,
            FREQ[hi]+DF/2, (hi-lo+1)*DF, 10*np.log10(power[~BAND].max()/power[BAND].mean()))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=7201)
    p.add_argument("--random", type=int, default=24)
    p.add_argument("--output", type=Path, default=HERE/"bursts.csv")
    p.add_argument("--plot", type=Path, default=HERE.parent/"plots/framed_bandwidth.png")
    args = p.parse_args()
    if args.random < 1:
        p.error("at least one random frame required")
    mode = Mode("GM25")
    curves = {}
    with args.output.open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(HEAD)
        for frame in range(args.random+3):
            content, burst, edges = packet(mode, args.seed, frame, args.random)
            for rate, up, down in PROFILES:
                sig = burst if up == down else resample_poly(burst, up, down, window=("kaiser", 9))
                for w in (256, 512):
                    for section, power, worst in spectral_sections(sig, edges*up/down, w):
                        metrics = (*widths(power), worst)
                        writer.writerow((args.seed, frame, content, rate, w, section, len(sig)/FS,
                                         *(round(float(x), 4) for x in metrics)))
                        if frame < args.random and w == 256 and section == "full":
                            curves[rate] = curves.get(rate, 0) + power/args.random
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4), layout="constrained")
    for rate, power in curves.items():
        ax.plot(FREQ, 10*np.log10(power/power[BAND].mean()), label=f"{rate} b/s")
    ax.axhline(-26, color="black", linewidth=.8, linestyle="--")
    for f in (-250, 250):
        ax.axvline(f, color="gray", linewidth=.8, linestyle=":")
    ax.set(xlim=(-420,420), ylim=(-65,12), xlabel="Baseband offset (Hz)",
           ylabel="PSD / mean PSD within ±250 Hz (dB)",
           title=f"Complete burst, mean spectrum of {args.random} random bodies")
    ax.legend()
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
