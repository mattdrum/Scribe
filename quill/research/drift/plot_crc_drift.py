"""Plot the baseline successes and additional CRC-valid recoveries."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("plot", type=Path)
    args = parser.parse_args()
    groups = defaultdict(list)
    with args.csv.open(newline="") as stream:
        for row in csv.DictReader(stream):
            groups[int(row["fd_hz"]), float(row["snr_db"]), float(row["drift_hz_s"])].append(row)
    channels = sorted({(fd, snr) for fd, snr, _ in groups})
    fig, axes = plt.subplots(1, len(channels), sharey=True, squeeze=False,
                             figsize=(8, 4), layout="constrained")
    for ax, (fd, snr) in zip(axes[0], channels):
        rates = sorted(rate for f, s, rate in groups if (f, s) == (fd, snr))
        for index, rate in enumerate(rates):
            rows = groups[fd, snr, rate]
            n = len(rows)
            base, recovered = (sum(r["path"] == path and r["correct"] == "1" for r in rows)
                               for path in ("baseline", "corrected"))
            wrong = sum(r["path"] in ("baseline", "corrected") and r["correct"] == "0" for r in rows)
            print(fd, snr, rate, n, base, recovered, base + recovered, wrong)
            ax.bar(index, base/n, color="#45688a", label="First pass" if index == 0 else None)
            ax.bar(index, recovered/n, bottom=base/n, color="#dd9a3c",
                   label="Recovered on retry" if index == 0 else None)
        channel = "AWGN" if fd == 0 else f"Legacy {fd} Hz fading"
        ax.set(title=f"{channel}, {snr:g} dB", xlabel="Drift (Hz/s)", ylim=(0, 1.04),
               xticks=range(len(rates)), xticklabels=[f"{rate:+g}" for rate in rates])
    axes[0, 0].set_ylabel("Fraction of transmitted frames decoded correctly")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=2)
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
