"""Compare single-lock and header-assisted reception in paired offline NVIS bursts."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import process_time

import numpy as np

from header_candidates import (FS, GM, NOISE_PREFIX, PRE_LEN, basis_for, receiver,
                               select_header)
from framing import header_symbols
from crc_drift import K, checksum, decode
from long_eq import decode_llr
from watterson import Preset, transmit

FIELDS = ("seed", "snr_db", "frame", "arm", "trigger", "attempts", "valid", "header_exact",
          "body_attempt", "delivered", "start_error_samples", "cfo_error_hz", "header_cpu_s",
          "total_cpu_s")


def protected_waveform(seed, frame):
    mode, _ = receiver()
    rng = np.random.default_rng([seed, 14, frame])
    info = rng.integers(0, 2, K).astype(np.uint8)
    body = np.packbits(info[:-32]).tobytes()
    info[-32:] = np.unpackbits(np.frombuffer(checksum(body), dtype=np.uint8))
    # Preserve the previous spot study's RNG position for channel, CFO and noise.
    rng.integers(0, 2, mode.nhdr)
    word = int(np.random.default_rng([seed, 8121, frame]).integers(65536))
    x = mode.tx_bits(info, rng, gmsk_header=header_symbols(word, True))
    lead, carrier = rng.uniform(.8, 2.4), rng.uniform(-25, 25)
    return x, lead, carrier, word, body, rng


def burst(seed, frame, snr):
    x, lead, carrier, word, body, rng = protected_waveform(seed, frame)
    y, start, _, _ = transmit(x, FS, snr, Preset(7, 1), rng, f0=carrier, lead=lead)
    return y, start, carrier, word, body


def payload(samples, start, carrier, delay, *, basis=None):
    mode, _ = receiver()
    last = start + PRE_LEN + 1 + (mode.nhdr + mode.lay[0] - 1)*GM.sps
    if last >= len(samples):
        return None
    llr = decode_llr(samples, mode, start, carrier, NOISE_PREFIX, PRE_LEN,
                     Preset(delay*1000/FS, 1), basis_for(delay) if basis is None else basis)
    bits, _, ok = decode(mode.code.H, np.clip(llr, -30, 30), 60)
    block = np.packbits(bits[:K]).tobytes()
    if ok and checksum(block[:-4]) == block[-4:]:
        return block[:-4]
    return None


def trial(task):
    seed, frame, snr = task
    if snr == "noise":
        rng = np.random.default_rng([seed, frame])
        samples = rng.normal(size=int(6 * FS)) + 1j*rng.normal(size=int(6 * FS))
        truth = carrier = word = body = None
    else:
        samples, truth, carrier, word, body = burst(seed, frame, snr)
    rows = []
    # Alternate order to distribute warm-cache effects across arms.
    for use_list in ((False, True) if frame % 2 == 0 else (True, False)):
        begin = process_time()
        trigger, attempts, hit = select_header(samples, use_list)
        hc = process_time() - begin
        exact = attempted = delivered = False
        timing_error = freq_error = ""
        if hit is not None and snr != "noise":
            got, start, fhat, delay = hit
            exact = got == word
            timing_error, freq_error = start - truth, fhat - carrier
            attempted = True
            received = payload(samples, start, fhat, delay)
            delivered = exact and received == body
        elapsed = process_time() - begin
        rows.append((seed, snr, frame, "list" if use_list else "single", int(trigger), attempts,
                     int(hit is not None), int(exact), int(attempted), int(delivered),
                     timing_error, freq_error, round(hc, 6), round(elapsed, 6)))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", nargs="+", type=int, default=[1850, 1851])
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--noise", type=int, default=1024)
    p.add_argument("--noise-seed", type=int, default=1852)
    p.add_argument("--output", type=Path, default=Path("header_trials.csv"))
    a = p.parse_args()
    if a.frames < 1 or a.noise < 0:
        p.error("frames must be positive and noise nonnegative")
    # Compile both paths and cache each pulse basis before CPU measurements.
    trial((1849, 0, 12))
    for delay in range(1, 19):
        basis_for(delay)
    tasks = [(seed, i, snr) for seed in a.seeds for i in range(a.frames) for snr in (-8, 12)]
    tasks += [(a.noise_seed, i, "noise") for i in range(a.noise)]
    with a.output.open("w", newline="") as f, ProcessPoolExecutor(4) as pool:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        for rows in pool.map(trial, tasks):
            writer.writerows(rows)


if __name__ == "__main__":
    main()
