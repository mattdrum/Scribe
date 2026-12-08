"""Reference resolution of a TUNE/TUNEX reference against the tunes library.

Output: a list of alpha-opcode audio ops (TEMPO/TPQ/PROGRAM/NOTES/PATDEF/PLAY/WAIT/CW/TONE/CHIRP)
that the existing receiver audio code (scribe.audio.clip_events) schedules, plus a status dict.
The tune starts at the clip cursor and does not move it (like NOTES)."""
from __future__ import annotations
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'scribe')))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scribe import format as F
import libfile

ALPHA_AUDIO = {"TEMPO", "TPQ", "PROGRAM", "NOTES", "PATDEF", "PLAY", "WAIT", "CW", "TONE", "CHIRP",
               "START", "START_KEY", "VOLUME"}


def load_library(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'library', 'tunes-starter-v1.stlb')):
    with open(path, 'rb') as f:
        return libfile.parse(f.read())


def decode_ops_bytes(b):
    return F.decode_ops(F.R(b), len(b))


def expand_events(ops):
    """Expand PATDEF/PLAY loops and NOTES into absolute-tick note events [(tick, note, dur, vel, ch)]."""
    pats = {}
    cur = 0
    ev = []
    for op in ops:
        n = op[0]
        if n == "PATDEF":
            _, pid, ch, lst = op
            t = 0; out = []
            vel = 100
            for item in lst:
                dt, note = item[0], item[1]
                t += dt
                if len(item) == 4:
                    vel, dur = item[2], item[3]
                else:
                    dur = item[2]
                out.append((t, note, dur, vel, ch))
            pats[pid] = out
        elif n == "PLAY":
            _, dt, pid, count, period = op
            cur += dt
            for c in range(count):
                for t, note, dur, vel, ch in pats[pid]:
                    ev.append((cur + c * period + t, note, dur, vel, ch))
        elif n == "WAIT":
            cur += op[1]
        elif n == "NOTES":
            _, ch, lst = op
            t = cur; vel = 100
            for item in lst:
                t += item[0]
                note = item[1]
                if len(item) == 4:
                    vel, dur = item[2], item[3]
                else:
                    dur = item[2]
                ev.append((t, note, dur, vel, ch))
        # TEMPO/PROGRAM/TPQ handled by caller
    return sorted(ev)


def events_to_notes_op(ev):
    lst = []
    prev = 0
    for t, note, dur, vel, ch in ev:
        lst.append((t - prev, note, vel, dur))
        prev = t
    return ("NOTES", 0, lst)


def bar_bounds(entry):
    """Bar start ticks; index = bar number (bar 0 = pickup when the entry has one). Adds the end tick."""
    return list(entry["bar_ticks"])


def resolve(ref, lib, clip_cursor=0):
    """ref: decoded dict from tune_ref.decode_ref. -> (ops, status)"""
    E = lib["entries"]
    tid = ref["id"]
    status = dict(id=tid, played=None, part97_music=False, title=None)
    entry = E.get(tid)
    inline = ref.get("fallback_ops")
    if entry is None or entry.get("retired"):
        status["reason"] = "unknown id" if entry is None else "retired id"
        if inline:
            ops = decode_ops_bytes(inline)
            status["played"] = "inline fallback"
            return ops, status
        status["played"] = "silent"
        status["title"] = ref.get("title") or (entry["text_fallback"] if entry else None)
        return [], status
    status["title"] = entry["title"]
    status["part97_music"] = bool(entry.get("music", True))
    ops = decode_ops_bytes(entry["ops_bytes"])
    tempo = entry["tempo"]
    tpq = entry.get("tpq", 4)
    program = entry.get("program")
    if ref.get("tempo") is not None:
        tempo = ref["tempo"]
    if ref.get("program") is not None:
        program = ref["program"]
    transpose = ref.get("transpose") or 0
    bars = ref.get("bars")
    primitives = not any(o[0] in ("NOTES", "PATDEF", "PLAY") for o in ops)
    if primitives:
        # CW / TONE / CHIRP entries: timing is in ticks of the entry's own tick grid.
        body = [o for o in ops if o[0] not in ("TEMPO", "TPQ", "PROGRAM")]
        if transpose or bars:
            status["ignored"] = "transpose/bars do not apply to CW/TONE/CHIRP entries"
    else:
        ev = expand_events(ops)
        if bars:
            bb = bar_bounds(entry)
            f, t = bars
            if f >= len(bb) or t < f:
                status["played"] = "silent"
                status["reason"] = "bar range outside the tune"
                return [], status
            start = bb[f]
            # end = start of bar t+1, or the end of the last note
            if t + 1 < len(bb):
                end = bb[t + 1]
            else:
                end = max((e[0] + e[2] for e in ev), default=start)
            cut = []
            for tick, note, dur, vel, ch in ev:
                if tick < start or tick >= end:
                    continue
                cut.append((tick - start, note, min(dur, end - tick), vel, ch))
            ev = cut
        if transpose:
            ev = [(t, max(0, min(127, n + transpose)), d, v, ch) for t, n, d, v, ch in ev]
        body = [events_to_notes_op(ev)]
    head = []
    if tempo != 120:
        head.append(("TEMPO", int(tempo)))
    if tpq != 4:
        head.append(("TPQ", int(tpq)))
    if program is not None:
        head.append(("PROGRAM", 0, int(program)))
    if ref.get("volume") is not None:
        head.append(("VOLUME", int(ref["volume"])))
    status["played"] = "library tune"
    return head + body, status
