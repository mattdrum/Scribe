"""File-only paired rig-profile and cascade trials at matched peak power."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import sys

import numpy as np
from profiles import PROFILES, errors, interpolate_curve, load_curve

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hardening"))
from experiment import CASES, FS, Draw, packet_for, synthesize, waveform
from object_phy import propagate
from quill.modem.hf250 import receive

CONTROL = ("linear_0.5", "warmup", "wander", "combined")
FIELDS = "profile db mode draw stock marker dd cascade wrong attempts winner".split()


def capture(draw, wave, profile, seed, reverse, traces=None):
    slot = 19.116 if reverse else 0.0
    times = draw.t - draw.start / FS
    if traces is None:
        freq = errors(times, profile, np.random.default_rng(seed), reverse, slot)
    else:
        tx, rx, at = traces
        q = times + at + slot
        freq = interpolate_curve(tx, q) - interpolate_curve(rx, q)
        if reverse:
            freq = -freq
    phase = np.exp(2j * np.pi / FS * np.cumsum(freq))
    taps = draw.taps if profile.endswith("_path") else [(0, 1.0)]
    return propagate(wave, (draw.start, taps, phase, draw.noise), False)


def inputs_for_draw(i, profiles, traces=None):
    payload, fw, rv, rig, phi = np.random.SeedSequence([735113, i]).spawn(5)
    rng = np.random.default_rng(payload)
    phase = np.random.default_rng(phi).uniform(-np.pi, np.pi, 2)
    packets = [packet_for(m, rng) for m in ("HF250", "ack15")]
    waves = [synthesize(m, p) for m, p in zip(("HF250", "ack15"), packets)]
    for k, (m, w, p, seed) in enumerate(zip(("HF250", "ack15"), waves, packets, (fw, rv))):
        draw = Draw(len(waves[0]) + 2 * FS, seed)
        for name in profiles:
            sig, n = (
                waveform(draw, w, name, phase[k])
                if name in CASES
                else capture(draw, w, name, rig, bool(k), traces)
            )
            for db in (6, -6):
                iq = sig + n * np.sqrt(FS / (2500 * 10 ** (db / 10)))
                yield name, db, m, p, iq


def one(task):
    i, profiles, traces = task
    rows = []
    for name, db, m, p, iq in inputs_for_draw(i, profiles, traces):
        cascade = receive(iq, len(p))
        stock = cascade.raw if cascade.stage == "stock" else None
        marker = cascade.raw if cascade.stage in ("stock", "marker") else None
        # A marker win hides what an independent DD-only receiver would do.
        dd = receive(iq, len(p), policy="dd").raw if cascade.stage == "marker" else cascade.raw
        rows.append(
            (
                name,
                db,
                m,
                i,
                int(stock == p),
                int(marker == p),
                int(dd == p),
                int(cascade.raw == p),
                int(cascade.raw is not None and cascade.raw != p),
                cascade.attempts,
                cascade.stage,
            )
        )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draws", type=int, default=256)
    p.add_argument("--first-draw", type=int, default=0)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--profiles", nargs="+", choices=(*PROFILES, *CASES), default=(*PROFILES, *CONTROL))
    p.add_argument("--tx-curve", type=Path)
    p.add_argument("--rx-curve", type=Path)
    p.add_argument("--start-s", type=float, default=65.0)
    a = p.parse_args()
    traces = None
    if a.tx_curve or a.rx_curve:
        if not (a.tx_curve and a.rx_curve):
            p.error("both endpoint curves are required")
        traces = (load_curve(a.tx_curve), load_curve(a.rx_curve), a.start_s)
        a.profiles = ("measured",)
    if min(a.jobs, a.draws) < 1 or a.first_draw < 0:
        p.error("positive draws and jobs required")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(FIELDS)
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(
            one, ((i, a.profiles, traces) for i in range(a.first_draw, a.first_draw + a.draws))
        ):
            writer.writerows(rows)
            sys.stdout.flush()
