"""Chunk framing of a SCRIBE stream, walked without decoding (type, varint length, payload, CRC-16).
Used by the sender to compute chunk-boundary pointers and by the receiver to salvage whole chunks from a
partly received message. Mirrors scribe.format; nothing here interprets chunk contents."""
from __future__ import annotations
from .. import hdr02
from ..format import R, ReceiveFuel, ReceiveWorkLimit, crc16


def has_crc(b) -> bool:
    """False only for a grammar-2 stream whose byte 0 sets NOCRC (its chunks carry no CRC-16)."""
    return not (len(b) > 0 and hdr02.is_v02(b[0]) and b[0] & hdr02.NOCRC)


def _uv(b: bytes, p: int, end: int, fuel=None):
    v = sh = 0
    while True:
        if fuel is not None:
            fuel.charge(1)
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


def header_len(b: bytes, end: int | None = None, *, fuel=None) -> int | None:
    """Length of the complete stream header available within the contiguous prefix."""
    end = len(b) if end is None else end
    try:
        if fuel is not None:
            fuel.charge(1)
        if end >= 1 and hdr02.is_v02(b[0]):
            r = R(b, end=min(end, len(b)), fuel=fuel if fuel is not None else ReceiveFuel())
            byte = r.u8()
            hdr02.read_header(r, byte)
            return r.p
        if end < 1 or b[0] >= 0x80 or b[0] == 0:
            return None
        p = 1
        _, p = _uv(b, p, end, fuel)
        libset, p = _uv(b, p, end, fuel)
        if libset == 0:
            n, p = _uv(b, p, end, fuel)
            # Each entry takes at least two single-byte varints and a two-byte hash.
            if n > (end - p) // 4:
                return None
            for _ in range(n):
                _, p = _uv(b, p, end, fuel)
                _, p = _uv(b, p, end, fuel)
                if fuel is not None:
                    fuel.charge(2)
                p += 2
                if p > end:
                    return None
        return p
    except ReceiveWorkLimit:
        raise
    except (IndexError, ValueError):
        return None


def chunk_at(b, p: int, end: int | None = None, avail=None, *, fuel=None, crc=True):
    """Read one candidate chunk; a supplied ledger charges scans and CRC before doing the work.

    Returns (status, typ, stop); status is 'ok', 'crc', or 'short'.
    Budget exhaustion propagates so a caller can stop attempting other candidates.
    """
    end = len(b) if end is None else end
    try:
        if fuel is not None:
            fuel.charge(1)
        if p >= end or (avail and not avail(p)):
            return "short", None, p
        t = b[p] & 0x7F
        n, q = _uv_av(b, p + 1, end, avail, fuel)
        stop = q + n + (2 if crc else 0)
        if stop > end:
            return "short", chr(t), stop
        if avail:
            if fuel is not None:
                fuel.charge(stop - p)
            if not avail_range(avail, p, stop):
                return "short", chr(t), stop
        if fuel is not None:
            fuel.charge(stop - p)
        view = memoryview(b)
        if crc and crc16(view[p:stop - 2]) != int.from_bytes(view[stop - 2:stop], "big"):
            return "crc", chr(t), stop
        return "ok", chr(t), stop
    except ReceiveWorkLimit:
        raise
    except (IndexError, ValueError):
        return "short", None, p


def _uv_av(b, p, end, avail, fuel=None):
    v = sh = 0
    while True:
        if fuel is not None:
            fuel.charge(1)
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
        st, t, stop = chunk_at(stream, p, crc=has_crc(stream))
        if st != "ok":
            return None
        out.append((p, stop, t))
        p = stop
    return h, out
