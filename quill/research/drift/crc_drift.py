"""Test buffered F4 drift recovery using a CRC to select a decoded frame."""
import argparse
import csv
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from drift_sweep import K, Mode, R, apply_drift, channel, decode, pilot_estimate


def checksum(body):
    return zlib.crc32(body).to_bytes(4, "big")


def decode_checked(mode, samples, start, carrier):
    soft = mode.rx(samples, start, carrier, start)
    bits, _, converged = decode(mode.code.H, np.clip(soft, -30, 30), 60)
    if converged:
        block = np.packbits(bits[:K]).tobytes()
        if checksum(block[:-4]) == block[-4:]:
            return block[:-4]
    return None


def receive(mode, samples):
    metric, start, carrier = R.acquire(samples)
    if metric < 2.15:
        return None, "no_trigger"
    return receive_payload(mode, samples, start, carrier)


def receive_payload(mode, samples, start, carrier):
    body = decode_checked(mode, samples, start, carrier)
    if body is not None:
        return body, "baseline"
    offset, slope, _ = pilot_estimate(samples, mode, start, carrier)
    corrected = apply_drift(samples, start, offset, slope)
    body = decode_checked(mode, corrected, start, carrier)
    return body, "corrected" if body is not None else "rejected"


def run_cell(fd, snr, drift, frames, seed):
    mode = Mode("GM25")
    rows = []
    for frame in range(frames):
        rng = np.random.default_rng([seed, fd, frame])
        body = rng.bytes(K // 8 - 4)
        info = np.unpackbits(np.frombuffer(body + checksum(body), dtype=np.uint8))
        x = mode.tx_bits(info, rng)
        samples, _ = channel(x, snr, rng, fd=fd, f0=rng.uniform(-25, 25),
                             drift=drift, pn=True, ppm=50)
        received, path = receive(mode, samples)
        rows.append((seed, fd, snr, drift, frame, path, int(received == body)))
    print(f"Finished {frames} frames at {snr} dB, {drift:+} Hz/s", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=73312)
    parser.add_argument("--frames", type=int, default=64)
    parser.add_argument("--output", type=Path, default=Path("crc_drift.csv"))
    args = parser.parse_args()
    if args.frames < 1 or args.seed < 0:
        parser.error("frames must be positive and seed nonnegative")
    Mode("GM25")  # Build the shared IRA cache before starting workers.
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(run_cell, fd, snr, drift, args.frames, args.seed)
                for fd, snr in ((0, -10), (1, -8)) for drift in (0.1, 0.5, -0.5)]
        cells = [job.result() for job in jobs]
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("seed", "fd_hz", "snr_db", "drift_hz_s", "frame", "path", "correct"))
        for rows in cells:
            writer.writerows(rows)


if __name__ == "__main__":
    main()
