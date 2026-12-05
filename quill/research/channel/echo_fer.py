"""Paired full-chain frame error rate for profile-bound HF reservation echoes."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from flutter import FS, encode, normal_burst
from heartbeat_rx import decode_information
from echo_trials import CYCLE, ECHO, NET_ID, OFFSET, TAG, unpack_echo
from transport import protect
from watterson import PRESETS, transmit


def trial(task):
    seed, frame, channel_index, snr = task
    name = ("awgn", *PRESETS)[channel_index]
    rng = np.random.default_rng([seed, frame, channel_index])
    carrier, lead = rng.uniform(-10, 10), rng.uniform(.85, 1.2)
    cycle = int(rng.integers(65536))
    generation = int(rng.integers(1, 256))
    field = bytes.fromhex("0082")
    fields = ECHO.pack(TAG, NET_ID, generation, cycle, field)
    packets = [protect(fields[1:]), protect(fields)]
    waves = [normal_burst(encode(p, len(p)), len(p)) for p in packets]
    outcomes = []
    for packet, burst in zip(packets, waves):
        # Equal array lengths and reinitialized RNG give identical taps AND I/Q noise.
        padded = np.pad(burst, (0, len(waves[1]) - len(burst)))
        received, _, _, _ = transmit(padded, FS, snr, PRESETS.get(name),
                                     np.random.default_rng([seed, frame, channel_index, 1]),
                                     f0=carrier, lead=lead)
        raw, _, status = decode_information(received, (len(packet),))
        if raw is not None:
            try:
                unpack_echo(raw, cycle, cycle*CYCLE + OFFSET, 7, compact=len(packet) == 11)
                status = "exact" if raw == packet else "wrong_frame"
            except ValueError:
                status = "invalid_echo"
        outcomes.append(status)
    return seed, frame, name, snr, *outcomes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=8201)
    parser.add_argument("--frames", type=int, default=64)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_suffix(".csv"))
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("positive frame count required")
    tasks = [(args.seed, i, ch, snr) for ch, name in enumerate(("awgn", *PRESETS))
             for snr in ((-8, 0, 12) if name in ("high_moderate", "high_disturbed") else (-8, 0))
             for i in range(args.frames)]
    with args.output.open("w", newline="") as stream, ProcessPoolExecutor(4) as pool:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("seed", "frame", "channel", "snr_db", "compact11", "legacy12"))
        writer.writerows(pool.map(trial, tasks, chunksize=4))
