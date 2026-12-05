"""Compare traffic outcomes at the approved echo cliff plus 150 ms."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
OPTIONS = ("original", "compact", "earlier", "next")


def main():
    with (HERE / "results/echo_options.csv").open() as stream:
        rows = [row for row in csv.DictReader(stream) if row["extra_ms"] == "334"]
    fig, (goodput, discovery) = plt.subplots(1, 2, figsize=(9, 3.6), layout="constrained")
    x = np.arange(len(OPTIONS))
    for cold, label in enumerate(("Established", "Cold admission")):
        rates, fractions = [], []
        for option in OPTIONS:
            matches = [r for r in rows if r["cold"] == str(cold) and r["option"] == option]
            def total(key):
                return sum(float(r[key]) for r in matches)
            rates.append(60 * total("net_bytes") / total("horizon_s"))
            fractions.append(100 * total("discovered_pairs") / total("reachable_pairs"))
        pos = x + (cold - .5) * .34
        goodput.bar(pos, rates, width=.34, label=label)
        discovery.plot(pos, fractions, "o", label=label)
    discovery.axhline(99, color="gray", ls=":", label="99% target")
    discovery.set(ylabel="Reachable pairs discovered (%)", ylim=(98.95, 99.55))
    goodput.set_ylabel("Delivered object bytes per minute")
    for ax in (goodput, discovery):
        ax.set_xticks(x, ("12 B", "11 B", "Earlier", "Next cycle"))
        ax.legend(loc="best")
    fig.suptitle("Shared HF net at 334 ms extra radio latency")
    fig.savefig(HERE.parent / "plots/echo_options.png", dpi=160)


if __name__ == "__main__":
    main()
