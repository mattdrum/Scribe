"""Bounded timing and carrier search with a protected F4 header."""
import binascii
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
from scipy.fft import fft, ifft, next_fast_len

from nvis_delay import FS, PRE_LEN, R, THRESHOLD, basis_for, receiver
from long_eq import symbol_llr
from watterson import Preset

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "drift"))
from framing import BLOCK, GM, REPS, conv_decode, header

PREAMBLE = R.PRE
HEADER_LEN = REPS * BLOCK * GM.sps
SEARCH_LEN = int(3 * FS)
NOISE_PREFIX = int(.65 * FS)
pilots = np.arange(REPS)[:, None] * BLOCK + np.arange(GM.npil)
data = np.setdiff1d(np.arange(REPS * BLOCK), pilots)
HEADER_LAYOUT = REPS * BLOCK, pilots.ravel(), data, REPS


@lru_cache(maxsize=1)
def matched_filters():
    blocks = PREAMBLE.reshape(8, -1)
    nfft = next_fast_len(SEARCH_LEN + PRE_LEN + blocks.shape[1])
    return fft(blocks[:, ::-1].conj(), n=nfft), nfft


def alternate_lock(samples):
    """Rank starts by summed block correlation energy across the whole search."""
    filters, nfft = matched_filters()
    width = PRE_LEN // len(filters)
    segment = samples[:SEARCH_LEN + PRE_LEN]
    times = np.arange(len(segment)) / FS
    best = (-np.inf, 0, 0.)
    for carrier in np.arange(-30., 30.1, 2.5):
        spectrum = fft(segment * np.exp(-2j*np.pi*carrier*times), nfft)
        matched = ifft(filters * spectrum)
        score = np.zeros(SEARCH_LEN)
        for j, row in enumerate(matched):
            offset = (j + 1) * width - 1
            score += abs(row[offset:offset + SEARCH_LEN])**2
        start = int(np.argmax(score))
        if score[start] > best[0]:
            best = score[start], start, carrier
    return best[1:]


def protected_word(samples, start, carrier, delay):
    stop = start + PRE_LEN + HEADER_LEN + 32
    if start < 0 or stop > len(samples):
        return None
    soft = symbol_llr(samples[:stop], GM, start, carrier, NOISE_PREFIX, PRE_LEN,
                      Preset(delay * 1000 / FS, 1), basis_for(delay), HEADER_LAYOUT, 0, BLOCK)
    raw = np.packbits(conv_decode(soft)).tobytes()
    if binascii.crc_hqx(raw[:2], 0xffff) == int.from_bytes(raw[2:], "big"):
        return int.from_bytes(raw[:2], "big")
    return None


def header_fit(samples, start, delay, word, carrier):
    """Refit CFO using the decoded word as two delayed waveform replicas."""
    reference = header(word, True)
    # Two complex gains per path pair, refreshed each 220 ms. Trim the
    # packet boundary and pulse transient, including the longest allowed echo.
    indices = np.arange(HEADER_LEN).reshape(4, -1)[:, 32:-12]
    observed = samples[start + PRE_LEN + indices]
    model = np.stack((reference[indices], reference[indices-delay]), axis=-1)
    q, _ = np.linalg.qr(model)
    offsets = np.arange(-1.5, 1.51, .25)
    frequencies = carrier + offsets
    rotated = observed[:, :, None] * np.exp(-2j*np.pi/FS * indices[:, :, None]*frequencies)
    power = (abs(q.conj().transpose(0, 2, 1) @ rotated)**2).sum(axis=(0, 1))
    best = np.argmax(power)
    return power[best], frequencies[best]


def select_header(samples, use_list):
    metric, coarse, carrier = R.acquire(samples)
    if metric < THRESHOLD:
        return False, 0, None
    locks = [(coarse, carrier)]
    if use_list:
        locks.append(alternate_lock(samples))
    _, search = receiver()
    candidates = {}
    attempts = 0
    for coarse, carrier in locks:
        start, delay = search.estimate(samples, coarse, carrier)
        for offset in ((0., -1., 1.) if use_list else (0.,)):
            freq = carrier + offset
            key = (start, delay, round(freq, 5))
            if key in candidates:
                continue
            attempts += 1
            word = protected_word(samples, start, freq, delay)
            candidates[key] = None
            if word is not None:
                score, refined = header_fit(samples, start, delay, word, freq) if use_list else (0., freq)
                candidates[key] = (score, word, start, refined, delay)
    valid = [item for item in candidates.values() if item is not None]
    if not valid or len({item[1] for item in valid}) != 1:
        return True, attempts, None
    return True, attempts, max(valid)[1:]
