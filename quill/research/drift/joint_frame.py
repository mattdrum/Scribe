"""Measure trigger, header and payload delivery on the same F4 burst."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from crc_drift import K, Mode, checksum, receive_payload
from framing import FS, PRE_LEN, channel, connect, hdr_decode, header_symbols, post, pre, rx

POINTS = ((0, -10), (1, -8), (2.5, -7))
FIELDS = ("seed", "fd_hz", "snr_db", "coding", "frame", "trigger", "acq_close",
          "header_valid", "header_exact", "payload_path", "body_exact", "delivered")


def read_header(samples, preamble, coded, *, search_s=3.0):
    metric, start, carrier = rx.acquire(samples, template=preamble, search_s=search_s)
    if metric < 2.15:
        return start, carrier, None, "no_trigger"
    if start <= 400:  # Header noise estimate uses samples [200:start-200].
        return start, carrier, None, "short_noise_prefix"
    word, valid = hdr_decode(samples, start, carrier, coded)
    return start, carrier, word if valid else None, "valid" if valid else "header_rejected"


def run_cell(point, coded, frames, seed):
    fd, snr = POINTS[point]
    mode = Mode("GM25")
    preamble, postamble = pre(True), post(True)
    rows = []
    for frame in range(frames):
        rng = np.random.default_rng([seed, point, frame])
        word = int(rng.integers(65536))
        body = rng.bytes(K // 8 - 4)
        bits = np.unpackbits(np.frombuffer(body + checksum(body), dtype=np.uint8))
        waveform = mode.tx_bits(bits, rng, gmsk_header=header_symbols(word, coded))
        burst = connect(connect(preamble, waveform[PRE_LEN:]), postamble)
        f0 = rng.uniform(-25, 25)
        samples, truth = channel(burst, snr, rng, fd=fd, f0=f0, drift=0.5,
                                 pn=True, ppm=50, lead=rng.uniform(0.8, 2.4))
        start, carrier, got, path = read_header(samples, preamble, coded)
        trigger = path != "no_trigger"
        # Truth is used only in the diagnostic and final scoring.
        close = trigger and abs(start - truth) <= 8 and abs(carrier - f0 - 0.5*(truth/FS + 0.56)) < 2
        valid = got is not None
        exact = valid and got == word
        body_exact = False
        if valid:
            received, path = receive_payload(mode, samples, start, carrier)
            body_exact = received == body
        rows.append((seed, fd, snr, "convolutional" if coded else "repetition", frame,
                     int(trigger), int(close), int(valid), int(exact), path,
                     int(body_exact), int(exact and body_exact)))
    print(f"Finished {frames} frames at {snr} dB, coded={coded}", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=64)
    parser.add_argument("--seed", type=int, default=12210)
    parser.add_argument("--output", type=Path, default=Path("joint_frame.csv"))
    args = parser.parse_args()
    if args.frames < 1 or args.seed < 0:
        parser.error("frames must be positive and seed nonnegative")
    Mode("GM25")  # Populate the shared IRA graph cache before spawning workers.
    with ProcessPoolExecutor(4) as pool:
        jobs = [pool.submit(run_cell, i, coded, args.frames, args.seed)
                for i in range(len(POINTS)) for coded in (False, True)]
        results = [job.result() for job in jobs]
    with args.output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        for rows in results:
            writer.writerows(rows)


if __name__ == "__main__":
    main()
