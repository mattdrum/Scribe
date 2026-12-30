"""USB audio for the existing single-lane HF250 waveform and audible station ID."""

from dataclasses import dataclass
from math import ceil
import re

import numpy as np
from scipy.signal import hilbert, welch

from quill.modem.lanes import CENTERS, COMPACT_WIRE, WIDE_RATE, modulate
from no_net import ADDRESS, Message, call_bytes
from transport import CRC
from transport import CHUNK, MAX_FRAGMENTS, fragments

RATE = WIDE_RATE
MORSE = dict(
    zip(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/",
        ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. "
        "--.- .-. ... - ..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- "
        "....- ..... -.... --... ---.. ----. -..-.".split(),
    )
)
# Every block is an ordinary directed message. No new header or reassembly format.
TEXT_BLOCK = CHUNK * MAX_FRAGMENTS - ADDRESS.size - CRC.size


def validate_call(call):
    call_bytes(call)
    if not re.search("[0-9]", call) or not re.search("[A-Z]", call):
        raise ValueError("set the assigned station call in the private local config")
    return call


def data_frames(call, destination, first_object, binding, text):
    payload = text.encode("ascii")
    if not payload or any(b not in (9, 10, 13) and not 32 <= b <= 126 for b in payload):
        raise ValueError("the test profile accepts readable ASCII text")
    return message_frames(call, destination, first_object, binding, payload)


def scribe_frames(call, destination, first_object, binding, document):
    from scribe import format as fmt

    payload = fmt.as_stream(document)
    if len(payload) > (256 - first_object) * TEXT_BLOCK:
        raise ValueError("document exceeds this session")
    validate_scribe(payload)
    return message_frames(call, destination, first_object, binding, payload)


def validate_scribe(payload):
    from scribe import format as fmt

    observations = []
    doc = fmt.decode(payload, report=observations)
    if doc.version != fmt.CORE_VERSION or any(
        status != "ok" for _, status in observations
    ):
        raise ValueError("SCRIBE stream has damaged or unsupported content")


def message_frames(call, destination, first_object, binding, payload):
    blocks = ceil(len(payload) / TEXT_BLOCK)
    if not 0 <= first_object <= 256 - blocks:
        raise ValueError("message would exhaust this session's object identifiers")
    result = []
    for n in range(blocks):
        obj = first_object + n
        part = payload[n * TEXT_BLOCK : (n + 1) * TEXT_BLOCK]
        message = Message(
            validate_call(call), validate_call(destination), obj, part
        ).pack()
        result.extend(
            (obj, k, raw)
            for k, raw in enumerate(fragments(message, (*binding, obj), compact=True))
        )
    return result


def envelope(n):
    edge = min(round(0.005 * RATE), n // 2)
    y = np.ones(n)
    if edge:
        y[:edge] = np.sin(np.linspace(0, np.pi / 2, edge)) ** 2
        y[-edge:] = y[:edge][::-1]
    return y


def tone(freq, seconds):
    count = round(seconds * RATE)
    return envelope(count) * np.sin(2 * np.pi * freq * np.arange(count) / RATE)


def cw_id(call, freq):
    unit = 1.2 / 18
    chunks = []
    for index, char in enumerate(validate_call(call)):
        if index:
            chunks.append(np.zeros(round(3 * unit * RATE)))
        for i, mark in enumerate(MORSE[char]):
            if i:
                chunks.append(np.zeros(round(unit * RATE)))
            chunks.append(0.5 * tone(freq, unit * (1 if mark == "." else 3)))
    return np.concatenate(chunks)


def pcm(mode, lane, call, packet=None, *, id_at="end", trailer=None):
    if lane not in range(len(CENTERS)):
        raise ValueError("lane must be 0 through 8")
    freq = 1500 + CENTERS[lane]
    identifier = cw_id(call, freq)
    if id_at not in ("none", "start", "end", "both"):
        raise ValueError("unknown ID placement")
    if mode == "id":
        if trailer is not None:
            identifier = np.concatenate((identifier, trailer))
        return np.round(identifier * 32767 * 10 ** (-18 / 20)).astype("<i2")
    if mode == "tone":
        base = tone(freq, 2)
    elif mode == "two-tone":
        base = 0.5 * (tone(freq - 75, 2) + tone(freq + 75, 2))
    elif mode in ("data", "ack", "identity"):
        from no_net import HEART
        from transport import ACK, CRC

        wire = {
            "data": COMPACT_WIRE,
            "ack": ACK.size + CRC.size,
            "identity": HEART.size + CRC.size,
        }[mode]
        if not packet or len(packet) > wire:
            raise ValueError("missing or oversize protocol frame")
        wave = modulate(packet, wire)
        base = (wave * np.exp(2j * np.pi * freq * np.arange(len(wave)) / RATE)).real
    else:
        raise ValueError("unsupported emission")
    # Fixed -18 dBFS digital peak. Audible ID is 6 dB below the data peak.
    parts = [base / max(1e-12, np.max(abs(base)))]
    gap = np.zeros(RATE // 5)
    if id_at in ("start", "both"):
        parts[:0] = [identifier, gap]
    if id_at in ("end", "both"):
        parts.extend((gap, identifier))
    signal = np.concatenate(parts)
    return np.round(signal * 32767 * 10 ** (-18 / 20)).astype("<i2")


@dataclass(frozen=True)
class Spectrum:
    obw99: float
    low: float
    high: float

    @property
    def width(self):
        return self.high - self.low


def spectrum(samples):
    data = np.asarray(samples, dtype=float)
    if len(data) < 2048 or not np.any(data) or not np.isfinite(data).all():
        raise ValueError("invalid audio")
    f, psd = welch(data, RATE, nperseg=2048, nfft=8192, detrend=False)
    step = f[1] - f[0]
    edges = np.interp([0.005, 0.995], np.cumsum(psd) / sum(psd), f + step / 2)
    lo = hi = psd.argmax()
    while True:
        found = np.flatnonzero(psd >= np.mean(psd[lo : hi + 1]) * 10 ** (-2.6))
        a, b = found[0], found[-1]
        if a == lo and b == hi:
            return Spectrum(
                float(edges[1] - edges[0]),
                float(f[a] - step / 2),
                float(f[b] + step / 2),
            )
        lo, hi = a, b


def busy(samples, quiet_rms, lane):
    """Compare recent 100 ms intervals with a station-measured quiet-channel RMS."""
    x = np.asarray(samples, dtype=float) / 32768
    if (
        len(x) < RATE
        or np.max(abs(x)) >= 0.99
        or not np.any(x)
        or not 0 < quiet_rms < 0.25
    ):
        raise ValueError(
            "missing, muted or clipped RX input, or invalid noise reference"
        )
    bins = np.fft.rfftfreq(RATE // 10, 1 / RATE)
    mask = abs(bins - (1500 + CENTERS[lane])) <= 200

    def power(v):
        window = np.hanning(len(v))
        return np.sqrt(
            2
            * np.sum(abs(np.fft.rfft(v * window)[mask]) ** 2)
            / (len(v) * sum(window**2))
        )

    ratio = max(power(v) for v in x[-RATE:].reshape(10, -1)) / quiet_rms
    return ratio >= 2, float(ratio)


def to_iq(samples):
    x = np.asarray(samples, dtype=float) / 32768
    return hilbert(x) * np.exp(-2j * np.pi * 1500 * np.arange(len(x)) / RATE)
