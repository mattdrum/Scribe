"""First paired QUILL control, takeover and opaque-object traffic experiment."""
import argparse
import csv
import hashlib
import random
from collections import Counter, OrderedDict, deque
from pathlib import Path
from zlib import crc32

from net_sim import HF4, VHF, Station, contend, percentile
from transport import ACK, CRC, Inbox, Transfer

FAULT = 8
N = 12
SIZES = (48, 400, 1000)
CASES = (
    ("HF", "open", 1, 2, 2, 0, 1950),
    ("HF", "open", 4, 2, 2, 0, 1950),
    ("VHF", "open", 4, 2, 2, 0, 1400),
    ("VHF", "group", 1, 2, 2, 0, 1400),
    ("VHF", "group", 4, 2, 2, 0, 1400),
    ("VHF", "group", 4, 3, 3, 0, 1400),
    ("VHF", "group", 4, 3, 3, 5, 1400),
    ("VHF", "group", 4, 2, 2, 0, 2400),
)


def callsign_hash(call):
    return crc32(call.upper().encode("ascii"))


def join_slot(call, cycle, slots):
    salt = cycle.to_bytes(2, "big")
    return int.from_bytes(hashlib.blake2s(salt + call.encode(), digest_size=4).digest(), "big") % slots


class Authority:
    """Connected backups share a roster and hear claims in reserved rank order."""
    def __init__(self, backups, misses, absent):
        self.roster = [f"B{i}SIM" for i in range(backups)]
        self.threshold = misses
        self.absent = absent
        self.missed = dict.fromkeys(self.roster, 0)
        self.active = "PRIMARY"
        self.winner = ""
        self.epoch = 1
        self.claim = None

    def cycle(self, cycle):
        if cycle == FAULT:
            self.active = None
        if self.active is not None:
            return True, self.claim is None or cycle > self.claim + 1
        if cycle >= FAULT + self.absent:
            for call in self.roster:
                self.missed[call] += 1
            eligible = [c for c in self.roster if self.missed[c] >= self.threshold]
            if eligible:
                self.winner = min(eligible, key=lambda c: (callsign_hash(c), c))
                self.active = self.winner
                self.epoch += 1
                self.claim = cycle
        return False, False


def run(seed, case, hf_fragment=None, *, compact=False, vhf_slot_ms=4000, vhf_period_ms=18000, admission_stats=False):
    band, join, cap, backups, misses, absent, join_ms = case
    hf = band == "HF"
    profile = HF4 if hf else VHF
    period = 90000 if hf else vhf_period_ms
    cycles = 2160000 // period
    calls = [f"S{seed}X{i}" for i in range(N)]
    clients = [Station(0) for _ in calls]
    recovery = [Station(0) for _ in calls]
    # Hidden uplinks, but the common control and claim broadcasts reach the backups.
    hear = [[i == j for j in range(N)] for i in range(N)]
    bodies = [random.Random(f"body/{seed}/{i}").randbytes(SIZES[i%3]) for i in range(N)]
    senders = [Transfer(b, (1, i+1, 1), cap, compact=compact) for i,b in enumerate(bodies)]
    authority = Authority(backups, misses, absent)
    inbox = Inbox()
    join_queue, ack_queue = OrderedDict(), OrderedDict()
    rotation = deque()
    counters = Counter()
    joins, fallback = [], []
    delivered = set()
    resumed = None

    def heard(event, *keys, probability):
        tag = "/".join(map(str, (seed, event, *keys)))
        return random.Random(tag).random() < probability

    def access(label, left, right, lanes, eligible, states, history):
        rng = random.Random(f"{seed}/{cycle}/{label}")
        return contend(rng, profile, states, hear, left, right, lanes, cycle, .25, history,
                       lambda i: rng.random() < .95, eligible=eligible,
                       airtime_ms=join_ms)

    def admit(ids, listeners, now):
        for i in ids:
            join_queue.pop(i)
            if i not in rotation:
                rotation.append(i)
            if i in listeners and clients[i].joined is None:
                clients[i].joined = now

    def deliver_acks(listeners):
        records = []
        for i in list(ack_queue)[:2]:
            packet = ack_queue.pop(i)
            records.append(packet)
            if i in listeners and heard("ack", cycle, i, probability=.9):
                senders[i].apply_ack(packet)
        return sum(map(len, records))

    def grants(row_count):
        rows = []
        for _ in range(row_count):
            row = []
            for _ in range(min(len(rotation), 3 if hf else 1)):
                i = rotation.popleft()
                rotation.append(i)
                row.append(i)
            rows.append(row)
        return rows

    for cycle in range(cycles):
        start = cycle * period
        beacon, allow = authority.cycle(cycle)
        if not beacon:
            if authority.claim == cycle:
                counters["control_bytes"] += 38 + 4*backups
            counters["missed_cycles"] += 1
            if cycle >= FAULT+1:
                responders = access("fallback", start+6000, start+12000, (0,), set(range(N)), recovery, fallback)
                counters["fallback_heard"] += len(responders)
            continue
        counters["beacons"] += 1
        listeners = {i for i in range(N) if heard("beacon", cycle, i, probability=.96)}
        wide = cycle % 3 == 0
        # Four-byte experimental extension: ACK count, cohort count, join-round salt.
        base = 38 + 4*backups
        beacon_bytes = base + deliver_acks(listeners)
        if not allow:
            counters["control_bytes"] += beacon_bytes
            continue
        if cycle > FAULT and resumed is None:
            resumed = cycle
        if hf:
            admissions = list(join_queue)[:2]
            admit(admissions, listeners, start+14000)
            slot = {None: 20000, "normal": 21000, "flutter": 56000}[hf_fragment]
            if compact:
                slot = {"normal": 20000, "flutter": 52000}[hf_fragment]
            available = period-14000-1000-(20000 if wide else 0)
            rows = grants(min(2, available//slot))
            beacon_bytes += 6*len(admissions) + 8*sum(map(len, rows))
            left = start+14000
            if wide:
                got = access("wide", left, left+20000, tuple(range(4)), listeners, clients, joins)
                join_queue.update((i, None) for i in sorted(got))
                left += 20000
            got = access("narrow", left, start+period-1000, (0,), set(range(N)), clients, joins)
            join_queue.update((i, None) for i in sorted(got))
            data_start = left
            grant_listeners = listeners
            control_budget = 14000
        else:
            left = start+1800
            slots = 2 if wide else 1
            eligible = listeners
            if join == "group":
                eligible = {i for i in listeners if callsign_hash(calls[i]) % 4 == cycle % 4}
                for j in range(slots):
                    candidates = {i for i in eligible if join_slot(calls[i], cycle, slots) == j}
                    got = access(f"slot{j}", left+vhf_slot_ms*j, left+vhf_slot_ms*(j+1), (0,), candidates, clients, joins)
                    join_queue.update((i, None) for i in sorted(got))
            else:
                got = access("open", left, left+slots*vhf_slot_ms, (0,), eligible, clients, joins)
                join_queue.update((i, None) for i in sorted(got))
            schedule_rx = {i for i in listeners if heard("schedule", cycle, i, probability=.96)}
            admissions = list(join_queue)[:2]
            data_start = left+vhf_slot_ms*slots+2000
            admit(admissions, schedule_rx, data_start)
            rows = grants(1)
            schedule = base + 6*len(admissions) + 8*sum(map(len, rows))
            assert profile.air(schedule, profile.control_Bps) + 300 <= 2000
            counters["control_bytes"] += schedule
            grant_listeners = schedule_rx
            slot = start+period-500-data_start
            control_budget = 1800
        assert profile.air(beacon_bytes, profile.control_Bps) + (200 if hf else 300) <= control_budget
        counters["control_bytes"] += beacon_bytes
        for row_id, row in enumerate(rows):
            assert len(set(row)) == len(row) and data_start+(row_id+1)*slot <= start+period
            for i in row:
                sender = senders[i]
                index = sender.next_index()
                if clients[i].joined is None or i not in grant_listeners or index is None:
                    continue
                packet = sender.frames[index]
                keyed_ms = (2200 if hf else 1400) + 1000*len(packet)/profile.data_Bps
                if hf_fragment:
                    keyed_ms = 1000 + {"normal": 19640, "flutter": 54624}[hf_fragment]
                if compact:
                    keyed_ms = 1000 + {"normal": 18616, "flutter": 50624}[hf_fragment]
                assert keyed_ms <= slot
                sender.tries[index] += 1
                attempt = sender.tries[index]
                counters["data_tx"] += 1
                counters["retries"] += attempt > 1
                counters["data_bytes"] += len(packet)
                if not heard("data", i, index, attempt, probability=.85):
                    continue
                ack, body = inbox.accept(packet, binding=(1, i+1) if compact else None)
                ack_queue[i] = ack
                if body is not None:
                    assert body == bodies[i] and i not in delivered
                    delivered.add(i)
    results = dict(seed=seed, band=band, join=join, cap=cap, backups=backups, misses=misses,
                absent=absent, join_ms=join_ms, cycles=cycles, stations=N, joined=sum(s.joined is not None for s in clients),
                join_p95_s=percentile([s.joined/1000 for s in clients if s.joined is not None], .95),
                objects=len(delivered), confirmed=sum(s.confirmed for s in senders),
                unique_bytes=sum(len(bodies[i]) for i in delivered), data_tx=counters["data_tx"],
                retries=counters["retries"], data_bytes=counters["data_bytes"], control_bytes=counters["control_bytes"],
                join_attempts=len(joins), join_overlaps=sum(joins), recovery_attempts=len(fallback),
                recovery_overlaps=sum(fallback), recovery_heard=counters["fallback_heard"],
                beacons=counters["beacons"], claim_cycle=authority.claim, elected=authority.winner,
                generation=authority.epoch, resume_cycle=resumed,
                grant_gap_s=(resumed-(FAULT-1))*period/1000)

    if admission_stats:
        for minutes in (5,10,20,36):
            results[f"joined_{minutes}m"] = sum(s.joined is not None and s.joined<=minutes*60000 for s in clients)
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=4100)
    p.add_argument("--runs", type=int, default=24)
    p.add_argument("--mode", choices=("net", "hf250", "no-net", "lanes", "hf250-compact"), default="net")
    p.add_argument("--output", type=Path)
    p.add_argument("--legacy-vhf", action="store_true", help="replay the archived 3 s / 15 s VHF sweep")
    a = p.parse_args()
    if a.runs < 1:
        p.error("runs must be positive")
    if a.output is None:
        a.output = Path("results") / {"net": "traffic.csv" if a.legacy_vhf else "traffic_vhf18.csv", "hf250": "hf250.csv", "no-net": "discovery.csv", "lanes": "lanes.csv", "hf250-compact": "hf250_compact.csv"}[a.mode]
    if a.mode in ("no-net", "lanes"):
        from discovery import compact_sweep, sweep
        simulate = compact_sweep if a.mode == "lanes" else sweep
        simulate(a.seed, a.runs, a.output)
        raise SystemExit(0)
    with a.output.open("w", newline="") as stream:
        writer = None
        configs = [(case, None) for case in CASES] if a.mode == "net" else [
            (CASES[1], profile) for profile in ("normal", "flutter")]
        for case, profile in configs:
            for seed in range(a.seed, a.seed+a.runs):
                timing = dict(vhf_slot_ms=3000, vhf_period_ms=15000) if a.legacy_vhf else {}
                row = run(seed, case, profile, compact=a.mode=="hf250-compact", **timing)
                if profile:
                    row["hf_fragment"] = profile
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
