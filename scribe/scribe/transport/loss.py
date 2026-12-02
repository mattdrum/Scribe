"""Packet-loss channels: i.i.d. random loss and Gilbert-Elliott burst loss (two-state Markov, bad state drops all)."""
from __future__ import annotations
import random


class Channel:
    """kind 'random': each packet lost with probability p.
    kind 'burst': Gilbert model. Good state loses nothing, bad state loses everything. Mean burst length `burst`
    packets; the stationary bad-state probability is p, so the long-run loss rate is p."""

    def __init__(self, kind: str, p: float, rng: random.Random, burst: float = 3.0):
        assert kind in ("random", "burst")
        self.kind, self.p, self.rng, self.burst = kind, p, rng, burst
        if kind == "burst" and 0 < p < 1:
            self.p_bg = 1.0 / burst
            self.p_gb = (p / (1 - p)) * self.p_bg
            if self.p_gb > 1:
                raise ValueError("loss rate too high for this burst length")
        self.new_epoch()

    def new_epoch(self):
        """Time has passed (a repair round): forget the burst state, resample from the stationary distribution."""
        self.bad = self.rng.random() < self.p

    def lost(self) -> bool:
        if self.kind == "random" or self.p in (0.0, 1.0):
            return self.rng.random() < self.p
        r = self.rng.random()
        self.bad = (r >= self.p_bg) if self.bad else (r < self.p_gb)
        return self.bad


class TimeChannel:
    """Loss as a function of transmit time, for the discrete-event simulation. 'random': each packet lost with
    probability p. 'burst': continuous-time Gilbert channel, bad periods last `mean_bad_s` seconds on average (an
    interference or fading event), long-run bad fraction p. Packets spaced much further apart than mean_bad_s are
    therefore almost independent, which is what duty-cycle pacing does to a real burst."""

    def __init__(self, kind: str, p: float, rng: random.Random, mean_bad_s: float = 10.0):
        self.kind, self.p, self.rng, self.mean_bad = kind, p, rng, mean_bad_s
        self.t = None
        self.bad = rng.random() < p

    def lost_at(self, t: float) -> bool:
        if self.kind == "random" or self.p in (0.0, 1.0):
            return self.rng.random() < self.p
        if self.t is not None and t > self.t:
            import math
            rate = 1.0 / ((1.0 - self.p) * self.mean_bad)
            pb = self.p + ((1.0 if self.bad else 0.0) - self.p) * math.exp(-rate * (t - self.t))
            self.bad = self.rng.random() < pb
        elif self.t is None:
            pass
        self.t = t if self.t is None else max(self.t, t)
        return self.bad
