"""Compare complete pair discovery under paired single- and ten-lane schedules."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def metric(rows, field, denominator):
    return 100*sum(int(r[field]) for r in rows)/sum(int(r[denominator]) for r in rows)


def main():
    with (HERE/"results/lanes.csv").open() as f:
        compact = list(csv.DictReader(f))
    with (HERE/"results/discovery.csv").open() as f:
        previous = list(csv.DictReader(f))
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    for period, ax in zip(("120","240"), axes):
        for name, data in (
            ("28 B, one lane", [r for r in previous if r["jitter"]=="1"]),
            ("16 B, one lane", [r for r in compact if r["lanes"]=="1"]),
            ("16 B, ten random lanes", [r for r in compact if r["lanes"]=="10" and
                r["lane_policy"]=="random" and r["long_calls"]=="0" and r["adjacent_db"]=="28.0"]),
            ("16 B, ten fixed hash lanes", [r for r in compact if r["lane_policy"]=="hash"])):
            values = []
            for n in (12,24,48):
                rows = [r for r in data if r["minimum_s"]==period and int(r["stations"])==n]
                values.append(metric(rows, "discovered_pairs", "reachable_pairs"))
            ax.plot((12,24,48), values, marker="o", label=name)
        ax.set(title=f"{period} s minimum between heartbeats", xlabel="Stations",
               xticks=(12,24,48), ylim=(0,104))
    axes[0].set_ylabel("Reachable directed pairs heard in 36 minutes (%)")
    axes[0].legend(fontsize=8, loc="lower left")
    fig.savefig(HERE.parent/"plots/compact_lanes.png", dpi=160)


if __name__ == "__main__":
    main()
