"""Many-station heartbeat traffic on one no-net HF channel."""
from collections import Counter
import csv
import math
import random

from net_sim import percentile
from no_net import HEART, Heartbeat, LocalStation, token
from transport import CRC

SLOT = 30.
CODED_BITS = round(8*(HEART.size + CRC.size)/.32)
HEARTBEAT_S = 4.280 + math.ceil(CODED_BITS/56)*64/250
KEYED = HEARTBEAT_S + 1.0  # 0.5 s each key-up and tail
HORIZON = 2160.


def simulate(seed, n, minimum, jitter):
    rng = random.Random(seed)
    nodes = [LocalStation(f"N{i}SIM") for i in range(n)]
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
            offset = timing.uniform(0, SLOT-KEYED) if jitter else 0.
            launches.append((s*SLOT+offset, i, seq))

    active = []  # start, station, packet, list of receiver-specific blockers
    first = {}
    per_station = {}
    metrics = Counter()

    def finish(burst):
        at, src, packet, blocked = burst
        for dst in range(n):
            if dst == src or snr[src][dst] < -8:
                continue
            metrics["possible_rx"] += 1
            if blocked[dst]:
                metrics["collision_rx"] += 1
                continue
            end = at+KEYED
            nodes[dst].hear(packet, round(snr[src][dst]), end)
            first.setdefault((src, dst), end)
            per_station.setdefault(dst, end)

    for t, i, seq in sorted(launches):
        for b in active:
            if b[0]+KEYED <= t:
                finish(b)
        active = [b for b in active if b[0]+KEYED > t]
        # CCA sees a keyed carrier only after a 250 ms detection/keying race.
        if any(t-b[0] >= .25 and snr[b[1]][i] >= -4 for b in active):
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
        packet = hb.pack()
        blockers = [False]*n
        for _, other, _, old in active:
            for dst in range(n):
                old[dst] |= dst == i or snr[i][dst] >= -10
                blockers[dst] |= dst == other or snr[other][dst] >= -10
        active.append((t, i, packet, blockers))
        metrics["sent"] += 1
    for b in active:
        finish(b)
    return dict(seed=seed, stations=n, minimum_s=minimum, jitter=int(jitter), horizon_s=HORIZON,
                sent=metrics["sent"], cca_deferred=metrics["deferred"], opportunities=len(launches),
                possible_rx=metrics["possible_rx"], collision_rx=metrics["collision_rx"],
                reachable_pairs=possible, discovered_pairs=len(first), stations_heard=len(per_station),
                first_peer_p50_s=percentile(list(per_station.values()), .5),
                pair_p95_s=percentile(list(first.values()), .95))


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
