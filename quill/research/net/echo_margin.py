"""Paired latency sensitivity for the default two-lane HF reservation echo."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from discovery import simulate
from echo_trials import EchoStudy, WINDOW_MS, WAVEFORM_MS
from reservation_trials import write
from shared_qso import DirectedPairs


def trial(task):
    seed, cold, extra = task
    transition = 1000 + extra
    stations = 48
    net = EchoStudy(seed,stations,cold=cold,transition_ms=transition,option="original")
    row = simulate(seed,stations,240,True,compact=True,lanes=9,adjacent_db=40.,
                   long_calls=True,full_every=2,sent_cadence=True,net=net,
                   qso=DirectedPairs(seed,stations,9))
    return dict(extra_ms=extra,raw_margin_ms=WINDOW_MS-WAVEFORM_MS-transition,
                cold=int(cold),echo_suppressed=net.counts["echo_suppressed"],**row)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=4100)
    p.add_argument("--runs",type=int,default=24)
    p.add_argument("--output",type=Path,default=Path("results/echo_margin.csv"))
    a = p.parse_args()
    levels = sorted({*range(0,401,25),183,184,185})
    tasks = ((s,cold,extra) for extra in levels for cold in (False,True)
             for s in range(a.seed,a.seed+a.runs))
    with ProcessPoolExecutor(4) as pool:
        write(a.output,pool.map(trial,tasks))
