"""Plot paired delivery counts and report header and payload losses."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

LABELS = {"equal": "Equal paths", "weak_late": "Weak late path", "strong_late": "Strong late path",
          "off_grid": "7.25 ms echo", "third_path": "Three paths"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("plot", type=Path)
    args = p.parse_args()
    cells = defaultdict(dict)
    with args.csv.open(newline="") as src:
        for row in csv.DictReader(src):
            cell = cells[int(row["snr_db"]), row["profile"]]
            key = (int(row["seed"]), int(row["frame"]))
            if key in cell:
                raise ValueError(f"duplicate trial {key}")
            cell[key] = row
    fig, axes = plt.subplots(1, 2, figsize=(9, 4), sharey=True, layout="constrained")
    for ax, snr in zip(axes, (-8, 12)):
        control = cells[snr, "equal"]
        for i, (profile, label) in enumerate(LABELS.items()):
            cell = cells[snr, profile]
            if cell.keys() != control.keys() or not cell:
                raise ValueError(f"incomplete group {snr}, {profile}")
            headers = sum(int(r["correct_header"]) for r in cell.values())
            delivered = sum(int(r["delivered"]) for r in cell.values())
            delta = [int(row["delivered"]) - int(control[k]["delivered"]) for k, row in cell.items()]
            print(snr, profile, "frames/header/delivery", len(cell), headers, delivered,
                  "paired gains/losses", delta.count(1), delta.count(-1))
            ax.barh(i + .17, headers, .32, color="#9abacd", label="Correct header" if i == 0 else None)
            ax.barh(i - .17, delivered, .32, color="#196d5e", label="Complete frame" if i == 0 else None)
            ax.text(delivered + .25, i - .17, str(delivered), va="center", fontsize=9)
        ax.set(title=f"{snr:+d} dB in 2,500 Hz", xlabel=f"Count out of {len(control)}",
               xlim=(0, len(control)*1.12), yticks=np.arange(len(LABELS)), yticklabels=list(LABELS.values()))
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower center", ncol=2)
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
