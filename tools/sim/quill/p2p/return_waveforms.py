"""Proposal-only 500-baud DATA and 400/500-baud feedback on the original station traces."""

import argparse
import csv
from contextlib import nullcontext
from concurrent.futures import ProcessPoolExecutor
import sys
from unittest.mock import patch

import numpy as np
from study import CH, DB, hf250, profiles, fading, ratio
from object_phy import packet_for, synthesize
from transport import ACK, checked
from spectrum import widths

AGES = (0, 30, 60, 120, 240, 480, 900, 1800)


def feedback(raw):
    tag, net, src, obj, bitmap = ACK.unpack(checked(raw)[:-1])
    if tag != 0x11:
        raise ValueError("feedback tag")
    return (net, src, obj), bitmap


def physical(task):
    ch, draw, age, *subset = task
    rig, forward, reverse, content = np.random.SeedSequence([827191, draw]).spawn(4)
    slot = np.random.default_rng(content).uniform(0, 600) if age == -1 else age
    if age != -1:
        forward, reverse, content = np.random.SeedSequence([827192, draw, age]).spawn(3)
    rows = []
    for level, factor, rev, mode in (
        ("gmsk500", 2.0, False, "HF250"),
        ("ack400", 1.6, True, "ack16"),
        ("reverse250", 1.0, True, "HF250"),
        ("reverse500", 2.0, True, "HF250"),
        ("forward_ack250", 1.0, False, "ack16"),
        ("forward_ack400", 1.6, False, "ack16"),
        ("ack500", 2.0, True, "ack16"),
        ("forward_ack500", 2.0, False, "ack16"),
        ("ack15", 1.0, True, "ack15"),
        ("forward_ack15", 1.0, False, "ack15"),
    ):
        if subset and level not in subset:
            continue
        fs = int(2000 * factor)
        raw = packet_for(mode, np.random.default_rng(content))
        wave = synthesize(mode, raw)
        _, low, high = widths(wave, fs)
        rng = np.random.default_rng(reverse if rev else forward)
        # The receiver uses the HF250 sample coordinate at the faster physical clock.
        # Scheduled timing includes a quiet prefix in that coordinate for acquisition.
        prefix = rng.integers(1600, 2401)
        x = np.pad(wave, (prefix, fs // 2))
        n = len(x)
        t = (np.arange(n) - prefix) / fs
        hz = profiles.errors(
            t,
            ch,
            np.random.default_rng(rig),
            rev,
            slot + 19.116 * rev,
            14e6,
            reverse_total=True,
        )
        if ch.endswith("_path"):
            delay = round(0.001 * fs)
            x = (
                x * fading(n, fs, 0.5, rng)
                + np.r_[np.zeros(delay), x[:-delay]] * fading(n, fs, 0.5, rng)
            ) / np.sqrt(2)
        x *= np.exp(2j * np.pi * np.cumsum(hz) / fs)
        z = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
        for db in DB:
            iq = x + z * np.sqrt(fs / (2500 * 10 ** (db / 10)))
            with (
                patch.object(hf250, "read_ack", feedback)
                if mode == "ack16"
                else nullcontext()
            ):
                r = hf250.receive_peer(
                    iq, len(raw), (1, 1), "cascade", hf250.PeerCarrier(), 0, 0, 400
                )
            ok = r.raw == raw
            margin = (
                ratio(iq, r.onset, len(wave), np.mean(abs(iq[:1000]) ** 2), fs, 0)
                if ok
                else -32
            )
            rows.append(
                (
                    ch,
                    draw,
                    age,
                    db,
                    level,
                    int(ok),
                    round(margin, 2),
                    len(wave) / fs,
                    round(high - low, 3),
                )
            )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", type=int, default=3)
    a = p.parse_args()
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("channel draw age db level exact reported_db seconds width26_hz".split())
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(
            physical,
            ((c, i, t) for c in CH for i in range(32) for t in AGES),
            chunksize=2,
        ):
            w.writerows(rows)
