"""Progressive reception: render whatever whole chunks have arrived and say what is missing.

SCRIBE messages are a stream header followed by self-framed chunks (coarse to fine). A fragment
that never arrives therefore costs only the chunks that overlap it. Fragments carry a chunk-boundary pointer
(PART header P field), so after a gap the receiver can re-synchronise on the next fragment that did arrive.
This module needs only the data fragments received so far; parity is used by the receiver when it can finish the
message outright.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from .. import hdr02, reassembly as guard
from ..format import CORE_VERSION, DEFAULT_LIBSET, ReceiveFuel, ReceiveWorkLimit, decode
from . import chunkmap


@dataclass
class Salvage:
    stream: bytes                  # header + the chunks that arrived whole: a valid SCRIBE stream
    k: int
    received: int                  # data fragments present
    missing: list                  # data fragment indices still missing
    missing_bytes: int
    total_bytes: int | None
    chunks: list = field(default_factory=list)   # (start, length, type or '?', 'ok'|'incomplete'|'corrupt')
    header_known: bool = True
    complete: bool = False
    notice: str = ""

    def doc(self):
        """Decode the salvaged stream (best-effort) and attach the missing-data notice so the renderer shows it."""
        d = decode(self.stream, policy="best-effort")
        if self.notice:
            d.warnings = tuple(d.warnings) + (self.notice,)
        return d


def salvage(shards: dict, k: int, s: int | None, tail: int | None, ptrs: dict | None = None, *, fuel: ReceiveFuel | None = None) -> Salvage:
    guard.check_count(k, 255)
    ptrs = ptrs or {}
    if len(shards) > 256 or len(ptrs) > 255:
        raise guard.ReassemblyError("too many PARTS fragments or pointers")
    data = {}
    used = 0
    for i, v in shards.items():
        # k is the data count, not the parity namespace; parity is still valid through 255.
        guard.check_index(i, 256)
        used = guard.add_bytes(used, len(v))
        if i < k:
            data[i] = v
    if s is None:
        s = max((len(v) for i, v in data.items() if i < k - 1), default=None) or (len(data[k - 1]) if (k - 1) in data else 0)
    total = guard.reconstruction_size(k, s, tail)
    for i, v in data.items():
        width = tail if i == k - 1 and tail is not None else s
        if len(v) != width:
            raise guard.ReassemblyError("fragment does not match reconstruction geometry")
    for i in ptrs:
        guard.check_index(i, k)
    buf = bytearray(total)
    have = bytearray(total)
    for i, v in data.items():
        buf[i * s:i * s + len(v)] = v
        have[i * s:i * s + len(v)] = b"\x01" * len(v)
    missing = [i for i in range(k) if i not in data]
    missing_bytes = sum((tail if (i == k - 1 and tail is not None) else s) for i in missing)
    avail = have.__getitem__
    fuel = ReceiveFuel() if fuel is None else fuel
    # Geometry checks guarantee whole, contiguous shards; locate the prefix
    # with one lookup per shard rather than scanning its bytes again.
    pre = 0
    for i in range(k):
        shard = data.get(i)
        if shard is None:
            break
        pre += len(shard)
    view = memoryview(buf)
    header = bytes([CORE_VERSION, 0, DEFAULT_LIBSET])
    if pre and hdr02.is_v02(buf[0]):
        # Keep the received grammar, NOCRC and LITE. The implicit libset is the default.
        header = bytes([buf[0] & ~(hdr02.MSG | hdr02.CANVAS | hdr02.LIBSET), 0])
    hl = None
    found = {}
    limited = False
    try:
        hl = chunkmap.header_len(buf, pre, fuel=fuel) if pre else None
        starts = {hl} if hl is not None else set()
        if hl is not None:
            header = view[:hl]
        if pre:  # Pointers locate frames, but only byte 0 tells us how to decode them.
            for i, p in ptrs.items():
                if i in data and 0 <= p < len(data[i]):
                    starts.add(i * s + p)
        used = len(header)
        with_crc = chunkmap.has_crc(header)
        for st in sorted(starts):
            p = st
            while p < total and p not in found:
                status, typ, stop = chunkmap.chunk_at(buf, p, total, avail, fuel=fuel,
                                                      crc=with_crc)
                if status == "ok":
                    # Independent resyncs can overlap; count even the overlap in the output.
                    used = guard.add_bytes(used, stop - p)
                    found[p] = (stop - p, typ, "ok")
                    p = stop
                else:
                    found[p] = (max(stop - p, 0), typ or "?", "incomplete" if status == "short" else "corrupt")
                    break
    except ReceiveWorkLimit:
        # Preserve previously verified siblings; no further candidate is examined.
        limited = True
    # an 'incomplete' entry may be superseded by an 'ok' discovered from another start; keep best per start
    chunks = [(a, n, t, st) for a, (n, t, st) in sorted(found.items())]
    ok = [(a, n) for a, n, t, st in chunks if st == "ok"]
    stream = b"".join([header, *(view[a:a + n] for a, n in ok)])
    complete = bool(pre) and not missing and not limited
    sv = Salvage(stream, k, len(data), missing, missing_bytes, total, chunks, hl is not None, complete)
    if not complete or any(st != "ok" for *_, st in chunks):
        parts = [f"PARTIAL: {len(data)} of {k} fragments received"]
        if missing:
            ms = ", ".join(f"#{i}" for i in missing[:6]) + ("..." if len(missing) > 6 else "")
            pct = 100.0 * missing_bytes / max(total, 1)
            parts.append(f"{len(missing)} missing ({ms}; about {pct:.0f}% of the data)")
        nin = sum(1 for c in chunks if c[3] != "ok")
        parts.append(f"{len(ok)} chunk(s) arrived whole" + (f", {nin} cut by a gap" if nin else ""))
        if not pre:
            parts.append("stream header not received, grammar unknown")
        elif not sv.header_known:
            parts.append("stream header not received, defaults assumed")
        if limited:
            parts.append("receive work budget reached; stopped checking further chunks")
        parts.append("Rendering available data. Repair requested or more packets needed.")
        sv.notice = ". ".join(parts)
    return sv


def salvage_slot(slot) -> Salvage:
    """Salvage from a receiver Slot (see receiver.Receiver.partial / the 'expired' event)."""
    return salvage(slot.shards, slot.k, slot.shard_len, slot.tail, slot.ptrs)


def render_partial(sv: Salvage, path=None, **kw):
    from ..render import render_png
    return render_png(sv.doc(), path, **kw)
