"""Standard MIDI File (SMF) import/export for SCRIBE U chunks (notes, programs, tempo).
CW/TONE/CHIRP have no MIDI equivalent and are dropped on export."""
from __future__ import annotations
import struct
from .audio import clip_events  # noqa


def _vlq(v):
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.append((v & 0x7F) | 0x80); v >>= 7
    return bytes(reversed(out))


def _track(events):
    """events: list of (abs_tick, bytes) -> MTrk chunk"""
    data = bytearray()
    prev = 0
    for t, msg in sorted(events, key=lambda e: (e[0], e[1][0] & 0xF0 == 0x90)):
        data += _vlq(t - prev) + msg
        prev = t
    data += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(data)) + bytes(data)


def export_mid(ops):
    """U-chunk ops -> SMF format 1 bytes (division = TPQ)."""
    bpm, tpq = 120, 4
    prog = {}
    blocks = []
    for op in ops:
        if op[0] == "TEMPO":
            bpm = op[1]
        elif op[0] == "TPQ":
            tpq = op[1]
        elif op[0] == "PROGRAM":
            prog[op[1]] = op[2]
        elif op[0] == "NOTES":
            blocks.append(op)
    tracks = [_track([(0, b"\xff\x51\x03" + struct.pack(">I", round(60e6 / bpm))[1:])])]
    # (cursor offsets from WAIT before a NOTES block are not used by our builder)
    for _, ch, notes in blocks:
        ev = []
        if ch in prog:
            ev.append((0, bytes([0xC0 | ch, prog[ch]])))
        t = 0
        for dt, n, v, d in notes:
            t += dt
            ev.append((t, bytes([0x90 | ch, n, v])))
            ev.append((t + d, bytes([0x80 | ch, n, 0])))
        tracks.append(_track(ev))
    hdr = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), tpq)
    return hdr + b"".join(tracks)


def export_mid_expanded(ops):
    """Like export_mid, but PATDEF/PLAY patterns are expanded and WAIT/START offsets are
    honoured, so the file holds every note the receiver would play. Returns None when the
    clip has no notes (CW, TONE and CHIRP have no SMF form)."""
    bpm, tpq = 120, 4
    prog = {}
    for op in ops:
        if op[0] == "TEMPO":
            bpm = op[1]
        elif op[0] == "TPQ":
            tpq = op[1]
        elif op[0] == "PROGRAM":
            prog[op[1]] = op[2]
    _start, events, _vol = clip_events(ops)
    sec = 60.0 / (bpm * tpq)
    by_ch = {}
    for kind, t, p in events:
        if kind != "note":
            continue
        on = round(t / sec)
        off = on + max(1, round(p["dur"] / sec))
        ev = by_ch.setdefault(p["ch"], [])
        ev.append((on, bytes([0x90 | p["ch"], p["note"], p["vel"]])))
        ev.append((off, bytes([0x80 | p["ch"], p["note"], 0])))
    if not by_ch:
        return None
    tracks = [_track([(0, b"\xff\x51\x03" + struct.pack(">I", round(60e6 / bpm))[1:])])]
    for ch in sorted(by_ch):
        ev = list(by_ch[ch])
        if ch in prog:
            ev.append((0, bytes([0xC0 | ch, prog[ch]])))
        tracks.append(_track(ev))
    hdr = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), tpq)
    return hdr + b"".join(tracks)


def import_mid(data, tpq_out=4):
    """SMF bytes -> U-chunk ops (notes quantised to tpq_out ticks/quarter)."""
    assert data[:4] == b"MThd"
    _, fmt, ntrk, div = struct.unpack(">IHHH", data[4:14])
    pos = 14
    bpm = 120
    notes = {}
    progs = {}
    for _ in range(ntrk):
        assert data[pos:pos + 4] == b"MTrk"
        ln = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        p, end = pos + 8, pos + 8 + ln
        t = 0
        run = 0
        on = {}
        while p < end:
            v = 0
            while True:
                b = data[p]; p += 1
                v = (v << 7) | (b & 0x7F)
                if not b & 0x80:
                    break
            t += v
            st = data[p]
            if st & 0x80:
                p += 1
                if st < 0xF0:
                    run = st
            else:
                st = run
            if st == 0xFF:
                typ = data[p]; p += 1
                l2 = 0
                while True:
                    b = data[p]; p += 1
                    l2 = (l2 << 7) | (b & 0x7F)
                    if not b & 0x80:
                        break
                if typ == 0x51:
                    bpm = round(60e6 / int.from_bytes(data[p:p + 3], "big"))
                p += l2
            elif st in (0xF0, 0xF7):
                l2 = data[p]; p += 1 + l2
            else:
                kind, ch = st & 0xF0, st & 0x0F
                if kind in (0xC0, 0xD0):
                    a = data[p]; p += 1
                    if kind == 0xC0:
                        progs[ch] = a
                else:
                    a, b2 = data[p], data[p + 1]; p += 2
                    if kind == 0x90 and b2 > 0:
                        on[(ch, a)] = (t, b2)
                    elif kind in (0x80, 0x90) and (ch, a) in on:
                        t0, vel = on.pop((ch, a))
                        q = lambda x: round(x * tpq_out / div)  # noqa
                        notes.setdefault(ch, []).append((q(t0), a, vel, max(1, q(t) - q(t0))))
        pos = end
    from .audio import AudioBuilder
    ab = AudioBuilder(tempo=bpm, tpq=tpq_out)
    for ch, p in progs.items():
        ab.program(ch, p)
    for ch, ns in notes.items():
        for t, n, v, d in ns:
            ab.note(ch, t, n, v, d)
    return ab.ops()
