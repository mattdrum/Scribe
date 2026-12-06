"""Build paired physical receiver traces and replay complete objects. File simulation only."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
from itertools import groupby
from math import lcm, sqrt
from pathlib import Path
import sys

import numpy as np

from object_phy import CHANNELS, DATA_MODES, MODES, one_draw
from transport import Inbox, Transfer

TRACE = ("channel", "draw", "snr", "stress", "mode", "decoded", "report_db", "seconds", "cpu_ms")
RESULT = (
    "channel",
    "peak_snr_db",
    "stress",
    "bytes",
    "profile",
    "objects",
    "delivered",
    "wilson_low",
    "wilson_high",
    "median_s",
    "p95_s",
    "mean_attempts",
    "mean_ofdm",
    "mean_switches",
    "mean_control_s",
    "delta_vs_hf250_pp",
    "paired_lo_pp",
    "paired_hi_pp",
)


def trace(args):
    tasks = (
        (args.seed, channel, i, args.snr, args.stress)
        for channel in args.channel
        for i in range(args.draws)
    )
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(TRACE)
    with ProcessPoolExecutor(args.jobs) as pool:
        for rows in pool.map(one_draw, tasks, chunksize=2):
            writer.writerows(rows)
            sys.stdout.flush()


def wilson(k, n):
    p = k / n
    z = 1.96
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    margin = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return center - margin, center + margin


def next_profile(previous, estimate):
    # Calibration is from separate full DATA bursts, never from the true channel.
    peak = estimate + (9.1 if previous == "OFDM" else 1.4)
    threshold = 3 if previous == "OFDM" else 6
    return "OFDM" if peak >= threshold else "4FSK"


def replay(body, profile, bank, draws, alternate=None, phase=0.0):
    # M2 transfers up to 16 fragments of 112 B. For 2 KiB, require delivery
    # of both separately bound transfers in order and compare original bytes.
    inbox = Inbox()
    completed = []
    elapsed = n_attempts = fast = switches = control = 0
    mode = "4FSK" if profile == "adaptive" else profile
    ack_mode = "ack16" if profile == "adaptive" else "ack15"
    for part, offset in enumerate(range(0, len(body), 1792)):
        piece = body[offset : offset + 1792]
        tx = Transfer(piece, (1, 1, part), 4, compact=True)
        # Four attempts at most per fragment. Round-robin retries; ACK loss
        # can duplicate DATA. The measurement ends at receiver delivery.
        while (index := tx.next_index()) is not None:
            attempt = tx.tries[index]
            tx.tries[index] += 1
            active = alternate if alternate is not None and int((elapsed + phase) // 90) % 2 else bank
            row = active[draws[16 * part + index, attempt] % len(active)]
            ok, estimate, data_s = row[mode]
            ack_ok, _, ack_s = row[ack_mode]
            n_attempts += 1
            fast += mode == "OFDM"
            elapsed += data_s
            if ok:
                ack, delivery = inbox.accept(tx.frames[index], binding=(1, 1))
                if delivery is not None:
                    completed.append(delivery)
                    if offset + len(piece) == len(body):
                        return (
                            b"".join(completed) == body,
                            elapsed,
                            n_attempts,
                            fast,
                            switches,
                            control,
                        )
                    # Confirmation is needed before sending the second transfer.
                if ack_ok:
                    tx.apply_ack(ack)
            # Fixed response slot, even on erasure. Includes two half-second
            # turnarounds. A failed ACK carries no mode recommendation.
            elapsed += ack_s + 1
            control += ack_s
            if profile == "adaptive":
                next_mode = "4FSK"
                if ok and ack_ok:
                    next_mode = next_profile(mode, estimate)
                switches += next_mode != mode
                mode = next_mode
        if not tx.confirmed:
            break
    return False, elapsed, n_attempts, fast, switches, control


def objects(args):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(RESULT)
    rows = []
    for path in args.traces:
        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt") as f:
            rows.extend(csv.DictReader(f))

    def cell(r):
        return r["channel"], float(r["snr"]), int(r["stress"])

    if not rows:
        raise ValueError("trace inputs contain no physical draws")
    cells = {}
    for (channel, snr, stress), records in groupby(sorted(rows, key=cell), cell):
        by_id = {}
        for r in records:
            d = by_id.setdefault(int(r["draw"]), {})
            if r["mode"] in d:
                raise ValueError("duplicate trace")
            d[r["mode"]] = (int(r["decoded"]), float(r["report_db"]), float(r["seconds"]))
        bank = [by_id[i] for i in sorted(by_id)]
        if any(set(row) != set(MODES) for row in bank):
            raise ValueError("incomplete paired trace")
        cells[channel, snr, stress] = bank
    scenarios = [(key, bank, None) for key, bank in cells.items()]
    if ("mid_moderate", -6, 0) in cells and ("awgn", 12, 0) in cells:
        scenarios.append(
            (("alternating", "−6/+12", 0), cells["mid_moderate", -6, 0], cells["awgn", 12, 0])
        )
    for (channel, snr, stress), bank, alternate in scenarios:
        # Uniform indices modulo either bank, even for different bank sizes.
        draw_count = lcm(len(bank), len(alternate)) if alternate is not None else len(bank)
        for size in (200, 500, 2048):
            samples = {m: [] for m in (*DATA_MODES, "adaptive")}
            for i in range(args.objects):
                rng = np.random.default_rng([args.seed, size, i])
                body = rng.bytes(size)
                draws = rng.integers(draw_count, size=(32, 4))
                phase = rng.uniform(0, 180)
                for m, trials in samples.items():
                    trials.append(replay(body, m, bank, draws, alternate, phase))
            control = np.array(samples["HF250"])[:, 0]
            for mode, trials in samples.items():
                values = np.asarray(trials)
                success = values[:, 0].astype(bool)
                k = success.sum()
                delta = success.astype(float) - control
                # Paired bootstrap over object trials, conditional on the PHY bank.
                rng = np.random.default_rng(2302)
                paired = rng.choice(delta, (1000, len(delta))).mean(axis=1)
                times = np.quantile(values[success, 1], [0.5, 0.95]) if k else ("", "")
                stats = (
                    *wilson(k, len(trials)),
                    *times,
                    *values[:, 2:].mean(axis=0),
                    100 * delta.mean(),
                    *np.quantile(100 * paired, [0.025, 0.975]),
                )
                writer.writerow(
                    [
                        channel,
                        snr,
                        stress,
                        size,
                        mode,
                        len(trials),
                        k,
                        *(round(float(x), 3) if x != "" else "" for x in stats),
                    ]
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    p = subs.add_parser("trace")
    p.add_argument("--draws", type=int, default=64)
    p.add_argument("--seed", type=int, default=3187)
    p.add_argument("--channel", nargs="+", choices=CHANNELS, default=CHANNELS)
    p.add_argument("--snr", type=float, nargs="+", default=[-12, -6, 0, 6, 12])
    p.add_argument("--stress", action="store_true")
    p.add_argument("--jobs", type=int, default=4)
    p = subs.add_parser("objects")
    p.add_argument("traces", nargs="+", type=Path)
    p.add_argument("--objects", type=int, default=400)
    p.add_argument("--seed", type=int, default=9068)
    args = parser.parse_args()
    if args.command == "trace":
        if min(args.draws, args.jobs) < 1:
            parser.error("draws and jobs must be positive")
        trace(args)
    else:
        if args.objects < 1:
            parser.error("objects must be positive")
        objects(args)


if __name__ == "__main__":
    main()
