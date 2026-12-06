"""Prepare fixed IQ fixtures, or time the actual buffered receivers on those files."""

import argparse
import csv
from pathlib import Path
import resource
import sys
import time

import numpy as np

from experiment import Draw, FS, REFERENCE, decision_receiver, packet_for, synthesize, trial
from object_phy import decode_information
from quill.modem.hf250 import receive


def prepare(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for i in range(9):  # seed zero warms caches, eight independent timed examples
        seeds = np.random.SeedSequence([735105, i]).spawn(3)
        rng = np.random.default_rng(seeds[0])
        for mode, seed in zip(("HF250", "ack15"), seeds[1:]):
            pkt = packet_for(mode, rng)
            wave = synthesize(mode, pkt)
            draw = Draw(len(wave) + 2 * FS, seed)
            y, n, *_ = draw.apply(wave, REFERENCE)
            for db in (-6, 6):
                np.savez(
                    directory / f"{mode}_{db}_{i}.npz",
                    samples=y + n * np.sqrt(FS / (2500 * 10 ** (db / 10))),
                    packet=np.frombuffer(pkt, np.uint8),
                )


def run(directory, policy, platform):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("platform policy mode db draw cpu_ms wall_ms process_hwm_kib exact".split())
    for mode in ("HF250", "ack15"):
        # The first stressed capture can fail before reaching BCJR or LDPC.
        # A clean scheduled burst primes the entire decoder before timing.
        clean_packet = packet_for(mode, np.random.default_rng(9321))
        clean_wave = synthesize(mode, clean_packet)
        rng = np.random.default_rng(9322)
        clean = np.pad(clean_wave, (FS, FS // 2))
        clean += 0.01 * (rng.standard_normal(len(clean)) + 1j * rng.standard_normal(len(clean)))
        checked, _, _ = decode_information(clean, (len(clean_packet),))
        assert checked == clean_packet
        for db in (-6, 6):
            for i in range(9):
                with np.load(directory / f"{mode}_{db}_{i}.npz") as f:
                    samples = f["samples"]
                    packet = f["packet"].tobytes()
                cpu = time.process_time()
                start = time.perf_counter()
                if policy == "stock":
                    raw, _, _ = decode_information(samples, (len(packet),))
                elif policy == "cascade":
                    raw = receive(samples, len(packet)).raw
                elif policy == "dd":
                    raw = decision_receiver(samples, len(packet))
                else:
                    raw = trial(samples, len(packet)).candidate
                elapsed = time.perf_counter() - start
                cpu = time.process_time() - cpu
                if i:
                    writer.writerow(
                        [
                            platform,
                            policy,
                            mode,
                            db,
                            i,
                            round(cpu * 1000, 3),
                            round(elapsed * 1000, 3),
                            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                            int(raw == packet),
                        ]
                    )
                    sys.stdout.flush()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("prepare", "run"))
    p.add_argument("directory", type=Path)
    p.add_argument("--policy", choices=("stock", "marker", "dd", "cascade"), default="stock")
    p.add_argument("--platform", default="local")
    args = p.parse_args()
    if args.action == "prepare":
        prepare(args.directory)
    else:
        run(args.directory, args.policy, args.platform)
