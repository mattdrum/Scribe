"""Render the measured sweep figures from stages.csv."""

import argparse
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

HERE = Path(__file__).resolve().parent
SNRS = (-6, 0, 6)
COLORS = ("#a3323a", "#14775f", "#285eae")


def curves(data, dest):
    fig, axes = plt.subplots(2, 3, figsize=(13, 7.1), sharey=True)
    panels = [
        (
            "Linear drift",
            "|drift| (Hz/s)",
            [0, 0.025, 0.05, 0.075, 0.1, 0.125, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1],
            lambda x: "clean" if x == 0 else f"drift_{x:g}",
        ),
        (
            "Static carrier offset",
            "|offset| (Hz)",
            [0, 4, 8, 12, 15, 16, 17, 18, 22, 30],
            lambda x: f"offset_{x}",
        ),
        (
            "Impulse rate at 10× amplitude",
            "Samples hit (%)",
            [0, 0.01, 0.1, 1],
            lambda x: "clean" if x == 0 else f"imp_{x / 100:g}_10",
        ),
        (
            "Impulse amplitude at 1% rate",
            "Noise amplitude multiplier",
            [1, 4, 10, 30],
            lambda x: "clean" if x == 1 else f"imp_0.01_{x}",
        ),
        (
            "AM/AM compression",
            "Saturation relative to input peak (dB)",
            [6, 0, -3, -6],
            lambda x: f"pa_{x}",
        ),
        (
            "AM/PM phase rotation",
            "Peak phase shift (degrees)",
            [0, 15, 45, 90],
            lambda x: "clean" if x == 0 else f"phase_{x}",
        ),
    ]
    for ax, (title, xlabel, xs, label) in zip(axes.flat, panels):
        for db, color in zip(SNRS, COLORS):
            rows = [data[label(x), db] for x in xs]
            for key, style, mark in [("candidate", "-", "o"), ("baseline", "--", "x")]:
                ax.plot(
                    xs,
                    [100 * int(r[key]) / int(r["n"]) for r in rows],
                    style,
                    marker=mark,
                    ms=4,
                    lw=1.6,
                    color=color,
                    alpha=0.85,
                )
        ax.set(title=title, xlabel=xlabel, ylim=(-4, 104), yticks=[0, 25, 50, 75, 100])
        ax.grid(color="#d8dadd", linewidth=0.7)
        if title.startswith("AM/AM"):
            ax.invert_xaxis()
            ax.set_xticks(xs)
    for ax in axes[:, 0]:
        ax.set_ylabel("Exact DATA bursts (%)")
    handles = [Line2D([0], [0], color=c, label=f"{db:+d} dB") for db, c in zip(SNRS, COLORS)]
    handles += [
        Line2D([0], [0], marker=m, linestyle=s, color="#263038", label=l)
        for m, s, l in [("x", "--", "Stock"), ("o", "-", "Marker retry")]
    ]
    fig.suptitle("HF250 single-impairment sweeps on moderate HF", fontsize=16, y=0.99)
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.943), ncol=5, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.89), h_pad=2, w_pad=1.3)
    fig.savefig(dest / "hf250_sweeps.png", dpi=150)
    plt.close(fig)


def interactions(data, dest):
    rows = [("clean", "Reference")]
    for a in (0.1, 0.5):
        for gain in (10, 30):
            rows.append((f"di_{a:g}_{gain}", f"Drift {a:g} + impulses {gain}×"))
    for a in (0.1, 0.5):
        for sat in (0, -6):
            rows.append((f"dp_{a:g}_{sat}", f"Drift {a:g} + PA {sat} dB"))
    for gain in (10, 30):
        for sat in (0, -6):
            rows.append((f"ip_{gain}_{sat}", f"Impulses {gain}× + PA {sat} dB"))
    for freq in (12, 18):
        rows.append((f"drift_offset_{freq}", f"Drift 0.5 + offset {freq} Hz"))
    rows.append(("combined", "Original three impairments"))
    fig, axs = plt.subplots(1, 2, figsize=(10.7, 7.6), sharey=True, layout="constrained")
    for ax, mode in zip(axs, ("HF250", "ack15")):
        mat = np.array(
            [
                [
                    int(data[label, db, mode][policy])
                    for db in SNRS
                    for policy in ("baseline", "candidate")
                ]
                for label, _ in rows
            ]
        )
        n = int(data["clean", 6, mode]["n"])
        ax.imshow(mat, aspect="auto", vmin=0, vmax=n, cmap="Blues")
        ax.set_xticks(
            range(6), ["−6\nstock", "−6\nretry", "0\nstock", "0\nretry", "+6\nstock", "+6\nretry"]
        )
        ax.set_yticks(range(len(rows)), [title for _, title in rows])
        ax.set_title("Forward DATA" if mode == "HF250" else "Return ACK")
        ax.set_xlabel("Peak SNR (dB) and receiver")
        for i, j in np.ndindex(mat.shape):
            ax.text(
                j,
                i,
                str(mat[i, j]),
                ha="center",
                va="center",
                color="white" if mat[i, j] > 0.55 * n else "#152234",
                fontsize=8,
            )
        for j in (1.5, 3.5):
            ax.axvline(j, color="white", lw=2)
    fig.suptitle(f"Paired impairments on moderate HF · exact decodes out of {n}", fontsize=15)
    fig.savefig(dest / "hf250_pairs.png", dpi=150)
    plt.close(fig)


def stages(data, dest):
    xs = [0, 0.025, 0.05, 0.075, 0.1, 0.125, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), sharey=True, layout="constrained")
    for ax, mode in zip(axes, ("HF250", "ack15")):
        rows = [data["clean" if x == 0 else f"drift_{x:g}", 6, mode] for x in xs]
        indices = np.arange(len(xs))
        bot = np.zeros(len(xs))
        for keys, col, label in [
            (("baseline_valid",), "#4a9c79", "Delivered"),
            (("baseline_fec", "baseline_crc"), "#e7a454", "FEC / CRC loss"),
            (("baseline_header", "baseline_length"), "#b65761", "Header loss"),
            (("baseline_acquisition", "baseline_truncated"), "#5b5975", "Acquisition / truncation"),
        ]:
            vals = np.array([sum(int(r[k]) for k in keys) for r in rows])
            ax.bar(indices, vals, bottom=bot, color=col, label=label)
            bot += vals
        ax.plot(
            indices,
            [int(r["candidate"]) for r in rows],
            color="#15283b",
            marker=".",
            lw=1.8,
            label="Exact with retry",
        )
        ax.set_xticks(indices, [f"{x:g}" for x in xs], rotation=55)
        ax.set_xlabel("|drift| (Hz/s)")
        ax.set_ylim(0, 1.07 * int(rows[0]["n"]))
        ax.set_title("Forward DATA" if mode == "HF250" else "Return ACK")
    axes[0].set_ylabel("Physical draws")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=5, frameon=False, fontsize=9)
    fig.suptitle("Where the stock receiver loses bursts at +6 dB", fontsize=15)
    fig.savefig(dest / "hf250_stages.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=HERE / "stages.csv")
    p.add_argument("--out", type=Path, default=HERE)
    args = p.parse_args()
    with args.data.open() as f:
        data = {
            (r["setting"], int(r["db"]), r["mode"]): r
            for r in csv.DictReader(f)
            if r["suite"] == "matrix"
        }
    curves({(s, d): r for (s, d, m), r in data.items() if m == "HF250"}, args.out)
    interactions(data, args.out)
    stages(data, args.out)
