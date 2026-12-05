"""Offline 250-baud fragment bursts and a scheduled noncoherent flutter fallback."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
from scipy.signal import resample_poly

from run import FS, PRE_LEN, decode
from ldpc import IRA
from long_eq import decode_llr, pulse
from quill_phy import GMSK
from watterson import PRESETS, Preset, transmit

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent/"drift"), str(HERE.parent/"net")]
from framing import connect, header_symbols, post, pre, ramp
from transport import CHUNK, COMPACT, DATA, CRC, Inbox, fragments

WIRE = CHUNK + DATA.size + CRC.size
COMPACT_WIRE = CHUNK + COMPACT.size + CRC.size
SYNC = np.random.default_rng(445).permutation(np.repeat([1., -1.], 32))
DWELL = 32  # four GMSK symbols at 250 baud and 2 ksample/s
INTEGRATE = 16
FIELDS = ("seed", "frame", "channel", "snr_db", "normal_crc_exact", "flutter_crc_exact",
          "sync_error_samples", "frequency_error_hz", "normal_s", "flutter_s")


@lru_cache(maxsize=2)
def modem(wire=WIRE):
    code = IRA(8*wire, .32, seed=0)
    gm = GMSK(BT=.25)
    return SimpleNamespace(code=code, gm=gm, nbits=code.n, nhdr=440,
                           lay=gm.layout(code.n), perm=np.random.default_rng(7).permutation(code.n))


def encode(packet, wire=WIRE):
    if len(packet) > wire:
        raise ValueError("oversize fragment")
    m = modem(wire)
    bits = np.unpackbits(np.frombuffer(packet.ljust(wire, b"\0"), np.uint8))
    return m.code.encode(bits)[m.perm]


def normal_burst(coded, wire=WIRE):
    m = modem(wire)
    length, pilots, data, blocks = m.lay
    symbols = np.ones(length)
    symbols[pilots] = np.tile(m.gm.pilot, blocks)
    symbols[data] = 1 - 2.*coded
    gmsk = m.gm.modulate(np.r_[header_symbols(wire, True), symbols])
    return resample_poly(connect(connect(pre(True), gmsk), post(True)), 2, 1, window=("kaiser", 9))


def flutter_burst(coded):
    # Choose input signs so differential precoding generates four consecutive
    # equal frequency pulses per coded bit, preserving the 250-baud Gaussian filter.
    pulses = np.repeat(np.r_[SYNC, 1-2.*coded], 4)
    signal = GMSK(rb=250, BT=.25).modulate(np.cumprod(pulses))
    signal[:40] *= ramp(40)
    signal[-40:] *= ramp(40)[::-1]
    return signal


def accept(llr, wire=WIRE, binding=None):
    m = modem(wire)
    bits, _, checked = decode(m.code.H, np.clip(llr, -30, 30), 60)
    if not checked:
        return None
    raw = np.packbits(bits[:m.code.k]).tobytes()
    if wire == COMPACT_WIRE and binding is not None:
        _, _, seq, last, _ = COMPACT.unpack_from(raw)
        used = COMPACT.size + CRC.size + (last if (seq >> 4) == (seq & 15) else CHUNK)
    elif wire == WIRE and binding is None:
        _, _, _, _, _, index, _, total, _ = DATA.unpack_from(raw)
        used = DATA.size + CRC.size + min(CHUNK, max(0, total-index*CHUNK))
    else:
        return None
    if any(raw[used:]):
        return None
    try:
        Inbox().accept(raw[:used], binding=binding)
    except ValueError:
        return None
    return raw[:used]


@lru_cache(maxsize=4)
def calibrated(delay):
    return pulse(modem().gm, (0, delay))


def normal_known(y, start, freq, preset, wire=WIRE, binding=None):
    # Undo 2x stretching. On the reference modem clock, CFO and Doppler
    # double, the delay in samples halves, and the pilot lattice is unchanged.
    short = resample_poly(y, 1, 2, window=("kaiser", 9))
    delay = round(preset.delay_ms*FS/2000)
    llr = decode_llr(short, modem(wire), start//2, 2*freq, 600, PRE_LEN,
                     Preset(preset.delay_ms/2, 2*preset.spread), calibrated(delay))
    return accept(llr, wire, binding)


def energy(samples, freq):
    t = np.arange(INTEGRATE)/FS
    return abs(np.correlate(samples, np.exp(2j*np.pi*freq*t), "valid"))**2 / INTEGRATE


def flutter_receive(y, wire=WIRE, binding=None):
    # Search only inside the scheduled arrival window. A fixed integration
    # offset leaves settling time for the Gaussian pulse and the delayed path.
    starts = np.arange(1400, 2601, 2)
    pre_indices = starts[:, None] + DWELL*np.arange(len(SYNC)) + 12
    search = y[:pre_indices.max() + INTEGRATE]
    best = -np.inf
    for freq in range(-30, 31, 5):
        plus = energy(search, freq+62.5)[pre_indices]
        minus = energy(search, freq-62.5)[pre_indices]
        scores = ((plus-minus) @ SYNC)/(plus+minus).sum(axis=1)
        i = int(scores.argmax())
        if scores[i] > best:
            best, start, carrier = scores[i], starts[i], freq
    pos = start + (len(SYNC)+np.arange(modem(wire).code.n))*DWELL + 12
    if pos[-1]+INTEGRATE > len(y):
        return None, start, carrier
    noise = np.mean(abs(y[:1200])**2)
    soft = (energy(y, carrier+62.5)[pos] - energy(y, carrier-62.5)[pos]) / max(noise, 1e-9)
    llr = np.empty_like(soft)
    llr[modem(wire).perm] = soft
    return accept(llr, wire, binding), start, carrier


def trial(task):
    seed, frame, name, snr = task
    rng = np.random.default_rng([seed, frame])
    packet = fragments(rng.bytes(CHUNK), (1, 1, frame))[0]
    coded = encode(packet)
    normal, flutter = normal_burst(coded), flutter_burst(coded)
    lead = rng.integers(800, 1201)/1000
    carrier = rng.uniform(-25, 25)
    preset = PRESETS[name]
    # Generate both at the same padded length so taps and noise agree sample
    # for sample over the common time span. Zero padding adds no keyed airtime.
    def channel(x):
        fade_rng = np.random.default_rng([seed, frame, list(PRESETS).index(name)])
        padded = np.pad(x, (0, len(flutter)-len(x)))
        return transmit(padded, FS, snr, preset, fade_rng, f0=carrier, lead=lead)[:2]
    y, start = channel(normal)
    normal_ok = normal_known(y[:start+len(normal)+1000], start, carrier, preset) == packet
    y, start = channel(flutter)
    got, acquired, fhat = flutter_receive(y)
    return (seed, frame, name, snr, int(normal_ok), int(got == packet),
            acquired-start, round(fhat-carrier, 5), len(normal)/FS, len(flutter)/FS)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=7301)
    p.add_argument("--frames", type=int, default=24)
    p.add_argument("--output", type=Path, default=HERE/"flutter.csv")
    a = p.parse_args()
    if a.frames < 1 or a.seed < 0:
        p.error("invalid trial count or seed")
    modem()
    tasks = [(a.seed, i, name, snr) for i in range(a.frames)
             for name in ("mid_disturbed", "high_moderate", "high_disturbed") for snr in (-8, 0, 12)]
    with a.output.open("w", newline="") as f, ProcessPoolExecutor(4) as pool:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FIELDS)
        w.writerows(pool.map(trial, tasks))
