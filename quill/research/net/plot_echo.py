"""Hidden-station reservation coverage and interference, established HF net."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent


def main():
    with (ROOT/"results/echo.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    fig, (coverage,blocks) = plt.subplots(1,2,figsize=(9,3.8),layout="constrained")
    for echo, label in (("0","Beacon only"),("1","Beacon and echo")):
        unknown, lost = [], []
        for n in (12,24,48):
            group = [r for r in rows if (r["count"],r["cold"],r["echo"],r["stations"])==("2","0",echo,str(n))]
            def total(k):
                return sum(int(r[k]) for r in group)
            unknown.append(100*total("hidden_uncovered")/total("hidden_samples"))
            lost.append(100*total("hidden_data_blocks")/total("net_tx"))
        for axis,values in ((coverage,unknown),(blocks,lost)):
            axis.plot((12,24,48),values,marker="o",label=label)
    coverage.set(ylabel="Hidden station-cycles without reservation (%)",ylim=(0,105))
    blocks.set(ylabel="Net DATA hit by a hidden station (%)",ylim=(0,None))
    for axis in (coverage,blocks):
        axis.set(xlabel="No-net stations",xticks=(12,24,48))
        axis.legend()
    fig.savefig(ROOT.parent/"plots/reservation_echo.png",dpi=160)


if __name__=="__main__":
    main()
