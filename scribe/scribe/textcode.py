"""STX1: short-text coder for free text (standard library id 6).

A static order-2/order-1 character model with an integer arithmetic coder.
The model tables are a pre-installed standard library (lib/stx1.bin), so nothing
about the model is sent. Normative rules:

* alphabet: the 95 printable ASCII chars (0x20-0x7E), '\\n', and EOS = 97 symbols.
  A string with any other character is sent raw (UTF-8).
* context: the two previous symbols (the start context is two spaces). If the pair
  has an order-2 table, use it; otherwise use the order-1 table of the previous symbol.
* coder: 32-bit binary arithmetic coder (Witten-Neal-Cleary), MSB first. The encoder
  ends with EOS and the 2-bit flush; trailing zero bytes are dropped. The decoder
  reads past the end as zero bits.
"""
from __future__ import annotations
import hashlib
import struct
import zlib
from functools import lru_cache
from .resources import RESOURCE_ROOT

import numpy as np

ALPHA = [chr(c) for c in range(32, 127)] + ["\n"]
EOS = len(ALPHA)                 # 96
NSYM = EOS + 1                   # 97
IDX = {c: i for i, c in enumerate(ALPHA)}
SPACE = IDX[" "]
LIB = RESOURCE_ROOT / "scribe" / "lib" / "stx1.bin"
TOTAL_BITS = 15

TOP = (1 << 32) - 1
HALF = 1 << 31
QTR = 1 << 30


# ------------------------------------------------------------------ model
def build_model(text: str, k2=3000, path=LIB):
    """Train tables from a corpus and write lib/stx1.bin. Run once (tools/build_stx.py)."""
    seq = [IDX.get(c, None) for c in text]
    # split into "strings": each line ends with EOS
    syms = []
    for line in text.split("\n"):
        line = "".join(c for c in line if c in IDX)
        if not line.strip():
            continue
        syms.append([IDX[c] for c in line] + [EOS])
    c0 = np.zeros(NSYM)
    c1 = np.zeros((NSYM, NSYM))
    c2 = {}
    for s in syms:
        a = b = SPACE
        for x in s:
            c0[x] += 1
            c1[b, x] += 1
            c2.setdefault((a, b), np.zeros(NSYM))[x] += 1
            a, b = b, x
    p0 = (c0 + 1) / (c0.sum() + NSYM)
    p1 = (c1 + 8 * p0) / (c1.sum(1, keepdims=True) + 8)
    keep = sorted(c2, key=lambda k: -c2[k].sum())[:k2]
    keep.sort()
    tabs = []
    scale = (1 << TOTAL_BITS) - NSYM
    t1 = np.floor(p1 * scale).astype(np.int64) + 1
    for k in keep:
        n = c2[k]
        p = (n + 12 * p1[k[1]]) / (n.sum() + 12)
        tabs.append(np.floor(p * scale).astype(np.int64) + 1)
    t2 = np.array(tabs, dtype=np.uint16)
    hdr = struct.pack("<4sHH", b"STX1", NSYM, len(keep))
    keys = np.array([a * NSYM + b for a, b in keep], dtype=np.uint16).tobytes()
    raw = hdr + keys + t1.astype(np.uint16).tobytes() + t2.tobytes()
    path.write_bytes(zlib.compress(raw, 9))
    return raw


@lru_cache(None)
def model():
    raw = zlib.decompress(LIB.read_bytes())
    _, nsym, k2 = struct.unpack("<4sHH", raw[:8])
    off = 8
    keys = np.frombuffer(raw, np.uint16, k2, off); off += 2 * k2
    t1 = np.frombuffer(raw, np.uint16, nsym * nsym, off).reshape(nsym, nsym); off += 2 * nsym * nsym
    t2 = np.frombuffer(raw, np.uint16, k2 * nsym, off).reshape(k2, nsym)
    ctx2 = {int(k): i for i, k in enumerate(keys)}
    cum1 = [np.concatenate([[0], np.cumsum(r)]).tolist() for r in t1.astype(np.int64)]
    cum2 = [np.concatenate([[0], np.cumsum(r)]).tolist() for r in t2.astype(np.int64)]
    return ctx2, cum1, cum2, hashlib.sha256(raw).digest()


def lib_hash():
    return model()[3][:4]


def _cum(a, b):
    ctx2, cum1, cum2, _ = model()
    i = ctx2.get(a * NSYM + b)
    return cum2[i] if i is not None else cum1[b]


def codable(s: str) -> bool:
    return all(c in IDX for c in s)


# ------------------------------------------------------------------ coder
def encode(s: str) -> bytes:
    lo, hi, pending = 0, TOP, 0
    bits = []

    def out(bit):
        nonlocal pending
        bits.append(bit)
        bits.extend([1 - bit] * pending)
        pending = 0
    a = b = SPACE
    for x in [IDX[c] for c in s] + [EOS]:
        cum = _cum(a, b)
        tot = cum[-1]
        rng = hi - lo + 1
        hi = lo + rng * cum[x + 1] // tot - 1
        lo = lo + rng * cum[x] // tot
        while True:
            if hi < HALF:
                out(0)
            elif lo >= HALF:
                out(1); lo -= HALF; hi -= HALF
            elif lo >= QTR and hi < HALF + QTR:
                pending += 1; lo -= QTR; hi -= QTR
            else:
                break
            lo = lo * 2; hi = hi * 2 + 1
        a, b = b, x
    pending += 1
    out(0 if lo < QTR else 1)
    while len(bits) % 8:
        bits.append(0)
    by = bytearray()
    for i in range(0, len(bits), 8):
        v = 0
        for bt in bits[i:i + 8]:
            v = v << 1 | bt
        by.append(v)
    while by and by[-1] == 0:
        by.pop()
    return bytes(by)


MAX_OUTPUT = 1_048_576
MAX_STRING = 100_000
OUTPUT_ERR = "STX1 expanded text exceeds receive limit"


class DecodeTextLimit(ValueError):
    pass


class DecodeTextArithmetic(ValueError):
    pass


def decode(data: bytes, max_len=MAX_STRING, *, fuel=None) -> str:
    def bit_iter():
        for by in data:
            for k in range(7, -1, -1):
                yield (by >> k) & 1
        while True:
            yield 0
    it = bit_iter()
    if fuel is not None:
        fuel.charge(32)
    v = 0
    for _ in range(32):
        v = v << 1 | next(it)
    lo, hi = 0, TOP
    a = b = SPACE
    out = []
    while True:
        if fuel is not None:
            fuel.charge(1)
        if not lo <= v <= hi <= TOP:
            raise DecodeTextArithmetic("invalid STX1 arithmetic state")
        cum = _cum(a, b)
        tot = cum[-1]
        rng = hi - lo + 1
        target = ((v - lo + 1) * tot - 1) // rng
        # binary search the symbol
        l, r = 0, NSYM - 1
        while l < r:
            mid = (l + r + 1) // 2
            if cum[mid] <= target:
                l = mid
            else:
                r = mid - 1
        x = l
        hi = lo + rng * cum[x + 1] // tot - 1
        lo = lo + rng * cum[x] // tot
        if not lo <= v <= hi <= TOP:
            raise DecodeTextArithmetic("invalid STX1 arithmetic state")
        while True:
            if hi < HALF:
                pass
            elif lo >= HALF:
                lo -= HALF; hi -= HALF; v -= HALF
            elif lo >= QTR and hi < HALF + QTR:
                lo -= QTR; hi -= QTR; v -= QTR
            else:
                break
            if fuel is not None:
                fuel.charge(1)
            lo = lo * 2; hi = hi * 2 + 1; v = v * 2 + next(it)
        if x == EOS:
            return "".join(out)
        if len(out) >= max_len or (fuel is not None and not fuel.stx_remaining):
            raise DecodeTextLimit(OUTPUT_ERR)
        if fuel is not None:
            fuel.stx_remaining -= 1
        out.append(ALPHA[x])
        a, b = b, x
