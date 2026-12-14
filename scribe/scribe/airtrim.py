"""Lossless authoring trims for grammar 2."""
from copy import copy
import re

from . import compact_slots, format as F, hdr02, hershey, lstyle, records, slots, tplref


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
    P_TQUAD P_TQUADS P_CATMULL P_CATMULL_CL P_BSPLINE P_BSPLINE_CL P_CLOSE P_END TEXT
    TEXTPATH TRANSLATE SCALE ROTATE MATRIX NOP END""".split())
_DEFAULTS = {key.upper(): (value,) for key, value in F.DEFAULT_STATE.items()}
_DEFAULTS.update(DASH=([],), MARKERS=(0, 0, 0), DASHOFF=(0,))
_PAINT = {"FILL", "STROKE", "TCOLOR"}


_BODY = {"SYMDEF": 2, "PATTERN": 4, "REPEAT": 5}
_PALETTE = {"COLOR", "COLORA", "LINGRAD", "RADGRAD", "CONIC", "PFX", "HATCH", "PATTERN", "TEXTURE"}


def _states(ops, inherited):
    # Label boxes can choose text ink at draw time. Their enclosing op list
    # is opaque to the state pass.
    if any(op[0] == "XOP" and op[1] == 70 for op in ops):
        return ops
    state = inherited.copy()
    # SHIFT controls chain encoding. Every body starts with a fresh wire pen,
    # and PUSH/POP only save and restore the renderer's state.
    shift = 0
    stack = []
    kept = []
    for op in ops:
        name = op[0]
        if name == "SHIFT":
            if op[1] == shift:
                continue
            shift = op[1]
        elif name in _DEFAULTS:
            args = tuple(op[1:])
            if state.get(name) == args:
                continue
            state[name] = args
        elif name == "PUSH":
            stack.append(state.copy())
        elif name == "POP":
            state = stack.pop() if stack else {}
        elif name in _BODY:
            entry = state if name == "REPEAT" else _DEFAULTS if name == "PATTERN" else {}
            op = (*op[:-1], _states(op[-1], entry))
        elif name not in _PRIMITIVES and name not in _PALETTE and name != "USE":
            state.clear()
            stack.clear()
        kept.append(op)
    return kept


def _walk(ops):
    for op in ops:
        yield op
        if op[0] in _BODY:
            yield from _walk(op[-1])


def _style_rows(canvas, chunks):
    entries = (canvas or {}).get("ops", ())
    used = set()
    defined = set()
    count = 0
    for ops in (entries, *(ch.ops for ch in chunks)):
        for op in _walk(ops):
            if op[0] == "SSTYLE":
                # Dropping an invalid definition would also drop its notice.
                try:
                    lstyle.check_limits(op[1], op[2])
                except lstyle.StyleLimit:
                    return
                defined.add(op[1])
                count += 1
            elif op[0] == "LSTYLE":
                used.add(lstyle.row_number(op[1]))
    # Removing an earlier definition could admit a previously ignored row.
    if count > lstyle.MAX_ROWS or defined <= used:
        return

    def prune(ops):
        for op in ops:
            if op[0] == "SSTYLE" and op[1] not in used:
                continue
            if op[0] in _BODY:
                op = (*op[:-1], list(prune(op[-1])))
            yield op

    if entries:
        canvas["ops"] = list(prune(entries))
    bound = {ch.tid for ch in chunks if ch.type == "F"}
    for ch in chunks:
        if ch.type != "T" or ch.tid not in bound:
            ch.ops = list(prune(ch.ops))


# Both readers price REPEAT using the unexpanded body's op count before
# rendering it. Keep the original ops when a large expansion could change
# admission or the point where the receiver stops drawing.
_PROOF_BUDGET = 32768


def _state_work_fits(canvas, chunks):
    roots = [ch.ops for ch in chunks if ch.type in ("D", "S")]
    entries = (canvas or {}).get("ops", ())
    symbols, tiles = {}, []
    for ops in [entries, *roots]:
        for op in _walk(ops):
            if op[0] in _PALETTE and op[1] == (1 << 64) - 1:
                return False
            if op[0] == "SYMDEF":
                symbols.setdefault(op[1], []).append(op[2])
            elif op[0] == "PATTERN":
                tiles.append(op[4])

    def cost(ops, room, depth):
        work = 0
        for op in ops:
            work += 1
            if work > room or depth >= F.MAX_NEST_DEPTH:
                return room + 1
            if op[0] == "REPEAT" and op[1]:
                turns = op[1]
                work += turns * (1 + cost(op[5], (room - work) // turns, depth + 1))
            elif op[0] == "USE":
                for body in symbols.get(op[1], ()):
                    work += 1 + cost(body, room - work, depth + 1)
                    if work > room:
                        break
            if work > room:
                return room + 1
        return work

    room = _PROOF_BUDGET
    for ops in [*roots, *tiles]:
        room -= cost(ops, room, 0)
        if room < 0:
            return False
    return True


def _palette(canvas, chunks):
    if not canvas or not canvas.get("ops"):
        return
    entries = canvas["ops"]
    if any(op[0] not in _PALETTE | {"LAYER", "REQLIB"} for op in entries):
        return
    # Index all possible definitions (including redefinitions). Only visit a
    # definition's dependencies once its paint or symbol can actually be used.
    paints, symbols = {}, {}
    pinned = set()
    pending = []
    for ch in chunks:
        if ch.type in ("r", "u", "G", "p"):
            if any(op[0] in ("XOP", "XOPM") for op in ch.ops):
                return
        elif ch.type in ("D", "S"):
            pending.append(ch.ops)
        else:
            return
    from . import textures
    texture_slots = set()
    texture_defs = pfx_defs = 0
    for ops in [entries, *pending]:
        for op in _walk(ops):
            if op[0] in _PALETTE:
                if op[1] == (1 << 64) - 1:
                    return
                if op[0] == "CONIC" and len(op[5]) > 16:
                    return  # even an unused definition emits the stop-limit notice
                if op[0] == "PFX":
                    pfx_defs += 1
                    if pfx_defs > 64:
                        return
                if op[0] == "TEXTURE":
                    texture_slots.add(op[1])
                    texture_defs += 1
                    # Pruning definitions could admit a texture that was flat.
                    if len(texture_slots) > textures.SLOT_LIMIT or texture_defs > textures.CHUNK_LIMIT:
                        return
                paints.setdefault(op[1] + 1, []).append(op)
            elif op[0] == "SYMDEF":
                symbols.setdefault(op[1], []).append(op[2])

    used = set()
    needed = [1, canvas["bg"]]
    seen_symbols = set()
    while needed or pending:
        if needed:
            paint = needed.pop()
            if paint in used:
                continue
            used.add(paint)
            for op in paints.get(paint, ()):
                if op[0] == "PATTERN":
                    pending.append(op[4])
                    continue
                if op[0] == "TEXTURE":
                    opts = op[3]
                    refs = list(opts.get("colors", ()))
                    if not refs and op[2] not in textures.registry():
                        refs.append(textures.shade_ref())
                    if "base" in opts:
                        refs.append(opts["base"][1])
                elif op[0] == "HATCH":
                    refs = op[5:7]
                elif op[0] in ("LINGRAD", "RADGRAD", "CONIC"):
                    refs = [p for _, p in op[-1]]
                else:
                    continue
                needed.extend(refs)
                pinned.update(refs)
        else:
            for op in pending.pop():
                name = op[0]
                if name in _PAINT:
                    needed.append(op[1])
                elif name == "USE":
                    sid = op[1]
                    if sid >= 128 or sid not in symbols:
                        return  # external or unresolved consumer
                    if sid not in seen_symbols:
                        seen_symbols.add(sid)
                        pending.extend(symbols[sid])
                elif name == "REPEAT":
                    if op[1]:
                        pending.append(op[5])
                elif name in _PALETTE:
                    pinned.add(op[1] + 1)  # inline assignments keep their slot numbers
                elif (name not in _DEFAULTS and name not in _PRIMITIVES
                      and name not in ("PUSH", "POP", "SYMDEF")):
                    return  # opaque code may use any palette slot

    custom = sorted({op[1] + 1 for op in entries if op[0] in _PALETTE
                     and op[1] >= F.NUM_STD_SLOTS} - pinned)
    remap = dict(zip((p for p in custom if p in used), custom))

    def rewrite(op):
        if op[0] in _PAINT:
            return (op[0], remap.get(op[1], op[1]))
        if op[0] in _BODY:
            return (*op[:-1], [rewrite(child) for child in op[-1]])
        return op

    kept = []
    for op in entries:
        if op[0] in _PALETTE:
            paint = op[1] + 1
            if paint not in used:
                continue
            op = (op[0], remap.get(paint, paint) - 1, *op[2:])
        kept.append(rewrite(op))
    canvas["ops"] = kept
    canvas["bg"] = remap.get(canvas["bg"], canvas["bg"])
    for ch in chunks:
        if ch.type in ("D", "S"):
            ch.ops = [rewrite(op) for op in ch.ops]


_GRID = re.compile(r"[A-Ra-r]{2}(?:[0-9]{2}(?:[A-Xa-x]{2}(?:[0-9]{2}(?:[A-Xa-x]{2})?)?)?)?")


def _drawn_grids(chunks, canvas):
    if not canvas:
        return set()
    layers = {}
    paper = canvas["bg"] or 2  # Default white paper, or an unchanged standard colour.
    inks = set(range(1, F.NUM_STD_SLOTS + 1))
    if paper not in inks:
        return set()
    inks.remove(paper)
    # Definitions executed inside a tile can escape into its caller in the
    # reference renderer. Only use fixed inks and ordered symbol definitions.
    def stable_resources(ops, tile=False):
        for op in ops:
            n = op[0]
            if tile and n == "SYMDEF":
                return False
            if n in _PALETTE:
                inks.discard(op[1] + 1)
            if n in _BODY and not stable_resources(op[-1], tile or n == "PATTERN"):
                return False
        return True

    for op in canvas.get("ops", ()):
        if op[0] == "LAYER":
            layers[op[1]] = op[2]
        elif op[0] in _PALETTE:
            paint = op[1] + 1
            if paint == canvas["bg"]:
                return set()
            inks.discard(paint)
            solid = op[0] == "COLOR" or (op[0] == "COLORA" and op[5] == 255)
            if paper == 2 and solid and tuple(op[2:5]) != (255, 255, 255):
                inks.add(paint)
        elif op[0] != "REQLIB":
            return set()
    for op in canvas.get("ops", ()):
        if op[0] == "PATTERN" and not stable_resources(op[4], tile=True):
            return set()
    if any(not stable_resources(ch.ops) for ch in chunks if ch.type in ("S", "D")):
        return set()

    symbols = {}
    page = 0
    # A proof may follow shared symbol bodies many times. Give up on dense
    # expansions and cycles rather than treating unexecuted text as drawn.
    remaining = _PROOF_BUDGET
    pages = {}
    painted = {}  # Earlier marks can spoil contrast; later marks can cover a label.
    full = (0, 0, canvas["w"], canvas["h"])

    def disjoint(a, b):
        return a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]

    def mark(box):
        nonlocal remaining
        labels = pages[page]
        remaining -= len(labels)
        labels[:] = [label for label in labels if disjoint(label[0], box)]
        painted[page].append(box)

    def visit(ops, st, depth):
        nonlocal remaining
        labels = pages.setdefault(page, [])
        marks = painted.setdefault(page, [])
        stack = []
        for op in ops:
            remaining -= 1
            if remaining < 0 or depth >= F.MAX_NEST_DEPTH:
                return False
            n = op[0]
            if n == "SYMDEF":
                symbols.setdefault(op[1], {})[page] = op[2]
            elif n == "PUSH":
                stack.append(st.copy())
            elif n == "POP":
                if stack:
                    st = stack.pop()
            elif n in ("TCOLOR", "TSIZE", "ALPHA", "FONT", "TALIGN", "WIDTH", "FILL", "STROKE"):
                st[n] = op[1]
            elif n == "TRANSLATE":
                st["x"] += st["sx"] * op[1]
                st["y"] += st["sy"] * op[2]
            elif n == "SCALE":
                st["sx"] *= op[1] / 256
                st["sy"] *= op[2] / 256
            elif n in ("MATRIX", "ROTATE", "CLIP", "CLIPRECT"):
                st["known"] = False
            elif n == "USE":
                defs = symbols.get(op[1], {})
                body = defs.get(page, defs.get(None))
                if body is None:
                    marks[:] = [full]
                    labels.clear()
                    continue
                sub = st.copy()
                sub["x"] += st["sx"] * op[2][0]
                sub["y"] += st["sy"] * op[2][1]
                sub["sx"] *= op[3] / 16
                sub["sy"] *= op[3] / 16
                if not visit(body, sub, depth + 1):
                    return False
            elif n == "REPEAT":
                if op[1] > remaining or (op[1] > 1 and op[4]):
                    return False
                remaining -= op[1]
                for turn in range(op[1]):
                    sub = st.copy()
                    sub["x"] += st["sx"] * op[2] * turn
                    sub["y"] += st["sy"] * op[3] * turn
                    if not visit(op[5], sub, depth + 1):
                        return False
            elif n == "TEXT":
                line = op[2]
                if not st["ALPHA"] or not st["TSIZE"] or not st["TCOLOR"]:
                    continue
                remaining -= len(line) + len(labels)
                if remaining < 0:
                    return False
                if (not st["known"] or st["FONT"] != 0 or not line.isascii() or not line.isprintable()
                        or len(line) > 256 or min(st["sx"], st["sy"]) <= 0):
                    labels.clear()
                    marks[:] = [full]
                    continue
                if any(previous == op and entry == st for _, _, previous, entry in labels):
                    continue  # A stationary repeat redraws the same strokes.
                strokes, _ = hershey.place(0, line, *op[1], st["TSIZE"], st["TALIGN"])
                points = [(st["x"] + st["sx"] * x, st["y"] + st["sy"] * y)
                          for stroke in strokes for x, y in stroke]
                if not points:
                    continue
                xs, ys = zip(*points)
                pad = max(1, st["WIDTH"]) * max(st["sx"], st["sy"]) / 2
                bounds = (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
                left, top, right, bottom = bounds
                remaining -= len(marks)
                if remaining < 0:
                    return False
                clear = all(disjoint(bounds, box) for box in marks)
                mark(bounds)
                if (clear and st["TCOLOR"] in inks and 0 <= left < right <= canvas["w"]
                        and 0 <= top < bottom <= canvas["h"]):
                    values = _grid_words(line)
                    if values:
                        labels.append((bounds, values, op, st.copy()))
            elif n == "RECT" and st["known"] and min(st["sx"], st["sy"]) > 0:
                x = st["x"] + st["sx"] * op[1][0]
                y = st["y"] + st["sy"] * op[1][1]
                right, bottom = x + st["sx"] * op[2], y + st["sy"] * op[3]
                if st["FILL"]:
                    mark((x, y, right, bottom))
                if st["STROKE"]:
                    pad = max(1, st["WIDTH"]) * max(st["sx"], st["sy"])
                    for a, b, c, d in ((x, y, right, y), (x, bottom, right, bottom),
                                       (x, y, x, bottom), (right, y, right, bottom)):
                        mark((a - pad, b - pad, c + pad, d + pad))
            elif n in _PRIMITIVES:
                if n not in ("NOP", "END", "MOVE") and not (n.startswith("P_") and n != "P_END"):
                    marks[:] = [full]
                    labels.clear()  # later artwork may cover the locator
            elif n not in _DEFAULTS and n not in _PALETTE:
                marks[:] = [full]
                labels.clear()
                st["known"] = False
        return remaining >= 0

    for ch in chunks:
        if ch.type == "G":
            page = ch.page
        elif ch.type == "S":
            for op in ch.ops:
                if op[0] != "SYMDEF":
                    return set()
                symbols[op[1]] = {None: op[2]}
        elif ch.type == "D" and not layers.get(ch.pass_, 0) & 1:
            st = dict(known=True, x=0., y=0., sx=1., sy=1., WIDTH=2, FILL=0, STROKE=1,
                      ALPHA=255, FONT=0, TSIZE=20, TALIGN=0, TCOLOR=1)
            if not visit(ch.ops, st, 0):
                return set()
        elif ch.type not in ("D", "r", "u", "p", "A", "T"):
            return set()
    return {grid for labels in pages.values() for _, values, _, _ in labels for grid in values}


def _grid_words(line):
    previous = ""
    values = set()
    for word in re.findall(r"[A-Za-z0-9_]+", line):
        if _GRID.fullmatch(word) and (len(word) > 2 or line.strip() == word or previous == "grid"):
            values.add(records.grid_pack(word))
        previous = word.lower()
    return values


def _grids(chunks, canvas, msg, drawn):
    if not any(op[0] == "GRID" for ch in chunks if ch.type == "r" for op in ch.ops):
        return
    duplicates = _drawn_grids(chunks, canvas)
    for ch in chunks:
        for op in ch.ops:
            if ch.type == "r" and op[0] == "VCARD":
                packed = dict(op[1]).get(records.VCARD[0]["GRID"])
                if isinstance(packed, int):
                    duplicates.add((packed >> 3, packed & 7 or 8))
    loc = msg.get("loc", {}).get("grid", "")
    if _GRID.fullmatch(loc):
        duplicates.add(records.grid_pack(loc))
    for line in drawn:
        duplicates.update(_grid_words(line))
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
        if ch.type not in ("r", "u", "p"):
            first_drawing = False
    _style_rows(canvas, out)
    _palette(canvas, out)
    if _state_work_fits(canvas, out):
        if canvas and canvas.get("ops"):
            canvas["ops"] = [(*op[:-1], _paths(_states(op[-1], _DEFAULTS))) if op[0] == "PATTERN" else op
                             for op in canvas["ops"]]
        for ch in out:
            if ch.type in ("D", "S"):
                ch.ops = _paths(_states(ch.ops, _DEFAULTS if ch.type == "D" else {}))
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


# --- compact path forms ---------------------------------------------------
# Adjacent single-segment path ops can share one chain header, and a cubic or
# quad whose first control point is the reflection the renderer would infer can
# drop it. Pick the smallest of those exact encodings; geometry is unchanged.

_FAMILY = {
    "P_LINE": "L", "P_LINES": "L", "P_CUBIC": "C", "P_CUBICS": "C",
    "P_SCUBIC": "C", "P_SCUBICS": "C", "P_QUAD": "Q", "P_QUADS": "Q",
    "P_TQUAD": "Q", "P_TQUADS": "Q",
}
_SINGLE = {"P_LINE", "P_CUBIC", "P_SCUBIC", "P_QUAD", "P_TQUAD"}
_SMOOTH = {"P_SCUBIC", "P_SCUBICS", "P_TQUAD", "P_TQUADS"}
_CURVES = {"P_CATMULL", "P_CATMULL_CL", "P_BSPLINE", "P_BSPLINE_CL"}
_PICK_SEGMENTS = 2048  # longer runs are left alone
_PICK_WINDOW = 256     # longest chain the search tries


def _vsize(value):
    size = 1
    while value >= 128:
        value >>= 7
        size += 1
    return size


def _zsize(value):
    return _vsize(value << 1 if value >= 0 else (-value << 1) - 1)


def _is_point(value):
    return isinstance(value, (tuple, list)) and len(value) == 2 and all(type(v) is int for v in value)


def _split(op):
    """Segments of a path-family op as tuples of points, or None if malformed."""
    name = op[0]
    if len(op) != 2:
        return None
    arg = op[1]
    try:
        if name in ("P_LINE", "P_TQUAD"):
            segs = [(arg,)]
        elif name in ("P_LINES", "P_TQUADS"):
            segs = [(p,) for p in arg]
        elif name in _SINGLE:
            segs = [tuple(arg)]
        else:
            segs = [tuple(s) for s in arg]
        width = {"C": 3, "Q": 2}.get(_FAMILY[name], 1)
        if name in _SMOOTH and _FAMILY[name] == "C":
            width = 2
        if name in ("P_TQUAD", "P_TQUADS"):
            width = 1
        if not segs or any(len(s) != width or not all(_is_point(p) for p in s) for s in segs):
            return None
    except TypeError:
        return None
    return [tuple(tuple(p) for p in s) for s in segs]


def _reflect(cp, ctl):
    return (2 * cp[0] - ctl[0], 2 * cp[1] - ctl[1]) if ctl else cp


def _step(pen, start, ctl, op):
    """Wire pen, subpath start and renderer smooth state (cp, last cubic ctl,
    last quad ctl) after op. ctl is None when it can't be known."""
    name = op[0]
    if name == "P_MOVE" and len(op) == 2 and _is_point(op[1]):
        p = tuple(op[1])
        return p, p, (p, None, None)
    if name == "P_CLOSE":
        return pen, start, ((start, None, None) if start is not None else None)
    if name == "P_END":
        # The next path starts a fresh PathState at the renderer's current point.
        return pen, (ctl[0] if ctl else None), None
    if name in _CURVES:
        pts = op[1] if len(op) == 2 else None
        if pts and all(_is_point(p) for p in pts):
            return tuple(pts[-1]), start, None
        return None, None, None
    segs = _split(op) if name in _FAMILY else None
    if segs is None:
        return None, None, None
    fam = _FAMILY[name]
    for seg in segs:
        end = seg[-1]
        pen = end
        if fam == "L":
            ctl = (end, None, None)
        elif fam == "C":
            ctl = (end, seg[-2], None)
        elif name in ("P_QUAD", "P_QUADS"):
            ctl = (end, None, seg[0])
        else:  # TQUAD: the control point is the reflection of the last one
            ctl = (end, None, _reflect(ctl[0], ctl[2])) if ctl else None
    return pen, start, ctl


def _paths(ops):
    if any(op[0] == "SHIFT" for op in ops):
        # An explicit SHIFT quantises chains, so regrouping could move points.
        return [(*op[:-1], _paths(op[-1])) if op[0] in _BODY else op for op in ops]
    out, pen, start, ctl, i = [], None, None, None, 0
    n = len(ops)
    while i < n:
        op = ops[i]
        if op[0] in _BODY:
            out.append((*op[:-1], _paths(op[-1])))
            pen = start = ctl = None
            i += 1
            continue
        fam = _FAMILY.get(op[0])
        j = i + 1
        if fam and pen is not None:
            while j < n and _FAMILY.get(ops[j][0]) == fam:
                j += 1
            picked = _pick_run(fam, ops[i:j], pen, ctl, bool(out) and out[-1][0] == "P_MOVE")
            out.extend(ops[i:j] if picked is None else picked)
        else:
            out.append(op)
        for k in range(i, j):
            pen, start, ctl = _step(pen, start, ctl, ops[k])
        i = j
    return out


def _pick_run(fam, run, pen, ctl, fused):
    items = []  # (op name, segment, is_smooth)
    for op in run:
        segs = _split(op)
        if segs is None:
            return None
        items.extend((op[0], seg) for seg in segs)
    count = len(items)
    if count > _PICK_SEGMENTS:
        return None
    kinds = ("E",) if fam == "L" else ("E", "S")
    per = {"L": 2, "C": {"E": 6, "S": 4}, "Q": {"E": 4, "S": 2}}[fam]
    opts = []  # per segment: {kind: (point tuple for the op, deltas)}
    for name, seg in items:
        at = pen
        smooth = name in _SMOOTH
        have = {}
        if fam == "L":
            have["E"] = (seg, _sub(seg[0], at))
            end = seg[0]
        else:
            end = seg[-1]
            if fam == "C":
                implied = _reflect(ctl[0], ctl[1]) if ctl else None
                c2 = seg[-2]
                if smooth:
                    c1 = implied
                else:
                    c1 = seg[0]
                if c1 is not None:
                    have["E"] = ((c1, c2, end), _sub(c1, at) + _sub(end, at) + _sub(end, c2))
                if smooth or (implied is not None and c1 == implied):
                    have["S"] = ((c2, end), _sub(end, at) + _sub(end, c2))
            else:
                implied = _reflect(ctl[0], ctl[2]) if ctl else None
                if smooth:
                    c = implied
                else:
                    c = seg[0]
                if c is not None:
                    have["E"] = ((c, end), _sub(c, at) + _sub(end, c))
                if smooth or (implied is not None and c == implied):
                    have["S"] = ((end,), _sub(end, at))
        opts.append(have)
        pen = end
        if fam == "L":
            ctl = (end, None, None)
        elif fam == "C":
            ctl = (end, seg[-2], None)
        else:
            c = have["E"][0][0] if "E" in have else None
            ctl = (end, None, c) if c is not None else None
    # prefix sums per kind: invalid segments, nibble outliers, varint bytes
    pref = {}
    for kind in kinds:
        bad, out, size = [0], [0], [0]
        for have in opts:
            if kind in have:
                d = have[kind][1]
                bad.append(bad[-1])
                out.append(out[-1] + (not all(-8 <= v <= 7 for v in d)))
                size.append(size[-1] + sum(_zsize(v) for v in d))
            else:
                bad.append(bad[-1] + 1)
                out.append(out[-1])
                size.append(size[-1])
        pref[kind] = (bad, out, size)

    def cost(kind, j, i, single):
        bad, out, size = pref[kind]
        if bad[i] != bad[j]:
            return None
        n = i - j
        nib = out[i] == out[j]
        if single:
            return 1 + size[i] - size[j] - (fused and fam == "L" and j == 0)
        body = n * (per if fam == "L" else per[kind]) // 2 if nib else size[i] - size[j]
        return 1 + _vsize(n << 1 | nib) + body

    # the original grouping, costed the same way
    original, at = 0, 0
    for op in run:
        n = len(_split(op))
        kind = "S" if op[0] in _SMOOTH else "E"
        original += cost(kind, at, at + n, op[0] in _SINGLE) if kind in kinds else 0
        at += n
    best = [(0, None)] + [None] * count
    for i in range(1, count + 1):
        pick = None
        for j in range(max(0, i - _PICK_WINDOW), i):
            if best[j] is None:
                continue
            for kind in kinds:
                for single in ((True, False) if i - j == 1 else (False,)):
                    c = cost(kind, j, i, single)
                    if c is not None and (pick is None or best[j][0] + c < pick[0]):
                        pick = (best[j][0] + c, (j, kind, single))
        best[i] = pick
    if best[count] is None or best[count][0] >= original:
        return None
    groups, i = [], count
    while i:
        j, kind, single = best[i][1]
        groups.append((j, i, kind, single))
        i = j
    out = []
    for j, i, kind, single in reversed(groups):
        args = [opts[k][kind][0] for k in range(j, i)]
        if fam == "L":
            name, args = ("P_LINE", args[0][0]) if single else ("P_LINES", [a[0] for a in args])
        else:
            stem = ("P_CUBIC", "P_SCUBIC") if fam == "C" else ("P_QUAD", "P_TQUAD")
            stem = stem[kind == "S"]
            if kind == "S" and fam == "Q":
                args = [a[0] for a in args]
            name = stem if single else stem + "S"
            args = args[0] if single else args
        out.append((name, args))
    return out


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1])
