"""Render the receiver and mixed-traffic checkpoint from its saved rows."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def percent(rows, num, den):
    return 100 * sum(int(r[num]) for r in rows) / sum(int(r[den]) for r in rows)


def main():
    phy = read(HERE.parent/"channel/spacing.csv")
    mac = read(HERE/"results/coexistence.csv")
    fig, (rx, net) = plt.subplots(1, 2, figsize=(10, 4.2), layout="constrained")
    modes = ("isolated", "linear", "gain_readback", "loaded_fixed", "loaded_overload")
    for spacing, offset in (("250",-.18), ("300",.18)):
        rates = []
        for mode in modes:
            matches = [r for r in phy if r["receiver"]==mode and r["spacing"]==spacing]
            rates.append(100 * sum(int(r["exact"]) for r in matches) / len(matches))
        rx.barh([i+offset for i in range(len(modes))],rates,.36,label=f"{spacing} Hz")
    rx.set_yticks(range(len(modes)),("Isolated", "Linear +30 dB", "AGC readback", "All lanes, fixed gain", "All lanes clipped"))
    rx.invert_yaxis()
    rx.set(xlabel="Exact weak heartbeats (%)",xlim=(0,102))
    rx.legend()
    for case, label in (("net_only","Net alone"),("shared","With heartbeats"),("shared_qso","With heartbeats and QSOs")):
        vals = []
        for population in (12,24,48):
            rows = [r for r in mac if r["case"]==case and int(r["stations"])==population]
            vals.append(percent(rows,"net_confirmed","net_offered"))
        net.plot((12,24,48),vals,marker="o",label=label)
    net.set(xlabel="No-net stations offered in shared case",ylabel="Net objects confirmed (%)",
            xticks=(12,24,48),ylim=(0,100))
    net.legend()
    fig.savefig(HERE.parent/"plots/shared_spacing.png",dpi=160)


if __name__ == "__main__":
    main()
