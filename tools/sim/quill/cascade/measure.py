"""Estimate LO error from a saved USB audio or IQ PCM16 WAV of a known carrier."""

import argparse
import csv
from contextlib import ExitStack
from pathlib import Path
import sys
import wave

import numpy as np


class Carrier:
    def __init__(self, wav, nominal, search):
        self.wav = wav
        self.n = wav.getframerate()
        self.channels = wav.getnchannels()
        self.nominal = nominal
        if wav.getsampwidth() != 2 or self.channels not in (1, 2) or wav.getcomptype() != "NONE":
            raise ValueError("use uncompressed mono USB audio or stereo I/Q, signed PCM16 WAV")
        if not 4000 <= self.n <= 192000:
            raise ValueError("export a downconverted WAV at 4–192 ksample/s")
        if (
            search < 10
            or abs(nominal) + search >= self.n / 2
            or (self.channels == 1 and nominal <= search)
        ):
            raise ValueError("carrier search window outside usable WAV passband")
        self.window = np.hanning(self.n)
        grid = np.fft.fftfreq(self.n, 1 / self.n)
        self.bins = np.flatnonzero(abs(grid - nominal) <= search)
        self.bins = self.bins[np.argsort(grid[self.bins])]
        self.f = grid[self.bins]

    def next_second(self):
        data = self.wav.readframes(self.n)
        if len(data) != 2 * self.n * self.channels:
            return None
        v = np.frombuffer(data, "<i2").reshape(self.n, self.channels).astype(float)
        y = v[:, 0] if self.channels == 1 else v[:, 0] + 1j * v[:, 1]
        s = abs(np.fft.fft(self.window * y)[self.bins]) ** 2
        k = int(np.argmax(s))
        if not 0 < k < len(s) - 1 or not s[k]:
            return (np.nan, -np.inf, False)
        floor = max(1e-15, np.median(s))
        snr = 10 * np.log10(s[k] / floor)
        lo, mid, hi = np.log(np.maximum(1e-15, s[k - 1 : k + 2]))
        delta = (lo - hi) / (2 * (lo - 2 * mid + hi)) if 2 * mid > lo + hi else 0
        rivals = s[abs(self.f - self.f[k]) > 4]
        separated = s[k] > 4 * max(rivals, default=0)
        valid = snr >= 15 and separated and np.max(abs(v)) < 32767
        return self.f[k] + delta - self.nominal, snr, valid


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recording", type=Path)
    p.add_argument("--nominal-hz", type=float, default=1000)
    p.add_argument("--search-hz", type=float, default=240)
    p.add_argument("--reference", type=Path, help="simultaneous warmed frequency-referenced receiver")
    p.add_argument("--reference-nominal-hz", type=float, default=1000)
    p.add_argument("--min-seconds", type=int, default=1800)
    a = p.parse_args()
    if a.min_seconds <= 0:
        p.error("positive duration required")
    with ExitStack() as files:

        def load(path, nom):
            w = files.enter_context(wave.open(str(path), "rb"))
            if w.getnframes() < a.min_seconds * w.getframerate():
                p.error(f"{path} is shorter than requested")
            return Carrier(w, nom, a.search_hz)

        sig = load(a.recording, a.nominal_hz)
        ref = load(a.reference, a.reference_nominal_hz) if a.reference else None
        writer = csv.writer(sys.stdout, lineterminator="\n")
        writer.writerow(
            [
                "time_s",
                "offset_hz",
                "valid",
                "rig_tone_error_hz",
                "reference_tone_error_hz",
                "rig_peak_floor_db",
                "reference_peak_floor_db",
            ]
        )
        i = 0
        while (r := sig.next_second()) is not None:
            b = ref.next_second() if ref else (0.0, np.nan, True)
            if b is None:
                break
            good = bool(r[2] and b[2])
            # For upper sideband or positive-orientation complex IQ a high LO lowers the beat.
            writer.writerow(
                [
                    i + 0.5,
                    round(b[0] - r[0], 5) if good else "",
                    int(good),
                    round(r[0], 5),
                    round(b[0], 5) if ref else "",
                    round(r[1], 2),
                    round(b[1], 2) if ref else "",
                ]
            )
            i += 1


if __name__ == "__main__":
    main()
