"""Preregistered paired object replay. Only secondary nomination differs from ccdd82b."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
import sys
from unittest.mock import patch

from persistent import PAIR_FIELDS, one
from quill.modem import hf250

BANK = 8124937
CASES = {"cold718_blind_path": 10, "cold718_path": 10, "digital_path": 28}
nominate = hf250.acquisition_candidates


def primary(iq, radius, second):
    return nominate(iq, radius, False)


class Primary:
    PeerCarrier = hf250.PeerCarrier

    @staticmethod
    def receive(*args, **kwargs):
        with patch.object(hf250, "acquisition_candidates", primary):
            return hf250.receive(*args, **kwargs)


def draw(args):
    profile, i = args
    rows = one((profile, i, CASES[profile] * 1e6, None, True, BANK, Primary))
    labeled = []
    for row in rows:
        row = list(row)
        row[4] = {"prior": "primary", "peer": "frozen"}[row[4]]
        labeled.append([BANK, *row])
    return labeled


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", choices=CASES)
    p.add_argument("--first", type=int, default=0)
    p.add_argument("--draws", type=int, default=256)
    p.add_argument("--jobs", type=int, default=4)
    args = p.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["bank", *PAIR_FIELDS])
    with ProcessPoolExecutor(args.jobs) as pool:
        for rows in pool.map(draw, ((args.profile, i) for i in range(args.first, args.first + args.draws))):
            writer.writerows(rows)
