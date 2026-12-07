"""SCRIBE encoding helpers: bytes of a list of ops as written into a D chunk, raw and zstd."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-ui/scribe")
from scribe import format as F
import zstandard as zstd

_ZC = zstd.ZstdCompressor(level=19)


def ops_bytes(ops) -> bytes:
    w = F.W()
    F.encode_ops(ops, w)
    return bytes(w.b)


def zsize(b: bytes) -> int:
    return len(_ZC.compress(b))


def card_bytes(ops, compress="robust", w=320, h=240) -> int:
    """a whole stream: header + H chunk + D chunk, per-chunk raw/zstd minimum when compress='robust'"""
    d = F.Doc()
    d.append(F.Chunk("H", [], w=w, h=h, bg=0))
    d.append(F.Chunk("D", list(ops)))
    return len(F.encode(d, compress=compress))
