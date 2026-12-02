"""Chunk framing of a SCRIBE stream, walked without decoding (type, varint length, payload, CRC-16).
Used by the sender to compute chunk-boundary pointers and by the receiver to salvage whole chunks from a
partly received message. Mirrors scribe.format; nothing here interprets chunk contents."""
from __future__ import annotations
from ..format import crc16


def _uv(b: bytes, p: int, end: int):
    v = sh = 0
    while True:
        if p >= end:
            raise IndexError
        x = b[p]
        p += 1
        v |= (x & 0x7F) << sh
        sh += 7
        if not x & 0x80:
            return v, p
        if sh > 35:
            raise ValueError


def header_len(b: bytes, end: int | None = None) -> int | None:
    """Length of the stream header (version u8, caps varint, libset varint [+ explicit library list])."""
    end = len(b) if end is None else end
    try:
        if end < 1 or b[0] >= 0x80 or b[0] == 0:
            return None
        p = 1
        _, p = _uv(b, p, end)
        libset, p = _uv(b, p, end)
        if libset == 0:
            n, p = _uv(b, p, end)
            for _ in range(n):
                _, p = _uv(b, p, end)
                _, p = _uv(b, p, end)
                p += 2
            if p > end:
                return None
        return p
    except (IndexError, ValueError):
        return None


def chunk_at(b, p: int, end: int | None = None, avail=None):
    """Try to read one chunk starting at p. Returns (status, typ, stop):
    status 'ok' (whole chunk present, CRC good), 'crc' (present but CRC bad), 'short' (bytes missing / not available)."""
    end = len(b) if end is None else end
    try:
        if p >= end or (avail and not avail(p)):
            return "short", None, p
        t = b[p] & 0x7F
        n, q = _uv_av(b, p + 1, end, avail)
        stop = q + n + 2
        if stop > end or (avail and not avail_range(avail, p, stop)):
            return "short", chr(t), stop
        if crc16(bytes(b[p:q + n])) != int.from_bytes(b[q + n:stop], "big"):
            return "crc", chr(t), stop
        return "ok", chr(t), stop
    except (IndexError, ValueError):
        return "short", None, p


def _uv_av(b, p, end, avail):
    v = sh = 0
    while True:
        if p >= end or (avail and not avail(p)):
            raise IndexError
        x = b[p]
        p += 1
        v |= (x & 0x7F) << sh
        sh += 7
        if not x & 0x80:
            return v, p
        if sh > 35:
            raise ValueError


def avail_range(avail, a, b):
    return all(avail(i) for i in range(a, b))


def spans(stream: bytes):
    """Return (header_len, [(start, end, type)]) if the stream is a clean sequence of valid chunks, else None."""
    h = header_len(stream)
    if h is None:
        return None
    out = []
    p = h
    while p < len(stream):
        st, t, stop = chunk_at(stream, p)
        if st != "ok":
            return None
        out.append((p, stop, t))
        p = stop
    return h, out
