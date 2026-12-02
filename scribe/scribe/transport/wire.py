"""PARTS wire format v0. See TRANSPORT_SPEC.md.

byte 0 = KK VV FFFF   K: 0 SINGLE, 1 PART, 2 reserved, 3 CONTROL;  V: transport version (0)
  SINGLE  F: bit0 S (src byte follows), bit1 C (CRC-8 trailer)                 [src] data... [crc8]
  PART    F: bit0 S, bit1 C, bit2 P (varint present)   [src] msgid(2,BE) idx k [P-varint] payload [crc8]
          idx < k: data shard (P present = offset of the first chunk boundary in this shard; absent = none)
          idx >= k: parity shard (P always present = pad = k*s - message_length)
  CONTROL F: bit0 S, bits3..2 subtype 0 NACK / 1 DONE   [src] msgid(2) ...
          NACK: k need [have-bitmap...]      DONE: (nothing more)
"""
from __future__ import annotations
from dataclasses import dataclass, field

VERSION = 0
K_SINGLE, K_PART, K_RSVD, K_CTRL = 0, 1, 2, 3
SUB_NACK, SUB_DONE = 0, 1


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


def encode_done(d: Done) -> bytes:
    f = (1 if d.src is not None else 0) | (SUB_DONE << 2)
    out = bytearray([_hdr(K_CTRL, f)])
    if d.src is not None:
        out.append(d.src & 0xFF)
    out += d.msgid.to_bytes(2, "big")
    return bytes(out)


def parse(pkt: bytes):
    """Parse one packet. Raises WireError on damage; returns Unknown for a newer version / reserved kind."""
    if not pkt:
        raise WireError("empty packet")
    b0 = pkt[0]
    kind, ver, f = b0 >> 6, (b0 >> 4) & 3, b0 & 15
    if ver != VERSION:
        return Unknown(f"PARTS transport version {ver} (this receiver: {VERSION}); packet not understood. "
                       f"Upgrade recommended.", ver)
    if kind == K_RSVD:
        return Unknown("reserved PARTS packet kind; ignored", ver)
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
        if k < 1:
            raise WireError("k = 0")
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
    if len(body) < p + 2:
        raise WireError("truncated control")
    msgid = int.from_bytes(body[p:p + 2], "big")
    p += 2
    if sub == SUB_NACK:
        if len(body) < p + 2:
            raise WireError("truncated NACK")
        k, need = body[p], body[p + 1]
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


def dearmor85(s: str) -> bytes:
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
