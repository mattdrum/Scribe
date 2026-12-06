"""Verify the reviewed-policy replay and summarize the raw threshold windows."""

import argparse
from collections import defaultdict
import csv
import gzip
from pathlib import Path

from peer_report import rows, summarize


def audit(objects, original):
    fields = ("profile", "rf_mhz", "draw", "db", "bytes")

    def reference(response):
        return {
            tuple(r[k] for k in fields): {
                k: v for k, v in r.items() if k not in ("policy", "seed")
            }
            for r in response
        }

    reviewed = reference(r for r in rows(original) if r["policy"] == "peer")
    rerun = reference(r for r in rows(objects, 735129) if r["policy"] == "prior")
    if len(reviewed) != 7680 or rerun != reviewed:
        raise ValueError(
            "reviewed policy does not reproduce the original station-pair records"
        )
    print(f"All {len(reviewed)} reviewed object observations reproduced")


def thresholds(raw, dest):
    groups = defaultdict(list)
    keys = ("population", "mode", "db", "radius", "cutoff")
    with gzip.open(raw, "rt") as f:
        for r in csv.DictReader(f):
            groups[tuple(r[k] for k in keys)].append(r)
    expected = 3 * 4 * 2 + 2 * 9 * 2
    if len(groups) != expected:
        raise ValueError("missing threshold cells")
    with dest.open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([*keys, "draws", "crossings", "exact", "false_accept", "peak"])
        for key, records in groups.items():
            n = 128 if key[0] == "signal" else 2048
            if len(records) != n or {int(r["draw"]) for r in records} != set(range(n)):
                raise ValueError("duplicate or missing windows")
            counts = [
                sum(int(r[k]) for r in records)
                for k in ("crossing", "exact", "false_accept")
            ]
            w.writerow([*key, n, *counts, max(float(r["metric"]) for r in records)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    base = args.dest
    raw = base / "trials.csv.gz"
    audit(raw, Path(__file__).with_name("peer_results") / "trials.csv.gz")
    for seed in (735129, 930671):
        summarize([raw], base / str(seed), seed=seed)
    thresholds(base / "threshold-trials.csv.gz", base / "thresholds.csv")
