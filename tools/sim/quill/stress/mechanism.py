"""Controlled receiver comparisons and pre-FEC error localization on identical IQ."""

from concurrent.futures import ProcessPoolExecutor
import csv
from itertools import product
import sys

import numpy as np
from scipy.signal import resample_poly

from sweep import Draw, REFERENCE, Setting
from receiver import acquire, attempt, estimate_slope
from object_phy import FS, encode, decode_information, packet_for, synthesize
from flutter import PRE_LEN, modem
from framing import rx

CASES = (
    REFERENCE,
    Setting("drift", drift=0.5),
    Setting("dense_impulses", impulse_rate=0.01, impulse_gain=30),
    Setting("clean"),
)
FIELDS = "setting draw db mode stock pilot_tracker blanker measured_slope oracle slope_error bit_errors_q1 bit_errors_q2 bit_errors_q3 bit_errors_q4 oracle_errors_q1 oracle_errors_q2 oracle_errors_q3 oracle_errors_q4 bits_q1 bits_q2 bits_q3 bits_q4".split()


def diagnostics(task):
    i, setting = task
    # Independent from the main matrix, original stress and direct-reassembly seeds.
    data, fwd, rev = np.random.SeedSequence([64088, 2, i, 1]).spawn(3)
    rng = np.random.default_rng(data)
    packets = [(mode, packet_for(mode, rng)) for mode in ("HF250", "ack15")]
    waves = [synthesize(mode, pkt) for mode, pkt in packets]
    rows = []
    for (mode, pkt), wave, seed in zip(packets, waves, (fwd, rev)):
        sig, noise, start, freq, a = Draw(len(waves[0]) + 2 * FS, seed).apply(wave, setting)
        wire = len(pkt)
        m = modem(wire)
        for db in (-6, 6):
            samples = sig + noise * np.sqrt(FS / (2500 * 10 ** (db / 10)))
            y = resample_poly(samples, 1, 2, window=("kaiser", 9))
            met, tau, carrier = acquire(y, wire)
            # A stand-alone front-end blanker gets only the observed capture.
            threshold = 6 * np.sqrt(np.median(abs(samples) ** 2) / np.log(2))
            blank, _, _ = decode_information(np.where(abs(samples) > threshold, 0, samples), (wire,))
            stock = track = fixed = oracle = None
            error = ""
            quartiles = [""] * 12
            if met >= 2.15 and tau > 400:
                t = (np.arange(len(y)) - tau - PRE_LEN / 2) * 2 / FS
                estimate = estimate_slope(y, tau, carrier, wire)
                error = round(estimate - a, 5)
                known = y * np.exp(-1j * np.pi * a * t * t)
                stock, _ = attempt(y, tau, carrier, wire)
                track = stock if stock is not None else attempt(y, tau, carrier, wire, track=True)[0]
                fixed = (
                    stock
                    if stock is not None
                    else attempt(y * np.exp(-1j * np.pi * estimate * t * t), tau, carrier, wire)[0]
                )
                oracle = attempt(known, tau, carrier, wire)[0]
                if mode == "HF250" and setting == REFERENCE and db == 6:
                    # Supervised scoring only. Keep header failures in the normal
                    # comparisons; force the known length here to inspect all bodies.
                    code = encode(pkt, wire)
                    parts = np.array_split(np.arange(len(code)), 4)
                    errs = []
                    for signal in (y, known):
                        soft, _ = rx.rx_gmsk(
                            signal, m.gm, m.lay, tau, carrier, 600, PRE_LEN, m.nhdr, track=False
                        )
                        errs.extend(int(np.sum((soft[idx] < 0) != code[idx])) for idx in parts)
                    quartiles = errs + [len(idx) for idx in parts]
            rows.append(
                (
                    setting.name,
                    i,
                    db,
                    mode,
                    int(stock == pkt),
                    int(track == pkt),
                    int(blank == pkt),
                    int(fixed == pkt),
                    int(oracle == pkt),
                    error,
                    *quartiles,
                )
            )
    return rows


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(FIELDS)
    with ProcessPoolExecutor(2) as pool:
        for rows in pool.map(diagnostics, product(range(32), CASES)):
            writer.writerows(rows)
            sys.stdout.flush()
