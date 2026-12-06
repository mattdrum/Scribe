"""Shared HF IF synthesis and nine-lane acquisition on timestamped wideband IQ."""
from dataclasses import dataclass

import numpy as np
from scipy.signal import fftconvolve, resample_poly

from .capture import WIDE_RATE
from .phy import RATE, encode, normal_burst
from .hf250 import receive
from discovery import keyed_seconds
from flutter import COMPACT_WIRE
from lane_bank import FILTER, FRONT, isolate
from no_net import COMPACT_HEART_BYTES, HEART
from transport import ACK, CRC

CENTERS = tuple(range(-1200, 1201, 300))
LENGTHS = (COMPACT_WIRE, COMPACT_HEART_BYTES, HEART.size + CRC.size, ACK.size + CRC.size)


@dataclass(frozen=True)
class Reception:
    tick: int  # 8 kHz sample clock
    lane: int
    raw: bytes
    snr_db: int  # approximate SNR in 2,500 Hz, relative IQ levels


    @property
    def end_tick(self):
        return self.tick + round((keyed_seconds(len(self.raw)) - 1) * WIDE_RATE)


def modulate(packet, wire):
    return resample_poly(normal_burst(encode(packet, wire), wire), 4, 1, window=("kaiser", 9))


def mix(bursts, count, rng):
    """bursts are (start tick relative to window, lane index, wideband-rate baseband)."""
    iq = .035 * (rng.standard_normal(count) + 1j * rng.standard_normal(count))
    for offset, lane, base in bursts:
        if not 0 <= lane < len(CENTERS) or offset < 0 or offset + len(base) > count:
            raise ValueError("burst outside HF window or lane grid")
        phase = (2j * np.pi * CENTERS[lane] / WIDE_RATE) * np.arange(offset, offset + len(base))
        iq[offset:offset + len(base)] += base * np.exp(phase)
    return iq


def scan(iq, first, binding=(1, 1), *, scheduled_lanes=None):
    """Scan overlapping acquisition windows on every lane, then release frames in decode-completion order."""
    # A receiver-side grant can supply a known wire length per lane.
    schedule = {} if scheduled_lanes is None else scheduled_lanes
    front = fftconvolve(iq, FRONT, mode="same")
    receptions = []
    # Input acquisition spans up to 6 s after 2x time compression. Overlap
    # searches so each onset after the noise prefix has at least one clean lead.
    for lane, center in enumerate(CENTERS):
        base = isolate(front, center)
        cursor = 0
        while cursor + RATE < len(base):
            chunk = base[cursor:cursor + 26 * RATE]
            result = receive(chunk, schedule.get(lane), binding)
            raw, onset = result.raw, result.onset
            if raw is None:
                cursor += 4 * RATE
                continue
            duration = round((keyed_seconds(len(raw)) - 1) * RATE)
            noise = max(np.mean(abs(chunk[200:onset-200])**2), 1e-15)
            total = np.mean(abs(chunk[onset:onset+duration])**2)
            bandwidth = WIDE_RATE * np.sum(FILTER**2)
            ratio = max(1e-12, (total / noise - 1) * bandwidth / 2500)
            snr = int(np.clip(np.rint(10*np.log10(ratio)), -128, 127))
            absolute = first + 4 * (cursor + onset)
            receptions.append(Reception(absolute, lane, raw, snr))
            cursor += onset + duration - RATE // 2
    return sorted(receptions, key=lambda r: (r.end_tick, r.lane))
