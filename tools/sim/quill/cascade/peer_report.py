"""Summarize paired complete-object trials; compare elapsed and occupied time with perfect ACK reception."""

import argparse
from collections import defaultdict
import csv
import gzip
from math import ceil
from pathlib import Path

import numpy as np

from persistent import PAIR_FIELDS, SLOT, SIZES
from analysis import ACK_S, DATA_S, interval, write


def rows(path, seed=None):
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != (PAIR_FIELDS if seed is None else ["seed", *PAIR_FIELDS]):
            raise ValueError("unexpected trial columns")
        yield from (r for r in reader if seed is None or int(r["seed"]) == seed)


def summarize(traces, dest, *, seed=None):
    groups = defaultdict(dict)
    for path in traces:
        for row in rows(path, seed):
            key = (row["profile"], float(row["rf_mhz"]), int(row["db"]), row["policy"], int(row["bytes"]))
            draw = int(row["draw"])
            if draw in groups[key]:
                raise ValueError("repeated draw in object cell")
            groups[key][draw] = row
    reference_policy = "fixed" if seed is None else "prior"
    cases = [("cold718_path",10), ("cold718_blind_path",10), ("digital_path",10),
             ("digital_path",21), ("digital_path",28)]
    draws = 256
    if seed == 930671:
        cases.extend([("cold718_fast_path",10), ("digital_step_path",28), ("cold718_retune_path",10)])
        draws = 1024
    expected = {(profile, rf, db, policy, size) for profile, rf in cases
                for db in (-6, 6) for policy in (reference_policy, "peer") for size in SIZES}
    if set(groups) != expected:
        raise ValueError("incomplete object matrix")
    objects, bursts, costs = [], [], []
    for (profile, rf, db, policy, size), samples in sorted(groups.items()):
        if set(samples) != set(range(draws)):
            raise ValueError("incomplete station-pair cell")
        meta = dict(profile=profile, rf_mhz=rf, db=db, policy=policy)
        if size == SIZES[0]:
            for field in ("data", "ack"):
                k = sum(int(r["first_"+field]) for r in samples.values())
                lo, hi = interval(k, len(samples))
                bursts.append(dict(**meta, mode=field, draws=len(samples), exact=k, lo=lo, hi=hi))
        reference = groups[profile, rf, db, reference_policy, size]
        gain = sum(int(r["delivered"]) > int(reference[i]["delivered"]) for i, r in samples.items())
        loss = sum(int(r["delivered"]) < int(reference[i]["delivered"]) for i, r in samples.items())
        k = sum(int(r["delivered"]) for r in samples.values())
        lo, hi = interval(k, len(samples))
        objects.append(dict(**meta, bytes=size, pairs=len(samples), delivered=k, lo=lo, hi=hi,
                            **{"gains_vs_"+reference_policy:gain, "losses_vs_"+reference_policy:loss}))
        elapsed, occupied = [], []
        ideal_only = actual_only = 0
        totals = {f: sum(int(r[f]) for r in samples.values()) for f in ("data_ok","data_sent","ack_ok","ack_sent")}
        for r in samples.values():
            actual, ideal = float(r["rx_s"]), float(r["ideal_ack_s"])
            ideal_only += ideal >= 0 > actual
            actual_only += actual >= 0 > ideal
            if min(actual, ideal) < 0:
                continue
            # With perfect feedback every decoded fragment is acknowledged on its first success.
            # Include the final response in both occupancy totals. Elapsed time ends at final DATA.
            ideal_slots = 1 + round((ideal - DATA_S) / SLOT)
            extra_data = int(r["data_sent"]) - ideal_slots
            extra_ack = int(r["ack_sent"]) - ceil(size / 112)
            elapsed.append(actual - ideal)
            occupied.append(extra_data * DATA_S + extra_ack * ACK_S)
        def statistics(v):
            return ([round(float(x), 3) for x in (np.mean(v), *np.percentile(v, [50, 95]))]
                    if v else ["", "", ""])
        costs.append(dict(**meta, bytes=size, **totals, both_complete=len(elapsed),
                          only_ideal=ideal_only, only_actual=actual_only,
                          **dict(zip(("mean_delay_s","p50_delay_s","p95_delay_s"),statistics(elapsed))),
                          **dict(zip(("mean_extra_rf_s","p50_extra_rf_s","p95_extra_rf_s"),statistics(occupied)))))
    dest.mkdir(parents=True, exist_ok=True)
    for name, table in (("objects", objects), ("first_bursts", bursts), ("ack_cost", costs)):
        write(dest / (name + ".csv"), table)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trials", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, choices=(735129, 930671))
    a = p.parse_args()
    summarize(a.trials, a.out, seed=a.seed)
