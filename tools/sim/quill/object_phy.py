"""Single-lane, file-only waveform trials for the matched-peak object experiment."""

from functools import lru_cache
from pathlib import Path
import sys
import time

import numpy as np
from scipy import signal

from compare import IRA, Profile, decode
from watterson import PRESETS, fading

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from quill.modem.phy import decode_information, encode, normal_burst
from flutter import COMPACT_WIRE
from transport import ACK, fragments, protect

FS = 2000
CHANNELS = ("awgn", "mid_quiet", "mid_moderate", "mid_disturbed", "mid_nvis", "vhf_rician")
DATA_MODES = ("4FSK", "OFDM", "HF250")
CONTROL_MODES = ("ack15", "ack16")
MODES = DATA_MODES + CONTROL_MODES


@lru_cache(maxsize=None)
def challenger(mode):
    # Chosen from an independent OBW99 calibration against the production burst.
    n, cutoff = {"4FSK": (36, 125), "OFDM": (94, 140)}[mode]
    return Profile(mode, 500, sample_rate=FS, symbol_samples=n, cutoff=cutoff)


@lru_cache(maxsize=1)
def fec():
    code = IRA(8 * COMPACT_WIRE, 0.5, seed=17)
    return code, np.random.default_rng(19).permutation(code.n)


def packet_for(mode, rng):
    if mode in DATA_MODES:
        return fragments(rng.bytes(112), (1, 1, 1), compact=True)[0]
    ack_body = ACK.pack(0x11, 1, 1, 1, int(rng.integers(1, 65536)))
    if mode == "ack16":
        ack_body += bytes([rng.integers(2)])
    return protect(ack_body)


def synthesize(mode, packet):
    if mode in ("4FSK", "OFDM"):
        code, perm = fec()
        bits = np.unpackbits(np.frombuffer(packet.ljust(COMPACT_WIRE, b"\0"), dtype=np.uint8))
        wave = challenger(mode).frame(code.encode(bits)[perm])
    else:
        wire = COMPACT_WIRE if mode == "HF250" else len(packet)
        wave = normal_burst(encode(packet, wire), wire)
    return wave / np.max(abs(wave))


def receive(mode, rx, length):
    if mode not in ("4FSK", "OFDM"):
        wire = COMPACT_WIRE if mode == "HF250" else length
        raw, start, _ = decode_information(rx, (wire,))
        return raw, start
    p = challenger(mode)
    code, perm = fec()
    # Receiver gets the scheduled 0.8–1.2 s arrival window, never the true start.
    base = int(0.8 * FS)
    stop = int(1.2 * FS) + len(p.preamble)
    noise = np.mean(abs(rx[100 : base - 100]) ** 2)
    offsets, refs = p.sync_bank
    scores = np.stack(
        [abs(signal.correlate(rx[base:stop], r, mode="valid", method="fft")) ** 2 for r in refs]
    )
    i, shift = np.unravel_index(scores.argmax(), scores.shape)
    if scores[i, shift] <= noise * np.log(scores.size / 0.001):
        return None, None
    at = base + shift
    first = at + len(p.preamble) + len(p.fir) // 2
    body = rx[first:] * np.exp(-2j * np.pi * offsets[i] * np.arange(len(rx) - first) / FS)
    symbols = (code.n + p.bps - 1) // p.bps + int(mode == "OFDM")
    if len(body) < symbols * p.period:
        return None, at
    llr = np.empty(code.n)
    llr[perm] = p.soft_bits(body, noise, code.n)
    hard, _, valid = decode(code.H, np.clip(llr, -25, 25), maxit=40)
    return (np.packbits(hard[: code.k]).tobytes() if valid else None), at


def report_db(rx, at, samples):
    """Lower-quartile received SNR over half-second blocks, referenced to 2500 Hz."""
    noise = np.mean(abs(rx[100:1400]) ** 2)
    body = rx[at : at + samples]
    powers = (abs(body[: len(body) // 1000 * 1000]) ** 2).reshape(-1, 1000).mean(axis=1)
    return 10 * np.log10(max(1e-8, (np.quantile(powers, 0.25) / noise - 1) * FS / 2500))


def medium(name, n, rng, stress):
    # All candidates see the same taps, oscillator, impulses and noise on the
    # common prefix. Generate a fixed length before any waveform is selected.
    start = int(rng.integers(int(0.8 * FS), int(1.2 * FS) + 1))
    freq = rng.uniform(-8, 8)
    if name == "awgn":
        taps = [(0, 1)]
    elif name == "vhf_rician":
        # Unit total expected power. 6 dB direct/scatter ratio, 1 ms echo.
        taps = [(0, np.sqrt(0.8)), (2, np.sqrt(0.2) * fading(n, FS, 4, rng))]
    else:
        preset = PRESETS[name]
        taps = [
            (d, fading(n, FS, preset.spread, rng) / np.sqrt(2))
            for d in (0, round(preset.delay_ms * FS / 1000))
        ]
    t = np.arange(n) / FS
    drift = rng.choice([-0.5, 0.5]) if stress else 0
    rotation = np.exp(2j * np.pi * (freq * t + drift * t**2 / 2))
    noise = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    if stress:
        noise[rng.random(n) < 0.001] *= 10
    return start, taps, rotation, noise


def propagate(wave, condition, stress):
    start, taps, rotation, noise = condition
    length = start + len(wave) + FS // 2
    if stress:
        wave = wave / (1 + abs(wave) ** 4) ** 0.25  # Rapp p=2, saturation amplitude 1
    y = np.zeros(length, dtype=complex)
    for delay, gain in taps:
        sl = slice(start + delay, start + delay + len(wave))
        y[sl] += wave * (gain[sl] if np.ndim(gain) else gain)
    return y * rotation[:length], noise[:length]


def one_draw(task):
    seed, name, draw, levels, stress = task
    root = np.random.SeedSequence([seed, CHANNELS.index(name), draw, int(stress)])
    data_seed, forward, reverse = root.spawn(3)
    rng = np.random.default_rng(data_seed)
    pkt = packet_for("HF250", rng)
    packets = {mode: pkt for mode in DATA_MODES}
    packets.update({m: packet_for(m, rng) for m in CONTROL_MODES})
    waves = {m: synthesize(m, p) for m, p in packets.items()}
    n = max(map(len, waves.values())) + 2 * FS
    channels = [medium(name, n, np.random.default_rng(s), stress) for s in (forward, reverse)]
    rows = []
    for mode in MODES:
        packet, wave = packets[mode], waves[mode]
        y, noise = propagate(wave, channels[int(mode in CONTROL_MODES)], stress)
        for snr in levels:
            rx = y + noise * np.sqrt(FS / (2500 * 10 ** (snr / 10)))
            tick = time.process_time()
            raw, at = receive(mode, rx, len(packet))
            cpu = time.process_time() - tick
            success = raw is not None and raw == packet.ljust(len(raw), b"\0")
            estimate = report_db(rx, at, len(wave)) if success and mode in DATA_MODES else -80
            rows.append(
                (
                    name,
                    draw,
                    snr,
                    int(stress),
                    mode,
                    int(success),
                    round(estimate, 2),
                    len(wave) / FS,
                    round(cpu * 1000, 3),
                )
            )
    return rows
