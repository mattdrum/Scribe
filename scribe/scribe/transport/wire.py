"""PARTS wire format v0. See TRANSPORT_SPEC.md.

byte 0 = KK VV FFFF   K: 0 SINGLE, 1 PART, 2 reserved, 3 CONTROL;  V: transport version (0)
  SINGLE  F: bit0 S (src byte follows), bit1 C (CRC-8 trailer)                 [src] data... [crc8]
  PART    F: bit0 S, bit1 C, bit2 P (varint present)   [src] msgid(2,BE) idx k [P-varint] payload [crc8]
          idx < k: data shard (P present = offset of the first chunk boundary in this shard; absent = none)
          idx >= k: parity shard (P always present = pad = k*s - message_length)
  CONTROL F: bit0 S, bits3..2 subtype 0 NACK / 1 DONE / 2 FETCH / 3 HAVE   [src] msgid(2) ...
          NACK: k need [have-bitmap...]      DONE: (nothing more)
          FETCH, HAVE: no PARTS msgid; they name SCRIBE message IDs (SPEC 28.8, section "Store and forward")
  RELAY  K=2 (was reserved), F: bit0 S     [src] hop inner-packet     hop = ttl<<4 | hops
"""
from __future__ import annotations
from dataclasses import dataclass, field

from .. import reassembly as guard

VERSION = 0
MAX_PACKET_BYTES = 65_536
MAX_ARMOR_CHARS = (MAX_PACKET_BYTES * 5 + 3) // 4
K_SINGLE, K_PART, K_RELAY, K_CTRL = 0, 1, 2, 3
K_RSVD = K_RELAY                      # kind 2 was reserved in 1.0 drafts; a receiver that predates RELAY ignores it
SUB_NACK, SUB_DONE, SUB_FETCH, SUB_HAVE = 0, 1, 2, 3
ID_LENS = (4, 5, 6, 8)                # SCRIBE message-ID lengths (refs.ID_LENS)


class WireError(ValueError):
    pass


def crc8(data: bytes, crc: int = 0) -> int:
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc


def put_u(v: int) -> bytes:
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def get_u(b: bytes, p: int) -> tuple[int, int]:
    v = sh = 0
    while True:
        if p >= len(b):
            raise WireError("truncated varint")
        x = b[p]
        p += 1
        v |= (x & 0x7F) << sh
        if not x & 0x80:
            return v, p
        sh += 7
        if sh > 28:
            raise WireError("varint too long")


@dataclass
class Single:
    data: bytes
    src: int | None = None
    crc: bool = False


@dataclass
class Part:
    msgid: int
    idx: int
    k: int
    payload: bytes
    src: int | None = None
    crc: bool = False
    ptr: int | None = None      # data shard: offset of first chunk boundary in the shard (len = none)
    pad: int | None = None      # parity shard: k*s - message_length (0..k-1), so the receiver learns the length

    @property
    def is_parity(self) -> bool:
        return self.idx >= self.k


@dataclass
class Nack:
    msgid: int
    k: int
    need: int
    have: frozenset = frozenset()   # indices the receiver holds (bitmap); may be empty
    hi: int = -1                    # highest index covered by the bitmap
    src: int | None = None


@dataclass
class Done:
    msgid: int
    src: int | None = None


@dataclass
class Fetch:
    """Ask for messages by SCRIBE ID (all ids one length). `origin` scopes them (a callsign) or is None."""
    ids: tuple
    origin: str | None = None
    src: int | None = None


@dataclass
class Have:
    """What a node holds. kind 'list': explicit ids. kind 'bloom': a Bloom filter over the first 4 ID bytes."""
    kind: str
    ids: tuple = ()
    idlen: int = 4
    k: int = 0
    seed: int = 0
    bits: bytes = b""
    src: int | None = None


@dataclass
class Relay:
    """Store-and-forward envelope: ttl and hops live here, never in the SCRIBE stream (so IDs do not change)."""
    ttl: int
    hops: int
    inner: bytes
    src: int | None = None


@dataclass
class Unknown:
    reason: str
    version: int = 0


def _hdr(kind: int, flags: int) -> int:
    return (kind << 6) | (VERSION << 4) | flags


def encode_single(s: Single) -> bytes:
    f = (1 if s.src is not None else 0) | (2 if s.crc else 0)
    out = bytearray([_hdr(K_SINGLE, f)])
    if s.src is not None:
        out.append(s.src & 0xFF)
    out += s.data
    if s.crc:
        out.append(crc8(bytes(out)))
    return bytes(out)


def encode_part(p: Part) -> bytes:
    if not (0 <= p.idx <= 255 and 1 <= p.k <= 255 and 0 <= p.msgid <= 0xFFFF):
        raise WireError("field out of range")
    parity = p.idx >= p.k
    varint = p.pad if parity else p.ptr
    if parity and varint is None:
        raise WireError("parity shard needs pad")
    f = (1 if p.src is not None else 0) | (2 if p.crc else 0) | (4 if varint is not None else 0)
    out = bytearray([_hdr(K_PART, f)])
    if p.src is not None:
        out.append(p.src & 0xFF)
    out += p.msgid.to_bytes(2, "big")
    out += bytes([p.idx, p.k])
    if varint is not None:
        out += put_u(varint)
    out += p.payload
    if p.crc:
        out.append(crc8(bytes(out)))
    return bytes(out)


def part_header_len(src: bool, crc: bool, varint_len: int) -> int:
    return 1 + (1 if src else 0) + 2 + 2 + varint_len + (1 if crc else 0)


def encode_nack(n: Nack) -> bytes:
    f = (1 if n.src is not None else 0) | (SUB_NACK << 2)
    out = bytearray([_hdr(K_CTRL, f)])
    if n.src is not None:
        out.append(n.src & 0xFF)
    out += n.msgid.to_bytes(2, "big")
    out += bytes([n.k, min(n.need, 255)])
    if n.have:
        hi = max(n.have)
        bm = bytearray((hi >> 3) + 1)
        for i in n.have:
            bm[i >> 3] |= 1 << (i & 7)
        out += bm
    return bytes(out)


def encode_fetch(f: Fetch) -> bytes:
    n = len(f.ids)
    if not 1 <= n <= 32:
        raise WireError("FETCH carries 1..32 ids")
    il = len(f.ids[0])
    if il not in ID_LENS or any(len(i) != il for i in f.ids):
        raise WireError("FETCH ids must share one length in %r" % (ID_LENS,))
    fl = (1 if f.src is not None else 0) | (SUB_FETCH << 2)
    out = bytearray([_hdr(K_CTRL, fl)])
    if f.src is not None:
        out.append(f.src & 0xFF)
    out.append((ID_LENS.index(il) << 6) | ((1 if f.origin else 0) << 5) | (n - 1))
    if f.origin:
        o = f.origin.strip().upper().encode("ascii")
        out += put_u(len(o)) + o
    for i in f.ids:
        out += i
    return bytes(out)


def _fmix32(h: int) -> int:
    """MurmurHash3 finalizer: a cheap 32-bit mixer that every platform can port in five lines."""
    h ^= h >> 16
    h = (h * 0x85EBCA6B) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0xC2B2AE35) & 0xFFFFFFFF
    return h ^ (h >> 16)


def bloom_positions(idb: bytes, k: int, seed: int, nbits: int):
    """Bit positions for one message ID. Only the first 4 ID bytes are used, so every ID length hashes alike.
    x = u32be(id[0:4]) xor (seed * 0x11111111); position i = fmix32(x + i * 0x9E3779B9 mod 2^32) mod nbits."""
    x = (int.from_bytes(idb[:4], "big") ^ ((seed * 0x11111111) & 0xFFFFFFFF)) & 0xFFFFFFFF
    return [_fmix32((x + i * 0x9E3779B9) & 0xFFFFFFFF) % nbits for i in range(k)]


def bloom_build(ids, m_bytes: int, k: int, seed: int = 0) -> bytes:
    bits = bytearray(m_bytes)
    for i in ids:
        for p in bloom_positions(i, k, seed, m_bytes * 8):
            bits[p >> 3] |= 1 << (p & 7)
    return bytes(bits)


def bloom_has(bits: bytes, idb: bytes, k: int, seed: int) -> bool:
    n = len(bits) * 8
    return all(bits[p >> 3] >> (p & 7) & 1 for p in bloom_positions(idb, k, seed, n))


def encode_have(h: Have) -> bytes:
    fl = (1 if h.src is not None else 0) | (SUB_HAVE << 2)
    out = bytearray([_hdr(K_CTRL, fl)])
    if h.src is not None:
        out.append(h.src & 0xFF)
    if h.kind == "list":
        n = len(h.ids)
        if not 1 <= n <= 16 or any(len(i) != h.idlen for i in h.ids):
            raise WireError("HAVE list carries 1..16 ids of one length")
        out.append((0 << 6) | (ID_LENS.index(h.idlen) << 4) | (n - 1))
        for i in h.ids:
            out += i
    elif h.kind == "bloom":
        if not (1 <= h.k <= 8 and 0 <= h.seed <= 7 and 1 <= len(h.bits) <= 255):
            raise WireError("bad Bloom parameters")
        out.append((1 << 6) | ((h.k - 1) << 3) | h.seed)
        out.append(len(h.bits))
        out += h.bits
    else:
        raise WireError("unknown HAVE kind")
    return bytes(out)


def encode_relay(r: Relay) -> bytes:
    if not (0 <= r.ttl <= 15 and 0 <= r.hops <= 15):
        raise WireError("ttl and hops are 4 bits")
    out = bytearray([_hdr(K_RELAY, 1 if r.src is not None else 0)])
    if r.src is not None:
        out.append(r.src & 0xFF)
    out.append((r.ttl << 4) | r.hops)
    out += r.inner
    return bytes(out)


def encode_done(d: Done) -> bytes:
    f = (1 if d.src is not None else 0) | (SUB_DONE << 2)
    out = bytearray([_hdr(K_CTRL, f)])
    if d.src is not None:
        out.append(d.src & 0xFF)
    out += d.msgid.to_bytes(2, "big")
    return bytes(out)


def parse(pkt: bytes):
    """Parse one packet. Raises WireError on damage; returns Unknown for a newer version / reserved kind."""
    try:
        pkt = memoryview(pkt)
        if pkt.nbytes > MAX_PACKET_BYTES:
            raise WireError("packet exceeds the receive limit")
        if pkt.ndim != 1 or pkt.format != "B":
            pkt = pkt.cast("B")
    except (TypeError, BufferError) as exc:
        raise WireError("packet must be a byte buffer") from exc
    if not pkt:
        raise WireError("empty packet")
    b0 = pkt[0]
    kind, ver, f = b0 >> 6, (b0 >> 4) & 3, b0 & 15
    if ver != VERSION:
        return Unknown(f"PARTS transport version {ver} (this receiver: {VERSION}); packet not understood. "
                       f"Upgrade recommended.", ver)
    if kind == K_RELAY:
        p = 2 if f & 1 else 1
        if len(pkt) < p + 2:
            return Unknown("malformed relay envelope; ignored", ver)
        # Relay envelopes are never nested. Reject without recursive slicing.
        if pkt[p + 1] >> 6 == K_RELAY:
            return Unknown("malformed relay envelope; ignored", ver)
        try:
            inner = parse(pkt[p + 1:])
        except WireError:
            return Unknown("malformed relay envelope; ignored", ver)
        if isinstance(inner, (Unknown, Relay)):
            return Unknown("malformed relay envelope; ignored", ver)
        return Relay(pkt[p] >> 4, pkt[p] & 15, bytes(pkt[p + 1:]), pkt[1] if f & 1 else None)
    has_src, has_crc = bool(f & 1), bool(f & 2)
    body = pkt
    if kind in (K_SINGLE, K_PART) and has_crc:
        if len(pkt) < 3 or crc8(pkt[:-1]) != pkt[-1]:
            raise WireError("fragment CRC-8 mismatch")
        body = pkt[:-1]
    p = 1
    src = None
    if has_src:
        if len(body) < 2:
            raise WireError("truncated")
        src = body[1]
        p = 2
    if kind == K_SINGLE:
        return Single(bytes(body[p:]), src, has_crc)
    if kind == K_PART:
        if len(body) < p + 4:
            raise WireError("truncated PART header")
        msgid = int.from_bytes(body[p:p + 2], "big")
        idx, k = body[p + 2], body[p + 3]
        p += 4
        try:
            guard.check_count(k, 255)
            guard.check_index(idx, 256)
        except guard.ReassemblyError as exc:
            raise WireError(str(exc)) from exc
        v = None
        if f & 4:
            v, p = get_u(body, p)
        parity = idx >= k
        if parity and v is None:
            raise WireError("parity shard without pad")
        return Part(msgid, idx, k, bytes(body[p:]), src, has_crc,
                    ptr=None if parity else v, pad=v if parity else None)
    # control
    sub = (f >> 2) & 3
    if sub == SUB_FETCH:
        if len(body) < p + 2:
            raise WireError("truncated FETCH")
        b0 = body[p]
        p += 1
        il = ID_LENS[b0 >> 6]
        n = (b0 & 31) + 1
        has_origin = bool(b0 & 32)
        olen = 0
        if has_origin:
            olen, p = get_u(body, p)
        remaining = len(body) - p
        if olen > remaining:
            raise WireError("truncated FETCH origin")
        if n * il > remaining - olen:
            raise WireError("truncated FETCH ids")
        ids_start = p + olen
        origin = bytes(body[p:ids_start]).decode("ascii", "replace") if has_origin else None
        return Fetch(tuple(bytes(body[j:j + il]) for j in range(ids_start, ids_start + n * il, il)), origin, src)
    if sub == SUB_HAVE:
        if len(body) < p + 1:
            raise WireError("truncated HAVE")
        b0 = body[p]
        p += 1
        if b0 >> 6 == 0:
            il, n = ID_LENS[(b0 >> 4) & 3], (b0 & 15) + 1
            if len(body) < p + n * il:
                raise WireError("truncated HAVE list")
            return Have("list", tuple(bytes(body[p + j * il:p + (j + 1) * il]) for j in range(n)), il, src=src)
        if b0 >> 6 == 1:
            if len(body) < p + 1 or len(body) < p + 1 + body[p]:
                raise WireError("truncated HAVE Bloom")
            m = body[p]
            return Have("bloom", k=((b0 >> 3) & 7) + 1, seed=b0 & 7, bits=bytes(body[p + 1:p + 1 + m]), src=src)
        return Unknown("unknown HAVE form; ignored", ver)
    if len(body) < p + 2:
        raise WireError("truncated control")
    msgid = int.from_bytes(body[p:p + 2], "big")
    p += 2
    if sub == SUB_NACK:
        if len(body) < p + 2:
            raise WireError("truncated NACK")
        k, need = body[p], body[p + 1]
        if not k or len(body) - p - 2 > 32:
            raise WireError("invalid NACK geometry")
        bm = body[p + 2:]
        have = frozenset(i for i in range(len(bm) * 8) if bm[i >> 3] >> (i & 7) & 1)
        return Nack(msgid, k, need, have, len(bm) * 8 - 1 if bm else -1, src)
    if sub == SUB_DONE:
        return Done(msgid, src)
    return Unknown("unknown PARTS control subtype; ignored", ver)


# ---------------------------------------------------------------- ASCII85 armor for text-only links (APRS)
_A85 = bytes(range(33, 33 + 85))   # '!' .. 'u'


def armor85(b: bytes) -> str:
    out = []
    for i in range(0, len(b), 4):
        chunk = b[i:i + 4]
        n = len(chunk)
        v = int.from_bytes(chunk + bytes(4 - n), "big")
        digits = []
        for _ in range(5):
            digits.append(_A85[v % 85])
            v //= 85
        out.append(bytes(reversed(digits))[:n + 1].decode("ascii"))
    return "".join(out)


def dearmor85(s: str, limit: int = MAX_PACKET_BYTES) -> bytes:
    if len(s) > MAX_ARMOR_CHARS or len(s) * 4 // 5 > limit:
        raise WireError("packet armor exceeds the receive limit")
    out = bytearray()
    for i in range(0, len(s), 5):
        chunk = s[i:i + 5]
        n = len(chunk)
        if n == 1:
            raise WireError("bad ASCII85 length")
        v = 0
        for ch in (chunk + "u" * (5 - n)):
            c = ord(ch) - 33
            if not 0 <= c < 85:
                raise WireError("bad ASCII85 character")
            v = v * 85 + c
        out += v.to_bytes(4, "big")[:n - 1]
    return bytes(out)
