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


def encode_for_air(source, *, compress=None):
    """Clean and size-trim a tool's outgoing SCRIBE bytes, preserving signed receipts exactly."""
    receipt = F.receive_bytes(source)
    doc = F.decode(receipt)
    nested = {"SYMDEF", "PATTERN", "REPEAT"}

    def signed(ops):
        return any(op[0] in {"SIG", "HASH"} or op[0] in nested and signed(op[-1]) for op in ops)

    canvas = getattr(doc, "canvas", {})
    if signed(canvas.get("ops", ())) or any(signed(chunk.ops) for chunk in doc):
        return receipt

    out = copy(doc)
    msg = dict(getattr(doc, "msg", {}))
    msg.pop("subject", None)
    if "unknown" in msg:
        msg["unknown"] = [entry for entry in msg["unknown"] if entry["tag"] != 48]
        if not msg["unknown"]:
            del msg["unknown"]
    if msg:
        out.msg = msg
    elif hasattr(out, "msg"):
        del out.msg
    sender = msg.get("from", "").strip().upper()
    loc = msg.get("loc", {}).get("grid")
    grid = records.grid_int(loc) if loc else None
    keys = records.VCARD[0]

    def cleaned(ops):
        for op in ops:
            if op[0] == "META":
                continue
            if op[0] == "VCARD":
                fields = [(key, value) for key, value in op[1]
                          if key != keys["NOTE"]
                          and not (key == keys["CALL"] and sender and value.strip().upper() == sender)
                          and not (key == keys["GRID"] and value == grid)]
                if not fields:
                    continue
                op = ("VCARD", fields)
            elif op[0] in nested:
                op = (*op[:-1], list(cleaned(op[-1])))
            yield op

    if canvas:
        out.canvas = dict(canvas, ops=list(cleaned(canvas.get("ops", ()))))
    out.clear()
    for chunk in doc:
        ch = copy(chunk)
        ch.ops = list(cleaned(chunk.ops))
        if ch.type != "r" or ch.ops or not chunk.ops:
            out.append(ch)
    # A received fill references the CRC of its template payload. Cleaning a
    # template body, or normalizing its wire spelling, can change that CRC.
    fills = [ch for ch in out if ch.type == "F"]
    for ch in out:
        if not fills or ch.type != "T":
            continue
        previous = ch.received_tcrc
        checksum = F.crc16(F.chunk_payload(ch, version=doc.version))
        if previous == checksum:
            continue
        for fill in fills:
            if fill.tid == ch.tid and fill.tcrc == checksum:
                raise ValueError("air template checksum collides with an unrelated form")
        for fill in fills:
            if fill.tid == ch.tid and fill.tcrc == previous:
                fill.tcrc = checksum
        ch.received_tcrc = checksum
    # Both candidates in the compression/size comparison must already be clean.
    return F.encode(out, file=True, trim=True, compress=compress)
