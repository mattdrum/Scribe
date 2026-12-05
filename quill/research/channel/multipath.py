"""Stress the frozen header-list receiver with paired HF echo profiles."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from header_trials import FS, payload, protected_waveform, receiver, select_header
from watterson import fading

# (delay in milliseconds, relative mean path power in dB, fading process index).
# The first two paths retain their fading realizations in the three-path case.
PROFILES = {
    "equal": ((0, 0, 0), (7, 0, 1)),
    "weak_late": ((0, 0, 0), (7, -6, 1)),
    "strong_late": ((0, -6, 0), (7, 0, 1)),
    "off_grid": ((0, 0, 0), (7.25, 0, 1)),
    "third_path": ((0, 0, 0), (7, 0, 1), (3, -3, 2)),
}
FIELDS = ("seed", "frame", "profile", "snr_db", "trigger", "attempts", "valid_header",
          "correct_header", "correct_body", "delivered", "start_error_samples",
          "estimated_spacing_ms", "cfo_error_hz")


def delayed(samples, delay):
    """Zero-filled delay, with a windowed sinc for noninteger samples."""
    whole = int(np.floor(delay))
    fraction = delay - whole
    if fraction:
        index = np.arange(-32, 33)
        kernel = np.sinc(index - fraction) * np.kaiser(len(index), 8.6)
        samples = np.convolve(samples, kernel / kernel.sum(), mode="same")
    if whole:
        return np.pad(samples, (whole, 0))[:len(samples)]
    return samples


def realizations(seed, frame):
    waveform, lead, carrier, word, body, rng = protected_waveform(seed, frame)
    start = round(lead * FS)
    padded = np.pad(waveform, (start, round(.5 * FS)))
    n = len(padded)
    gains = [fading(n, FS, 1, rng) for _ in range(2)]
    noise = rng.normal(size=n) + 1j*rng.normal(size=n)
    gains.append(fading(n, FS, 1, np.random.default_rng([seed, 3, frame])))
    phase = np.exp(2j * np.pi * carrier * np.arange(n) / FS)
    for profile, paths in PROFILES.items():
        amplitudes = 10 ** (np.array([db for _, db, _ in paths]) / 20)
        amplitudes /= np.linalg.norm(amplitudes)
        clean = sum(amp * gains[idx] * delayed(padded, ms * FS / 1000)
                    for amp, (ms, _, idx) in zip(amplitudes, paths))
        for snr in (-8, 12):
            sigma = np.sqrt(FS / (2 * 2500 * 10 ** (snr/10)))
            yield profile, snr, clean * phase + noise * sigma, start, carrier, word, body


def trial(task):
    seed, frame = task
    rows = []
    for profile, snr, samples, truth, carrier, word, body in realizations(seed, frame):
        trigger, attempts, hit = select_header(samples, use_list=True)
        exact = body_ok = False
        start_error = spacing = cfo_error = ""
        if hit is not None:
            got, start, fhat, delay = hit
            exact = got == word
            start_error, spacing, cfo_error = start-truth, delay*1000/FS, fhat-carrier
            body_ok = payload(samples, start, fhat, delay) == body
        rows.append((seed, frame, profile, snr, int(trigger), attempts, int(hit is not None),
                     int(exact), int(body_ok), int(exact and body_ok), start_error, spacing, cfo_error))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=1853)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--output", type=Path, default=Path("multipath.csv"))
    args = p.parse_args()
    if args.frames < 1 or args.seed < 0:
        p.error("frames must be positive and seed nonnegative")
    receiver()
    tasks = [(args.seed, i) for i in range(args.frames)]
    with args.output.open("w", newline="") as out, ProcessPoolExecutor(4) as pool:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(FIELDS)
        for rows in pool.map(trial, tasks):
            writer.writerows(rows)


if __name__ == "__main__":
    main()
