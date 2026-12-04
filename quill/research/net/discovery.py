"""Many-station no-net heartbeat discovery across one or more HF lanes."""
from collections import Counter
from dataclasses import dataclass
from zlib import crc32
import csv
import math
import random

from net_sim import percentile
from no_net import COMPACT_HEART_BYTES, HEART, UnknownCall, Heartbeat, LocalStation, token
from transport import CRC

SLOT = 30.
CODED_BITS = round(8*(HEART.size + CRC.size)/.32)
HEARTBEAT_S = 4.280 + math.ceil(CODED_BITS/56)*64/250
KEYED = HEARTBEAT_S + 1.0  # 0.5 s each key-up and tail
HORIZON = 2160.


def keyed_seconds(size):
    blocks = math.ceil(round(8*size/.32)/56)
    return 1 + 4.280 + blocks*64/250


@dataclass
class Airborne:
    start: float
    end: float
    source: int
    lane: int
    packet: bytes
    blocked: list


def simulate(seed, n, minimum, jitter, *, compact=False, lanes=1, policy="random",
             adjacent_db=28., long_calls=False):
    rng = random.Random(seed)
    nodes = [LocalStation(f"N{i}SIM" + ("/QRP" if long_calls and i%4==0 else "")) for i in range(n)]
    # Torus avoids edge stations having fewer peers simply by construction.
    positions = [(rng.random(), rng.random()) for _ in nodes]
    def link(i, j):
        dx, dy = (abs(a-b) for a,b in zip(positions[i], positions[j]))
        return 10-32*math.hypot(min(dx, 1-dx), min(dy, 1-dy))
    snr = [[link(i, j) for j in range(n)] for i in range(n)]
    possible = sum(i != j and snr[i][j] >= -8 for i in range(n) for j in range(n))
    stride = math.ceil(minimum/SLOT)+1
    slots = [rng.randrange(stride) for _ in nodes]
    launches = []
    for i, phase in enumerate(slots):
        timing = random.Random(f"heartbeat/{seed}/{i}")
        for seq, s in enumerate(range(phase, int(HORIZON/SLOT), stride)):
            call = nodes[i].call
            identity_beat = len(call)>7 and seq%4==0
            size = COMPACT_HEART_BYTES if compact and not identity_beat else HEART.size + CRC.size
            keyed = keyed_seconds(size)
            offset = timing.uniform(0, SLOT-keyed) if jitter else 0.
            lane = 0
            if lanes > 1:
                lane = (crc32(call.encode()) % lanes if policy == "hash"
                        else random.Random(f"lane/{seed}/{i}/{seq}").randrange(lanes))
            launches.append((s*SLOT+offset, i, seq, lane, keyed))

    active = []
    # Integrate adjacent-bin leakage against the available margin above the
    # isolated -8 dB threshold. Reference noise is specified in 2500 Hz;
    # the channelizer passes about 250 Hz. Same-lane collision rule is frozen.
    residual = [[10**((level-adjacent_db)/10) for level in row] for row in snr]
    allowance = [[(10**((level+8)/10)-1)/10 for level in row] for row in snr]
    first = {}
    per_station = {}
    metrics = Counter()

    def finish(burst):
        src = burst.source
        for dst in range(n):
            if dst == src or snr[src][dst] < -8:
                continue
            metrics["possible_rx"] += 1
            if burst.blocked[dst]:
                metrics["collision_rx"] += 1
                continue
            end = burst.end
            try:
                nodes[dst].hear(burst.packet, round(snr[src][dst]), end)
            except UnknownCall:
                metrics["unresolved"] += 1
                continue
            first.setdefault((src, dst), end)
            per_station.setdefault(dst, end)

    for t, i, seq, lane, keyed in sorted(launches):
        for b in sorted(active, key=lambda item: item.end):
            if b.end <= t:
                finish(b)
        active = [b for b in active if b.end > t]
        # CCA sees a keyed carrier only after a 250 ms detection/keying race.
        if any(b.lane == lane and t-b.start >= .25 and snr[b.source][i] >= -4 for b in active):
            metrics["deferred"] += 1
            continue
        last = nodes[i].direct
        report = None
        if last:
            peer = max(last, key=lambda c: last[c][0])
            when, value, _ = last[peer]
            if t-when < 900:
                report = (token(peer), value)
        hb = Heartbeat(nodes[i].call, "FN31", seq%256, i%2==0, report=report)
        packet = hb.pack_compact() if compact else hb.pack()
        assert abs(keyed_seconds(len(packet))-keyed) < 1e-9
        arriving = Airborne(t, t+keyed, i, lane, packet, [False]*n)
        for other in active:
            for dst in range(n):
                same = other.lane == lane
                other.blocked[dst] |= dst == i or (same and snr[i][dst] >= -10)
                arriving.blocked[dst] |= dst == other.source or (same and snr[other.source][dst] >= -10)
        active.append(arriving)
        if lanes > 1:
            for target in active:
                adjacent = [b.source for b in active if abs(b.lane-target.lane)==1]
                if adjacent:
                    for dst, limit in enumerate(allowance[target.source]):
                        if sum(residual[src][dst] for src in adjacent) > limit:
                            target.blocked[dst] = True
        metrics["sent"] += 1
    for b in sorted(active, key=lambda item: item.end):
        finish(b)
    result = dict(seed=seed, stations=n, minimum_s=minimum, jitter=int(jitter), horizon_s=HORIZON,
                sent=metrics["sent"], cca_deferred=metrics["deferred"], opportunities=len(launches),
                possible_rx=metrics["possible_rx"], collision_rx=metrics["collision_rx"],
                reachable_pairs=possible, discovered_pairs=len(first), stations_heard=len(per_station),
                first_peer_p50_s=percentile(list(per_station.values()), .5),
                pair_p95_s=percentile(list(first.values()), .95))
    if compact:
        result.update(lanes=lanes, lane_policy=policy, adjacent_db=adjacent_db,
                      long_calls=int(long_calls), unresolved_rx=metrics["unresolved"])
    return result


def sweep(seed, runs, output):
    with output.open("w", newline="") as stream:
        writer = None
        for n in (12, 24, 48):
            for minimum in (120, 240):
                for jitter in (False, True):
                    for s in range(seed, seed+runs):
                        row = simulate(s, n, minimum, jitter)
                        if writer is None:
                            writer = csv.DictWriter(stream, fieldnames=row, lineterminator="\n")
                            writer.writeheader()
                        writer.writerow(row)

def compact_sweep(seed, runs, output):
    with output.open("w", newline="") as stream:
        writer = None
        for n in (12,24,48):
            for minimum in (120,240):
                for lanes, policy, rejection, mixed in (
                        (1,"random",28.,False), (10,"random",28.,False),
                        (10,"hash",28.,False), (10,"random",15.,False),
                        (10,"random",28.,True)):
                    for s in range(seed,seed+runs):
                        row = simulate(s,n,minimum,True,compact=True,lanes=lanes,
                                       policy=policy,adjacent_db=rejection,long_calls=mixed)
                        if writer is None:
                            writer = csv.DictWriter(stream, fieldnames=row, lineterminator="\n")
                            writer.writeheader()
                        writer.writerow(row)
