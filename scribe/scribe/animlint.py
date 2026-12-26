"""Authoring-time lint for animation loop seams.

Not a decoder or renderer check: a looping TIMELINE whose cycling TRACK
periods do not divide the duration (within one 10 ms tick) jumps at the
wrap. Non-cycling tracks whose last key value differs from the first
also jump; that note is lower severity. Nothing here is written into
the file or shown to a receiver.
"""
from __future__ import annotations
import sys
import warnings

CYCLE = 0x80


class ScribeLintWarning(UserWarning):
    """An authoring issue that does not affect decode or render."""


def format_seconds(ticks):
    """1400 -> '14 s'; 750 -> '7.5 s'; 701 -> '7.01 s'."""
    ticks = int(ticks)
    if ticks % 100 == 0:
        return f"{ticks // 100} s"
    return f"{ticks / 100:.2f}".rstrip("0") + " s"


def divides_within_tick(duration, period):
    """True when some positive integer number of periods lands within 1 tick of duration."""
    if period <= 0:
        return True
    n = max(1, int(round(duration / period)))
    return abs(n * period - duration) <= 1


def _chunks(doc):
    if doc is None:
        return []
    chunks = getattr(doc, "chunks", None)
    if chunks is not None and not isinstance(doc, (list, tuple)):
        return chunks
    return list(doc)


def _timeline(chunks):
    """Last TIMELINE in the document, matching the reference renderer."""
    found = None
    for chunk in chunks:
        if getattr(chunk, "type", None) != "A":
            continue
        for op in getattr(chunk, "ops", ()) or ():
            if op and op[0] == "TIMELINE" and len(op) >= 4:
                found = op
    return found


def _divisors(n):
    out = []
    if n <= 0:
        return out
    i = 1
    # Bound the search so a pathological duration cannot stall authoring.
    while i * i <= n and i <= 100_000:
        if n % i == 0:
            out.append(i)
            q = n // i
            if q != i:
                out.append(q)
        i += 1
    if not out:
        out.append(n)
    return out


def suggest_periods(duration, period):
    """Tick periods that divide *duration*, closest first, then the duration itself."""
    if duration <= 0:
        return []
    divs = _divisors(duration)
    closest = min(divs, key=lambda d: (abs(d - period), -d))
    out = []
    if closest != period:
        out.append(closest)
    if duration != period and duration not in out:
        out.append(duration)
    return out


def _use_clause(duration, period):
    labels = [format_seconds(t) for t in suggest_periods(duration, period)]
    if not labels:
        return ""
    return "; use " + " or ".join(labels)


def lint_morphs(doc):
    """Authoring warnings for MORPH / PMORPH records: bounds, topology, determinism."""
    from . import morph
    chunks = _chunks(doc)
    bases = morph.collect_bases(chunks)
    paints = {}
    for chunk in chunks:
        if getattr(chunk, "type", None) != "H":
            continue
        for op in getattr(chunk, "ops", ()) or ():
            if op and op[0] in ("COLOR", "COLORA", "LINGRAD", "RADGRAD"):
                paints[op[1] + 1] = op
    out = []
    morphs = 0
    tracks = {}
    anim_ops = []
    for chunk in chunks:
        if getattr(chunk, "type", None) != "A":
            continue
        for op in getattr(chunk, "ops", ()) or ():
            if not op:
                continue
            anim_ops.append(op)
            if op[0] == "TRACK" and len(op) > 4:
                tracks.setdefault(op[1], set()).add(op[2])
    for op in anim_ops:
        if op[0] == "MORPH":
            morphs += 1
            oid, kind, targets = op[1], op[2], op[3]
            if morphs > morph.MAX_MORPHS:
                out.append(f"morph {oid}: more than {morph.MAX_MORPHS} morph records")
            if not targets or len(targets) > morph.MAX_TARGETS:
                out.append(f"morph {oid}: target count {len(targets)} is outside 1..{morph.MAX_TARGETS}")
            base = bases.get(oid)
            if base is None:
                out.append(f"morph {oid}: no morphable shape in the matching OBJ")
                continue
            if base[0] != kind:
                out.append(f"morph {oid}: kind {kind} does not match the base shape")
                if morph.PROP_MORPH not in tracks.get(oid, ()):
                    out.append(f"note: morph {oid} has targets but no morph track")
                continue
            if morph.point_count(kind, base[1]) > morph.MAX_POINTS:
                out.append(f"morph {oid}: base point count exceeds {morph.MAX_POINTS}")
            for i, target in enumerate(targets, 1):
                if not morph.topology_ok(kind, base[1], target):
                    out.append(f"morph {oid} target {i}: topology or vertex count does not match the base")
                elif morph.point_count(kind, target) > morph.MAX_POINTS:
                    out.append(f"morph {oid} target {i}: point count exceeds {morph.MAX_POINTS}")
            if morph.PROP_MORPH not in tracks.get(oid, ()):
                out.append(f"note: morph {oid} has targets but no morph track")
        elif op[0] == "PMORPH":
            oid, channel, refs = op[1], op[2], op[3]
            if not refs or len(refs) > morph.MAX_PAINT_TARGETS:
                out.append(f"paint morph {oid}: target count {len(refs)} is outside 1..{morph.MAX_PAINT_TARGETS}")
            kinds = []
            for ref in refs:
                rec = paints.get(ref)
                kinds.append(None if rec is None and ref else (rec[0] if rec else "none"))
                if rec is None and ref > 16:
                    out.append(f"paint morph {oid}: paint {ref} is not defined in the header")
            if len({k for k in kinds if k}) > 1:
                out.append(f"paint morph {oid}: mixed paint types; playback steps or falls back")
            prop = morph.PROP_FILL_MORPH if channel == 0 else morph.PROP_STROKE_MORPH
            if prop not in tracks.get(oid, set()):
                out.append(f"note: paint morph {oid} channel {channel} has no driving track")
    return out


def lint_loop_seams(doc):
    """Return authoring warning strings for a Doc or an editor {chunks} object."""
    chunks = _chunks(doc)
    tl = _timeline(chunks)
    if not tl or not tl[3]:
        return []
    duration = int(tl[1])
    if duration <= 0:
        return []
    dur_s = format_seconds(duration)
    out = []
    index = 0
    for chunk in chunks:
        if getattr(chunk, "type", None) != "A":
            continue
        for op in getattr(chunk, "ops", ()) or ():
            if not op or op[0] != "TRACK":
                continue
            index += 1
            keys = op[4] if len(op) > 4 else ()
            if not keys or len(keys) < 2:
                continue
            ease = int(op[3]) if len(op) > 3 else 0
            first_t, first_v = keys[0][0], keys[0][1]
            last_t, last_v = keys[-1][0], keys[-1][1]
            if ease & CYCLE:
                period = int(last_t) - int(first_t)
                if period > 0 and not divides_within_tick(duration, period):
                    out.append(
                        f"track {index} period {format_seconds(period)} does not divide "
                        f"{dur_s} loop{_use_clause(duration, period)}"
                    )
            elif first_v != last_v:
                out.append(
                    f"note: track {index} start and end values differ; the {dur_s} loop will jump"
                )
    return out


def lint_animation(doc):
    """Loop-seam notes plus morph target, bounds and mismatch notes."""
    return lint_loop_seams(doc) + lint_morphs(doc)


def warn_loop_seams(doc, stacklevel=2):
    """Lint and emit :class:`ScribeLintWarning` for each finding. Returns the messages."""
    messages = lint_animation(doc)
    for text in messages:
        warnings.warn(text, ScribeLintWarning, stacklevel=stacklevel)
    return messages


def print_authoring_warnings(doc, file=None):
    """Write 'authoring: …' lines to *file* (stderr by default)."""
    file = sys.stderr if file is None else file
    messages = lint_animation(doc)
    for text in messages:
        print(f"authoring: {text}", file=file)
    return messages
