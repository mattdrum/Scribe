"""Plot exact DATA and ACK rates with physical-draw confidence intervals."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
STYLES = {
    "stock": ("#65696b", "Stock", "x"),
    "marker": ("#175d9b", "Marker retry", "o"),
    "dd": ("#ae4a22", "Decision-directed", "^"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE / "physical.csv")
    parser.add_argument("--out", type=Path, default=HERE)
    args = parser.parse_args()
    with args.data.open() as f:
        data = {(r["case"], int(r["db"]), r["mode"], r["policy"]): r for r in csv.DictReader(f)}
    linear = sorted((float(c[7:]), c) for c in {k[0] for k in data} if c.startswith("linear_"))
    fig, axes = plt.subplots(2, 2, figsize=(10.5, 7.4), sharey=True, layout="constrained")
    for row, db in zip(axes, (-6, 6)):
        for ax, (title, points) in zip(
            row,
            [
                ("Requested range", [v for v in linear if v[0] <= 0.5]),
                ("Ceiling extension", [v for v in linear if v[0] >= 0.5]),
            ],
        ):
            for pol, (col, label, mark) in STYLES.items():
                rs = [data[c, db, "HF250", pol] for _, c in points]
                x = [x for x, _ in points]
                ax.fill_between(
                    x,
                    [float(r["lo"]) * 100 for r in rs],
                    [float(r["hi"]) * 100 for r in rs],
                    color=col,
                    alpha=0.10,
                )
                ax.plot(
                    x,
                    [int(r["exact"]) * 100 / int(r["n"]) for r in rs],
                    color=col,
                    label=label,
                    marker=mark,
                    ms=3.5,
                )
            ax.axhline(90, ls=":", color="#787878", lw=0.75)
            ax.grid(alpha=0.25)
            ax.set_title(f"{title} at {db:+d} dB")
            ax.set(xlabel="Absolute drift (Hz/s)", ylim=(-3, 103))
        row[0].set_ylabel("Exact DATA bursts (%)")
    fig.suptitle("Linear carrier drift · 256 independent channel draws per point")
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=3, frameon=False
    )
    fig.savefig(args.out / "linear.png", dpi=150)
    plt.close(fig)
    cases = ("linear_0.5", "warmup", "wander", "combined")
    labels = ("Linear 0.5", "Warm-up", "Wander", "Combined")
    fig, axes = plt.subplots(2, 2, sharey=True, figsize=(10, 6.3), layout="constrained")
    for row, db in zip(axes, (-6, 6)):
        for ax, mode in zip(row, ("HF250", "ack15")):
            for j, (pol, (col, label, _)) in enumerate(STYLES.items()):
                rs = [data[c, db, mode, pol] for c in cases]
                y = np.array([int(r["exact"]) / int(r["n"]) * 100 for r in rs])
                err = [
                    np.maximum(0, y - [float(r["lo"]) * 100 for r in rs]),
                    np.maximum(0, [float(r["hi"]) * 100 for r in rs] - y),
                ]
                ax.bar(
                    np.arange(4) + (j - 1) * 0.23,
                    y,
                    0.23,
                    color=col,
                    label=label,
                    yerr=err,
                    capsize=2,
                    error_kw={"lw": 0.8},
                )
            ax.set(
                xticks=range(4),
                xticklabels=labels,
                ylim=(0, 107),
                title=f"{'DATA' if mode == 'HF250' else 'ACK'} at {db:+d} dB",
            )
            ax.grid(axis="y", alpha=0.2)
        row[0].set_ylabel("Exact bursts (%)")
    fig.suptitle("Changing oscillator rate and slow wander · 95% exact intervals")
    fig.legend(
        *axes[0, 0].get_legend_handles_labels(), loc="outside lower center", ncol=3, frameon=False
    )
    fig.savefig(args.out / "curved.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
