"""Plot paired HF fragment recovery and finite-horizon no-net discovery."""
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
fig, (ax, net) = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
with (HERE.parent/"channel/flutter.csv").open() as f:
    rows = list(csv.DictReader(f))
for channel, label, line in (("high_moderate", "10 Hz", "-"), ("high_disturbed", "30 Hz", "--")):
    for key, name, color in (("normal_crc_exact","Normal (known sync)","#4b6782"),
                              ("flutter_crc_exact","Flutter","#16755f")):
        counts = [sum(int(r[key]) for r in rows if r["channel"]==channel and int(r["snr_db"])==s)
                  for s in (-8,0,12)]
        ax.plot((-8,0,12), counts, line, color=color, marker="o", label=f"{name}, {label}")
ax.set(title="High-latitude HF", xlabel="SNR in 2,500 Hz (dB)", ylabel="Correct fragments out of 24",
       xticks=(-8,0,12), ylim=(-1,26))
ax.legend(fontsize=8)
groups = defaultdict(list)
with (HERE/"results/discovery.csv").open() as f:
    for row in csv.DictReader(f):
        groups[int(row["stations"]),int(row["minimum_s"]),int(row["jitter"])].append(row)
for jitter, style in ((0,":"),(1,"-")):
    for rate, color in ((120,"#946218"),(240,"#176f77")):
        cover = []
        for n in (12,24,48):
            cell = groups[n,rate,jitter]
            cover.append(100*sum(int(r["discovered_pairs"]) for r in cell)/sum(int(r["reachable_pairs"]) for r in cell))
        net.plot((12,24,48), cover, style, color=color, marker="o",
                 label=f"{rate} s min, " + ("random start" if jitter else "aligned"))
net.set(title="No-net heartbeat discovery in 36 minutes", xlabel="Listening stations",
        ylabel="Reachable directed pairs heard (%)", xticks=(12,24,48), ylim=(-4,104))
net.legend(fontsize=8)
fig.savefig(HERE.parent/"plots/flutter_discovery.png", dpi=160)
