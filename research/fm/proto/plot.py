import json, os, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R = "/workspace/scribe-fm/results/"
sw = json.load(open(R + "sweep.json"))
fig, axs = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True)
titles = {"cable": "Cable (audio interface / VOX cable)", "acoustic_close": "Acoustic, phone close to radio (DRR 20 dB per pass)",
          "acoustic_room": "Acoustic, arm's length in a room (DRR 10 dB per pass)"}
for ax, cfg in zip(axs, ["cable", "acoustic_close", "acoustic_room"]):
    for case, d in sw[cfg].items():
        s = sorted(d, key=int)
        ax.plot([int(x) for x in s], [100 * d[x][0] / d[x][1] for x in s], marker="o", label=case)
    ax.set_title(titles[cfg], fontsize=9); ax.set_xlabel("audio SNR after de-emphasis, 300-3000 Hz (dB)"); ax.grid(alpha=.3)
axs[0].set_ylabel("station_card (546 B) delivered intact, %"); axs[0].legend(fontsize=8)
fig.suptitle("SCRIBE-FM v0 prototype: whole-message success vs SNR (12 trials/point, +-100 ppm clock, +-2 Hz offset, squelch, limiter)", fontsize=10)
fig.tight_layout(); fig.savefig(R + "success_vs_snr.png", dpi=120)
if os.path.exists(R + "rg_compare.json"):
    rg = json.load(open(R + "rg_compare.json"))
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, cfg in zip(axs, rg):
        for case, d in rg[cfg].items():
            s = sorted(d, key=int)
            ax.plot([int(x) for x in s], [100 * d[x][0] / d[x][1] for x in s], marker="o", ls="--" if case.startswith("ratt") else "-",
                    label="%s (%.2f s)" % (case, d[s[0]][2]))
        ax.set_title(titles[cfg], fontsize=9); ax.set_xlabel("audio SNR (dB)"); ax.grid(alpha=.3)
    axs[0].set_ylabel("single frame delivered intact, %"); axs[0].legend(fontsize=7)
    fig.suptitle("Real Rattlegram modem (C++) vs SCRIBE-FM v0 on the same channel model; Rattlegram payload 85/128/170 B, SCRIBE-FM 170 B", fontsize=9)
    fig.tight_layout(); fig.savefig(R + "rattlegram_vs_scribefm.png", dpi=120)
print("ok")
