"""Run sealed-seed receiver comparisons against the reviewed, hash-pinned Python source."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from functools import lru_cache
import hashlib
import importlib.util
from pathlib import Path
import sys

from persistent import PAIR_FIELDS, one

HOLDOUT = 930671
SOURCE_DIGEST = "4a68ef3c5bdd0b2cbf132bd501096eaab1669cd91353c465d06622abd12ec746"


@lru_cache(maxsize=1)
def original(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SOURCE_DIGEST:
        raise ValueError("expected the reviewed aa23744 receiver")
    spec = importlib.util.spec_from_file_location("quill.modem.reviewed_receiver", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def run(task):
    profile, mhz, draw, bank, path = task
    return [(bank, *r) for r in one((profile, draw, mhz*1e6, None, True, bank, original(path)))]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile")
    p.add_argument("mhz", type=int)
    p.add_argument("prior", type=Path)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--draws", type=int, default=128)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--bank", type=int, choices=(735129,HOLDOUT), default=HOLDOUT)
    a = p.parse_args()
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["seed", *PAIR_FIELDS])
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(run, ((a.profile,a.mhz,i,a.bank,a.prior)
                             for i in range(a.first, a.first+a.draws))):
            w.writerows(rows)
            sys.stdout.flush()
