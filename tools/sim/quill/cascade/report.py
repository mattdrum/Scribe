"""Confidence intervals on independent physical draws, plus M2 replay with bounded retries."""

import argparse
from collections import defaultdict
import csv
import gzip
from pathlib import Path

from rig_trials import np
from profiles import PROFILES
from analysis import interval, summary, SIZES, write

POLICIES = ("stock", "marker", "dd", "cascade")


def fixed_pairs(trace, out):
    groups = defaultdict(list)
    with gzip.open(trace, "rt") if trace.suffix == ".gz" else trace.open() as f:
        for row in csv.DictReader(f):
            groups[row["profile"], int(row["db"]), row["policy"], int(row["bytes"])].append(row)
    expected = {
        (profile, db, policy, size)
        for profile in PROFILES
        for db in (-6, 6)
        for policy in POLICIES
        for size in SIZES
    }
    if set(groups) != expected:
        raise ValueError("incomplete persistent object matrix")
    table = []
    for (profile, db, policy, size), rows in sorted(groups.items()):
        if len(rows) != 256 or {int(r["draw"]) for r in rows} != set(range(256)):
            raise ValueError("incomplete station-pair sample")
        times = [float(r["rx_s"]) for r in rows if int(r["delivered"])]
        k = len(times)
        lo, hi = interval(k, len(rows))
        quantiles = np.percentile(times, (50, 95)).round(3) if k else ("", "")
        table.append(
            dict(
                profile=profile,
                db=db,
                policy=policy,
                bytes=size,
                station_pairs=len(rows),
                delivered=k,
                lo=lo,
                hi=hi,
                rx_p50_s=quantiles[0],
                rx_p95_s=quantiles[1],
            )
        )
    write(out / "fixed_pair_objects.csv", table)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("traces", type=Path, nargs="+")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--fixed-pair", type=Path, help="optional complete fixed-station object trial file")
    a = p.parse_args()
    groups = defaultdict(dict)
    for path in a.traces:
        with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as f:
            for row in csv.DictReader(f):
                group = groups[row["profile"], int(row["db"]), row["mode"]]
                draw = int(row["draw"])
                if draw in group:
                    raise ValueError("duplicate physical input")
                group[draw] = row
    physical = []
    objects = []
    for name, db in sorted({(n, d) for n, d, _ in groups}):
        banks = {}
        for mode in ("HF250", "ack15"):
            group = groups[name, db, mode]
            if set(group) != set(range(256)):
                raise ValueError("need 256 independent draws")
            for policy in POLICIES:
                exact = np.array([int(group[i][policy]) for i in range(256)], dtype=np.int8)
                banks[mode, policy] = exact
                k = int(exact.sum())
                lo, hi = interval(k, len(exact))
                physical.append(
                    dict(profile=name, db=db, mode=mode, policy=policy, draws=256, exact=k, lo=lo, hi=hi)
                )
        for size in SIZES:
            draws = np.random.default_rng([735107, size]).integers(
                256, size=(10000, 19, 4), dtype=np.int32
            )
            for policy in POLICIES:
                meta = dict(profile=name, db=db, policy=policy)
                row, _ = summary(
                    banks["HF250", policy],
                    banks["ack15", policy],
                    draws,
                    size,
                    meta,
                    validate=(name == "combined"),
                )
                objects.append(row)
    a.out.mkdir(exist_ok=True, parents=True)
    write(a.out / "physical.csv", physical)
    write(a.out / "objects.csv", objects)
    if a.fixed_pair:
        fixed_pairs(a.fixed_pair, a.out)


if __name__ == "__main__":
    main()
