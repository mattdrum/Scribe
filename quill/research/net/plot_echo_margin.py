"""Plot two-lane alpha echo timing and guarded transmissions across paired seeds."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def main():
    with (HERE/"results/echo_margin.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    levels = sorted({int(r["extra_ms"]) for r in rows})
    fig, (margin, tx) = plt.subplots(1, 2, figsize=(9,3.6), layout="constrained")
    raw = {int(r["extra_ms"]):int(r["raw_margin_ms"]) for r in rows}
    margin.plot(levels,[raw[level] for level in levels],color="tab:blue")
    margin.axhline(0,color="gray",ls=":")
    margin.set(ylabel="Time left before final guard (ms)")
    for cold, label in (("0","Established net"),("1","Cold admission")):
        counts = [sum(int(r["echo_tx"]) for r in rows
                      if r["cold"]==cold and int(r["extra_ms"])==level) for level in levels]
        tx.plot(levels,counts,marker=".",label=label)
    tx.set(ylabel="Echoes transmitted in 24 runs")
    tx.legend()
    for ax in (margin,tx):
        ax.axvline(184,color="gray",ls="--")
        ax.set_xlabel("Extra radio latency above 1,000 ms (ms)")
    fig.savefig(HERE.parent/"plots/echo_margin.png",dpi=160)


if __name__=="__main__":
    main()
