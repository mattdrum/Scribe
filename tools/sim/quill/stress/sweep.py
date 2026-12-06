"""Paired HF250 impairment ablations and the original #90 comparison cells."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from dataclasses import dataclass
from itertools import product
import sys

import numpy as np

from receiver import trial
from object_phy import (
    CHANNELS,
    FS,
    PRESETS,
    decode_information,
    fading,
    medium,
    packet_for,
    propagate,
    synthesize,
)


@dataclass(frozen=True)
class Setting:
    name: str
    drift: float = 0.0
    # Default is uniform ±8 Hz. Offset sweep fixes the magnitude and varies sign.
    offset: float | None = None
    impulse_rate: float = 0.0
    impulse_gain: float = 1.0
    impulse_span: int = 1
    saturation_db: float | None = None
    phase_deg: float = 0.0


REFERENCE = Setting("combined", drift=0.5, impulse_rate=0.001, impulse_gain=10, saturation_db=0.0)
LEVELS = (-6, 0, 6)


def settings():
    out = [Setting("clean")]
    for a in (0.025, 0.05, 0.075, 0.10, 0.125, 0.15, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0):
        out.append(Setting(f"drift_{a:g}", drift=a))
    for freq in (0, 4, 8, 12, 15, 16, 17, 18, 22, 30):
        out.append(Setting(f"offset_{freq}", offset=freq))
    for rate, gain in product((0.0001, 0.001, 0.01), (4, 10, 30)):
        out.append(Setting(f"imp_{rate:g}_{gain}", impulse_rate=rate, impulse_gain=gain))
    out.append(Setting("burst_5ms", impulse_rate=0.001, impulse_gain=10, impulse_span=10))
    for sat in (6, 0, -3, -6):
        out.append(Setting(f"pa_{sat}", saturation_db=sat))
    for phase in (15, 45, 90):
        out.append(Setting(f"phase_{phase}", phase_deg=phase))
    out.append(Setting("pa_deep_phase", saturation_db=-6, phase_deg=45))
    # Cross two doses of each impairment family, holding the third family off.
    for a, (rate, gain) in product((0.1, 0.5), ((0.001, 10), (0.01, 30))):
        out.append(Setting(f"di_{a:g}_{gain}", drift=a, impulse_rate=rate, impulse_gain=gain))
    for a, (sat, phase) in product((0.1, 0.5), ((0, 0), (-6, 45))):
        out.append(Setting(f"dp_{a:g}_{sat}", drift=a, saturation_db=sat, phase_deg=phase))
    for (rate, gain), (sat, phase) in product(((0.001, 10), (0.01, 30)), ((0, 0), (-6, 45))):
        out.append(
            Setting(
                f"ip_{gain}_{sat}",
                impulse_rate=rate,
                impulse_gain=gain,
                saturation_db=sat,
                phase_deg=phase,
            )
        )
    for offset in (12, 18):
        out.append(Setting(f"drift_offset_{offset}", drift=0.5, offset=offset))
    return out + [REFERENCE]


class Draw:
    """Factor the #90 stress generator without changing the order of its random draws."""

    def __init__(self, n, seed):
        rng = np.random.default_rng(seed)
        self.start = int(rng.integers(int(0.8 * FS), int(1.2 * FS) + 1))
        self.offset = rng.uniform(-8, 8)
        self.taps = [
            (d, fading(n, FS, PRESETS["mid_moderate"].spread, rng) / np.sqrt(2)) for d in (0, 2)
        ]
        self.sign = rng.choice([-1, 1])
        self.noise = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
        self.uniform = rng.random(n)
        self.t = np.arange(n) / FS

    def apply(self, wave, setting):
        f = self.offset if setting.offset is None else np.copysign(setting.offset, self.offset)
        drift = self.sign * setting.drift
        rotation = np.exp(2j * np.pi * (f * self.t + drift * self.t**2 / 2))
        # Fixed pre-PA peak. No normalization following compression.
        power = abs(wave) ** 2
        if setting.saturation_db is not None:
            wave = wave / (1 + (power / 10 ** (setting.saturation_db / 10)) ** 2) ** 0.25
        if setting.phase_deg:
            wave = wave * np.exp(1j * np.deg2rad(setting.phase_deg) * 2 * power / (1 + power))
        noise = self.noise.copy()
        if setting.impulse_rate:
            starts = self.uniform < setting.impulse_rate / setting.impulse_span
            mask = (
                np.convolve(starts.astype(int), np.ones(setting.impulse_span, int), "full")[: len(noise)]
                > 0
            )
            noise[mask] *= setting.impulse_gain
        sig, noise = propagate(wave, (self.start, self.taps, rotation, noise), False)
        return sig, noise, self.start, f, drift


FIELDS = "suite setting channel db draw mode drift offset onset_error cfo_error base_stage fix_stage baseline candidate est_slope base_ms retry_ms oracle".split()
ANCHORS = {"awgn": (12,), "mid_moderate": (-6,), "vhf_rician": (6,), "mid_nvis": (0,)}


def frame_rows(task):
    suite, channel, i, seed, selected = task
    stressed = suite != "anchor_clean"
    seeds = np.random.SeedSequence([seed, CHANNELS.index(channel), i, int(stressed)]).spawn(3)
    rng = np.random.default_rng(seeds[0])
    packets = [(mode, packet_for(mode, rng)) for mode in ("HF250", "ack15")]
    waves = [synthesize(m, p) for m, p in packets]
    n = len(waves[0]) + 2 * FS
    cases = settings() if suite == "matrix" else [REFERENCE if stressed else Setting("clean")]
    if selected:
        cases = [s for s in cases if s.name in selected]
    levels = LEVELS if suite == "matrix" else ((-6, 6) if stressed else ANCHORS[channel])
    result = []
    for (mode, packet), wave, seed_part in zip(packets, waves, seeds[1:]):
        draw = Draw(n, seed_part) if stressed else None
        if draw is None:
            condition = medium(channel, n, np.random.default_rng(seed_part), False)
            sig, noise = propagate(wave, condition, False)
            start = condition[0]
            freq = np.angle(condition[2][1]) * FS / (2 * np.pi)
            a = 0.0
        for setting in cases:
            if stressed:
                sig, noise, start, freq, a = draw.apply(wave, setting)
            for db in levels:
                samples = sig + noise * np.sqrt(FS / (2500 * 10 ** (db / 10)))
                r = trial(samples, len(packet))
                oracle = ""
                if suite == "anchor_stress":
                    t = np.arange(len(samples)) / FS
                    raw, _, _ = decode_information(
                        samples * np.exp(-1j * np.pi * a * t * t), (len(packet),)
                    )
                    oracle = int(raw == packet)
                # The 2.24 s preamble's midpoint is the CFO scoring reference.
                err = r.carrier - (freq + a * (start / FS + 1.12))
                result.append(
                    (
                        suite,
                        setting.name,
                        channel,
                        db,
                        i,
                        mode,
                        round(a, 4),
                        round(freq, 4),
                        r.onset - start,
                        round(err, 4),
                        r.baseline_stage,
                        r.candidate_stage,
                        int(r.baseline == packet),
                        int(r.candidate == packet),
                        "" if r.slope is None else round(r.slope, 5),
                        round(r.base_ms, 3),
                        round(r.retry_ms, 3),
                        oracle,
                    )
                )
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("suite", choices=("matrix", "anchors"))
    p.add_argument("--draws", type=int, default=64)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument(
        "--settings", nargs="+", choices=[s.name for s in settings()], help="Subset of matrix settings"
    )
    args = p.parse_args()
    if args.settings and args.suite != "matrix":
        p.error("--settings applies to the matrix only")
    if min(args.draws, args.jobs) < 1:
        p.error("draws and jobs must be positive")
    cells = (
        [("matrix", "mid_moderate", 62071)]
        if args.suite == "matrix"
        else [
            *(("anchor_clean", name, 3187) for name in ANCHORS),
            ("anchor_stress", "mid_moderate", 3189),
        ]
    )
    tasks = ((suite, ch, i, seed, args.settings) for suite, ch, seed in cells for i in range(args.draws))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(FIELDS)
    with ProcessPoolExecutor(args.jobs) as pool:
        for rows in pool.map(frame_rows, tasks):
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
