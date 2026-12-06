"""Virtual sample clock, one-shot grants and a simulated half-duplex radio."""
from dataclasses import dataclass, field

import numpy as np

from .phy import RATE


@dataclass(frozen=True)
class Grant:
    number: int
    start: int
    clear_by: int


@dataclass
class SimRadio:
    tick: int = 0
    keyup: int = RATE // 2
    tail: int = RATE // 2
    used: set[int] = field(default_factory=set)
    events: list[tuple[str, int]] = field(default_factory=list)

    def dispatch(self, samples, grant: Grant) -> int:
        """Schedule a burst and return its first sample tick, including key-up delay."""
        ticks = (self.tick, self.keyup, self.tail, grant.start, grant.clear_by)
        if any(type(tick) is not int or tick < 0 for tick in ticks):
            raise ValueError("radio timing must use nonnegative integer sample ticks")
        if not len(samples) or grant.clear_by <= grant.start:
            raise ValueError("invalid radio timing or grant")
        if grant.number in self.used:
            raise ValueError("grant already consumed")

        key = max(self.tick, grant.start)
        start = key + self.keyup
        release = start + len(samples)
        clear = release + self.tail
        if clear > grant.clear_by:
            raise ValueError("grant deadline exceeded before PTT")

        self.used.add(grant.number)
        self.events.extend((("ptt_on", key), ("waveform", start),
                            ("ptt_off", release), ("rx_ready", clear)))
        self.tick = clear
        return start

    def capture(self, samples, grant: Grant, seed: int):
        first = self.tick
        rng = np.random.default_rng(seed)
        start = self.dispatch(samples, grant)
        count = self.tick - first
        iq = .025 * (rng.standard_normal(count) + 1j * rng.standard_normal(count))
        offset = start - first
        iq[offset:offset + len(samples)] += samples
        return first, iq
