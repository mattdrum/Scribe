"""Replay deterministic IQ through the native decoder and compare accepted bytes to Python trials."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
from itertools import groupby
from pathlib import Path
import struct
import subprocess
import sys

from rig_trials import CASES, Draw, FS, capture, np, packet_for, synthesize, waveform


def records(i, profiles):
    payload, fw, rv, rig, phi = np.random.SeedSequence([735113, i]).spawn(5)
    rng = np.random.default_rng(payload)
    phases = np.random.default_rng(phi).uniform(-np.pi, np.pi, 2)
    packets = [packet_for(m, rng) for m in ("HF250", "ack15")]
    waves = [synthesize(m, p) for m, p in zip(("HF250", "ack15"), packets)]
    for k, (mode, w, p, seed) in enumerate(zip(("HF250", "ack15"), waves, packets, (fw, rv))):
        draw = Draw(len(waves[0]) + 2 * FS, seed)
        for name in profiles:
            result = (
                waveform(draw, w, name, phases[k])
                if name in CASES
                else capture(draw, w, name, rig, bool(k))
            )
            sig, n = result
            for db in (6, -6):
                iq = sig + n * np.sqrt(FS / (2500 * 10 ** (db / 10)))
                yield (
                    (name, str(db), mode),
                    p,
                    struct.pack("<IHHH", len(iq), len(p), 1, 1) + iq.astype("<c16").tobytes(),
                )


def compare(task):
    binary, i, rows = task
    ref = {(r["profile"], r["db"], r["mode"]): r for r in rows}
    staged = list(records(i, sorted({r["profile"] for r in rows})))
    stream = b"".join(blob for _, _, blob in staged)
    summary = []
    for policy in ("stock", "marker", "dd", "cascade"):
        result = subprocess.run([binary, "-", policy], input=stream, stdout=subprocess.PIPE, check=True)
        n = 0
        disagreements = []
        for (key, p, _), line in zip(staged, result.stdout.decode().splitlines(), strict=True):
            stage, attempts, onset, us, data = line.split(",")
            row = ref[key]
            # No wrong Python bytes were delivered on this measured population.
            if int(row["wrong"]):
                raise ValueError("wrong-byte witness requires explicit reference hex")
            correct = bytes.fromhex(data) == p if int(row[policy]) else not data
            if policy == "cascade":
                correct = correct and int(attempts) == int(row["attempts"])
                if data:
                    correct = (
                        correct
                        and stage == dict(stock="Stock", marker="Marker", dd="Tracking")[row["winner"]]
                    )
            if not correct:
                disagreements.append(f"{key}/{stage}/{attempts}")
            n += 1
        summary.append((i, policy, n, len(disagreements), " ".join(disagreements)))
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("traces", type=Path)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--draws", type=int, default=256)
    a = p.parse_args()
    with gzip.open(a.traces, "rt") if a.traces.suffix == ".gz" else a.traces.open() as f:
        rows = sorted(
            (r for r in csv.DictReader(f) if int(r["draw"]) < a.draws), key=lambda r: int(r["draw"])
        )
    tasks = [(a.binary.resolve(), i, list(rs)) for i, rs in groupby(rows, key=lambda r: int(r["draw"]))]
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("draw policy frames mismatches details".split())
    failed = False
    with ProcessPoolExecutor(a.jobs) as pool:
        for group in pool.map(compare, tasks):
            w.writerows(group)
            sys.stdout.flush()
            failed |= any(r[3] for r in group)
    sys.exit(int(failed))
