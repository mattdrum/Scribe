"""PARTS receiver: reassembly, duplicate/out-of-order tolerance, erasure decoding, polite repair requests.

The receiver is a pure state machine driven by `feed(packet, now)` and `poll(now)`; it never sleeps and never
transmits by itself. Everything it wants to send comes back as an Event, so a gateway can add its own pacing.
"""
from __future__ import annotations
import math
import random
import zlib
from collections import OrderedDict
from dataclasses import dataclass, field

from .. import reassembly as guard
from . import rs, wire


MAX_DEDUP_ENTRIES = 1024  # Per history; no payload bytes are retained.


class _DedupHistory:
    """Bounded LRU plus delivery-time expiry; a duplicate cannot extend its TTL."""

    def __init__(self, capacity: int):
        self._capacity = capacity
        self._by_age = OrderedDict()
        self._lru = OrderedDict()
        self._now = -math.inf

    def __len__(self):
        return len(self._by_age)

    def expire(self, now: float, ttl: float):
        # A caller's backwards timestamp must not corrupt expiry ordering.
        self._now = max(self._now, now)
        while self._by_age:
            key = next(iter(self._by_age))
            if self._now - self._by_age[key] < ttl:
                break
            del self._by_age[key]
            del self._lru[key]

    def touch(self, key) -> bool:
        if key not in self._lru:
            return False
        self._lru.move_to_end(key)
        return True

    def remember(self, key):
        # A new delivery goes on both queues; capacity and expiry delete from both.
        if key not in self._lru and len(self._lru) == self._capacity:
            old, _ = self._lru.popitem(last=False)
            del self._by_age[old]
        self._by_age[key] = self._now
        self._by_age.move_to_end(key)
        self._lru[key] = None
        self._lru.move_to_end(key)


@dataclass
class Event:
    kind: str                 # 'complete' | 'send' | 'partial' | 'notice' | 'expired' | 'dropped'
    key: tuple | None = None
    data: bytes | None = None       # complete: the message; send: the control packet to transmit
    text: str = ""
    info: dict = field(default_factory=dict)


@dataclass
class Slot:
    key: tuple
    k: int
    first: float
    last: float
    shard_len: int | None = None
    tail: int | None = None
    shards: dict = field(default_factory=dict)       # idx -> bytes
    ptrs: dict = field(default_factory=dict)         # data idx -> chunk-boundary pointer
    buffered_bytes: int = 0
    hi: int = -1
    gap_ewma: float | None = None
    nacks: int = 0
    next_due: float | None = None
    suppressed: bool = False
    direct: bool = True

    def nbytes(self) -> int:
        return sum(len(v) for v in self.shards.values())


class Receiver:
    """
    max_msgs / max_bytes: memory caps (oldest incomplete message is evicted first).
    dedup_ttl: age since delivery at which a recent reception stops suppressing duplicates.
    dedup_max_entries: LRU cap per history (SINGLEs and completed PARTS), at most 1,024 each.
    ttl: seconds after the last packet before an incomplete message is dropped (a final 'expired' event reports
         what was salvaged).
    nack: 'off' | 'direct' | 'broadcast'.  'direct': the message arrived unicast from a known sender, so a NACK
         is a single small unicast reply.  'broadcast': a NACK is sent only once, after a random delay up to
         `bcast_jitter` seconds, and is cancelled if the receiver overhears repair traffic or a NACK that already
         asks for at least as much.
    idle_min / idle_max / idle_factor: a NACK is due after `idle_factor` x the smoothed packet gap of that message
         (clamped to [idle_min, idle_max]) with no new fragment.
    backoff: delay before the next NACK attempt is multiplied by `backoff`**attempt (with 1.0-1.5 jitter).
    max_nacks: attempts per message.  nack_min_interval: minimum spacing between ANY two NACKs from this receiver.
    margin: ask for need/(1-p_est) shards (p_est = observed loss so far, capped at 50%) instead of exactly the shortfall.
    """

    def __init__(self, max_msgs: int = 4, max_bytes: int = 32768, ttl: float = 900.0, nack: str = "direct",
                 idle_min: float = 8.0, idle_max: float = 90.0, idle_factor: float = 3.0, idle_initial: float = 20.0,
                 backoff: float = 2.0, max_nacks: int = 4, nack_min_interval: float = 10.0,
                 bcast_jitter: float = 30.0, margin: bool = True, seed: int | None = None, send_done: bool = True,
                 dedup_ttl: float = 300.0, assume_src: int | None = None,
                 dedup_max_entries: int = MAX_DEDUP_ENTRIES):
        if not isinstance(dedup_max_entries, int) or not 1 <= dedup_max_entries <= MAX_DEDUP_ENTRIES:
            raise ValueError(f"dedup_max_entries must be in 1..{MAX_DEDUP_ENTRIES}")
        self.max_msgs, self.max_bytes, self.ttl = max_msgs, max_bytes, ttl
        self.nack_mode = nack
        self.idle_min, self.idle_max, self.idle_factor, self.idle_initial = idle_min, idle_max, idle_factor, idle_initial
        self.backoff, self.max_nacks, self.nack_min_interval = backoff, max_nacks, nack_min_interval
        self.bcast_jitter, self.margin, self.send_done, self.dedup_ttl = bcast_jitter, margin, send_done, dedup_ttl
        self.rng = random.Random(seed)
        self.slots: dict[tuple, Slot] = {}
        self.done = _DedupHistory(dedup_max_entries)       # recently completed keys (late duplicates are ignored)
        self.singles = _DedupHistory(dedup_max_entries)    # crc32 of recently delivered single-packet messages
        self.last_nack_t = -1e18
        self.stats = dict(packets=0, bad=0, dup=0, unknown=0, evicted=0, nacks=0, conflicts=0, singles=0,
                          completed=0, expired=0)

    # --------------------------------------------------------------- input
    def feed(self, pkt: bytes, now: float, direct: bool | None = None) -> list[Event]:
        """direct: True if this packet was addressed to us alone by a known sender (NACKs allowed); False for a
        broadcast / group channel; None = use the receiver's `nack` setting."""
        self.stats["packets"] += 1
        ev: list[Event] = []
        try:
            p = wire.parse(pkt)
        except wire.WireError as e:
            self.stats["bad"] += 1
            return [Event("notice", text=f"dropped damaged packet: {e}")]
        if isinstance(p, wire.Unknown):
            self.stats["unknown"] += 1
            return [Event("notice", text=p.reason)]
        self._expire(now, ev)
        if isinstance(p, wire.Single):
            return ev + self._single(p, pkt)
        if isinstance(p, wire.Part):
            return ev + self._part(p, now, direct)
        if isinstance(p, wire.Nack):
            return ev + self._overheard_nack(p)
        return ev     # DONE from someone else: nothing to do

    def _single(self, p: wire.Single, pkt: bytes) -> list[Event]:
        h = zlib.crc32(pkt)
        if self.singles.touch(h):
            self.stats["dup"] += 1
            return []
        self.singles.remember(h)
        self.stats["singles"] += 1
        self.stats["completed"] += 1
        return [Event("complete", key=(p.src, None, 1), data=p.data, info=dict(via="single", fragments=1))]

    def _part(self, p: wire.Part, now: float, direct) -> list[Event]:
        key = (p.src, p.msgid, p.k)
        ev: list[Event] = []
        if self.done.touch(key):
            self.stats["dup"] += 1      # late repair for a message we already delivered
            return ev
        slot = self.slots.get(key)
        new_slot = slot is None
        if new_slot:
            # The sender and message ID identify one transmission.  Keep k
            # in the public event key, but never open another active geometry.
            if any(active[:2] == key[:2] for active in self.slots):
                self.stats["conflicts"] += 1
                return [Event("notice", key, text="part count conflicts with the open message id; ignored")]
            slot = Slot(key, p.k, now, now, direct=self._is_direct(direct))
        slen = len(p.payload)
        shard_len, tail = slot.shard_len, slot.tail
        if p.is_parity:
            next_width, next_tail = slen, slen - p.pad
        elif p.idx == p.k - 1:
            next_width, next_tail = shard_len, slen
        else:
            next_width, next_tail = slen, tail
        ok = (slen > 0 and (shard_len is None or next_width == shard_len)
              and (tail is None or next_tail == tail)
              and (next_tail is None or next_tail > 0)
              and (next_width is None or next_tail is None or next_tail <= next_width))
        if not ok:
            self.stats["conflicts"] += 1
            ev.append(Event("notice", key, text="fragment geometry conflicts with earlier fragments of this message id; ignored"))
            return ev
        if p.idx in slot.shards:
            self.stats["dup"] += 1
            return ev
        try:
            guard.reconstruction_size(slot.k, next_width if next_width is not None else next_tail,
                                      next_tail, self.max_bytes)
            # The FEC solver works with padded shards including the final shard.
            if next_width is not None:
                guard.reconstruction_size(slot.k, next_width, limit=self.max_bytes)
            buffered = guard.add_bytes(slot.buffered_bytes, slen, self.max_bytes)
        except guard.ReassemblyError as exc:
            self.slots.pop(key, None)
            ev.append(Event("notice", key, text=str(exc)))
            return ev
        if new_slot:
            self.slots[key] = slot
        slot.shard_len, slot.tail, slot.buffered_bytes = next_width, next_tail, buffered
        if slot.last is not None and slot.shards:
            gap = now - slot.last
            slot.gap_ewma = gap if slot.gap_ewma is None else 0.7 * slot.gap_ewma + 0.3 * gap
        slot.last = now
        slot.shards[p.idx] = p.payload
        if p.ptr is not None and not p.is_parity:
            slot.ptrs[p.idx] = p.ptr
        slot.hi = max(slot.hi, p.idx)
        slot.next_due = None       # recompute below
        slot.suppressed = False if p.idx < p.k else slot.suppressed
        self._enforce_caps(ev, keep=key)
        if key not in self.slots:
            return ev
        # complete?
        if len(slot.shards) >= slot.k and slot.shard_len is not None and slot.tail is not None:
            chosen = sorted(slot.shards)[:slot.k]  # any k suffice; prefer data over parity
            data = rs.solve(slot.k, {i: self._pad(slot.shards[i], slot.shard_len) for i in chosen})
            if data is not None:
                msg = b"".join(data[:-1]) + data[-1][:slot.tail]
                via = "data" if all(i in slot.shards for i in range(slot.k)) else "fec"
                del self.slots[key]
                self.done.remember(key)
                self.stats["completed"] += 1
                ev.append(Event("complete", key=key, data=msg,
                                info=dict(via=via, fragments=slot.k, received=len(slot.shards), nacks=slot.nacks,
                                          first=slot.first, last=now)))
                if self.send_done and slot.direct and self.nack_mode != "off" and slot.nacks > 0:
                    ev.append(Event("send", key=key, data=wire.encode_done(wire.Done(key[1], key[0])),
                                    text="DONE"))
                return ev
        ev.append(Event("partial", key=key, info=dict(have=len(slot.shards), k=slot.k)))
        self._schedule(slot, now)
        return ev

    @staticmethod
    def _pad(v: bytes, s: int) -> bytes:
        return v if len(v) == s else v + bytes(s - len(v))

    def _is_direct(self, direct) -> bool:
        if direct is not None:
            return bool(direct)
        return self.nack_mode == "direct"

    def _overheard_nack(self, n: wire.Nack) -> list[Event]:
        for key, slot in self.slots.items():
            if key[1] == n.msgid and key[2] == n.k and (key[0] is None or n.src is None or key[0] == n.src):
                if slot.k - len(slot.shards) <= n.need:
                    slot.suppressed = True      # somebody already asked for at least as much
        return []

    # --------------------------------------------------------------- timers / repair requests
    def _idle(self, slot: Slot) -> float:
        g = slot.gap_ewma if slot.gap_ewma is not None else self.idle_initial / self.idle_factor
        return min(self.idle_max, max(self.idle_min, self.idle_factor * g))

    def _schedule(self, slot: Slot, now: float):
        if self.nack_mode == "off" or slot.nacks >= (self.max_nacks if slot.direct else 1):
            slot.next_due = None
            return
        due = slot.last + self._idle(slot) * (self.backoff ** slot.nacks) * (1.0 + 0.5 * self.rng.random() if slot.nacks else 1.0)
        if not slot.direct:
            due += self.rng.random() * self.bcast_jitter
        slot.next_due = due

    def poll(self, now: float) -> list[Event]:
        ev: list[Event] = []
        self._expire(now, ev)
        due = [s for s in self.slots.values() if s.next_due is not None and s.next_due <= now and not s.suppressed]
        for slot in sorted(due, key=lambda s: s.next_due):
            if now - self.last_nack_t < self.nack_min_interval:
                slot.next_due = self.last_nack_t + self.nack_min_interval
                continue
            if len(slot.shards) >= slot.k:
                continue
            need = slot.k - len(slot.shards)
            if self.margin and slot.hi >= 0:
                got = len(slot.shards)
                p_est = min(0.5, max(0.0, 1.0 - got / (slot.hi + 1)))
                need = math.ceil(need / (1.0 - p_est))
            need = min(need, 255)
            have = frozenset(i for i in slot.shards if i <= slot.hi)
            pk = wire.encode_nack(wire.Nack(slot.key[1], slot.k, need, have, src=slot.key[0]))
            slot.nacks += 1
            self.stats["nacks"] += 1
            self.last_nack_t = now
            ev.append(Event("send", key=slot.key, data=pk, text="NACK", info=dict(need=need, attempt=slot.nacks)))
            self._schedule_after_send(slot, now)
        return ev

    def _schedule_after_send(self, slot: Slot, now: float):
        limit = self.max_nacks if slot.direct else 1
        if slot.nacks >= limit:
            slot.next_due = None
            return
        d = self._idle(slot) * (self.backoff ** slot.nacks) * (1.0 + 0.5 * self.rng.random())
        slot.next_due = now + d

    def next_wakeup(self) -> float | None:
        ds = [s.next_due for s in self.slots.values() if s.next_due is not None]
        return min(ds) if ds else None

    # --------------------------------------------------------------- housekeeping
    def _expire(self, now: float, ev: list):
        for key in [k for k, s in self.slots.items() if now - s.last > self.ttl]:
            slot = self.slots.pop(key)
            self.stats["expired"] += 1
            ev.append(Event("expired", key=key, info=dict(received=len(slot.shards), k=slot.k, slot=slot),
                            text=f"message expired with {len(slot.shards)}/{slot.k} fragments"))
        self.done.expire(now, self.dedup_ttl)
        self.singles.expire(now, self.dedup_ttl)

    def _enforce_caps(self, ev: list, keep=None):
        def total():
            return sum(s.nbytes() for s in self.slots.values())
        while len(self.slots) > self.max_msgs or total() > self.max_bytes:
            victims = [s for s in self.slots.values() if s.key != keep] or list(self.slots.values())
            v = min(victims, key=lambda s: s.last)
            del self.slots[v.key]
            self.stats["evicted"] += 1
            ev.append(Event("dropped", key=v.key, text=f"memory cap: dropped incomplete message ({len(v.shards)}/{v.k} fragments)",
                            info=dict(slot=v)))
            if v.key == keep:
                break

    # --------------------------------------------------------------- partial view
    def partial(self, key: tuple) -> Slot | None:
        return self.slots.get(key)
