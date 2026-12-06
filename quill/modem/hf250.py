"""Receive scheduled HF250 compact DATA and ACK from bounded 2 kHz complex IQ windows."""

from functools import lru_cache
from typing import NamedTuple

import numpy as np
from numba import njit
from scipy.ndimage import median_filter
from scipy.signal import resample_poly

from .phy import RATE as FS
from .hf250_ldpc import information
from flutter import COMPACT_WIRE, PRE_LEN, modem
from framing import BLOCK, GM, hdr_decode, header_symbols, post, pre, rx
from no_net import COMPACT_HEART_BYTES, HEART
from quill_phy import rrc
from transport import ACK, BINDING, CHUNK, COMPACT, CRC, checked, read_ack

MAX_SAMPLES = 26 * FS
MAX_ATTEMPTS = 3
SUPPORTED = (COMPACT_WIRE, ACK.size + CRC.size)
HEARTBEATS = (COMPACT_HEART_BYTES, HEART.size + CRC.size)


def valid(raw, wire, binding):
    if raw is None or len(raw) != wire:
        return False
    try:
        if wire == COMPACT_WIRE:
            _, _, seq, last, _ = COMPACT.unpack_from(raw)
            if (seq >> 4) > (seq & 15) or last > CHUNK or ((seq & 15) and not last):
                return False
            used = COMPACT.size + CRC.size + (last if seq >> 4 == seq & 15 else CHUNK)
            checked(BINDING.pack(*binding) + raw[:used])
            return not any(raw[used:])
        if wire in HEARTBEATS:
            checked(raw)
        else:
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


def body(y, start, carrier, wire, binding):
    m = modem(wire)
    if start + PRE_LEN + (m.nhdr + m.lay[0]) * m.gm.sps > len(y):
        return None, "truncated"
    soft, _ = rx.rx_gmsk(y, m.gm, m.lay, start, carrier, 600, PRE_LEN, m.nhdr, track=False)
    llr = np.empty_like(soft)
    llr[m.perm] = soft
    bits, ok = information(m.code.H, llr)
    if not ok:
        return None, "fec"
    raw = np.packbits(bits[: m.code.k]).tobytes()
    return (raw, "valid") if valid(raw, wire, binding) else (None, "crc")


def attempt(y, start, carrier, wire, binding):
    word, ok = hdr_decode(y, start, carrier, True)
    if not ok or word != wire:
        return None, "header" if not ok else "length"
    return body(y, start, carrier, wire, binding)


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


def track_baseband(y, wire, tau, carrier, binding):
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
    return attempt(corrected, tau, 2 * carrier, wire, binding)[0]


class Result(NamedTuple):
    raw: bytes | None
    onset: int | None
    stage: str
    attempts: int


def receive(samples, wire=None, binding=(1, 1), *, policy="cascade"):
    """Share one acquisition across at most three attempts. A grant may supply the wire length."""
    if (wire is not None and wire not in SUPPORTED) or policy not in (
        "stock",
        "marker",
        "dd",
        "cascade",
    ):
        raise ValueError("unsupported HF250 frame or receiver policy")
    if len(binding) != 2 or any(not 0 <= x <= 65535 for x in binding):
        raise ValueError("invalid compact binding")
    if np.ndim(samples) != 1 or not 2 * (PRE_LEN + 600) <= len(samples) <= MAX_SAMPLES:
        return Result(None, None, "window", 0)
    if not np.isfinite(samples).all():
        return Result(None, None, "window", 0)
    y = resample_poly(samples, 1, 2, window=("kaiser", 9))
    search = min(3.0, (len(y) - PRE_LEN - 100) / FS)
    metric, start, carrier = rx.acquire(y, template=pre(True), search_s=search)
    if metric < 2.15 or start <= 400:
        return Result(None, None, "acquisition", 0)
    onset = 2 * start
    if wire is None:
        # Unscheduled discovery has no trusted length. Only a valid header
        # releases a wire length; keep the known-length retries for DATA/ACK.
        word, ok = hdr_decode(y, start, carrier, True)
        if not ok or word not in (*SUPPORTED, *HEARTBEATS):
            return Result(None, onset, "header", 1)
        wire = word
        raw, status = body(y, start, carrier, wire, binding)
        if wire in HEARTBEATS:
            return Result(raw, onset, "stock" if raw is not None else status, 1)
    else:
        raw, status = attempt(y, start, carrier, wire, binding)
    if raw is not None or policy == "stock":
        return Result(raw, onset, "stock" if raw is not None else status, 1)
    attempts = 1
    if policy in ("cascade", "marker"):
        slope = estimate_slope(y, start, carrier, wire)
        t = (np.arange(len(y)) - start - PRE_LEN / 2) * 2 / FS
        corrected = y * np.exp(-1j * np.pi * slope * t**2)
        raw, status = attempt(corrected, start, carrier, wire, binding)
        attempts += 1
        if raw is not None or policy == "marker":
            return Result(raw, onset, "marker" if raw is not None else status, attempts)
    assert attempts < MAX_ATTEMPTS
    raw = track_baseband(y, wire, start, carrier / 2, binding)
    return Result(raw, onset, "dd" if raw is not None else "rejected", attempts + 1)
