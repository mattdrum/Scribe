"""Aggregate the two receiver allocations using the same complete-object clock as G."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import sys

import numpy as np
from scipy.stats import binomtest

base = Path(__file__).resolve().parent
cells = defaultdict(dict)
with gzip.open(base / "trials.csv.gz", "rt") as f:
    for r in csv.DictReader(f):
        assert int(r["bank"]) == 8124937
        key = r["profile"], int(r["db"]), int(r["bytes"]), r["policy"]
        draw = int(r["draw"])
        assert draw not in cells[key]
        cells[key][draw] = r
assert len(cells) == 36
w = csv.writer(sys.stdout, lineterminator="\n")
w.writerow("profile db bytes policy draws delivered first_data first_ack ack_ci_low ack_ci_high both_complete mean_delay_s p95_delay_s".split())
for key, draws in sorted(cells.items()):
    assert set(draws) == set(range(256))
    rows = list(draws.values())
    delays = [float(r["rx_s"]) - float(r["ideal_ack_s"]) for r in rows
              if min(float(r["rx_s"]), float(r["ideal_ack_s"])) >= 0]
    count = lambda field: sum(int(r[field]) for r in rows)
    ack = count("first_ack")
    ci = binomtest(ack, 256).proportion_ci(method="exact")
    w.writerow([*key, 256, count("delivered"), count("first_data"), ack,
                round(ci.low, 5), round(ci.high, 5), len(delays),
                round(float(np.mean(delays)), 3), round(np.percentile(delays, 95), 3)])
