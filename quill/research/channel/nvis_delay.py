"""Paired F4 receiver trials with unknown first arrival and echo separation."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

from run import FS, PRE_LEN, Mode, R, decode_result
from delay_search import PreambleDelaySearch
from long_eq import decode_llr, pulse
from watterson import Preset, transmit

# Controls span the receiver's delay-search interval. Each channel has 1 Hz spread.
CELLS = ((2, -8), (4.5, -8), (7, -10), (7, -8), (7, 0), (7, 12))
THRESHOLD = 1.7694  # Frozen noise calibration from the channel spot study.


@lru_cache(maxsize=1)
def receiver():
    return Mode("GM25"), PreambleDelaySearch(R.PRE, FS)


@lru_cache(maxsize=18)
def basis_for(delay):
    mode, _ = receiver()
    return pulse(mode.gm, (0, delay))


def trial(args):
    cell, frame, seed = args
    delay_ms, snr = CELLS[cell]
    mode, search = receiver()
    # Reuse each burst, taps, and noise draw across SNRs for the same delay.
    rng = np.random.default_rng([seed, round(delay_ms * FS / 1000), frame])
    bits, waveform = mode.tx(rng)
    lead, carrier = rng.uniform(.8, 2.4), rng.uniform(-25, 25)
    samples, truth, _, delays = transmit(waveform, FS, snr, Preset(delay_ms, 1), rng,
                                          f0=carrier, lead=lead)
    clean_n = int(.65 * FS)
    metric, coarse, fhat = R.acquire(samples)
    # Only the spread is used for Wiener interpolation in the pilot equalizer.
    def long_result(start, frequency, delay):
        llr = decode_llr(samples, mode, start, frequency, clean_n, PRE_LEN,
                         Preset(delay * 1000 / FS, 1), basis_for(delay))
        return decode_result(mode, bits, llr)[0]

    known_ok = long_result(truth, carrier, delays[1])
    triggered = metric >= THRESHOLD
    estimated_start = estimated_delay = None
    legacy_ok = blind_ok = 0
    if triggered:
        legacy_ok = decode_result(mode, bits, mode.rx(samples, coarse, fhat, clean_n))[0]
        estimated_start, estimated_delay = search.estimate(samples, coarse, fhat)
        last_sample = estimated_start + PRE_LEN + 1 + (mode.nhdr + mode.lay[0] - 1)*mode.gm.sps
        if 0 <= estimated_start and last_sample < len(samples):
            blind_ok = long_result(estimated_start, fhat, estimated_delay)
    return (seed, delay_ms, snr, frame, int(triggered), truth, coarse, estimated_start,
            estimated_delay, float(fhat - carrier), legacy_ok, blind_ok, known_ok)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=1850)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--output", type=Path, default=Path("nvis_delay.csv"))
    a = p.parse_args()
    if a.frames < 1 or a.seed < 0:
        p.error("frames must be positive and seed nonnegative")
    receiver()
    tasks = [(cell, i, a.seed) for cell in range(len(CELLS)) for i in range(a.frames)]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(trial, tasks))
    with a.output.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("seed", "delay_ms", "snr_db", "frame", "trigger", "true_start",
                         "coarse_start", "est_start", "delay_samples", "cfo_error_hz",
                         "legacy_ok", "estimated_ok", "known_sync_delay_ok"))
        writer.writerows(rows)


if __name__ == "__main__":
    main()
