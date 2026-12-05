"""Plot join coverage and delivered-byte fairness from the net sweep (no rerun)."""
import csv
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def main():
    with (HERE / "net/results/net_sweep.csv").open() as source:
        rows = list(csv.DictReader(source))
    modes = [("HF", "5", "90", "20", "HF · five lanes, 90 s"),
             ("HF", "4", "90", "20", "HF · four lanes, 90 s"),
             ("VHF FM", "1", "15", "3", "VHF FM · one lane, 15 s")]
    fig, axes = plt.subplots(2, 3, figsize=(11.2, 6.2), sharey="row", layout="constrained")
    for j, (profile, lanes, cycle, wide, title) in enumerate(modes):
        for i, (metric, label) in enumerate((("join_fraction", "Joined by horizon"),
                                             ("jain_all", "Jain fairness, all 24"))):
            ax = axes[i][j]
            for wi, (w, color) in enumerate((("0", "#536783"), (wide, "#088269"))):
                values = []
                for hidden in ("none", "partial", "full"):
                    sub = [r for r in rows if (r["profile"], r["lanes"], r["cycle_s"],
                            r["window_s"], r["n"], r["hidden"], r["every"])
                           == (profile, lanes, cycle, w, "24", hidden, "3")]
                    assert len(sub) == 12, (profile, hidden, w, len(sub))
                    values.append(mean(float(r[metric]) for r in sub if r[metric]))
                bars = ax.bar([x + (wi - .5) * .36 for x in range(3)], values,
                              .34, color=color, label=("Base only", "Periodic wide")[wi])
                ax.bar_label(bars, labels=[f"{v:.0%}" if i == 0 else f"{v:.2f}"
                                           for v in values], fontsize=8, padding=2)
            ax.set_ylim(0, 1.16)
            ax.set_xticks(range(3), ["None", "Grouped", "Full"])
            ax.grid(axis="y", alpha=.25)
            ax.set_axisbelow(True)
            if j == 0:
                ax.set_ylabel(label)
            if i == 0:
                ax.set_title(title)
            if i == 1:
                ax.set_xlabel("Hidden-terminal severity")
    axes[0][2].legend(loc="upper right", framealpha=.9)
    axes[0][0].set_yticks([0, .25, .5, .75, 1], ["0%", "25%", "50%", "75%", "100%"])
    fig.suptitle("QUILL simulated admission • 24 stations, 24 cycles\n"
                 "Periodic wide every 3 cycles: 20 s HF, 3 s VHF; mean of 12 seeds")
    fig.savefig(HERE / "admission.png", dpi=170)


if __name__ == "__main__":
    main()
