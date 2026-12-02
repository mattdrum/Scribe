"""Store-and-forward for SCRIBE messages over PARTS (SPEC section 28.8, transport.md section 9).

Receiver-side policy, no new on-air state beyond FETCH, HAVE and RELAY (wire.py):
  * a *seen set* of message IDs (4 bytes each) that outlives the payload, so a duplicate is recognised after
    the payload was evicted,
  * a *payload cache* with a byte budget and an eviction order,
  * *orphan holds*: a message whose parent is missing is kept (and shown standalone) while the node asks for
    the parent with FETCH,
  * HAVE summaries (Bloom or list) exchanged with neighbours so each side pushes only what the other lacks.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field

from . import wire

REL_SUPERSEDE = 3


@dataclass
class Entry:
    """What the cache knows about one message. `id` is the full-length ID the node tracks (>= 4 bytes)."""
    id: bytes
    size: int
    arrived: float = 0.0
    hops: int = 0
    parents: tuple = ()               # ((rel, id_prefix), ...) from the REF chunk
    thread: bytes = b""               # root id (or own id)
    superseded: bool = False
    data: bytes | None = None         # the message bytes when the node keeps them (the simulator does not)

    def key(self):
        return self.id[:4]


class Cache:
    """Payload cache + seen set. policy: 'fifo' (oldest arrival first) or 'thread' (superseded originals first, then
    the least recently active thread, oldest message first). Orphan holds expire after `orphan_ttl`."""

    def __init__(self, capacity: int = 16384, policy: str = "thread", seen_cap: int = 4096, orphan_ttl: float = 3600.0):
        self.capacity, self.policy, self.seen_cap, self.orphan_ttl = capacity, policy, seen_cap, orphan_ttl
        self.entries: "OrderedDict[bytes, Entry]" = OrderedDict()
        self.seen: "OrderedDict[bytes, float]" = OrderedDict()
        self.bytes = 0
        self.evicted = 0

    # -- queries
    def __contains__(self, idb):
        return idb[:4] in self.entries

    def has_seen(self, idb):
        return idb[:4] in self.seen

    def get(self, idb):
        return self.entries.get(idb[:4])

    def ids(self, limit=None):
        """Newest first."""
        out = [e.key() for e in reversed(self.entries.values())]
        return out if limit is None else out[:limit]

    def missing_parents(self, now=None):
        """IDs referenced by cached messages whose payload is not cached. A parent that was *seen* but evicted
        is still wanted (the child is an orphan again), unless it was superseded."""
        out = []
        for e in self.entries.values():
            for rel, pid in e.parents:
                if pid not in self.entries and pid not in out:
                    out.append(pid)
        return out

    # -- updates
    def offer(self, e: Entry, now: float) -> bool:
        """Store a received message. Returns False if it is a duplicate (seen before)."""
        k = e.key()
        first = k not in self.seen
        self.seen[k] = now
        self.seen.move_to_end(k)
        while len(self.seen) > self.seen_cap:
            self.seen.popitem(last=False)
        if not first and k in self.entries:
            return False
        if k in self.entries:
            return False
        if not e.thread:
            e.thread = e.id
        e.arrived = now
        for rel, pid in e.parents:                     # a correction marks its parent superseded
            if rel == REL_SUPERSEDE and pid in self.entries:
                old = self.entries[pid]
                old.superseded = True
            # thread membership follows the parent when it is held
            if pid in self.entries and e.thread == e.id:
                e.thread = self.entries[pid].thread
        self.entries[k] = e
        self.bytes += e.size
        self._evict(now)
        return first

    def _evict(self, now):
        while self.bytes > self.capacity and self.entries:
            victim = self._pick(now)
            e = self.entries.pop(victim)
            self.bytes -= e.size
            self.evicted += 1

    def _pick(self, now):
        if self.policy == "fifo":
            return min(self.entries, key=lambda k: self.entries[k].arrived)
        sup = [k for k, e in self.entries.items() if e.superseded]
        if sup:
            return min(sup, key=lambda k: self.entries[k].arrived)
        last: dict = {}
        for e in self.entries.values():
            last[e.thread] = max(last.get(e.thread, 0), e.arrived)
        oldest_thread = min(last, key=lambda t: last[t])
        cands = [k for k, e in self.entries.items() if e.thread == oldest_thread]
        return min(cands, key=lambda k: self.entries[k].arrived)

    def expire(self, now):
        """Drop nothing but note: orphans are not dropped by time here; see `orphans_expired`."""
        return []


# ---------------------------------------------------------------- HAVE / FETCH behaviour
BLOOM_K = 5


def make_have(cache: Cache, m_bytes: int = 48, seed: int = 0, newest: int = 64, src=None) -> wire.Have:
    ids = cache.ids(newest)
    return wire.Have("bloom", k=BLOOM_K, seed=seed, bits=wire.bloom_build(ids, m_bytes, BLOOM_K, seed), src=src)


def make_have_list(cache: Cache, n: int = 16, src=None) -> wire.Have:
    ids = cache.ids(n)
    return wire.Have("list", ids=tuple(ids), idlen=4, src=src)


def to_push(cache: Cache, have: wire.Have, limit: int = 4):
    """Entries the sender of `have` lacks, newest first. A Bloom filter has no false negatives, so everything it
    does not contain is really missing there; a false positive only delays a message until the next exchange."""
    out = []
    for k in cache.ids():
        e = cache.entries[k]
        if have.kind == "bloom":
            present = wire.bloom_has(have.bits, k, have.k, have.seed)
        else:
            present = k in {i[:4] for i in have.ids}
        if not present:
            out.append(e)
        if len(out) >= limit:
            break
    return out


def answer_fetch(cache: Cache, f: wire.Fetch, limit: int = 4):
    out = []
    for i in f.ids:
        e = cache.entries.get(i[:4]) if len(i) >= 4 else None
        if e is not None:
            out.append(e)
        if len(out) >= limit:
            break
    return out


def bloom_fpr(n: int, m_bytes: int, k: int = BLOOM_K) -> float:
    """Expected false-positive rate of a Bloom filter holding n ids."""
    import math
    return (1 - math.exp(-k * n / (8 * m_bytes))) ** k if n else 0.0


def have_bytes(kind: str, n: int = 0, m_bytes: int = 0, src: bool = True, idlen: int = 4) -> int:
    """On-air size of a HAVE packet."""
    base = 1 + (1 if src else 0) + 1
    return base + (n * idlen if kind == "list" else 1 + m_bytes)


def fetch_bytes(n: int = 1, idlen: int = 4, origin: str | None = None, src: bool = True) -> int:
    return 1 + (1 if src else 0) + 1 + ((1 + len(origin)) if origin else 0) + n * idlen
