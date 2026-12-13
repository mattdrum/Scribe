"""Lossless authoring trims for grammar 2."""
from copy import copy
import re

from . import compact_slots, format as F, hdr02, records, slots, tplref


def _template(chunk, msg):
    chunk.data = data = tplref.omit_header_calls(chunk.data, tplref.header_calls(msg))
    try:
        ref, start = tplref._read_ref(data)
    except (ValueError, IndexError, OverflowError):
        return None
    if not data[0] & 8 and not ref.unknown_slots:
        # The frozen short tags have the legacy operand layouts. Admit the
        # conversion only when the keyed reader recovers the same slot values.
        reader = F.R(data, start)
        count = reader.u()
        if count <= 48:
            lead = compact_slots.SHORT_BASE + count if count else 0
            candidate = (bytes([data[0] | 8]) + data[1:start] +
                         bytes([lead]) + data[reader.p:])
            try:
                keyed = tplref.decode(candidate)
            except (ValueError, IndexError, OverflowError):
                keyed = None
            if keyed and not keyed.unknown_slots and keyed.slots == ref.slots:
                ref, data = keyed, candidate
    pack = tplref.get_pack(ref.pack_id)
    if not pack:
        return None
    bound = tplref.bind_header_calls(ref, msg)
    alias, theme, _, notice = pack.resolve(bound)
    canvas = pack.compiled.get((alias, theme))
    if notice or canvas is None:
        return None

    def values():
        flat = slots.flat(bound.slots)
        return [slots.expand_field(fmt, flat) for fmt in pack.templates[alias]["fields"]]

    drawn = values()
    # Preserve the header bytes and opaque fields. Legacy lists may contain
    # positional data whose extent is unknown to this registry.
    if data[0] & 8:
        bound.slots = dict(bound.slots)
        calls = tplref.header_calls(msg)
        omit = set()
        for name in sorted(ref.slots, key=lambda k: slots.KEYED_NAMES[k]["id"]):
            sid = slots.KEYED_NAMES[name]["id"]
            if sid in ref.unknown_slots:
                continue
            previous = bound.slots.pop(name)
            if name in calls:
                bound.slots[name] = calls[name]
            if values() == drawn:
                omit.add(sid)
            else:
                bound.slots[name] = previous
        fields = [f for f in ref.received_fields if f.slot_id not in omit]
        try:
            block = compact_slots.smallest(fields)
        except (ValueError, IndexError, OverflowError):
            block = compact_slots._keyed_count(tplref.wire.encode(fields))
        if start + len(block) <= len(chunk.data):
            chunk.data = data[:start] + block
    return canvas, drawn


# These drawing ops neither assign the tracked state nor refer to an
# implicit custom paint. An unclassified op invalidates our state knowledge.
_PRIMITIVES = set("""MOVE LINE POLYLINE POLYGON RECT RRECT CIRCLE ELLIPSE ARC PIE
    CLIP CLIPRECT P_MOVE P_LINE P_LINES P_CUBIC P_CUBICS P_SCUBIC P_QUAD P_QUADS
    P_TQUAD P_CATMULL P_CATMULL_CL P_BSPLINE P_BSPLINE_CL P_CLOSE P_END TEXT
    TEXTPATH TRANSLATE SCALE ROTATE MATRIX""".split())
_DEFAULTS = {key.upper(): (value,) for key, value in F.DEFAULT_STATE.items()}
_DEFAULTS.update(DASH=([],), MARKERS=(0, 0, 0), DASHOFF=(0,))
_PAINT = {"FILL", "STROKE", "TCOLOR"}


def _states(ops):
    state = dict(_DEFAULTS)
    kept = []
    for op in ops:
        name = op[0]
        if name in _DEFAULTS:
            args = tuple(op[1:])
            if state.get(name) == args:
                continue
            state[name] = args
        elif name not in _PRIMITIVES:
            state.clear()
        kept.append(op)
    return kept


def _palette(canvas, chunks):
    # Symbols, pattern bodies and extensions can read implicit paints.
    if not canvas or not canvas.get("ops"):
        return
    deps = {}
    for op in canvas["ops"]:
        if op[0] in ("LINGRAD", "RADGRAD"):
            refs = (paint for _, paint in op[-1])
        elif op[0] == "HATCH":
            refs = op[-2:]
        elif op[0] in ("COLOR", "COLORA"):
            continue
        else:
            return
        deps.setdefault(op[1] + 1, set()).update(refs)
    used = {1, canvas["bg"]}  # default stroke and text paint
    for ch in chunks:
        if ch.type in ("r", "u", "G", "p"):
            continue
        if ch.type != "D":
            return
        for op in ch.ops:
            if op[0] in _PAINT:
                used.add(op[1])
            elif op[0] not in _DEFAULTS and op[0] not in _PRIMITIVES:
                return
    # Paint zero is none. All other paints refer to slot (paint - 1).
    # Keep indirect paint IDs fixed, including cycles and missing stops.
    pinned = set()
    pending = list(used)
    while pending:
        for paint in deps.get(pending.pop(), ()):
            pinned.add(paint)
            if paint not in used:
                used.add(paint)
                pending.append(paint)
    custom = sorted({op[1] + 1 for op in canvas["ops"] if op[1] >= F.NUM_STD_SLOTS} - pinned)
    remap = dict(zip((paint for paint in custom if paint in used), custom))
    canvas["ops"] = [(op[0], remap.get(op[1] + 1, op[1] + 1) - 1, *op[2:])
                     for op in canvas["ops"] if op[1] + 1 in used]
    canvas["bg"] = remap.get(canvas["bg"], canvas["bg"])
    for ch in chunks:
        if ch.type == "D":
            ch.ops = [(op[0], remap.get(op[1], op[1])) if op[0] in _PAINT else op for op in ch.ops]


_GRID = re.compile(r"[A-Ra-r]{2}(?:[0-9]{2}(?:[A-Xa-x]{2}(?:[0-9]{2}(?:[A-Xa-x]{2})?)?)?)?")


def _grids(chunks, canvas, msg, drawn):
    if not any(op[0] == "GRID" for ch in chunks if ch.type == "r" for op in ch.ops):
        return
    duplicates = set()
    layers = {op[1]: op[2] for op in (canvas or {}).get("ops", ()) if op[0] == "LAYER"}
    for ch in chunks:
        for op in ch.ops:
            if ch.type == "D" and op[0] == "TEXT" and not layers.get(ch.pass_, 0) & 1:
                drawn.append(op[2])
            if ch.type == "r" and op[0] == "VCARD":
                packed = dict(op[1]).get(records.VCARD[0]["GRID"])
                if isinstance(packed, int):
                    duplicates.add((packed >> 3, packed & 7 or 8))
    loc = msg.get("loc", {}).get("grid", "")
    if _GRID.fullmatch(loc):
        duplicates.add(records.grid_pack(loc))
    for line in drawn:
        previous = ""
        for word in re.findall(r"[A-Za-z0-9_]+", line):
            if _GRID.fullmatch(word) and (len(word) > 2 or line.strip() == word or previous == "grid"):
                duplicates.add(records.grid_pack(word))
            previous = word.lower()
    kept = []
    for ch in chunks:
        if ch.type == "r" and ch.ops:
            ch.ops = [op for op in ch.ops if op[0] != "GRID" or tuple(op[1:]) not in duplicates]
            if not ch.ops:
                continue
        kept.append(ch)
    chunks[:] = kept


def trim_for_air(doc, *, header=True):
    """Trim a grammar-2 card without mutating its authoring inputs."""
    if getattr(doc, "grammar", None) != 2 or any(
        op[0] in ("HASH", "SIG") for ch in doc if ch.type == "r" for op in ch.ops
    ):
        return doc
    canvas, chunks = F._canvas02(doc)
    out = copy(doc)
    out[:] = [copy(ch) for ch in chunks]
    if canvas is not None:
        out.canvas = canvas = dict(canvas)
    msg = hdr02.decode_message(hdr02.encode_message(doc.msg))[0] if header and hasattr(doc, "msg") else {}
    drawn = []
    first_drawing = True
    for ch in out:
        if ch.type == "x" and ch.ext_id == tplref.EXT_ID:
            result = _template(ch, msg)
            if result:
                supplied, fields = result
                drawn.extend(fields)
                if (first_drawing and canvas and not canvas.get("ops") and
                        (canvas["w"], canvas["h"]) == (supplied.w, supplied.h) and
                        canvas["bg"] in (0, supplied.bg)):
                    del out.canvas
                    canvas = None
        elif ch.type == "D":
            ch.ops = _states(ch.ops)
        if ch.type not in ("r", "u", "p"):
            first_drawing = False
    _palette(canvas, out)
    _grids(out, canvas, msg, drawn)
    return out
