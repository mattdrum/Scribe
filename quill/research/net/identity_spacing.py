"""Paired long-call identity discovery and established-net coexistence sweeps."""
import argparse
import csv
from pathlib import Path

from discovery import simulate
from shared_net import SharedNet
from shared_qso import DirectedPairs


def sweep(seed, runs, study):
    for n in (12,24,48):
        for s in range(seed,seed+runs):
            if study == "identity":
                for lanes, rejection in ((10,28.), (9,40.)):
                    for long_calls, period, by_tx in ((False,4,False),(True,4,False),(True,2,False),
                                                      (True,4,True),(True,2,True),(True,1,True)):
                        row = simulate(s,n,240,True,compact=True,lanes=lanes,adjacent_db=rejection,
                                       long_calls=long_calls,full_every=period,sent_cadence=by_tx,identity_stats=True)
                        yield dict(full_every=period,cadence="sent" if by_tx else "opportunity", **row)
            else:
                for case in ("net_only","discovery_only","shared","qso_only","shared_qso"):
                    net = SharedNet(s,n,9) if case in ("shared","shared_qso","net_only") else None
                    row = simulate(s,n,240,True,compact=True,lanes=9,adjacent_db=40.,
                                   long_calls=True,full_every=2,sent_cadence=True,identity_stats=True,net=net,heartbeats=case!="net_only",
                                   qso=DirectedPairs(s,n,9) if case in ("qso_only","shared_qso") else None)
                    yield dict(case=case,full_every=2, **row)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study",choices=("identity","coexistence"))
    p.add_argument("--seed",type=int,default=4100)
    p.add_argument("--runs",type=int,default=24)
    p.add_argument("--output",type=Path)
    args = p.parse_args()
    out = args.output or Path("results") / (args.study+".csv")
    with out.open("w",newline="") as f:
        rows = sweep(args.seed,args.runs,args.study)
        first = next(rows)
        fields = list(first)
        if args.study == "coexistence":
            fields.extend(DirectedPairs(0,0,9).results())
        writer = csv.DictWriter(f,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerow(first)
        writer.writerows(rows)
