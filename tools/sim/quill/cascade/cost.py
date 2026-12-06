"""Time whole selectable receivers on the same saved Package E captures."""

import argparse
import csv
from pathlib import Path
import resource
import sys
import time

import numpy as np
from rig_trials import receive
from benchmark import prepare
from quill.modem.hf250 import FS
from object_phy import packet_for, synthesize

FIELDS = "platform backend policy mode db draw attempts cpu_ms wall_ms peak_kib exact".split()


def frames(directory):
    for m in ("HF250", "ack15"):
        clean = packet_for(m, np.random.default_rng(9321))
        wave = np.pad(synthesize(m, clean), (FS, FS // 2))
        rng = np.random.default_rng(9322)
        iq = wave + 0.01 * (rng.standard_normal(len(wave)) + 1j * rng.standard_normal(len(wave)))
        yield m, 0, -1, clean, iq
        for db in (-6, 6):
            for i in range(9):
                with np.load(directory / f"{m}_{db}_{i}.npz") as z:
                    yield m, db, i, z["packet"].tobytes(), z["samples"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("prepare", "python"), help="one fresh process per policy")
    p.add_argument("directory", type=Path)
    p.add_argument("--platform", required=True)
    p.add_argument("--policy", choices=("stock", "marker", "dd", "cascade"), default="cascade")
    a = p.parse_args()
    if a.action == "prepare":
        prepare(a.directory)
        return
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(FIELDS)
    for mode, db, i, pkt, iq in frames(a.directory):
        c = time.process_time_ns()
        t = time.perf_counter_ns()
        out = receive(iq, len(pkt), policy=a.policy)
        elapsed = time.perf_counter_ns() - t
        cpu = time.process_time_ns() - c
        if i > 0:
            w.writerow(
                [
                    a.platform,
                    a.action,
                    a.policy,
                    mode,
                    db,
                    i,
                    out.attempts,
                    cpu / 1e6,
                    elapsed / 1e6,
                    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    int(out.raw == pkt),
                ]
            )


if __name__ == "__main__":
    main()
