"""Plot exact binomial confidence intervals for a complete or partial sweep."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter, MultipleLocator
from scipy.stats import binomtest
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", nargs="+", type=Path)
    p.add_argument("--output", type=Path, default=Path("ldpc-sweeps.png"))
    a = p.parse_args()
    pooled = defaultdict(lambda: np.zeros(2, int))
    groups = defaultdict(list)
    for path in a.csv:
        with path.open(newline="") as f:
            for item in csv.DictReader(f):
                pooled[item["channel"], item["code"], float(item["snr_db"])] += [
                    int(item["failures"]), int(item["frames"])]
    for (channel, code, snr), (fail, frames) in pooled.items():
        ci = binomtest(fail, frames).proportion_ci(method="exact")
        groups[channel, code].append([snr, fail / frames, ci.low, ci.high])
    labels = {"ira": "QUILL IRA", "bg1": "NR BG1", "bg2": "Forced NR BG2"}
    titles = {"awgn": "Binary AWGN", "f4-clean": "F4 clean channel",
              "f4-1hz": "F4 two-path / 1 Hz"}
    colors = {"ira": "#297b67", "bg1": "#19598e", "bg2": "#b4521a"}
    panels = [name for name in titles if any(key[0] == name for key in groups)]
    fig, axs = plt.subplots(1, len(panels), figsize=(4.35 * len(panels), 4.35),
                            sharey=True, squeeze=False, layout="constrained")
    for ax, name in zip(axs[0], panels):
        for code in labels:
            if (name, code) not in groups:
                continue
            snr, fer, lo, hi = np.array(sorted(groups[name, code])).T
            ax.errorbar(snr, 100 * fer, yerr=100 * np.maximum([fer - lo, hi - fer], 0),
                        marker="o", markersize=4, capsize=2, alpha=0.87, color=colors[code],
                        label=labels[code])
        ax.set_title(titles[name], size=11)
        ax.set_xlabel("Information bit Eᵦ/N₀ (dB)" if name == "awgn" else "SNR in 2,500 Hz (dB)")
        ax.xaxis.set_major_locator(MultipleLocator(0.5))
        ax.xaxis.set_major_formatter(FormatStrFormatter("%.1f"))
        ax.set_ylim(-4, 104)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.grid(alpha=0.2)
    axs[0, 0].set_ylabel("Frame error rate (%)")
    axs[0, 0].legend(loc="best", fontsize=8)
    fig.suptitle("QUILL FEC screening: equal 25,300-bit airtime, exact 95% intervals")
    fig.savefig(a.output, dpi=175)


if __name__ == "__main__":
    main()
