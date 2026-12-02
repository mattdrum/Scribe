"""Store-and-forward simulation over a lossy, moving multi-hop mesh (SPEC 28.8).

Three behaviours are compared on the same mesh, the same messages and the same loss draws:

  flood      every received copy is rebroadcast while hops < TTL (what happens with no message ID at all)
  dedupe     rebroadcast only the first copy of each ID (the seen set), hops < TTL
  s&f        dedupe + HAVE exchange (Bloom) + FETCH of missing parents + a byte-budgeted cache

Everything is deterministic for a seed. Bytes on air count each transmission once (a broadcast reaches every
neighbour), at PARTS packet granularity: single packet = size + 3, parted message = k x (payload + 7), RELAY
envelope +2 per packet (s&f only), HAVE and FETCH as encoded in wire.py.

    python -m scribe.transport.sfsim --out samples/refs/sfsim
"""
from __future__ import annotations

import argparse
import json
import math
import random
from dataclasses import dataclass, field

from . import storefwd as S
from . import wire

MTU = 225
PART_OVH, SINGLE_OVH, RELAY_OVH = 7, 3, 2


def packets(size: int, relay: bool):
    """(k data shards, r parity shards, bytes on air) for one transmission of a message of `size` bytes."""
    ovh = RELAY_OVH if relay else 0
    if size + SINGLE_OVH + ovh <= MTU:
        return 1, 0, size + SINGLE_OVH + ovh
    pay = MTU - PART_OVH - ovh
    k = math.ceil(size / pay)
    r = max(1, math.ceil(0.25 * k))
    return k, r, (k + r) * (pay + PART_OVH + ovh)


def p_msg(k: int, r: int, p: float) -> float:
    """P(at least k of k+r packets arrive), independent loss p per packet."""
    n = k + r
    return sum(math.comb(n, j) * (1 - p) ** j * p ** (n - j) for j in range(k, n + 1))


@dataclass
class Msg:
    idx: int
    id: bytes
    size: int
    t0: int
    origin: int
    parent: int | None = None          # index of the parent message
    rel: int = 0


@dataclass
class Node:
    i: int
    x: float
    y: float
    tx: float
    ty: float
    speed: float
    cache: S.Cache
    held: dict = field(default_factory=dict)         # msg idx -> hops   (every message ever received)
    queue: list = field(default_factory=list)        # [msg idx, hops] waiting to be transmitted
    first: dict = field(default_factory=dict)        # msg idx -> step first received
    dup_rx: int = 0
    last_have_sig: object = None
    last_have_t: int = -99
    fetch_state: dict = field(default_factory=dict)   # wanted id -> (attempts, next step allowed)


def make_messages(n_msgs, rng, spread_steps, n_nodes):
    sizes = [90, 130, 180, 260, 420, 700, 1100]
    wts = [3, 4, 4, 3, 3, 2, 1]
    out = []
    for i in range(n_msgs):
        sz = rng.choices(sizes, wts)[0]
        t0 = int(i * spread_steps / n_msgs + rng.random() * 3)
        parent, rel = None, 0
        if i > 3 and rng.random() < 0.45:
            parent = rng.randrange(max(0, i - 12), i)
            rel = rng.choice([0, 0, 2, 3])
            sz = rng.choice([90, 130, 180, 260])       # replies, annotations and corrections are small
        idb = rng.randbytes(8)
        out.append(Msg(i, idb, sz, t0, rng.randrange(n_nodes), parent, rel))
    return out


def run(mode: str, seed: int = 1, n_nodes: int = 36, area: float = 12.0, rng_km: float = 2.2, steps: int = 480,
        n_msgs: int = 40, ttl: int = 6, budget: int = 1200, cache_bytes: int = 1 << 30, policy: str = "thread",
        sync_every: int = 6, bloom_bytes: int = 48, series: bool = False):
    rng = random.Random(seed)
    msgs = make_messages(n_msgs, rng, steps // 2, n_nodes)
    nodes = []
    for i in range(n_nodes):
        x, y = rng.uniform(0, area), rng.uniform(0, area)
        nodes.append(Node(i, x, y, rng.uniform(0, area), rng.uniform(0, area), rng.uniform(0.04, 0.22),
                          S.Cache(cache_bytes, policy)))
    relay = mode == "s&f"
    chan = random.Random(seed * 7919 + 1)               # the same loss draws for every mode
    tot = dict(tx_msgs=0, tx_bytes=0, ctl_bytes=0, ctl_pkts=0, dup=0, fetch=0)
    curve = []
    byid = {m.id[:4]: m for m in msgs}

    def entry(m):
        par = ((m.rel, msgs[m.parent].id[:4]),) if m.parent is not None else ()
        return S.Entry(m.id, m.size, parents=par)

    def deliver(nd, m, hops, t, mode_dup):
        """A copy of message m reached node nd."""
        if m.idx in nd.held:
            nd.dup_rx += 1
            tot["dup"] += 1
            if mode == "flood" and hops < ttl:           # no ID, no memory: rebroadcast again
                if not any(q[0] == m.idx for q in nd.queue):
                    nd.queue.append([m.idx, hops])
            return
        nd.held[m.idx] = hops
        nd.first[m.idx] = t
        if mode == "flood":
            nd.cache.offer(entry(m), t)
        else:
            nd.cache.offer(entry(m), t)
        if hops < ttl:
            nd.queue.append([m.idx, hops])

    for t in range(steps):
        # --- movement
        for nd in nodes:
            dx, dy = nd.tx - nd.x, nd.ty - nd.y
            d = math.hypot(dx, dy)
            if d < nd.speed:
                nd.x, nd.y = nd.tx, nd.ty
                nd.tx, nd.ty = rng.uniform(0, area), rng.uniform(0, area)
            else:
                nd.x += dx / d * nd.speed
                nd.y += dy / d * nd.speed
        # --- neighbours and per-packet loss
        nbr = {nd.i: [] for nd in nodes}
        for a in nodes:
            for b in nodes:
                if a.i < b.i:
                    d = math.hypot(a.x - b.x, a.y - b.y)
                    if d <= rng_km:
                        p = 0.05 + 0.55 * (d / rng_km) ** 3
                        nbr[a.i].append((b, p)); nbr[b.i].append((a, p))
        # --- injection
        for m in msgs:
            if m.t0 == t:
                o = nodes[m.origin]
                if m.parent is not None and m.parent not in o.held:
                    # a reply is written by someone who has seen the parent: give the origin the parent
                    o.held[m.parent] = 0
                    o.first.setdefault(m.parent, t)
                    o.cache.offer(entry(msgs[m.parent]), t)
                o.held[m.idx] = 0
                o.first[m.idx] = t
                o.cache.offer(entry(m), t)
                o.queue.append([m.idx, 0])
        # --- sync: HAVE broadcasts and FETCH
        order = list(nodes)
        rng.shuffle(order)
        extra = {nd.i: [] for nd in nodes}                # pushes triggered this step: (msg idx, hops)
        if mode == "s&f":
            for nd in order:
                if (t + nd.i) % sync_every == 0 and nbr[nd.i]:
                    sig = (len(nd.cache.entries), frozenset(o.i for o, _ in nbr[nd.i]))
                    if sig != nd.last_have_sig or t - nd.last_have_t >= 30:       # quiet when nothing changed
                        nd.last_have_sig, nd.last_have_t = sig, t
                        h = S.make_have(nd.cache, bloom_bytes, seed=t % 8)
                        pb = len(wire.encode_have(h)) + RELAY_OVH
                        tot["ctl_bytes"] += pb; tot["ctl_pkts"] += 1
                        for other, p in nbr[nd.i]:
                            if chan.random() < 1 - p:
                                for e in S.to_push(other.cache, h, limit=2):
                                    mi = byid[e.key()].idx
                                    if nd.held.get(mi) is None:
                                        extra[other.i].append((mi, nd.i))
                due = []
                for w_ in nd.cache.missing_parents():
                    att, nxt = nd.fetch_state.get(w_, (0, 0))
                    if t >= nxt:
                        due.append((w_, att))
                if due and nbr[nd.i]:
                    for w_, att in due[:4]:
                        nd.fetch_state[w_] = (att + 1, t + min(60, 3 * 2 ** att))      # exponential back-off
                    f = wire.Fetch(tuple(w_ for w_, _ in due[:4]))
                    tot["ctl_bytes"] += len(wire.encode_fetch(f)) + RELAY_OVH; tot["ctl_pkts"] += 1; tot["fetch"] += 1
                    for other, p in nbr[nd.i]:
                        if chan.random() < 1 - p:
                            for e in S.answer_fetch(other.cache, f, limit=2):
                                extra[other.i].append((byid[e.key()].idx, nd.i))
        # --- transmissions (byte budget per node per step)
        for nd in order:
            budget_left = budget
            pushes = [(mi, "push", target) for mi, target in extra[nd.i]]
            work = [(q[0], "flood", None) for q in nd.queue] + pushes
            if not work:
                continue
            nd.queue = []
            done = set()
            for mi, kind, target in work:
                if (mi, kind, target) in done:
                    continue
                done.add((mi, kind, target))
                m = msgs[mi]
                if mi not in nd.held:
                    continue
                k, r, nbytes = packets(m.size, relay)
                if nbytes > budget_left:
                    if kind == "flood":
                        nd.queue.append([mi, nd.held[mi]])          # wait for next step
                    continue
                budget_left -= nbytes
                tot["tx_msgs"] += 1; tot["tx_bytes"] += nbytes
                hops = nd.held[mi] + 1
                for other, p in nbr[nd.i]:
                    if kind == "push" and other.i != target:
                        continue
                    if chan.random() < p_msg(k, r, p):
                        deliver(other, m, hops, t, False)
        if series:
            got = sum(1 for nd in nodes for m in msgs if m.t0 <= t and m.idx in nd.held)
            possible = sum(1 for m in msgs if m.t0 <= t) * n_nodes
            curve.append(got / possible if possible else 0.0)
    # --- results
    arr = 0
    ever = 0
    orphans = held_children = 0
    lat = []
    for nd in nodes:
        for m in msgs:
            if m.idx in nd.held:
                ever += 1
                lat.append(nd.first[m.idx] - m.t0)
            if m.id[:4] in nd.cache.entries:
                arr += 1
                if m.parent is not None:
                    held_children += 1
                    if msgs[m.parent].id[:4] not in nd.cache.entries:
                        orphans += 1
    n_pairs = len(msgs) * n_nodes
    res = dict(mode=mode, delivered=ever / n_pairs, held=arr / n_pairs,
               tx_bytes=tot["tx_bytes"], ctl_bytes=tot["ctl_bytes"], total_bytes=tot["tx_bytes"] + tot["ctl_bytes"],
               tx_msgs=tot["tx_msgs"], dup_rx=tot["dup"], dup_per_delivery=tot["dup"] / max(1, ever),
               bytes_per_delivery=(tot["tx_bytes"] + tot["ctl_bytes"]) / max(1, ever),
               orphan_frac=orphans / held_children if held_children else 0.0,
               median_latency_min=sorted(lat)[len(lat) // 2] if lat else None, fetches=tot["fetch"])
    if series:
        res["curve"] = curve
    return res


def sweep(seeds=range(1, 9), **kw):
    out = {}
    for mode in ("flood", "dedupe", "s&f"):
        rs = [run(mode, seed=s, **kw) for s in seeds]
        out[mode] = {k: sum(r[k] for r in rs) / len(rs) for k in rs[0] if isinstance(rs[0][k], (int, float)) and k != "curve"}
    return out


def cache_sweep(sizes=(1000, 2000, 4000, 8000, 16000, 1 << 30), seeds=range(1, 7)):
    out = {}
    for pol in ("fifo", "thread"):
        out[pol] = {}
        for sz in sizes:
            rs = [run("s&f", seed=s, cache_bytes=sz, policy=pol) for s in seeds]
            out[pol][sz] = dict(held=sum(r["held"] for r in rs) / len(rs), orphan=sum(r["orphan_frac"] for r in rs) / len(rs))
    return out


def bloom_table(ns=(16, 32, 64, 128, 256), ms=(32, 48, 96, 160)):
    rows = []
    for n in ns:
        row = dict(n=n, list_bytes=S.have_bytes("list", n))
        for m in ms:
            row[f"bloom{m}"] = (S.have_bytes("bloom", m_bytes=m), round(S.bloom_fpr(n, m), 4))
        rows.append(row)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="samples/refs/sfsim")
    ap.add_argument("--seeds", type=int, default=8)
    a = ap.parse_args()
    from pathlib import Path
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    seeds = range(1, a.seeds + 1)
    summary = sweep(seeds)
    curves = {}
    for mode in ("flood", "dedupe", "s&f"):
        cs = [run(mode, seed=s, series=True)["curve"] for s in seeds]
        curves[mode] = [sum(c[i] for c in cs) / len(cs) for i in range(len(cs[0]))]
    csw = cache_sweep(seeds=range(1, max(3, a.seeds // 2)))
    data = dict(summary=summary, cache_sweep={p: {str(k): v for k, v in d.items()} for p, d in csw.items()},
                bloom=bloom_table(), params=dict(nodes=36, area_km=12, range_km=2.2, steps_min=480, messages=40, ttl=6,
                                                 budget_B_per_step=1200, seeds=a.seeds))
    (out / "results.json").write_text(json.dumps(data, indent=1))
    plot(out / "sfsim.png", summary, curves, csw)
    print(json.dumps(summary, indent=1))


def plot(path, summary, curves, csw):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = {"flood": "#c0392b", "dedupe": "#e67e22", "s&f": "#1d6fa5"}
    lab = {"flood": "flood, no ID", "dedupe": "flood + dedupe by ID", "s&f": "dedupe + HAVE/FETCH + cache"}
    fig, ax = plt.subplots(2, 2, figsize=(12, 8))
    a = ax[0][0]
    for m, c in curves.items():
        a.plot([i / 60 for i in range(len(c))], c, label=lab[m], color=col[m], lw=2)
    a.set_title("Delivery: fraction of (node, message) pairs received"); a.set_xlabel("hours"); a.set_ylim(0, 1.02); a.legend(loc="lower right"); a.grid(alpha=.3)
    a = ax[0][1]
    ms = list(summary)
    w = 0.38
    xs = range(len(ms))
    a.bar([x - w / 2 for x in xs], [summary[m]["total_bytes"] / 1000 for m in ms], w, color=[col[m] for m in ms])
    a.set_xticks(list(xs)); a.set_xticklabels([lab[m].replace(" + ", "\n+ ") for m in ms], fontsize=8)
    a.set_yscale("log")
    a.set_title("Bytes on air, whole mesh (kB, log scale, includes HAVE/FETCH)")
    for x, m in zip(xs, ms):
        a.text(x - w / 2, summary[m]["total_bytes"] / 1000, f'{summary[m]["bytes_per_delivery"]:.0f} B/deliv', ha="center", va="bottom", fontsize=8)
    a.grid(alpha=.3, axis="y")
    a = ax[1][0]
    a.bar([x - w / 2 for x in xs], [summary[m]["dup_per_delivery"] for m in ms], w, color=[col[m] for m in ms])
    a.set_xticks(list(xs)); a.set_xticklabels([lab[m].replace(" + ", "\n+ ") for m in ms], fontsize=8)
    a.set_yscale("log")
    a.set_title("Duplicate copies received per delivery (log scale)"); a.grid(alpha=.3, axis="y")
    a = ax[1][1]
    for pol, st in (("fifo", "--"), ("thread", "-")):
        sizes = list(csw[pol])
        a.plot([min(s, 40000) / 1000 for s in sizes], [csw[pol][s]["held"] for s in sizes], st, marker="o", color="#1d6fa5", label=f"{pol}: held")
        a.plot([min(s, 40000) / 1000 for s in sizes], [csw[pol][s]["orphan"] for s in sizes], st, marker="s", color="#8e44ad", label=f"{pol}: orphan share")
    a.set_xscale("log"); a.set_xlabel("cache per node (kB; right-most point = unlimited)"); a.set_title("Cache size and eviction (s&f)")
    a.legend(fontsize=8); a.grid(alpha=.3)
    fig.suptitle("SCRIBE store-and-forward: 36 moving nodes, 2.2 km range, 40 messages, per-packet loss 5% to 60%", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
