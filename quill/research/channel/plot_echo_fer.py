"""Print paired error counts and plot FER by SNR for both echo profiles."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
from scipy.stats import binomtest

HERE = Path(__file__).resolve().parent
with (HERE / "echo_fer.csv").open() as stream:
    cells = defaultdict(list)
    for row in csv.DictReader(stream):
        cells[row["channel"], int(row["snr_db"])].append(row)
names = list(dict.fromkeys(name for name, snr in cells))
fig, axes = plt.subplots(1, 3, figsize=(12, 4.5), sharey=True, layout="constrained")
for ax, snr in zip(axes, (-8, 0, 12)):
    for field, label, offset, marker in (("compact11", "11 B", -.09, "o"), ("legacy12", "12 B", .09, "x")):
        for i, name in enumerate(names):
            rows = cells.get((name, snr), [])
            if not rows:
                continue
            errors = sum(row[field] != "exact" for row in rows)
            n = len(rows)
            lo, hi = binomtest(errors, n).proportion_ci(method="wilson")
            y = errors / n
            ax.errorbar(i + offset, y, yerr=[[max(0, y-lo)], [max(0, hi-y)]], fmt=marker,
                        color="C0" if field == "compact11" else "C1",
                        label=label if name == ("high_moderate" if snr == 12 else "awgn") else None)
    ax.set(title=f"{snr:+} dB", xticks=range(len(names)), xticklabels=names)
    ax.tick_params(axis="x", rotation=75)
    ax.legend()
axes[0].set_ylabel("Frame error rate (95% Wilson interval)")
fig.savefig(HERE.parent / "plots/echo_fer.png", dpi=160)
