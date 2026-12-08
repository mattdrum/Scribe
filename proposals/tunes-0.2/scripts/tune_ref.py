"""Reference model for the proposed 0.2 TUNE (0x95) and TUNEX (0x96) ops.

Wire (0.2 numbering, audio family, plain codes 0x95 TUNE and 0x96 TUNEX; 0xD2 released):
  0x95 TUNE   u id
  0x96 TUNEX  u len  u id  b flags  [fields in bit order]
flags: bit0 tempo (u quarter-bpm), bit1 transpose (z zigzag -> signed semitones),
       bit2 program (u GM 0-127), bit3 volume (b 0-255),
       bit4 bar range (u from_bar, u to_bar; both inclusive),
       bit5 inline fallback (u n, n bytes of audio ops),
       bit6 inline title fallback (str), bit7 reserved for a future length-delimited field
Unknown flag bits: the receiver uses len to skip the rest of the body after the fields it knows.
"""
from __future__ import annotations

TUNE = 0x95
TUNEX = 0x96
F_TEMPO, F_TRANSPOSE, F_PROGRAM, F_VOLUME, F_BARS, F_FALLBACK, F_TITLE = (1, 2, 4, 8, 16, 32, 64)


def uleb(v):
    out = bytearray()
    while True:
        x = v & 0x7F
        v >>= 7
        if v:
            out.append(x | 0x80)
        else:
            out.append(x)
            return bytes(out)


def rd_uleb(b, p, end=None):
    v = 0; s = 0
    while True:
        if end is not None and p >= end:
            raise ValueError("uleb overrun")
        x = b[p]; p += 1
        v |= (x & 0x7F) << s
        if not x & 0x80:
            return v, p
        s += 7
        if s > 28:
            raise ValueError("uleb too long")


def zigzag(n):
    return (n << 1) if n >= 0 else ((-n) << 1) - 1


def unzigzag(z):
    return (z >> 1) if z % 2 == 0 else -((z + 1) >> 1)


def encode_tune(id_):
    if id_ == 0:
        raise ValueError("tune id 0 is reserved")
    return bytes([TUNE]) + uleb(id_)


def encode_tunex(id_, tempo=None, transpose=None, program=None, volume=None, bars=None,
                 fallback_ops=None, title=None):
    if id_ == 0:
        raise ValueError("tune id 0 is reserved")
    flags = 0
    body = bytearray()
    if tempo is not None:
        flags |= F_TEMPO; body += uleb(int(tempo))
    if transpose is not None:
        flags |= F_TRANSPOSE; body += uleb(zigzag(int(transpose)))
    if program is not None:
        flags |= F_PROGRAM; body += uleb(int(program))
    if volume is not None:
        flags |= F_VOLUME; body.append(int(volume))
    if bars is not None:
        flags |= F_BARS; body += uleb(bars[0]) + uleb(bars[1])
    if fallback_ops is not None:
        flags |= F_FALLBACK; body += uleb(len(fallback_ops)) + fallback_ops
    if title is not None:
        t = title.encode("utf-8")
        flags |= F_TITLE; body += uleb(len(t)) + t
    inner = uleb(id_) + bytes([flags]) + bytes(body)
    return bytes([TUNEX]) + uleb(len(inner)) + inner


def decode_ref(b, p=0):
    """Decode one TUNE/TUNEX at p -> (dict, next_p)."""
    code = b[p]; p += 1
    if code == TUNE:
        i, p = rd_uleb(b, p)
        if i == 0:
            raise ValueError("tune id 0 is reserved")
        return dict(op="TUNE", id=i), p
    if code != TUNEX:
        raise ValueError("not a tune op")
    ln, p = rd_uleb(b, p)
    end = p + ln
    i, q = rd_uleb(b, p, end)
    if i == 0:
        raise ValueError("tune id 0 is reserved")
    flags = b[q]; q += 1
    d = dict(op="TUNEX", id=i, flags=flags)
    if flags & F_TEMPO:
        d["tempo"], q = rd_uleb(b, q, end)
    if flags & F_TRANSPOSE:
        z, q = rd_uleb(b, q, end); d["transpose"] = unzigzag(z)
    if flags & F_PROGRAM:
        d["program"], q = rd_uleb(b, q, end)
    if flags & F_VOLUME:
        d["volume"] = b[q]; q += 1
    if flags & F_BARS:
        a, q = rd_uleb(b, q, end); c, q = rd_uleb(b, q, end); d["bars"] = [a, c]
    if flags & F_FALLBACK:
        n, q = rd_uleb(b, q, end); d["fallback_ops"] = bytes(b[q:q + n]); q += n
    if flags & F_TITLE:
        n, q = rd_uleb(b, q, end); d["title"] = bytes(b[q:q + n]).decode("utf-8"); q += n
    d["unknown_flag_bits"] = flags & 0x80
    return d, end
