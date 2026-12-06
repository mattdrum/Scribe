"""Summarize paired delivery, false accepts, and measured receiver CPU cost."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

import matplotlib.pyplot as plt
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", type=Path)
    p.add_argument("plot", type=Path)
    args = p.parse_args()
    cells = defaultdict(dict)
    with args.csv.open(newline="") as source:
        for r in csv.DictReader(source):
            key = (int(r["seed"]), r["snr_db"], r["arm"])
            frame = int(r["frame"])
            assert frame not in cells[key]
            cells[key][frame] = r
    groups = sorted({(seed, snr) for seed, snr, arm in cells}, key=lambda k: (k[0], float(k[1]) if k[1] != "noise" else 0))
    fig, (delivery, cost) = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    labels = []
    for seed, snr in groups:
        single, candidates = (cells[seed, snr, arm] for arm in ("single", "list"))
        assert single.keys() == candidates.keys()
        fids = sorted(single)
        assert fids == list(range(len(fids)))
        if snr != "noise":
            labels.append(f"{snr} dB\nseed {seed}")
        for arm, rows, offset, color in (("single", single, -.18, "#48647a"),
                                         ("list", candidates, .18, "#087c65")):
            counts = [sum(int(r[key]) for r in rows.values()) for key in
                      ("trigger", "attempts", "valid", "header_exact", "delivered")]
            cpu = [median(float(r[key]) for r in rows.values()) for key in
                   ("header_cpu_s", "total_cpu_s")]
            print(seed, snr, arm, len(rows), "trigger/attempts/valid/exact/delivered", *counts,
                  "median CPU ms (header,total)", *(round(v*1000, 1) for v in cpu))
            if snr != "noise":
                x = len(labels) - 1 + offset
                label = ("Single lock" if arm == "single" else "Candidate list") if len(labels) == 1 else None
                delivery.bar(x, counts[-1]/len(rows), .34, color=color, label=label)
                cost.bar(x, 1000*cpu[0], .34, color=color)
        diff = [int(candidates[i]["delivered"]) - int(single[i]["delivered"]) for i in fids]
        print("gained/lost", diff.count(1), diff.count(-1))
    for ax in (delivery, cost):
        ax.set_xticks(np.arange(len(labels)), labels)
    delivery.set(ylabel="Fraction of complete bursts delivered", ylim=(0, 1.05))
    delivery.legend(loc="lower right")
    cost.set(ylabel="Median CPU time through header decision (ms)")
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
