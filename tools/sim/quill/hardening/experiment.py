"""Paired, file-only carrier trials. Receiver functions never see injected channel values."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import sys

import numpy as np
from numba import njit
from scipy.ndimage import median_filter
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stress"))
from receiver import PRE_LEN, acquire, attempt, trial
from sweep import Draw, REFERENCE, Setting
from object_phy import FS, packet_for, synthesize
from flutter import modem
from framing import GM, BLOCK, header_symbols
from quill_phy import rrc

RATES = tuple(i / 40 for i in range(21))
# Continue beyond the requested range to distinguish a tested ceiling from a censored result.
CASES = {
    **{f"linear_{a:g}": a for a in (*RATES, 0.75, 1.0, 1.25, 1.30, 1.35, 1.40, 1.5, 2.0)},
    "warmup": None,
    "wander": None,
    "combined": 0.5,
}


@njit(cache=True)
def decision_loop(symbols, known):
    # Second-order, symbol-spaced BPSK PLL on the principal GMSK component.
    # Data decisions are made using the phase predicted from previous symbols.
    phase = np.angle(symbols[0] * known[0])
    freq = 0.0
    trace = np.empty(len(symbols))
    for k in range(len(symbols)):
        predicted = phase + freq
        v = symbols[k] * np.exp(-1j * predicted)
        decision = known[k] if known[k] else (1.0 if v.real >= 0 else -1.0)
        error = np.angle(v * decision)
        freq = min(0.55, max(-0.55, freq + 0.0025 * error))
        phase = predicted + 0.11 * error
        trace[k] = freq
    return trace


def dd_retry(samples, wire, onset, carrier):
    y = resample_poly(samples, 1, 2, window=("kaiser", 9))
    return track_baseband(y, wire, onset // 2, carrier)


def track_baseband(y, wire, tau, carrier):
    m = modem(wire)
    count = m.nhdr + m.lay[0]
    k = np.arange(count)
    sample_t = (np.arange(len(y)) - tau) * 2 / FS
    residual = y * np.exp(-2j * np.pi * carrier * sample_t)
    mf = np.convolve(residual, rrc(0.5, m.gm.sps, 6), "same")
    pos = tau + PRE_LEN + 1 + k * m.gm.sps
    if pos[-1] + 4 >= len(y):
        return None
    known = np.zeros(count)
    known[: m.nhdr] = header_symbols(wire, True)
    known[m.nhdr + m.lay[1]] = np.tile(m.gm.pilot, m.lay[3])
    # Choose timing using known interior header pilots; differential decisions
    # on unknown payload symbols then drive the in-burst carrier loop.
    hidx = np.arange(10)[:, None] * BLOCK + np.arange(2, GM.npil - 2)
    rot = (1j) ** (-(k % 4))
    best = max(
        range(-4, 5),
        key=lambda d: np.sum(abs((mf[pos[hidx] + d] * rot[hidx] * known[hidx]).sum(axis=1)) ** 2),
    )
    symbols = mf[pos + best] * rot
    rad_per_symbol = decision_loop(symbols, known)
    # Suppress fast channel phase excursions and feed estimated frequency back
    # at sample rate; preserve the baseline's independently estimated carrier.
    hz = median_filter(rad_per_symbol, size=63, mode="nearest") * (FS / 2 / m.gm.sps) / (2 * np.pi)
    interp = np.interp(np.arange(len(y)), pos, hz, left=0.0)
    corrected = y * np.exp(-2j * np.pi * np.cumsum(interp) * 2 / FS)
    return attempt(corrected, tau, 2 * carrier, wire)[0]


def decision_receiver(samples, wire):
    y = resample_poly(samples, 1, 2, window=("kaiser", 9))
    metric, tau, carrier = acquire(y, wire)
    if metric < 2.15 or tau <= 400:
        return None
    raw, _ = attempt(y, tau, carrier, wire)
    if raw is not None:
        return raw
    return track_baseband(y, wire, tau, carrier / 2)


def waveform(draw, wave, case, phase):
    setting = REFERENCE if case == "combined" else Setting(case, drift=CASES[case] or 0)
    sig, noise, start, _, _ = draw.apply(wave, setting)
    if case in ("warmup", "wander"):
        u = np.arange(len(sig)) / FS - start / FS
        if case == "warmup":
            # Continuous frequency. Initial ramp .5 Hz/s relaxes to .05 Hz/s halfway through.
            cycles = 0.25 * u**2 - 0.225 * np.maximum(0, u - len(wave) / (2 * FS)) ** 2
        else:
            # 2 Hz peak, 20 s period. Subtract initial offset so the CFO control is shared.
            omega = 2 * np.pi / 20
            cycles = 2 * ((np.cos(phase) - np.cos(omega * u + phase)) / omega - u * np.sin(phase))
        sig *= np.exp(2j * np.pi * draw.sign * cycles)
    return sig, noise


FIELDS = "case db draw mode stock marker dd retried marker_wrong dd_wrong marker_stage".split()


def one_draw(task):
    i, cases = task
    data, forward, reverse, phases = np.random.SeedSequence([735103, i]).spawn(4)
    rng = np.random.default_rng(data)
    packets = [(m, packet_for(m, rng)) for m in ("HF250", "ack15")]
    waves = [synthesize(m, p) for m, p in packets]
    phase = np.random.default_rng(phases).uniform(-np.pi, np.pi, 2)
    rows = []
    for (mode, pkt), wave, seed, phi in zip(packets, waves, (forward, reverse), phase):
        draw = Draw(len(waves[0]) + 2 * FS, seed)
        for case in cases:
            sig, noise = waveform(draw, wave, case, phi)
            for db in (-6, 6):
                samples = sig + noise * np.sqrt(FS / (2500 * 10 ** (db / 10)))
                r = trial(samples, len(pkt))
                dd = r.baseline
                if r.slope is not None:
                    dd = dd_retry(samples, len(pkt), r.onset, r.carrier)
                rows.append(
                    (
                        case,
                        db,
                        i,
                        mode,
                        int(r.baseline == pkt),
                        int(r.candidate == pkt),
                        int(dd == pkt),
                        int(r.slope is not None),
                        int(r.candidate is not None and r.candidate != pkt and r.slope is not None),
                        int(dd is not None and dd != pkt and r.slope is not None),
                        r.candidate_stage,
                    )
                )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draws", type=int, default=256)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    args = p.parse_args()
    if min(args.draws, args.jobs) < 1:
        p.error("positive draws and workers required")
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(FIELDS)
    with ProcessPoolExecutor(args.jobs) as pool:
        for rows in pool.map(one_draw, ((i, args.cases) for i in range(args.draws))):
            w.writerows(rows)
            sys.stdout.flush()
