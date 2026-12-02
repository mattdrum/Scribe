"""PARTS sender: split a message into packets, add erasure repair, answer repair requests."""
from __future__ import annotations
import math
import os
from dataclasses import dataclass, field

from . import rs, wire
from .presets import resolve_mtu
from . import chunkmap


def binom_tail_ge(n: int, p_ok: float, k: int) -> float:
    """P(X >= k), X ~ Binomial(n, p_ok)."""
    if k <= 0:
        return 1.0
    if k > n:
        return 0.0
    tot = 0.0
    for i in range(k, n + 1):
        tot += math.comb(n, i) * p_ok ** i * (1 - p_ok) ** (n - i)
    return min(1.0, tot)


def auto_repair(k: int, p_loss: float, target: float = 0.99) -> int:
    """Smallest number of parity shards m so that P(at least k of k+m arrive) >= target, iid loss p_loss."""
    for m in range(0, 256 - k):
        if binom_tail_ge(k + m, 1 - p_loss, k) >= target:
            return m
    return 255 - k


def parse_repair(r, k: int, assumed_loss: float = 0.10, target: float = 0.99) -> int:
    """repair spec -> number of parity shards. r: 0, 0.25, '25%', 'auto', or an int number with 'n' suffix ('3n')."""
    if r is None:
        return 0
    if isinstance(r, str):
        s = r.strip().lower()
        if s == "auto":
            return auto_repair(k, assumed_loss, target)
        if s.endswith("%"):
            r = float(s[:-1]) / 100
        elif s.endswith("n"):
            return min(int(s[:-1]), 256 - k)
        else:
            r = float(s)
    m = 0 if r <= 0 else math.ceil(r * k - 1e-9)
    return min(m, 256 - k)


class Sender:
    """One outgoing message.

    mtu: preset name or int.  repair: 0 / 0.25 / '25%' / 'auto' / '3n'.  src: optional 1-byte sender tag.
    crc: add a CRC-8 to every packet (links without their own check).  pointer: carry chunk-boundary pointers in
    data fragments so a receiver can salvage whole chunks without FEC.  repeat: extra copies of a single-packet
    message (a one-packet message has no parity to send).
    on_demand: answer NACKs with fresh parity (True) or by resending the listed missing data fragments (False).
    max_repair_frac: cumulative cap on answered repairs, as a fraction of k (airtime politeness), but never below
    min_repair_budget packets so tiny messages can still be repaired.
    """

    def __init__(self, data: bytes, mtu="meshtastic", repair=0, src: int | None = None, crc: bool = False,
                 pointer: bool = True, repeat: int = 0, msgid: int | None = None, on_demand: bool = True,
                 max_repair_frac: float = 1.0, assumed_loss: float = 0.10, target: float = 0.99,
                 min_repair_interval: float = 0.0, min_repair_budget: int = 4):
        self.mtu, self.armor = resolve_mtu(mtu)
        self.data = bytes(data)
        self.src, self.crc = src, crc
        self.on_demand, self.repeat = on_demand, repeat
        self.max_repair_frac = max_repair_frac
        self.min_repair_budget = min_repair_budget
        self.msgid = int.from_bytes(os.urandom(2), "big") if msgid is None else msgid & 0xFFFF
        single_hdr = 1 + (1 if src is not None else 0) + (1 if crc else 0)
        self.single = len(self.data) + single_hdr <= self.mtu
        self.min_repair_interval = min_repair_interval
        self._last_repair_t = None
        self._repaired = 0
        self.done = False
        if self.single:
            self.k, self.s, self.tail = 1, len(self.data), len(self.data)
            self.m0 = parse_repair(repair, 1, assumed_loss, target) if repair else 0
            self.shards = [self.data]
            self.ptrs = [None]
            self.pad = 0
        else:
            self._layout(pointer)
            self.m0 = parse_repair(repair, self.k, assumed_loss, target)
        self.n_next = self.k              # next unused parity index
        self.padded = [x + bytes(self.s - len(x)) for x in self.shards]
        self._parity_cache: dict[int, bytes] = {}

    def _layout(self, pointer: bool):
        """Choose k and the (balanced) shard size s so every packet fits the MTU. Header: byte0 [src] msgid(2) idx k
        [varint] ... data packets carry the varint only if a chunk boundary starts in the shard (1 byte when the offset
        is < 128), parity packets always carry pad = k*s - L. Try 1-byte varints first, fall back to 2."""
        L = len(self.data)
        sp = chunkmap.spans(self.data) if pointer else None     # None: not a clean SCRIBE stream, or pointers off
        starts = {a for a, _, _ in sp[1]} if sp else None
        hl = chunkmap.header_len(self.data) if sp else None
        for vlen in (1, 2):
            s_max = self.mtu - wire.part_header_len(self.src is not None, self.crc, vlen)
            if s_max < 1:
                raise ValueError("MTU too small")
            k = math.ceil(L / s_max)
            if k > 254:
                raise ValueError(f"message needs {k} fragments at MTU {self.mtu}; the maximum is 254 "
                                 f"({254 * s_max} bytes). Raise the MTU or split the message.")
            s = math.ceil(L / k)             # balanced: fragments of nearly equal size
            shards = [self.data[i * s:(i + 1) * s] for i in range(k)]
            ptrs = []
            for i, sh in enumerate(shards):
                lo, hi = i * s, i * s + len(sh)
                if starts is None:
                    ptrs.append(None)
                elif i == 0:
                    ptrs.append(hl if hl < hi else None)
                else:
                    c = [a for a in starts if lo <= a < hi]
                    ptrs.append(min(c) - lo if c else None)
            pad = k * s - L
            worst = max(
                max(wire.part_header_len(self.src is not None, self.crc, 0 if p is None else len(wire.put_u(p))) + len(sh)
                    for p, sh in zip(ptrs, shards)),
                wire.part_header_len(self.src is not None, self.crc, len(wire.put_u(pad))) + s)
            if worst <= self.mtu:
                break
        self.k, self.s, self.shards, self.ptrs, self.pad = k, s, shards, ptrs, pad
        self.tail = len(shards[-1])

    # ------------------------------------------------------------------ packet builders
    def data_packet(self, i: int) -> bytes:
        if self.single:
            return wire.encode_single(wire.Single(self.data, self.src, self.crc))
        return wire.encode_part(wire.Part(self.msgid, i, self.k, self.shards[i], self.src, self.crc, ptr=self.ptrs[i]))

    def parity_packet(self, idx: int) -> bytes:
        if idx not in self._parity_cache:
            self._parity_cache[idx] = rs.parity_shard(self.padded, idx)
        return wire.encode_part(wire.Part(self.msgid, idx, self.k, self._parity_cache[idx], self.src, self.crc,
                                          pad=self.pad))

    def _next_parity(self) -> int:
        idx = self.n_next
        self.n_next += 1
        if self.n_next > 255:
            self.n_next = self.k          # wrap: re-send old parity; harmless duplicates
        return idx

    def initial_packets(self) -> list[bytes]:
        """Data fragments in order (coarse first) then the planned parity."""
        if self.single:
            p = self.data_packet(0)
            return [p] * (1 + max(self.repeat, self.m0))
        out = [self.data_packet(i) for i in range(self.k)]
        for _ in range(self.m0):
            out.append(self.parity_packet(self._next_parity()))
        return out

    @property
    def n_initial(self) -> int:
        return (1 + max(self.repeat, self.m0)) if self.single else self.k + self.m0

    # ------------------------------------------------------------------ repair
    def on_control(self, pkt: bytes, now: float | None = None) -> list[bytes]:
        """Handle a received CONTROL packet (NACK / DONE) for this message; returns packets to transmit."""
        try:
            c = wire.parse(pkt)
        except wire.WireError:
            return []
        if isinstance(c, wire.Done) and c.msgid == self.msgid:
            self.done = True
            return []
        if not isinstance(c, wire.Nack) or c.msgid != self.msgid or self.done:
            return []
        if (self.src is not None and c.src is not None and c.src != self.src):
            return []
        if now is not None and self._last_repair_t is not None and now - self._last_repair_t < self.min_repair_interval:
            return []                      # coalesce: a repair for this message is already in flight
        return self.repair_packets(c.need, c.have, now)

    def repair_packets(self, need: int, have=frozenset(), now: float | None = None) -> list[bytes]:
        need = max(0, need)
        cap = max(self.min_repair_budget, math.ceil(self.k * self.max_repair_frac))
        room = cap - self._repaired
        if self.single:
            room = max(room, 1) if self._repaired < 3 else 0
        n = min(need, max(room, 0))
        if n <= 0:
            return []
        self._repaired += n
        if now is not None:
            self._last_repair_t = now
        if self.single:
            return [self.data_packet(0)] * n
        if self.on_demand:
            return [self.parity_packet(self._next_parity()) for _ in range(n)]
        missing = [i for i in range(self.k) if i not in have]
        out = [self.data_packet(i) for i in missing[:n]]
        while len(out) < n:                # nothing specific missing: add parity
            out.append(self.parity_packet(self._next_parity()))
        return out

    # ------------------------------------------------------------------ numbers
    def summary(self) -> dict:
        pk = self.initial_packets()
        return dict(single=self.single, k=self.k, shard=self.s, parity=0 if self.single else self.m0,
                    packets=len(pk), bytes_on_link=sum(len(x) for x in pk), message_bytes=len(self.data),
                    msgid=self.msgid)
