"""Compare delivery retention, discovery and cold admission in the saved sweeps."""
import csv
from pathlib import Path
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent


def read(filename):
    with (HERE/"results"/filename).open() as stream:
        return list(csv.DictReader(stream))


def total(rows,key):
    return sum(int(r[key]) for r in rows)


def main():
    hf = read("reservations.csv")
    vhf = read("cold_vhf.csv")
    fig, (delivery,discovery,join) = plt.subplots(1,3,figsize=(12,4),layout="constrained")
    for count in ("2","3"):
        arms = [r for r in hf if r["cold"]=="0" and r["count"]==count]
        alone = total([r for r in arms if r["case"]=="alone"],"net_delivered")
        for case, style in (("unaware","--"),("reserved","-")):
            retention, covered = [], []
            for n in ("12","24","48"):
                a = [r for r in arms if r["case"]==case and r["stations"]==n]
                retention.append(100*total(a,"net_delivered")/alone)
                covered.append(100*total(a,"discovered_pairs")/total(a,"reachable_pairs"))
            label = f"{count} lanes, {case}"
            for ax,y in ((delivery,retention),(discovery,covered)):
                ax.plot((12,24,48),y,style,marker="o",label=label)
    for ax,target,title in ((delivery,95,"Net-alone delivery retained (%)"),
                             (discovery,99,"Reachable pairs discovered (%)")):
        ax.axhline(target,color="gray",ls=":")
        ax.set(xlabel="No-net stations",ylabel=title,xticks=(12,24,48))
    delivery.legend(fontsize=8)
    groups = {
        "HF, 2 reserved":[r for r in hf if (r["case"],r["cold"],r["stations"],r["count"])==("reserved","1","48","2")],
        "HF, 3 reserved":[r for r in hf if (r["case"],r["cold"],r["stations"],r["count"])==("reserved","1","48","3")],
        "VHF open":[r for r in vhf if r["join"]=="open"],
        "VHF grouped":[r for r in vhf if r["join"]=="group" and r["join_ms"]=="1400"],
    }
    for label, rows in groups.items():
        times = (5,10,20,36)
        join.plot(times,[100*total(rows,f"joined_{m}m")/(12*len(rows)) for m in times],marker=".",label=label)
    join.set(xlabel="Minutes from cold start",ylabel="Entrants admitted (%)",xticks=(5,10,20,36))
    join.legend(fontsize=8)
    fig.savefig(HERE.parent/"plots/reservations.png",dpi=160)


if __name__=="__main__":
    main()
