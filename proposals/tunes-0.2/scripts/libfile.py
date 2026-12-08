"""Binary Tunes and Music library file (receiver-side data, never sent on the air).

Layout (little-endian ULEB128 'u' as in SCRIBE):
  magic 'STUN' (4)  u format_version=1  u library_id  u library_version  u entry_count
  index: entry_count x (u id, u offset_from_data_start)   -- sorted by id, includes retired ids
  groups: u n, n x str
  data: entries, each:
     b flags   bit0 retired, bit1 excerpt, bit2 has_pickup, bit3 music (Part 97 music flag; 0 = signal/CW)
     u group
     u tempo (quarter bpm)
     b tpq
     b program (GM, 0xFF = none)
     bar table, one of:
       u nbars (>= 1), nbars x u bar_start_tick          -- explicit list (meter changes)
       u 0, u nbars, u full_bar_ticks, u pickup_ticks    -- uniform bars (all 253 seed entries)
     str title
     str text_fallback
     u ops_len, ops bytes (alpha/0.2 audio ops: NOTES/PATDEF/PLAY/CW/TONE/CHIRP/TEMPO/PROGRAM)
"""
from __future__ import annotations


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


def rd_uleb(b, p):
    v = 0; s = 0
    while True:
        x = b[p]; p += 1
        v |= (x & 0x7F) << s
        if not x & 0x80:
            return v, p
        s += 7


def s_(t):
    e = t.encode("utf-8")
    return uleb(len(e)) + e


def rd_s(b, p):
    n, p = rd_uleb(b, p)
    return b[p:p + n].decode("utf-8"), p + n



def is_uniform(bars, pickup):
    if len(bars) < 2:
        return True
    diffs = [bars[k + 1] - bars[k] for k in range(len(bars) - 1)]
    body = diffs[1:] if pickup else diffs
    return len(set(body)) <= 1


def full_bar_len(bars, pickup):
    if len(bars) < 2:
        return 0
    diffs = [bars[k + 1] - bars[k] for k in range(len(bars) - 1)]
    body = diffs[1:] if pickup else diffs
    return int(body[0]) if body else int(diffs[0])


def build(entries, groups, library_id=14, library_version=1):
    gidx = {g: i for i, g in enumerate(groups)}
    blobs = []
    for e in sorted(entries, key=lambda e: e["id"]):
        flags = ((1 if e.get("retired") else 0) | (2 if e.get("excerpt") else 0) |
                 (4 if e.get("pickup") else 0) | (8 if e.get("music", True) else 0))
        b = bytearray([flags])
        b += uleb(gidx[e["group"]])
        b += uleb(int(e["tempo"]))
        b.append(int(e.get("tpq", 4)))
        b.append(0xFF if e.get("program") is None else int(e["program"]))
        bars = e.get("bar_ticks", [])
        if is_uniform(bars, e.get("pickup", False)):
            full = full_bar_len(bars, e.get("pickup", False))
            pickup = int(bars[1]) if e.get("pickup", False) and len(bars) > 1 else 0
            b += uleb(0)                      # nbars = 0: uniform form follows
            b += uleb(len(bars)) + uleb(full) + uleb(pickup)
        else:
            b += uleb(len(bars))
            for t in bars:
                b += uleb(int(t))
        b += s_(e["title"])
        b += s_(e["text_fallback"])
        ops = e["ops_bytes"]
        b += uleb(len(ops)) + ops
        blobs.append((e["id"], bytes(b)))
    data = bytearray()
    index = bytearray()
    for i, blob in blobs:
        index += uleb(i) + uleb(len(data))
        data += blob
    head = b"STUN" + uleb(1) + uleb(library_id) + uleb(library_version) + uleb(len(blobs))
    g = uleb(len(groups)) + b"".join(s_(x) for x in groups)
    return bytes(head + index + g + data)


def parse(buf):
    assert buf[:4] == b"STUN"
    p = 4
    fv, p = rd_uleb(buf, p); lid, p = rd_uleb(buf, p); lv, p = rd_uleb(buf, p); n, p = rd_uleb(buf, p)
    idx = []
    for _ in range(n):
        i, p = rd_uleb(buf, p); o, p = rd_uleb(buf, p); idx.append((i, o))
    ng, p = rd_uleb(buf, p)
    groups = []
    for _ in range(ng):
        s, p = rd_s(buf, p); groups.append(s)
    base = p
    out = {}
    for i, o in idx:
        q = base + o
        flags = buf[q]; q += 1
        g, q = rd_uleb(buf, q); tempo, q = rd_uleb(buf, q)
        tpq = buf[q]; prog = buf[q + 1]; q += 2
        nb, q = rd_uleb(buf, q)
        bars = []
        if nb == 0:
            nbars, q = rd_uleb(buf, q)
            full, q = rd_uleb(buf, q); pickup, q = rd_uleb(buf, q)
            if pickup:
                bars = [0] + [pickup + k * full for k in range(nbars - 1)] if nbars else [0]
            else:
                bars = [k * full for k in range(nbars)]
        for _ in range(nb):
            t, q = rd_uleb(buf, q); bars.append(t)
        title, q = rd_s(buf, q); fb, q = rd_s(buf, q)
        ln, q = rd_uleb(buf, q)
        ops = buf[q:q + ln]
        out[i] = dict(retired=bool(flags & 1), excerpt=bool(flags & 2), pickup=bool(flags & 4),
                      music=bool(flags & 8), group=groups[g], tempo=tempo, tpq=tpq,
                      program=None if prog == 0xFF else prog, bar_ticks=bars, title=title,
                      text_fallback=fb, ops_bytes=ops)
    return dict(format_version=fv, library_id=lid, library_version=lv, entries=out, index=idx)
