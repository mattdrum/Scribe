"""Replay the frozen three-path trials with the supplied 0/3/7 ms path delays."""
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from header_trials import payload, receiver, select_header
from long_eq import pulse
from multipath import realizations

@lru_cache(maxsize=1)
def three_basis():
    mode, _ = receiver()
    return pulse(mode.gm, (0, 6, 14))


def trial(frame):
    rows = []
    for profile, snr, samples, origin, _, word, body in realizations(1853, frame):
        if profile != "third_path":
            continue
        _, _, hit = select_header(samples, use_list=True)
        exact = old = relative = absolute = False
        if hit is not None:
            got, start, freq, delay = hit
            exact = got == word
            old = payload(samples, start, freq, delay) == body
            relative = payload(samples, start, freq, 14, basis=three_basis()) == body
            absolute = relative if start == origin else payload(samples, origin, freq, 14, basis=three_basis()) == body
        rows.append((1853, frame, snr, int(exact), int(exact and old),
                     int(exact and relative), int(exact and absolute)))
    return rows


if __name__ == "__main__":
    receiver()
    with ProcessPoolExecutor(4) as pool, open("three_path_diagnostic.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("seed", "frame", "snr_db", "header_exact", "old_delivered",
                         "known_spacing_delivered", "known_arrivals_delivered"))
        for rows in pool.map(trial, range(24)):
            writer.writerows(rows)
