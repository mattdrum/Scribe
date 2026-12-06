"""Paired synthetic interference and signal measurements for the frozen acquisition policy."""

import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly

from persistent import FS, channel, packet_for, synthesize
from quill.modem import hf250 as h

RADII = (30, 60, 120, 400)
CUTS = (2.25, 2.35)


def probe(iq, wire, packet, radius, noise):
    y = resample_poly(iq, 1, 2, window=("kaiser", 9))
    metric = h.acquisition_candidates(y, radius, False)[0][0]
    results = []
    for cut in CUTS:
        result = None
        if metric >= cut:
            old = h.WIDE_THRESHOLD, h.TRACK_THRESHOLD
            try:
                h.WIDE_THRESHOLD = h.TRACK_THRESHOLD = cut
                result = h.receive_peer(
                    iq, wire, (1, 1), "cascade", h.PeerCarrier(), 0.0, 0.0, radius
                )
            finally:
                h.WIDE_THRESHOLD, h.TRACK_THRESHOLD = old
        accepted = result is not None and result.raw is not None
        exact = accepted and result.raw == packet
        results.append(
            (
                round(metric, 6),
                cut,
                int(metric >= cut),
                int(exact),
                int(accepted and (noise or not exact)),
                result.attempts if result else 0,
            )
        )
    return results


def trial(task):
    kind, i = task
    rng = np.random.default_rng([641799, i])
    rows = []
    if kind == "signal":
        rig, data, ack = np.random.SeedSequence([641800, i]).spawn(3)
        for k, (mode, link) in enumerate(zip(("HF250", "ack15"), (data, ack))):
            packet = packet_for(mode, rng)
            sig, noise = channel(
                synthesize(mode, packet),
                "cold718_blind_path",
                rig,
                link,
                bool(k),
                19.116 * k,
                reverse_total=True,
            )
            for db in range(-12, -3):
                iq = sig + noise * np.sqrt(FS / (2500 * 10 ** (db / 10)))
                rows.extend(
                    (kind, i, mode, db, 400, *r)
                    for r in probe(iq, len(packet), packet, 400, False)
                )
    else:
        iq = (rng.standard_normal(26000) + 1j * rng.standard_normal(26000)) / np.sqrt(2)
        if kind == "carrier":
            f = rng.uniform(-400, 400)
            iq += np.sqrt(10) * np.exp(
                1j
                * (rng.uniform(-np.pi, np.pi) + 2 * np.pi * f * np.arange(len(iq)) / FS)
            )
        if kind == "impulse":
            for start in rng.integers(0, len(iq), rng.poisson(4 * len(iq) / FS)):
                width = min(len(iq) - start, rng.integers(1, 21))
                iq[start : start + width] += (
                    10
                    * (rng.normal(size=width) + 1j * rng.normal(size=width))
                    / np.sqrt(2)
                )
        for radius in RADII:
            rows.extend(
                (kind, i, "idle", "", radius, *r)
                for r in probe(iq, 124, None, radius, True)
            )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--noise", type=int, default=2048)
    parser.add_argument("--signals", type=int, default=128)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    tasks = [
        (kind, i)
        for kind in ("awgn", "carrier", "impulse", "signal")
        for i in range(args.signals if kind == "signal" else args.noise)
    ]
    with args.output.open("w") as out, ProcessPoolExecutor(args.jobs) as pool:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(
            "population draw mode db radius metric cutoff crossing exact false_accept attempts".split()
        )
        for rows in pool.map(trial, tasks, chunksize=4):
            w.writerows(rows)
