"""Count false header accepts per independent three-second acquisition search."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from framing import FS, GM, channel, connect, pre
from joint_frame import read_header


def screen(decoy, coded, trials, seed):
    preamble = pre(True)
    triggered = validated = 0
    for index in range(trials):
        rng = np.random.default_rng([seed, int(decoy), index])
        if decoy:
            # Real preamble followed by random GMSK symbols with no encoded header.
            data = GM.modulate(1 - 2.0 * rng.integers(0, 2, 1800))
            samples, _ = channel(connect(preamble, data), -8, rng, fd=1,
                                 f0=rng.uniform(-25, 25), drift=0.5,
                                 pn=True, ppm=50, lead=rng.uniform(0.8, 2.4))
        else:
            samples = rng.normal(size=int(6 * FS)) + 1j*rng.normal(size=int(6 * FS))
        _, _, word, stage = read_header(samples, preamble, coded)
        triggered += stage != "no_trigger"
        validated += word is not None
    return ("preamble_random_gmsk" if decoy else "noise",
            "convolutional" if coded else "repetition", seed, trials, triggered, validated)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=512)
    parser.add_argument("--seed", type=int, default=12211)
    parser.add_argument("--output", type=Path, default=Path("joint_null.csv"))
    args = parser.parse_args()
    if args.trials < 1 or args.seed < 0:
        parser.error("trials must be positive and seed nonnegative")
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(screen, decoy, coded, args.trials, args.seed)
                for decoy in (False, True) for coded in (False, True)]
        rows = [job.result() for job in jobs]
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("input", "coding", "seed", "searches", "triggers", "valid_headers"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
