"""Plot cumulative receiver stage counts for paired F4 header candidates."""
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
            groups[float(row["fd_hz"]), float(row["snr_db"]), row["coding"]].append(row)
    points = sorted({(fd, snr) for fd, snr, _ in groups})
    fig, axes = plt.subplots(1, len(points), figsize=(10, 4), sharey=True,
                             squeeze=False, layout="constrained")
    for ax, (fd, snr) in zip(axes[0], points):
        for coding, offset in (("repetition", -0.18), ("convolutional", 0.18)):
            rows = groups[fd, snr, coding]
            counts = [sum(int(r[key]) for r in rows) for key in ("trigger", "header_exact", "delivered")]
            print(fd, snr, coding, len(rows), *counts)
            bars = ax.bar([x + offset for x in range(3)], [v/len(rows) for v in counts],
                          width=0.36, label=coding.capitalize())
            ax.bar_label(bars, labels=counts, fontsize=8)
        channel = "AWGN" if fd == 0 else f"Legacy {fd:g} Hz fading"
        ax.set(title=f"{channel}, {snr:g} dB", xticks=range(3),
               xticklabels=["Trigger", "Header", "Delivery"], ylim=(0, 1.12))
    axes[0, 0].set_ylabel("Fraction of transmitted bursts")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=2)
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
