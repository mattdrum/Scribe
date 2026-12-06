"""Summarize paired NVIS receiver scores and differential-delay estimates."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("plot", type=Path)
    args = parser.parse_args()
    groups = defaultdict(list)
    with args.csv.open(newline="") as source:
        for row in csv.DictReader(source):
            groups[float(row["delay_ms"]), int(row["snr_db"])].append(row)
    metrics = (("legacy_ok", "Legacy F4"), ("estimated_ok", "Estimated arrivals and CFO"),
               ("known_sync_delay_ok", "Supplied arrivals and CFO"))
    fig, (ax, error_ax) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    nvis_snrs = sorted(snr for delay, snr in groups if delay == 7)
    for (key, label), offset in zip(metrics, (-.24, 0, .24)):
        fractions = []
        for snr in nvis_snrs:
            rows = groups[7, snr]
            fractions.append(sum(int(r[key]) for r in rows) / len(rows))
        ax.bar(np.arange(len(fractions)) + offset, fractions, .23, label=label)
    ax.set(title="7 ms NVIS, 1 Hz spread", xlabel="SNR in 2,500 Hz (dB)",
           ylabel="Fraction of transmitted frames decoded", ylim=(0, 1.06),
           xticks=range(len(nvis_snrs)), xticklabels=nvis_snrs)
    ax.legend(fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.18))
    labels = []
    for index, ((delay, snr), rows) in enumerate(sorted(groups.items())):
        errors = [.5*int(r["delay_samples"]) - delay for r in rows if r["delay_samples"]]
        counts = [sum(int(r[key]) for r in rows) for key, _ in metrics]
        exact = sum(e == 0 for e in errors)
        within = sum(abs(e) <= .5 for e in errors)
        print(delay, snr, len(rows), "triggered", len(errors), "exact", exact,
              "within 0.5 ms", within, "decoded", *counts)
        values, frequencies = np.unique(errors, return_counts=True)
        error_ax.scatter([index]*len(values), values, s=frequencies*8, alpha=.65)
        labels.append(f"{delay:g} ms\n{snr:+} dB")
    error_ax.axhline(0, color="gray", linewidth=.7, zorder=0)
    error_ax.set(title="Estimated separation on triggered frames",
                 ylabel="Estimate minus injected delay (ms)", xticks=range(len(labels)),
                 xticklabels=labels, xlabel="Marker area is proportional to frame count")
    error_ax.tick_params(axis="x", labelsize=8)
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
