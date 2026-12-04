"""Paired reservation and cold-admission trials. No radio I/O."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from discovery import simulate
from reservation import ReservationNet
from shared_qso import DirectedPairs
from traffic import CASES, run


def hf(task):
    seed, count, n, case, cold = task
    net = ReservationNet(seed,n,count,avoid=case!="unaware",cold=cold,
                         listen_first=case=="listen_first")
    qso = DirectedPairs(seed,n,9) if case in ("unaware","reserved","listen_first") else None
    row = simulate(seed,n,240,True,compact=True,lanes=9,adjacent_db=40.,long_calls=True,
                   full_every=2,sent_cadence=True,net=net,heartbeats=case!="alone",qso=qso)
    return dict(count=count,case=case,cold=int(cold),**row)


def vhf(task):
    seed, case, slot, period = task
    return dict(slot_ms=slot,period_ms=period,**run(seed,case,vhf_slot_ms=slot,
                vhf_period_ms=period,admission_stats=True))


def write(path, rows):
    rows = list(rows)
    fields = dict.fromkeys(k for row in rows for k in row)
    with path.open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=fields,lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=4100)
    p.add_argument("--runs",type=int,default=24)
    p.add_argument("--vhf-only",action="store_true",help="rerun the VHF timing comparison")
    a = p.parse_args()
    seeds = range(a.seed,a.seed+a.runs)
    tasks = [(s,count,n,case,cold) for cold in (False,True) for count in (2,3)
             for case in ("alone","unaware","reserved","heartbeats","listen_first")
             for n in ((0,) if case=="alone" else (12,24,48)) for s in seeds]
    with ProcessPoolExecutor(4) as workers:
        if not a.vhf_only:
            write(Path("results/reservations.csv"),workers.map(hf,tasks))
        write(Path("results/cold_vhf.csv"),workers.map(vhf,((s,case,slot,period) for case,slot,period in
              ((CASES[2],3000,15000),(CASES[4],3000,15000),(CASES[7],3000,15000),
               ((*CASES[4][:-1],3200),3000,15000),((*CASES[4][:-1],3200),4000,18000)) for s in seeds)))
