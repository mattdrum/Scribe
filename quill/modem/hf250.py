"""Receive scheduled HF250 compact DATA and ACK from bounded 2 kHz complex IQ windows."""

from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

import numpy as np
from numba import njit
from scipy.ndimage import median_filter
from scipy.signal import resample_poly

from . import announce
from .phy import RATE as FS
from flutter import COMPACT_WIRE, PRE_LEN, decode, modem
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
        if wire in announce.LENGTHS:
            announce.unpack(raw)
        elif wire in HEARTBEATS:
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
    bits, _, ok = decode(m.code.H, np.clip(llr, -30, 30), 60)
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


@dataclass
class PeerCarrier:
    """Local receiver history for one peer and RF channel, in physical Hz and seconds."""
    misses: int = 0
    binding: tuple | None = None
    time_s: float | None = None
    frequency_hz: float = 0.0
    rate_hz_s: float = 0.0
    confirmed_rate: bool = False
    rate_uncertainty: float = 1.25

    def predict(self, time_s):
        if self.time_s is None:
            return 0.0
        if not self.confirmed_rate and self.misses % 2:
            return self.frequency_hz
        return self.frequency_hz + self.rate_hz_s * max(0.0, time_s - self.time_s)

    def search(self, time_s):
        if self.time_s is None:
            return 0.0, 400
        dt = max(0.0, time_s - self.time_s)
        widths = (30, 60, 120, 400)
        required = dt * self.rate_uncertainty
        radius = next((v for v in widths if v >= required), 400)
        radius = max(radius, widths[min(self.misses, 3)])
        # A full reacquisition searches the original physical contact envelope.
        return (0.0 if radius == 400 else self.predict(time_s)), radius

    def observe(self, time_s, frequency_hz, marker_rate):
        if self.time_s is not None:
            if time_s <= self.time_s:
                return
            rate = (frequency_hz - self.frequency_hz) / (time_s - self.time_s)
            self.rate_uncertainty = float(np.clip(abs(rate - self.rate_hz_s), 0.15, 1.25))
            self.confirmed_rate = True
        else:
            rate = marker_rate
        self.misses = 0
        self.time_s, self.frequency_hz = time_s, frequency_hz
        self.rate_hz_s = float(np.clip(rate, -1.25, 1.25))


# Thresholds refer to the seven-tone energy ratio over all searched offsets and onsets.
WIDE_THRESHOLD = 2.35
TRACK_THRESHOLD = 2.25


@njit(cache=True)
def coarse_candidates(energy, tones, nstart, radius, second):
    # Each column of the transposed STFT is a time frame. Sum the same seven
    # comparison tones as the stock receiver, in contiguous time-order slices.
    nf, frames = energy.shape
    hop_symbols = rx.PRE_SPS // rx.HOP
    first_hop = 400 // rx.HOP + 1
    best = (-1.0, 0, 0)
    other = separated = best
    if nstart <= first_hop:
        return best, other, separated
    scores = np.empty((2 * radius + 1 if second else 0, nstart))
    for b in range(-radius, radius + 1):
        all_tones = np.zeros(frames)
        for relative in rx.TB7:
            all_tones += energy[(b + relative) % nf]
        selected = np.zeros(nstart)
        total = np.zeros(nstart)
        for k, tone in enumerate(tones):
            start = k * hop_symbols
            selected += energy[(b + rx.TB7[tone]) % nf, start:start+nstart]
            total += all_tones[start:start+nstart]
        ratio = selected / ((total - selected) / 6.0 + 1e-30)
        if second:
            scores[b + radius] = ratio
        i = first_hop + np.argmax(ratio[first_hop:])
        if ratio[i] > best[0]:
            best = (ratio[i], i, b)
    if second:
        # Suppress the first peak's local timing/frequency lobe before ranking again.
        for b in range(-radius, radius + 1):
            for i in range(first_hop, nstart):
                if abs(i-best[1]) <= 5 and abs(b-best[2]) <= 8:
                    continue
                value = scores[b+radius, i]
                # Once a different peer has actually decoded, ignore its own
                # preamble aliases inside half the 300 Hz lane spacing.
                if abs(b-best[2]) > 120 and value > separated[0]:
                    separated = (value, i, b)
                if value > other[0]:
                    other = (value, i, b)
    return best, other, separated


def acquisition_candidates(y, radius, second=True):
    search = min(3.0, (len(y) - PRE_LEN - 100) / FS)
    nstart = int(search * FS) // rx.HOP
    segment = y[:int(search * FS) + PRE_LEN]
    windows = np.lib.stride_tricks.sliding_window_view(segment, rx.PRE_SPS)[::rx.HOP]
    energy = np.ascontiguousarray((abs(np.fft.fft(windows, rx.NF, axis=1)) ** 2).T)
    # One digital FFT bin is 1.25 physical Hz after decimation.
    return coarse_candidates(energy, rx.PRE_TONES, nstart, int(radius / 1.25), second)


def acquisition_peak(y, wide):
    return acquisition_candidates(y, 400 if wide else 30, False)[0]


def shifted(samples, hz):
    if not hz:
        return samples
    return samples * np.exp(-2j * np.pi * hz / FS * np.arange(len(samples)))


def receive(samples, wire=None, binding=(1, 1), *, policy="cascade", peer=None, time_s=0.0):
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
    if peer is None:
        y = resample_poly(samples, 1, 2, window=("kaiser", 9))
        search = min(3.0, (len(y) - PRE_LEN - 100) / FS)
        metric, start, carrier = rx.acquire(y, template=pre(True), search_s=search)
        if metric < 2.15 or start <= 400:
            return Result(None, None, "acquisition", 0)
        return decode_acquired(y, start, carrier, wire, binding, policy)

    if wire is None or not np.isfinite(time_s):
        raise ValueError("peer tracking needs a scheduled frame and a finite capture time")
    if peer.binding is None:
        peer.binding = tuple(binding)
    elif peer.binding != tuple(binding):
        raise ValueError("carrier history belongs to another peer binding")
    center, radius = peer.search(time_s)
    result = receive_peer(samples, wire, binding, policy, peer, time_s, center, radius)
    if result.raw is None:
        peer.misses += 1
    return result


def receive_peer(samples, wire, binding, policy, peer, time_s, center, radius):
    y = resample_poly(shifted(samples, center), 1, 2, window=("kaiser", 9))
    threshold = WIDE_THRESHOLD if radius > 30 else TRACK_THRESHOLD
    peaks = acquisition_candidates(y, radius, radius == 400)
    candidates = []
    attempts = 0
    onset = None
    foreign = False
    for index in range(2):
        peak = peaks[2] if index and foreign and peaks[2][0] >= threshold else peaks[index]
        if peak[0] < threshold:
            break
        _, start, carrier = rx.refine_acquisition(y, pre(True), *peak)
        if start <= 400:
            continue
        frequency = center + carrier / 2
        signal = y
        if abs(carrier) > 120:
            signal = resample_poly(shifted(samples, frequency), 1, 2, window=("kaiser", 9))
            carrier = 0.0
        onset = 2 * start
        raw, status = attempt(signal, start, carrier, wire, binding)
        attempts += 1
        if raw is not None and wire != COMPACT_WIRE and read_ack(raw)[0][:2] != tuple(binding):
            raw, status = None, "binding"
        if raw is not None:
            return accept_peer(raw, "stock", attempts, peer, time_s, signal, start, carrier, frequency)
        foreign = status in ("binding", "crc")
        if status != "binding":
            candidates.append((status, signal, start, carrier, frequency))
    if not candidates or policy == "stock":
        return Result(None, onset, "rejected" if attempts else "acquisition", attempts)
    # Prefer a candidate that decoded the protected length but failed FEC.
    _, signal, start, carrier, frequency = max(candidates, key=lambda c: c[0] == "fec")
    if policy in ("cascade", "marker"):
        slope = estimate_slope(signal, start, carrier, wire)
        t = (np.arange(len(signal)) - start - PRE_LEN / 2) * 2 / FS
        corrected = signal * np.exp(-1j * np.pi * slope * t**2)
        raw, _ = attempt(corrected, start, carrier, wire, binding)
        attempts += 1
        if raw is not None and (wire == COMPACT_WIRE or read_ack(raw)[0][:2] == tuple(binding)):
            return accept_peer(raw, "marker", attempts, peer, time_s, signal, start, carrier, frequency)
    if attempts < MAX_ATTEMPTS and policy in ("cascade", "dd"):
        raw = track_baseband(signal, wire, start, carrier / 2, binding)
        attempts += 1
        if raw is not None and (wire == COMPACT_WIRE or read_ack(raw)[0][:2] == tuple(binding)):
            return accept_peer(raw, "dd", attempts, peer, time_s, signal, start, carrier, frequency)
    return Result(None, 2 * start, "rejected", attempts)


def accept_peer(raw, stage, attempts, peer, time_s, signal, start, carrier, frequency):
    rate = estimate_slope(signal, start, carrier, len(raw)) if peer.time_s is None else 0.0
    peer.observe(time_s + (start + PRE_LEN / 2) * 2 / FS, frequency, rate)
    return Result(raw, 2 * start, stage, attempts)


def decode_acquired(y, start, carrier, wire, binding, policy):
    onset = 2 * start
    if wire is None:
        # Unscheduled discovery has no trusted length. Only a valid header
        # releases a wire length; keep the known-length retries for DATA/ACK.
        word, ok = hdr_decode(y, start, carrier, True)
        if not ok or word not in (*SUPPORTED, *HEARTBEATS, *announce.LENGTHS):
            return Result(None, onset, "header", 1)
        wire = word
        raw, status = body(y, start, carrier, wire, binding)
        if wire in (*HEARTBEATS, *announce.LENGTHS):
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
