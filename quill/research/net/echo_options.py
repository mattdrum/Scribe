"""Matched echo formats and slot placements under nominal and late transitions."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from discovery import keyed_seconds, simulate
from echo_trials import EchoStudy
from reservation_trials import write
from shared_qso import DirectedPairs


def trial(task):
    seed, cold, option, extra = task
    net = EchoStudy(seed,48,cold=cold,transition_ms=1000+extra,option=option)
    row = simulate(seed,48,240,True,compact=True,lanes=9,adjacent_db=40.,long_calls=True,
                   full_every=2,sent_cadence=True,net=net,qso=DirectedPairs(seed,48,9))
    nominal = keyed_seconds(11 if option=="compact" else 12)
    return dict(option=option,extra_ms=extra,cold=int(cold),headroom_ms=net.window_ms-round(nominal*1000),
                echo_suppressed=net.counts["echo_suppressed"],**row)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=4100)
    p.add_argument("--runs",type=int,default=24)
    p.add_argument("--output",type=Path,default=Path("results/echo_options.csv"))
    a = p.parse_args()
    tasks = ((s,cold,option,extra) for cold in (False,True)
             for option in ("original","compact","earlier","next") for extra in (0,334,400)
             for s in range(a.seed,a.seed+a.runs))
    with ProcessPoolExecutor(4) as pool:
        write(a.output,pool.map(trial,tasks))
