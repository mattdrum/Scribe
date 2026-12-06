"""Offline single-lane waveform comparison. See docs/research/QUILL_PHY_OPTIONS.md."""
import argparse
import csv
from functools import cached_property
from math import ceil
from pathlib import Path
import sys
from time import process_time
import zlib

import numpy as np
from scipy import signal
from scipy.special import logsumexp

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "quill"))
sys.path.insert(0, str(ROOT / "quill/research/channel"))
from ldpc import IRA, decode
from watterson import PRESETS, transmit

FS = 8000
PAYLOAD = 32
INFO_BITS = 8 * (PAYLOAD + 8 + 4)  # model header, payload, CRC32
MODES = ("4FSK", "OFDM", "CSS")


class Profile:
    def __init__(self, mode, slot, *, sample_rate=FS, symbol_samples=None, cutoff=None):
        self.fs = sample_rate
        self.mode = mode
        self.n = symbol_samples or (256 if slot == 500 else 64)
        self.spacing = self.fs / self.n
        self.bps = {"4FSK": 2, "OFDM": 8, "CSS": 3}[mode]
        self.period = self.n + (self.n // 4 if mode == "OFDM" else 0)
        self.carriers = np.array([-4, -3, -2, -1, 1, 2, 3, 4])
        # A fixed linear-phase channel-shaping FIR. Retain its complete transient.
        self.fir = signal.firwin(self.n + 1, cutoff or .42 * slot, fs=self.fs, window=("kaiser", 7))

    @cached_property
    def alphabet(self):
        t = np.arange(self.n) / self.n
        if self.mode == "4FSK":
            return np.exp(2j * np.pi * np.arange(-2, 2)[:, None] * t)
        # Eight circular time shifts of one linear baseband chirp. Sweep = 8/T.
        base = np.exp(2j * np.pi * (4 * t**2 - 4 * t))
        return np.stack([np.roll(base, -k * self.n // 8) / base[k * self.n // 8]
                         for k in range(8)])

    def modulate(self, bits):
        rows = np.pad(bits, (0, -len(bits) % self.bps)).reshape(-1, self.bps)
        if self.mode == "OFDM":
            # Differential BPSK on eight tones. The first symbol is the reference.
            phase = np.vstack([np.ones(8), np.cumprod(1.0 - 2 * rows, axis=0)])
            bins = np.zeros((len(phase), self.n), complex)
            bins[:, self.carriers] = phase
            data = np.fft.ifft(bins, axis=1) * self.n / np.sqrt(8)
            return np.column_stack([data[:, -(self.n // 4):], data]).ravel()
        index = rows @ (2 ** np.arange(self.bps - 1, -1, -1))
        return self.alphabet[index].ravel()

    @cached_property
    def preamble(self):
        # Known symbols, shaped exactly as at the start of a real burst.
        rng = np.random.default_rng(37)
        return self.modulate(rng.integers(0, 2, 8 * self.bps))

    def frame(self, bits):
        raw = np.concatenate([self.preamble, self.modulate(bits)])
        wave = signal.fftconvolve(raw, self.fir)
        return wave / np.sqrt(np.mean(abs(wave)**2))

    @cached_property
    def sync_bank(self):
        template = signal.fftconvolve(self.preamble, self.fir)[:len(self.preamble)]
        # Coherent search out to half a subcarrier spacing, with at most 1/4
        # cycle between adjacent hypotheses across the integration interval.
        steps = ceil(2 * self.spacing * len(template) / self.fs)
        offsets = np.linspace(-self.spacing / 2, self.spacing / 2, 2 * steps + 1)
        t = np.arange(len(template)) / self.fs
        refs = template * np.exp(2j * np.pi * offsets[:, None] * t)
        return offsets, refs / np.linalg.norm(template)

    def acquire(self, rx, noise):
        offsets, refs = self.sync_bank
        search = rx[:len(self.preamble) + 2 * self.n]
        scores = np.stack([abs(signal.correlate(search, ref, mode="valid", method="fft"))**2
                           for ref in refs])
        i, start = np.unravel_index(scores.argmax(), scores.shape)
        # Bonferroni bound 1e-3/window for the maximum of complex AWGN
        # matched-filter powers (noise variance known to this receiver).
        return start, offsets[i], scores[i, start] > noise * np.log(scores.size / .001)

    def soft_bits(self, rx, noise, count):
        rows = rx[:self.period * (ceil(count / self.bps) + (self.mode == "OFDM"))].reshape(-1, self.period)
        if self.mode == "OFDM":
            spectrum = np.fft.fft(rows[:, -self.n:], axis=1)[:, self.carriers]
            # Scale each DFT bin to unit signal amplitude before differencing.
            tones = spectrum * (np.sqrt(8) / self.n)
            variance = noise * 8 / self.n
            return (2 * (tones[:-1].conj() * tones[1:]).real / variance).ravel()[:count]
        powers = abs(rows @ self.alphabet.conj().T / self.n)**2
        variance = noise / self.n
        # Noncoherent Rayleigh-symbol likelihood; also use this metric in AWGN.
        metric = powers / (variance * (1 + variance))
        indices = np.arange(2**self.bps)
        llr = []
        for shift in reversed(range(self.bps)):
            one = ((indices >> shift) & 1) == 1
            llr.append(logsumexp(metric[:, ~one], axis=1) - logsumexp(metric[:, one], axis=1))
        return np.column_stack(llr).ravel()[:count]


def make_bits(rng):
    message = rng.bytes(PAYLOAD + 8)
    packet = message + zlib.crc32(message).to_bytes(4, "big")
    return np.unpackbits(np.frombuffer(packet, np.uint8))


def obw99(waves):
    # Average burst periodograms on a common 1.95 Hz grid (Hann, 75% overlap).
    spectra = [signal.welch(w, FS, nperseg=1024, noverlap=768, nfft=4096,
                            detrend=False, return_onesided=False)[1] for w in waves]
    power = np.fft.fftshift(np.mean(spectra, axis=0))
    cdf = np.cumsum(power) / power.sum()
    freq = np.fft.fftshift(np.fft.fftfreq(len(power), 1 / FS))
    return np.interp([.005, .995], cdf, freq)


def run_cell(profile, code, perm, frames, snr, channel, seed, offset_bins):
    ok = locks = correct_time = 0
    seconds = 0.0
    waves = []
    preset = PRESETS["mid_moderate"] if channel == "Watterson" else None
    noise = FS / (2500 * 10**(snr / 10))
    for i in range(frames):
        data_rng, channel_rng = (np.random.default_rng(s) for s in
                                 np.random.SeedSequence([seed, i]).spawn(2))
        info = make_bits(data_rng)
        wave = profile.frame(code.encode(info)[perm])
        if i < 8:
            waves.append(wave)
        cfo = channel_rng.uniform(-offset_bins, offset_bins) * profile.spacing
        lead = channel_rng.integers(0, 2 * profile.n + 1) / FS
        rx, start, _, delays = transmit(wave, FS, snr, preset, channel_rng, f0=cfo,
                                         lead=lead, tail=3 * profile.n / FS)
        timer = process_time()
        at, hz, trigger = profile.acquire(rx, noise)
        if trigger:
            locks += 1
            correct_time += min(abs(at - start - d) for d in delays) <= profile.n // 16
            first = at + len(profile.preamble) + len(profile.fir) // 2
            body = rx[first:]
            body = body * np.exp(-2j * np.pi * hz * np.arange(len(body)) / FS)
            llr = np.empty(code.n)
            llr[perm] = profile.soft_bits(body, noise, code.n)
            hard, _, valid = decode(code.H, np.clip(llr, -25, 25), maxit=40)
            # Exact-byte oracle includes the CRC; do not credit undetected errors.
            ok += bool(valid and np.array_equal(hard[:code.k], info))
        seconds += process_time() - timer
    duration = len(wave) / FS
    lo, hi = obw99(waves)
    return (ok, locks, correct_time, round(PAYLOAD * 8 * ok / (duration * frames), 2),
            round(duration, 4), round(lo, 1), round(hi, 1), round(hi - lo, 1), round(1000 * seconds / frames, 2))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frames", type=int, default=32)
    ap.add_argument("--seed", type=int, default=401)
    ap.add_argument("--snr", type=int, nargs="+", default=[-12, -6, 0, 6])
    ap.add_argument("--offset-bins", type=float, default=.4)
    args = ap.parse_args()
    if args.frames < 1 or args.offset_bins < 0:
        ap.error("frames must be positive and offset-bins nonnegative")
    code = IRA(INFO_BITS, .5, seed=17)
    perm = np.random.default_rng(19).permutation(code.n)
    decode(code.H, np.ones(code.n), maxit=1)  # exclude JIT compilation from timing
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["mode", "slot_hz", "channel", "snr2500_db", "trials", "decoded",
                     "triggered", "timed", "goodput_bps", "frame_s", "lo_hz", "hi_hz", "obw99_hz", "rx_cpu_ms"])
    for slot in (500, 2500):
        for mode in MODES:
            profile = Profile(mode, slot)
            _ = profile.sync_bank
            for channel in ("AWGN", "Watterson"):
                for snr in args.snr:
                    result = run_cell(profile, code, perm, args.frames, snr, channel,
                                      args.seed, args.offset_bins)
                    writer.writerow([mode, slot, channel, snr, args.frames, *result])
                    sys.stdout.flush()


if __name__ == "__main__":
    main()
