"""Print pooled traffic metrics and render the first MAC and PHY checkpoint."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("traffic", type=Path)
    p.add_argument("diagnostic", type=Path)
    p.add_argument("plot", type=Path)
    a = p.parse_args()
    groups = defaultdict(list)
    with a.traffic.open(newline="") as f:
        for r in csv.DictReader(f):
            key = tuple(r[k] for k in ("band", "join", "cap", "backups", "misses", "absent", "join_ms"))
            groups[key].append(r)
    fig, (phy, mac) = plt.subplots(1, 2, figsize=(11, 5), layout="constrained")
    with a.diagnostic.open(newline="") as f:
        diag = list(csv.DictReader(f))
    for i, (column, label) in enumerate((("old_delivered", "Original"),
                                          ("known_spacing_delivered", "Known spacings"),
                                          ("known_arrivals_delivered", "Known arrivals"))):
        scores = [sum(int(r[column]) for r in diag if r["snr_db"] == snr) for snr in ("-8", "12")]
        bars = phy.bar(np.arange(2)+(i-1)*.24, scores, .23, label=label)
        phy.bar_label(bars)
    phy.set(xticks=[0, 1], xticklabels=["−8 dB", "+12 dB"], ylim=(0, 27),
            title="Three-path HF replay", ylabel="Complete frames out of 24")
    phy.legend(loc="upper left", fontsize=8)
    labels = []
    for i, (key, rows) in enumerate(groups.items()):
        band, join, cap, backups, misses, absent, duration = key
        def total(col):
            return sum(int(r[col]) for r in rows)
        n = total("stations")
        collision_pct = 100*total("join_overlaps")/total("join_attempts")
        print(*key, "joined/objects/confirmed/offered", total("joined"), total("objects"),
              total("confirmed"), n, "retries", total("retries"), "overlap_pct", round(collision_pct,1),
              "goodput_Bps", round(total("unique_bytes")/(2160*len(rows)),2),
              "mean_cond_p95_s", round(np.mean([float(r["join_p95_s"]) for r in rows]),1),
              "gap_s", rows[0]["grant_gap_s"], "fallback requests/overlaps/heard",
              total("recovery_attempts"), total("recovery_overlaps"), total("recovery_heard"))
        labels.append(f"{band} {join}, {cap}×" + (" slow" if duration=="2400" else "")
                      + (f", {misses} misses" if misses!="2" else "") + (" + outage" if absent!="0" else ""))
        for offset, col, color, title in ((-.16,"joined","#a4c4ca","Joined"),
                                           (.16,"objects","#12766b","Object received")):
            mac.barh(i+offset, total(col)/n, .32, color=color, label=title if i==0 else None)
    mac.set(yticks=np.arange(len(labels)), yticklabels=labels, xlim=(0, 1.03),
            xlabel="Fraction of all offered stations", title="36-minute net simulation")
    mac.invert_yaxis()
    mac.legend(loc="lower left", bbox_to_anchor=(0,-.24), ncol=2, fontsize=8)
    fig.savefig(a.plot, dpi=160)


if __name__ == "__main__":
    main()
