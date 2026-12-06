"""M2 object clocks with fixed station oscillators for the lifetime of each object."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import sys
from pathlib import Path

from profiles import RF_HZ, interpolate_curve, load_curve

from rig_trials import FS, PROFILES, errors, np, packet_for, synthesize
from quill.modem.hf250 import PeerCarrier, receive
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


def bank(iq, packet):
    out = receive(iq, len(packet))
    tracking = receive(iq, len(packet), policy="dd") if out.stage == "marker" else out
    if any(r.raw is not None and r.raw != packet for r in (out, tracking)):
        raise ValueError("incorrect CRC-valid frame")
    return dict(
        stock=out.stage == "stock",
        marker=out.stage in ("stock", "marker"),
        dd=tracking.raw is not None,
        cascade=out.raw is not None,
    )


def channel(wave, profile, rig, seed, reverse, slot, rf_hz=RF_HZ, traces=None, *, reverse_total=False):
    rng = np.random.default_rng(seed)
    lead = int(rng.integers(1600, 2401))
    n = lead + len(wave) + FS // 2
    t = (np.arange(n) - lead) / FS
    if traces is None:
        f = errors(t, profile, np.random.default_rng(rig), reverse, slot, rf_hz, reverse_total=reverse_total)
    else:
        tx, rx, origin = traces
        times = origin + slot + t
        f = interpolate_curve(tx, times) - interpolate_curve(rx, times)
        if reverse:
            f = -f
    y = np.pad(wave, (lead, FS // 2))
    if profile.endswith("_path"):
        delayed = np.r_[np.zeros(2), y[:-2]]
        y = (y * fading(n, FS, 0.5, rng) + delayed * fading(n, FS, 0.5, rng)) / np.sqrt(2)
    sig = y * np.exp(2j * np.pi / FS * np.cumsum(f))
    noise = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / np.sqrt(2)
    return sig, noise


def one(task):
    name, i, rf_hz, traces, compare, *evaluation = task
    seed_bank, prior = evaluation if evaluation else (735129, None)
    payload, rig, link = np.random.SeedSequence([seed_bank, i]).spawn(3)
    rng = np.random.default_rng(payload)
    packets = [packet_for(m, rng) for m in ("HF250", "ack15")]
    waves = [synthesize(m, p) for m, p in zip(("HF250", "ack15"), packets)]
    if compare:
        return compare_pairs(name, i, rf_hz, traces, rig, link, packets, waves, prior)
    clocks = {
        (db, policy, size): TransferClock(size)
        for db in (-6, 6)
        for policy in POLICIES
        for size in SIZES
    }
    for tick, seeds in enumerate(link.spawn(77)):
        if all(x.done is not None for x in clocks.values()):
            break
        start = tick * SLOT
        fw, rv = seeds.spawn(2)
        links = [
            channel(waves[k], name, rig, s, bool(k), start + (19.116 if k else 0.0), rf_hz, traces)
            for k, s in enumerate((fw, rv))
        ]
        for db in (-6, 6):
            live = {k: x for k, x in clocks.items() if k[0] == db and x.done is None}
            if not live:
                continue
            scale = np.sqrt(FS / (2500 * 10 ** (db / 10)))
            sig, n = links[0]
            data = bank(sig + scale * n, packets[0])
            ack = dict.fromkeys(POLICIES, False)
            if any(data[p] for _, p, _ in live):
                sig, n = links[1]
                ack = bank(sig + scale * n, packets[1])
            for (_, p, _), x in live.items():
                x.slot(data[p], ack[p], start)
    assert all(x.done is not None for x in clocks.values())
    return [
        (name, i, db, p, size, int(x.done >= 0), round(x.done, 3)) for (db, p, size), x in clocks.items()
    ]


PAIR_FIELDS = ("profile rf_mhz draw db policy bytes delivered rx_s ideal_ack_s "
               "data_sent data_ok ack_sent ack_ok first_data first_ack").split()


def compare_pairs(name, draw, rf_hz, traces, rig, link, packets, waves, prior=None):
    # Each receiver owns its history. The reverse endpoint learns only from ACK IQ.
    endpoints = {(db, k): PeerCarrier() for db in (-6, 6) for k in range(2)}
    previous = {(db, k): prior.PeerCarrier() for db in (-6, 6) for k in range(2)} if prior else {}
    policies = ("prior", "peer") if prior else ("fixed", "peer")
    clocks = {(db, policy, size, ideal): TransferClock(size)
              for db in (-6, 6) for policy in policies
              for size in SIZES for ideal in (False, True)}
    counters = {key: [0, 0, 0, 0] for key in clocks if not key[-1]}
    first = {}
    for tick, seed in enumerate(link.spawn(77)):
        live = {}
        for key, clock in clocks.items():
            if clock.done is None:
                if any(n < 4 and not clock.confirmed & (1 << i) for i, n in enumerate(clock.tries)):
                    live[key] = clock
                else:
                    clock.done = -1.0
        if not live:
            break
        start = tick * SLOT
        signals = [channel(waves[k], name, rig, sub, bool(k), start + 19.116*k, rf_hz, traces, reverse_total=True)
                   for k, sub in enumerate(seed.spawn(2))]
        for db in (-6, 6):
            iq = [sig + noise * np.sqrt(FS / (2500 * 10 ** (db / 10))) for sig, noise in signals]
            for policy in policies:
                active = [(key, clock) for key, clock in live.items() if key[:2] == (db, policy)]
                if not active:
                    continue
                exact = []
                for k in range(2):
                    diagnostic = k == 1 and not exact[0]
                    if diagnostic and tick != 0:
                        break
                    decoder = prior.receive if policy == "prior" else receive
                    peer = endpoints[db, k] if policy == "peer" else previous.get((db, k))
                    if diagnostic and peer is not None:
                        # Measure the first ACK unconditionally, without teaching the live
                        # endpoint from an ACK that the failed DATA would never elicit.
                        peer = type(peer)()
                    result = decoder(iq[k], len(packets[k]), peer=peer,
                                     time_s=start + 19.116*k)
                    if result.raw is not None and result.raw != packets[k]:
                        raise ValueError("wrong CRC-accepted packet")
                    exact.append(result.raw is not None)
                    if tick == 0:
                        first[db, policy, k] = int(exact[-1])
                data, ack = exact[0], exact[0] and exact[1]
                for key, clock in active:
                    if not key[-1]:
                        counts = counters[key]
                        for k, inc in enumerate((1, data, data, ack)):
                            counts[k] += inc
                    clock.slot(data, data if key[-1] else ack, start)
    assert all(clock.done is not None for clock in clocks.values())
    return [(name, rf_hz / 1e6, draw, db, policy, size,
             int(clocks[key].done >= 0), round(clocks[key].done, 3),
             round(clocks[db, policy, size, True].done, 3), *counts,
             first[db, policy, 0], first.get((db, policy, 1), ""))
            for key, counts in counters.items() for db, policy, size, _ in (key,)]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile", choices=(*PROFILES, "measured"))
    p.add_argument("--draws", type=int, default=256)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--first-draw", type=int, default=0)
    p.add_argument("--rf-mhz", type=float, default=10)
    p.add_argument("--tx-curve", type=Path)
    p.add_argument("--rx-curve", type=Path)
    p.add_argument("--start-s", type=float, default=65)
    p.add_argument("--compare-peer", action="store_true")
    a = p.parse_args()
    if bool(a.tx_curve) != bool(a.rx_curve) or (a.profile == "measured") != bool(a.tx_curve):
        p.error("measured replay requires profile measured and both station curves")
    if not np.isfinite(a.rf_mhz) or a.rf_mhz <= 0 or min(a.draws, a.jobs) < 1 or a.first_draw < 0:
        p.error("invalid frequency, draw range or worker count")
    traces = (load_curve(a.tx_curve), load_curve(a.rx_curve), a.start_s) if a.tx_curve else None
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(PAIR_FIELDS if a.compare_peer else "profile draw db policy bytes delivered rx_s".split())
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(one, ((a.profile, i, a.rf_mhz * 1e6, traces, a.compare_peer)
                                  for i in range(a.first_draw, a.first_draw + a.draws))):
            w.writerows(rows)
            sys.stdout.flush()
