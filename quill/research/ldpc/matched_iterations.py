"""Paired 60/200-iteration F4 trials at the two reference operating points."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from compare_ldpc import Baseline, F4, K, NR

POINTS = (("f4-clean", -10.5, None), ("f4-1hz", -9.0, 1.0))


def trials(point_index, code, frames, seed, ira_cache):
    channel, snr, doppler = POINTS[point_index]
    model = Baseline(ira_cache) if code == "ira" else NR(1)
    phy = F4()
    rows = []
    for frame in range(frames):
        rng = np.random.default_rng([seed, point_index, frame])
        payload = rng.integers(0, 2, K, dtype=np.uint8)
        soft = np.clip(phy(model.encode(payload), snr, rng, doppler), -30, 30)
        for cap in (60, 200):
            ok, iterations = model.decode(soft, payload, max_iterations=cap)
            rows.append((channel, snr, seed, frame, code, cap, int(ok), int(iterations)))
        if (frame + 1) % 25 == 0:
            print(f"{channel} {code}: {frame + 1}/{frames}", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=100)
    parser.add_argument("--seed", type=int, default=41209)
    parser.add_argument("--ira-cache", type=Path)
    parser.add_argument("--output", type=Path, default=Path("matched_iterations.csv"))
    args = parser.parse_args()
    if args.frames < 1 or args.seed < 0:
        parser.error("frames must be positive and seed must be nonnegative")
    if args.ira_cache and not args.ira_cache.exists():
        Baseline(args.ira_cache)
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(trials, point, code, args.frames, args.seed, args.ira_cache)
                for point in range(len(POINTS)) for code in ("ira", "bg1")]
        results = [job.result() for job in jobs]
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("channel", "snr_db", "seed", "frame", "code", "cap", "decoded", "iterations"))
        for rows in results:
            writer.writerows(rows)


if __name__ == "__main__":
    main()
