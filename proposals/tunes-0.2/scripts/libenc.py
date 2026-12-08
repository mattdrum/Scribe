"""Encode a monophonic melody (list of (start_ql, dur_ql, midi)) as SCRIBE 1.0/0.2 audio ops,
and measure the encoded bytes with the existing encoder (scribe.format.encode_ops)."""
from __future__ import annotations
import os
import sys
from fractions import Fraction

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "scribe")))  # repo scribe package
from scribe import format as F  # noqa: E402

TPQ = 4  # 16th-note grid


def quantize(notes, tpq=TPQ):
    """notes: [(start_ql, dur_ql, midi)] -> (events [(tick, note, dur_ticks)], offgrid_count)
    tick = quarter-length * tpq. Overlaps are trimmed so a monophonic line never overlaps."""
    ev = []
    off = 0
    for s, d, p in sorted(notes, key=lambda x: x[0]):
        ts = s * tpq
        td = d * tpq
        a = int(round(ts)); b = int(round(ts + td))
        if ts != a or ts + td != b:
            off += 1
        if b <= a:
            b = a + 1
        ev.append([a, p, b - a])
    # trim overlaps (e.g. ties across voices) and drop exact duplicates
    out = []
    for e in ev:
        if out and e[0] < out[-1][0] + out[-1][2]:
            if e[0] == out[-1][0] and e[1] == out[-1][1]:
                continue
            out[-1][2] = max(1, e[0] - out[-1][0])
        out.append(e)
    return out, off


def notes_ops(events, tempo=None, program=None, ch=0):
    ops = []
    if tempo and int(tempo) != 120:
        ops.append(("TEMPO", int(tempo)))
    if program is not None:
        ops.append(("PROGRAM", ch, program))
    lst = []
    prev = 0
    for t, p, d in events:
        lst.append((t - prev, p, 100, d))
        prev = t
    ops.append(("NOTES", ch, lst))
    return ops


def ops_size(ops):
    w = F.W()
    F.encode_ops(ops, w)
    return len(w.b)


def ops_bytes(ops):
    w = F.W()
    F.encode_ops(ops, w)
    return bytes(w.b)
