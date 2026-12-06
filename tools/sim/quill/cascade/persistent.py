"""M2 object clocks with fixed station oscillators for the lifetime of each object."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import subprocess
import sys

from rig_trials import FS, PROFILES, errors, np, packet_for, synthesize
from cost import block
from watterson import fading

POLICIES = ("stock", "marker", "dd", "cascade")
SIZES = (200, 500, 2048)
SLOT = 25.688


class TransferClock:
    """One M2 receipt timeline. A first part needs confirmation before the next part."""

    def __init__(self, size):
        self.remaining = (size + 111) // 112
        self.done = None
        self.next_part()

    def next_part(self):
        self.count = min(16, self.remaining)
        self.tries = [0] * self.count
        self.seen = self.confirmed = 0

    def slot(self, data, ack, start):
        eligible = [i for i, n in enumerate(self.tries) if n < 4 and not self.confirmed & (1 << i)]
        if not eligible:
            self.done = -1.0
            return
        i = min(eligible, key=self.tries.__getitem__)
        self.tries[i] += 1
        if not data:
            return
        self.seen |= 1 << i
        if ack:
            self.confirmed = self.seen
        mask = (1 << self.count) - 1
        if self.seen == mask and self.remaining == self.count:
            self.done = start + 18.616
        elif self.confirmed == mask:
            self.remaining -= self.count
            self.next_part()


def outcome(proc, iq, p):
    proc.stdin.write(block(iq, p))
    proc.stdin.flush()
    line = proc.stdout.readline().decode()
    if not line:
        raise RuntimeError("native replay exited")
    stage, _, _, _, raw = line.strip().split(",")
    if raw and bytes.fromhex(raw) != p:
        raise ValueError("incorrect CRC-valid frame")
    return stage


def bank(proc, dd_proc, iq, p):
    s = outcome(proc, iq, p)
    dd = outcome(dd_proc, iq, p) if s == "Marker" else s
    return dict(
        stock=s == "Stock",
        marker=s in ("Stock", "Marker"),
        dd=dd in ("Stock", "Tracking"),
        cascade=s in ("Stock", "Marker", "Tracking"),
    )


def channel(wave, profile, rig, seed, reverse, slot):
    rng = np.random.default_rng(seed)
    lead = int(rng.integers(1600, 2401))
    n = lead + len(wave) + FS // 2
    t = (np.arange(n) - lead) / FS
    f = errors(t, profile, np.random.default_rng(rig), reverse, slot)
    y = np.pad(wave, (lead, FS // 2))
    if profile.endswith("_path"):
        delayed = np.r_[np.zeros(2), y[:-2]]
        y = (y * fading(n, FS, 0.5, rng) + delayed * fading(n, FS, 0.5, rng)) / np.sqrt(2)
    sig = y * np.exp(2j * np.pi / FS * np.cumsum(f))
    noise = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    return sig, noise


def one(task):
    binary, name, i = task
    payload, rig, link = np.random.SeedSequence([735129, i]).spawn(3)
    rng = np.random.default_rng(payload)
    packets = [packet_for(m, rng) for m in ("HF250", "ack15")]
    waves = [synthesize(m, p) for m, p in zip(("HF250", "ack15"), packets)]
    clocks = {
        (db, policy, size): TransferClock(size)
        for db in (-6, 6)
        for policy in POLICIES
        for size in SIZES
    }
    with (
        subprocess.Popen(
            [binary, "-", "cascade"], stdin=subprocess.PIPE, stdout=subprocess.PIPE
        ) as proc,
        subprocess.Popen([binary, "-", "dd"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as dd,
    ):
        try:
            for tick, seeds in enumerate(link.spawn(77)):
                if all(x.done is not None for x in clocks.values()):
                    break
                start = tick * SLOT
                fw, rv = seeds.spawn(2)
                links = [
                    channel(waves[k], name, rig, s, bool(k), start + (19.116 if k else 0.0))
                    for k, s in enumerate((fw, rv))
                ]
                for db in (-6, 6):
                    live = {k: x for k, x in clocks.items() if k[0] == db and x.done is None}
                    if not live:
                        continue
                    scale = np.sqrt(FS / (2500 * 10 ** (db / 10)))
                    sig, n = links[0]
                    data = bank(proc, dd, sig + scale * n, packets[0])
                    ack = dict.fromkeys(POLICIES, False)
                    if any(data[p] for _, p, _ in live):
                        sig, n = links[1]
                        ack = bank(proc, dd, sig + scale * n, packets[1])
                    for (_, p, _), x in live.items():
                        x.slot(data[p], ack[p], start)
        finally:
            proc.stdin.close()
            dd.stdin.close()
    assert all(x.done is not None for x in clocks.values())
    return [
        (name, i, db, p, size, int(x.done >= 0), round(x.done, 3)) for (db, p, size), x in clocks.items()
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("profile", choices=PROFILES)
    p.add_argument("--draws", type=int, default=256)
    p.add_argument("--jobs", type=int, default=4)
    a = p.parse_args()
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("profile draw db policy bytes delivered rx_s".split())
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(one, ((a.binary.resolve(), a.profile, i) for i in range(a.draws))):
            w.writerows(rows)
            sys.stdout.flush()
