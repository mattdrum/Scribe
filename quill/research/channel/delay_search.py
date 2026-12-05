"""Two-path arrival estimates from the known F4 Costas preamble."""
import numpy as np


class PreambleDelaySearch:
    def __init__(self, preamble, sample_rate, radius=20, max_delay=18):
        self.sample_rate = sample_rate
        self.offsets = np.arange(-radius, radius + 1)
        # One set of complex path gains per seven-tone (140 ms) block.
        # Trim edges so every shifted reference sample lies in the preamble.
        self.times = np.arange(len(preamble)).reshape(8, -1)[:, radius:-radius]
        templates = preamble[self.times[:, :, None] - self.offsets]
        templates /= np.linalg.norm(templates, axis=1, keepdims=True)
        self.matched = templates.conj().transpose(0, 2, 1)
        first, second = np.triu_indices(len(self.offsets), k=1)
        keep = second - first <= max_delay
        self.first, self.second = first[keep], second[keep]
        gram = self.matched @ templates
        self.cross = gram[:, self.first, self.second]
        self.det = 1 - np.abs(self.cross)**2

    def estimate(self, samples, coarse_start, carrier):
        times = coarse_start + self.times
        y = samples[times] * np.exp(-2j * np.pi * carrier * self.times / self.sample_rate)
        dots = (self.matched @ y[:, :, None])[:, :, 0]
        a, b = dots[:, self.first], dots[:, self.second]
        # Explained energy of the two-column complex least-squares fit.
        energy = (abs(a)**2 + abs(b)**2 - 2*(a.conj()*self.cross*b).real) / self.det
        best = np.argmax(energy.sum(axis=0))
        start = coarse_start + int(self.offsets[self.first[best]])
        delay = int(self.second[best] - self.first[best])
        return start, delay
