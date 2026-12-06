"""Buffered, receive-only HF250 experiment. The channel truth is unavailable here."""

from functools import lru_cache
from pathlib import Path
import sys
from time import process_time
from typing import NamedTuple

import numpy as np
from scipy.signal import resample_poly

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from object_phy import FS, COMPACT_WIRE
from flutter import PRE_LEN, decode, modem
from framing import hdr_decode, post, pre, rx
from transport import BINDING, CHUNK, COMPACT, CRC, checked, read_ack


def valid(raw, wire):
    if raw is None:
        return False
    try:
        if wire == COMPACT_WIRE:
            _, _, seq, last, _ = COMPACT.unpack_from(raw)
            if (seq >> 4) > (seq & 15) or last > CHUNK:
                return False
            used = COMPACT.size + CRC.size + (last if seq >> 4 == seq & 15 else CHUNK)
            checked(BINDING.pack(1, 1) + raw[:used])
            return not any(raw[used:])
        read_ack(raw)
        return True
    except ValueError:
        return False


@lru_cache(maxsize=None)
def markers(wire):
    m = modem(wire)
    # Marker samples are on the decimated modem clock, 1,000 physical samples/s.
    offset = PRE_LEN + (m.nhdr + m.lay[0]) * m.gm.sps
    return pre(True), post(True), offset


def marker_frequency(samples, template, start, center, radius):
    # A small delay bank covers resolved taps and acquisition error. A Hann window
    # suppresses spectral leakage from the short postamble.
    n = len(template)
    shifts = np.arange(-3, 4)
    idx = start + shifts[:, None] + np.arange(n)
    if idx.min() < 0 or idx.max() >= len(samples):
        return center
    despread = samples[idx] * template.conj() * np.hanning(n)
    fft_size = 4096
    freq = np.fft.fftfreq(fft_size, 2 / FS)
    keep = abs(freq - center) <= radius
    spec = abs(np.fft.fft(despread, fft_size, axis=1)[:, keep]) ** 2
    return freq[keep][spec.max(axis=0).argmax()]


def estimate_slope(y, start, carrier, wire):
    head, tail, offset = markers(wire)
    # Use the second half of the preamble and the scheduled postamble. Unknown
    # phase at the junction is immaterial to each frequency measurement.
    cut = len(head) // 2
    f1 = marker_frequency(y, head[cut:], start + cut, carrier / 2, 3)
    f2 = marker_frequency(y, tail, start + offset, f1, 27)
    elapsed = (offset + len(tail) / 2 - (cut + len(head)) / 2) * 2 / FS
    return np.clip((f2 - f1) / elapsed, -1.25, 1.25)


def body(y, start, carrier, wire, *, track=False):
    m = modem(wire)
    if start + PRE_LEN + (m.nhdr + m.lay[0]) * m.gm.sps > len(y):
        return None, "truncated"
    soft, _ = rx.rx_gmsk(y, m.gm, m.lay, start, carrier, 600, PRE_LEN, m.nhdr, track=track)
    llr = np.empty_like(soft)
    llr[m.perm] = soft
    bits, _, ok = decode(m.code.H, np.clip(llr, -30, 30), 60)
    if not ok:
        return None, "fec"
    raw = np.packbits(bits[: m.code.k]).tobytes()
    return (raw, "valid") if valid(raw, wire) else (None, "crc")


def attempt(y, start, carrier, wire, *, track=False):
    word, ok = hdr_decode(y, start, carrier, True)
    if not ok or word != wire:
        return None, "header" if not ok else "length"
    return body(y, start, carrier, wire, track=track)


class Outcome(NamedTuple):
    baseline: bytes | None
    candidate: bytes | None
    baseline_stage: str
    candidate_stage: str
    slope: float | None
    onset: int
    carrier: float
    base_ms: float
    retry_ms: float


def acquire(y, wire):
    search = min(3.0, (len(y) - PRE_LEN - 100) / FS)
    return rx.acquire(y, template=markers(wire)[0], search_s=search)


def trial(samples, wire):
    begin = process_time()
    y = resample_poly(samples, 1, 2, window=("kaiser", 9))
    metric, start, carrier = acquire(y, wire)
    if metric < 2.15 or start <= 400:
        return Outcome(
            None,
            None,
            "acquisition",
            "acquisition",
            None,
            start * 2,
            carrier / 2,
            (process_time() - begin) * 1000,
            0.0,
        )
    base, status = attempt(y, start, carrier, wire)
    tick = process_time()
    base_ms = (tick - begin) * 1000
    if base is not None:
        return Outcome(base, base, status, status, None, start * 2, carrier / 2, base_ms, 0.0)
    slope = estimate_slope(y, start, carrier, wire)
    # Anchor instantaneous frequency to the preamble midpoint used for acquisition.
    t = (np.arange(len(y)) - start - PRE_LEN / 2) * 2 / FS
    corrected = y * np.exp(-1j * np.pi * slope * t**2)
    fixed, last = attempt(corrected, start, carrier, wire)
    return Outcome(
        base, fixed, status, last, slope, start * 2, carrier / 2, base_ms, (process_time() - tick) * 1000
    )
