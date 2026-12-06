"""Independent direct reassembly and empty/corrupt receive-window checks."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import product
import sys

import numpy as np

from receiver import trial
from object_phy import COMPACT_WIRE, FS, packet_for, receive, synthesize
from object_validation import exact_object
from flutter import PRE_LEN, modem


def patched(mode, samples, wire):
    result = trial(samples, wire)
    return result.candidate, result.onset


def direct(task):
    seed, size, db, policy = task
    exact, attempts, _, elapsed = exact_object(
        size,
        "HF250",
        "mid_moderate",
        db,
        seed,
        stress=True,
        receiver=receive if policy == "baseline" else patched,
    )
    return seed, size, db, policy, int(exact), attempts, round(elapsed, 3)


def null_window(i):
    rng = np.random.default_rng([88093, i])
    wave = synthesize("HF250", packet_for("HF250", rng))
    n = 24 * FS
    noise = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
    noise[rng.random(n) < 0.001] *= 10
    noise *= np.sqrt(FS / (2500 * 10**0.6))
    # A valid preamble/header followed by noise forces the retry behind a real CRC gate.
    length = 2 * (PRE_LEN + modem(COMPACT_WIRE).nhdr * modem(COMPACT_WIRE).gm.sps)
    start = int(rng.integers(int(0.8 * FS), int(1.2 * FS) + 1))
    output = []
    for kind in ("noise", "header_then_noise"):
        samples = noise.copy()
        if kind == "header_then_noise":
            samples[start : start + length] += wave[:length]
        r = trial(samples, COMPACT_WIRE)
        output.append(
            (
                i,
                kind,
                r.baseline_stage,
                r.candidate_stage,
                int(r.baseline is not None),
                int(r.candidate is not None),
            )
        )
    return output


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", choices=("objects", "null"))
    p.add_argument("--jobs", type=int, default=3)
    args = p.parse_args()
    out = csv.writer(sys.stdout, lineterminator="\n")
    with ProcessPoolExecutor(args.jobs) as pool:
        if args.run == "objects":
            out.writerow(("seed", "bytes", "db", "policy", "exact", "attempts", "seconds"))
            for row in pool.map(
                direct,
                product(range(88001, 88009), (200, 500, 2048), (-6, 6), ("baseline", "candidate")),
            ):
                out.writerow(row)
                sys.stdout.flush()
        else:
            out.writerow(
                (
                    "draw",
                    "window",
                    "baseline_stage",
                    "candidate_stage",
                    "baseline_accepted",
                    "candidate_accepted",
                )
            )
            for rows in pool.map(null_window, range(128)):
                out.writerows(rows)
