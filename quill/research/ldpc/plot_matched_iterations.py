"""Summarize paired frame outcomes and plot marginal exact binomial intervals."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib.pyplot as plt
from scipy.stats import binomtest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("plot", type=Path)
    args = parser.parse_args()
    groups = defaultdict(dict)
    with args.csv.open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["channel"], float(row["snr_db"]), row["code"], int(row["cap"])
            trial = int(row["seed"]), int(row["frame"])
            if trial in groups[key]:
                raise ValueError(f"duplicate trial {trial} in {key}")
            groups[key][trial] = int(row["decoded"]), int(row["iterations"])

    conditions = sorted({(channel, snr) for channel, snr, _, _ in groups})
    fig, axes = plt.subplots(1, len(conditions), figsize=(8, 4), sharey=True,
                             squeeze=False, layout="constrained")
    for ax, (channel, snr) in zip(axes[0], conditions):
        expected = groups[channel, snr, "ira", 60].keys()
        for code, offset in (("ira", -0.07), ("bg1", 0.07)):
            rates, lower, upper = [], [], []
            for cap in (60, 200):
                trials = groups[channel, snr, code, cap]
                if trials.keys() != expected:
                    raise ValueError("unpaired trial IDs")
                failures = sum(1 - ok for ok, _ in trials.values())
                n = len(trials)
                rate = failures / n
                ci = binomtest(failures, n).proportion_ci(method="exact")
                rates.append(rate)
                lower.append(rate - ci.low)
                upper.append(ci.high - rate)
                print(channel, code, cap, f"errors {failures}/{n},",
                      f"mean iterations {mean(it for _, it in trials.values()):.2f}")
            ax.errorbar([1 + offset, 2 + offset], rates, yerr=[lower, upper],
                        marker="o", capsize=4, label=code.upper())
        for cap in (60, 200):
            ira, bg1 = (groups[channel, snr, code, cap] for code in ("ira", "bg1"))
            only_ira = sum(ira[i][0] > bg1[i][0] for i in expected)
            only_bg1 = sum(ira[i][0] < bg1[i][0] for i in expected)
            print(channel, cap, f"only IRA decoded {only_ira}, only BG1 decoded {only_bg1}")
        title = "AWGN" if channel == "f4-clean" else "Legacy 1 Hz fading"
        ax.set(title=f"{title}, {snr:g} dB", xlabel="Decoder iteration cap",
               xticks=[1, 2], xticklabels=["60", "200"], xlim=(0.65, 2.35), ylim=(-0.02, 1))
        ax.grid(axis="y", alpha=0.25)
    axes[0, 0].set_ylabel("Frame error rate (95% exact interval)")
    axes[0, -1].legend()
    fig.savefig(args.plot, dpi=160)


if __name__ == "__main__":
    main()
