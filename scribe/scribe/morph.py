"""Chunk A shape, paint and transform morphing.

MORPH (0x84) attaches 1..N target geometries to an OBJ. PMORPH (0x85) attaches
fill or stroke paint targets. TRACK properties drive the blend. See ADR 0054.
"""
from __future__ import annotations

from copy import deepcopy

# Shape kinds on the wire.
KIND_LINE = 0
KIND_RECT = 1
KIND_RRECT = 2
KIND_CIRCLE = 3
KIND_ELLIPSE = 4
KIND_POLYLINE = 5
KIND_POLYGON = 6
KIND_PATH = 7
KIND_ARC = 8
KIND_PIE = 9

KIND_NAME = {
    KIND_LINE: "LINE", KIND_RECT: "RECT", KIND_RRECT: "RRECT",
    KIND_CIRCLE: "CIRCLE", KIND_ELLIPSE: "ELLIPSE",
    KIND_POLYLINE: "POLYLINE", KIND_POLYGON: "POLYGON", KIND_PATH: "PATH",
    KIND_ARC: "ARC", KIND_PIE: "PIE",
}

PATH_OPS = (
    "P_MOVE", "P_LINE", "P_LINES", "P_CUBIC", "P_CUBICS", "P_SCUBIC", "P_SCUBICS",
    "P_QUAD", "P_QUADS", "P_TQUAD", "P_TQUADS", "P_CATMULL", "P_CATMULL_CL",
    "P_BSPLINE", "P_BSPLINE_CL", "P_CLOSE",
)

MAX_TARGETS = 16
MAX_POINTS = 4096
MAX_MORPHS = 64
MAX_PAINT_TARGETS = 16
MORPH_UNIT = 256  # TRACK morph / fill_morph / stroke_morph: 256 = one target step

# TRACK property ids. 0-8 are the original table; 9 is dash-phase (ADR 0016,
# already live). 10 stays reserved for ADR 0053 path reveal.
PROP_DASH_PHASE = 9
PROP_REVEAL = 10
PROP_MORPH = 11
PROP_SCALE_X = 12
PROP_SCALE_Y = 13
PROP_SKEW_X = 14
PROP_SKEW_Y = 15
PROP_STROKE_WIDTH = 16
PROP_FILL_MORPH = 17
PROP_STROKE_MORPH = 18

PROP_NAMES = {
    "tx": 0, "ty": 1, "rot": 2, "scale": 3, "opacity": 4, "visible": 5,
    "rx": 6, "ry": 7, "rz": 8,
    "dash_phase": 9, "dash-phase": 9,
    "reveal": 10,
    "morph": 11,
    "scale_x": 12, "scale_y": 13,
    "skew_x": 14, "skew_y": 15,
    "stroke_width": 16,
    "fill_morph": 17, "stroke_morph": 18,
}

MISMATCH_NOTE = "a morph target does not match the base shape; the base shape is drawn"
PAINT_NOTE = "a paint morph target does not match; the authored paint is kept"
LIMIT_NOTE = "a morph record exceeds the animation safety limit; the base drawing is kept"


def _pt(p):
    return (int(p[0]), int(p[1]))


def _lerp(a, b, u):
    return a + (b - a) * u


def _lerp_i(a, b, u):
    return int(round(_lerp(a, b, u)))


def _lerp_pt(a, b, u):
    return (_lerp_i(a[0], b[0], u), _lerp_i(a[1], b[1], u))


def extract_base(ops):
    """Return (kind, geometry, span) for the first morphable figure in *ops*.

    *span* is (start, end) indices into *ops* covering the figure, including a
    leading MOVE when the primitive uses the pen. Returns None when nothing
    morphable is present.
    """
    i = 0
    n = len(ops)
    while i < n:
        op = ops[i]
        name = op[0]
        if name == "MOVE" and i + 1 < n:
            nxt = ops[i + 1]
            if nxt[0] == "LINE":
                x0, y0 = _pt(op[1])
                x1, y1 = _pt(nxt[1])
                return KIND_LINE, (x0, y0, x1, y1), (i, i + 2)
            if nxt[0] == "POLYLINE":
                pts = [_pt(op[1])] + [_pt(p) for p in nxt[1]]
                return KIND_POLYLINE, pts, (i, i + 2)
            if nxt[0] == "POLYGON":
                pts = [_pt(op[1])] + [_pt(p) for p in nxt[1]]
                return KIND_POLYGON, pts, (i, i + 2)
        if name == "LINE":
            x1, y1 = _pt(op[1])
            return KIND_LINE, (x1, y1, x1, y1), (i, i + 1)
        if name == "RECT":
            (x, y), w, h = op[1], op[2], op[3]
            return KIND_RECT, (int(x), int(y), int(w), int(h)), (i, i + 1)
        if name == "RRECT":
            (x, y), w, h, r = op[1], op[2], op[3], op[4]
            return KIND_RRECT, (int(x), int(y), int(w), int(h), int(r)), (i, i + 1)
        if name == "CIRCLE":
            (x, y), r = op[1], op[2]
            return KIND_CIRCLE, (int(x), int(y), int(r)), (i, i + 1)
        if name == "ELLIPSE":
            (x, y), rx, ry = op[1], op[2], op[3]
            return KIND_ELLIPSE, (int(x), int(y), int(rx), int(ry)), (i, i + 1)
        if name == "POLYLINE":
            return KIND_POLYLINE, [_pt(p) for p in op[1]], (i, i + 1)
        if name == "POLYGON":
            return KIND_POLYGON, [_pt(p) for p in op[1]], (i, i + 1)
        if name in ("ARC", "PIE"):
            (x, y), r, s0, sw = op[1], op[2], op[3], op[4]
            kind = KIND_ARC if name == "ARC" else KIND_PIE
            return kind, (int(x), int(y), int(r), int(s0), int(sw)), (i, i + 1)
        if name in PATH_OPS or name == "P_END":
            start = i
            cmds = []
            while i < n and (ops[i][0] in PATH_OPS or ops[i][0] == "P_END"):
                if ops[i][0] != "P_END":
                    cmds.append(_norm_path_op(ops[i]))
                i += 1
            if cmds:
                return KIND_PATH, cmds, (start, i)
            continue
        i += 1
    return None


def _norm_path_op(op):
    name = op[0]
    if name in ("P_MOVE", "P_LINE", "P_TQUAD"):
        return (name, _pt(op[1]))
    if name in ("P_LINES", "P_TQUADS", "P_CATMULL", "P_CATMULL_CL", "P_BSPLINE", "P_BSPLINE_CL"):
        return (name, [_pt(p) for p in op[1]])
    if name in ("P_CUBIC",):
        c1, c2, e = op[1]
        return (name, (_pt(c1), _pt(c2), _pt(e)))
    if name == "P_CUBICS":
        return (name, [(_pt(c1), _pt(c2), _pt(e)) for c1, c2, e in op[1]])
    if name in ("P_QUAD",):
        c, e = op[1]
        return (name, (_pt(c), _pt(e)))
    if name == "P_QUADS":
        return (name, [(_pt(c), _pt(e)) for c, e in op[1]])
    if name in ("P_SCUBIC",):
        c2, e = op[1]
        return (name, (_pt(c2), _pt(e)))
    if name == "P_SCUBICS":
        return (name, [(_pt(c2), _pt(e)) for c2, e in op[1]])
    if name == "P_CLOSE":
        return (name,)
    raise ValueError(name)


def topology_ok(kind, base, target):
    """True when *target* can interpolate with *base*."""
    try:
        if kind in (KIND_LINE, KIND_RECT, KIND_RRECT, KIND_CIRCLE, KIND_ELLIPSE, KIND_ARC, KIND_PIE):
            return isinstance(target, (tuple, list)) and len(target) == len(base)
        if kind in (KIND_POLYLINE, KIND_POLYGON):
            return (isinstance(target, (tuple, list)) and len(target) == len(base)
                    and all(isinstance(p, (tuple, list)) and len(p) == 2 for p in target))
        if kind == KIND_PATH:
            if not isinstance(target, (tuple, list)) or len(target) != len(base):
                return False
            for a, b in zip(base, target):
                if a[0] != b[0]:
                    return False
                if a[0] == "P_CLOSE":
                    continue
                if a[0] in ("P_MOVE", "P_LINE", "P_TQUAD"):
                    continue
                if a[0] in ("P_LINES", "P_TQUADS", "P_CATMULL", "P_CATMULL_CL",
                            "P_BSPLINE", "P_BSPLINE_CL"):
                    if len(a[1]) != len(b[1]):
                        return False
                elif a[0] in ("P_CUBIC", "P_QUAD", "P_SCUBIC"):
                    if len(a[1]) != len(b[1]):
                        return False
                elif a[0] in ("P_CUBICS", "P_QUADS", "P_SCUBICS"):
                    if len(a[1]) != len(b[1]):
                        return False
                    if any(len(x) != len(y) for x, y in zip(a[1], b[1])):
                        return False
            return True
    except (TypeError, ValueError, IndexError):
        return False
    return False


def point_count(kind, geom):
    if kind in (KIND_POLYLINE, KIND_POLYGON):
        return len(geom)
    if kind == KIND_PATH:
        n = 0
        for cmd in geom:
            if cmd[0] == "P_CLOSE":
                continue
            if cmd[0] in ("P_MOVE", "P_LINE", "P_TQUAD"):
                n += 1
            elif cmd[0] in ("P_LINES", "P_TQUADS", "P_CATMULL", "P_CATMULL_CL",
                            "P_BSPLINE", "P_BSPLINE_CL"):
                n += len(cmd[1])
            elif cmd[0] == "P_CUBIC":
                n += 3
            elif cmd[0] == "P_CUBICS":
                n += 3 * len(cmd[1])
            elif cmd[0] in ("P_QUAD", "P_SCUBIC"):
                n += 2
            elif cmd[0] in ("P_QUADS", "P_SCUBICS"):
                n += 2 * len(cmd[1])
        return n
    return 1


def _delta_nums(prev, cur):
    return [int(c) - int(p) for p, c in zip(prev, cur)]


def _apply_nums(prev, deltas):
    return tuple(int(p) + int(d) for p, d in zip(prev, deltas))


def _path_points(cmds):
    pts = []
    for cmd in cmds:
        name = cmd[0]
        if name == "P_CLOSE":
            continue
        if name in ("P_MOVE", "P_LINE", "P_TQUAD"):
            pts.append(cmd[1])
        elif name in ("P_LINES", "P_TQUADS", "P_CATMULL", "P_CATMULL_CL",
                      "P_BSPLINE", "P_BSPLINE_CL"):
            pts.extend(cmd[1])
        elif name == "P_CUBIC":
            pts.extend(cmd[1])
        elif name == "P_CUBICS":
            for trip in cmd[1]:
                pts.extend(trip)
        elif name in ("P_QUAD", "P_SCUBIC"):
            pts.extend(cmd[1])
        elif name in ("P_QUADS", "P_SCUBICS"):
            for pair in cmd[1]:
                pts.extend(pair)
    return pts


def _path_from_points(template, pts):
    out = []
    i = 0
    for cmd in template:
        name = cmd[0]
        if name == "P_CLOSE":
            out.append((name,))
            continue
        if name in ("P_MOVE", "P_LINE", "P_TQUAD"):
            out.append((name, pts[i])); i += 1
        elif name in ("P_LINES", "P_TQUADS", "P_CATMULL", "P_CATMULL_CL",
                      "P_BSPLINE", "P_BSPLINE_CL"):
            n = len(cmd[1])
            out.append((name, list(pts[i:i + n]))); i += n
        elif name == "P_CUBIC":
            out.append((name, (pts[i], pts[i + 1], pts[i + 2]))); i += 3
        elif name == "P_CUBICS":
            trips = []
            for _ in cmd[1]:
                trips.append((pts[i], pts[i + 1], pts[i + 2])); i += 3
            out.append((name, trips))
        elif name in ("P_QUAD", "P_SCUBIC"):
            out.append((name, (pts[i], pts[i + 1]))); i += 2
        elif name in ("P_QUADS", "P_SCUBICS"):
            pairs = []
            for _ in cmd[1]:
                pairs.append((pts[i], pts[i + 1])); i += 2
            out.append((name, pairs))
    return out


def flatten_geom(kind, geom):
    """Geometry -> flat integer list used for delta coding."""
    if kind in (KIND_LINE, KIND_RECT, KIND_RRECT, KIND_CIRCLE, KIND_ELLIPSE, KIND_ARC, KIND_PIE):
        return [int(v) for v in geom]
    if kind in (KIND_POLYLINE, KIND_POLYGON):
        out = []
        for x, y in geom:
            out.extend((int(x), int(y)))
        return out
    if kind == KIND_PATH:
        out = []
        for x, y in _path_points(geom):
            out.extend((int(x), int(y)))
        return out
    raise ValueError(kind)


def unflatten_geom(kind, template, vals):
    if kind in (KIND_LINE, KIND_RECT, KIND_RRECT, KIND_CIRCLE, KIND_ELLIPSE, KIND_ARC, KIND_PIE):
        return tuple(int(v) for v in vals)
    if kind in (KIND_POLYLINE, KIND_POLYGON):
        return [(int(vals[i]), int(vals[i + 1])) for i in range(0, len(vals), 2)]
    if kind == KIND_PATH:
        pts = [(int(vals[i]), int(vals[i + 1])) for i in range(0, len(vals), 2)]
        return _path_from_points(template, pts)
    raise ValueError(kind)


def encode_morph(w, args):
    """Write a MORPH body. *args* is (oid, kind, targets) with absolute targets
    already converted to per-step deltas by :func:`bind_for_encode`."""
    oid, kind, targets = args
    w.u(int(oid))
    w.u8(int(kind))
    w.u(len(targets))
    for flat in targets:
        w.u(len(flat))
        for d in flat:
            w.s(int(d))


def decode_morph(r):
    oid = r.u()
    kind = r.u8()
    n = r.u()
    if n > MAX_TARGETS:
        raise ValueError("morph target count exceeds the limit")
    targets = []
    for _ in range(n):
        count = r.u()
        if count > MAX_POINTS * 2:
            raise ValueError("morph point count exceeds the limit")
        targets.append([r.s() for _ in range(count)])
    return (oid, kind, targets)


def encode_pmorph(w, args):
    oid, channel, paints = args
    w.u(int(oid))
    w.u8(int(channel) & 1)
    w.u(len(paints))
    for p in paints:
        w.u(int(p))


def decode_pmorph(r):
    oid = r.u()
    channel = r.u8() & 1
    n = r.u()
    if n > MAX_PAINT_TARGETS:
        raise ValueError("paint morph target count exceeds the limit")
    return (oid, channel, [r.u() for _ in range(n)])


def collect_bases(doc):
    """Map object id -> (kind, geometry) from drawing and symbol chunks."""
    bases = {}

    def walk(ops):
        i = 0
        while i < len(ops):
            op = ops[i]
            if not op:
                i += 1
                continue
            if op[0] == "OBJ" and len(op) >= 2:
                oid = op[1]
                body = []
                i += 1
                depth = 1
                while i < len(ops) and depth:
                    if ops[i][0] == "OBJ":
                        depth += 1
                    elif ops[i][0] == "OBJ_END":
                        depth -= 1
                        if depth == 0:
                            break
                    if depth:
                        body.append(ops[i])
                    i += 1
                found = extract_base(body)
                if found:
                    bases[oid] = (found[0], found[1])
            elif op[0] in ("SYMDEF", "REPEAT", "PATTERN") and isinstance(op[-1], list):
                walk(op[-1])
            i += 1

    for chunk in doc:
        ops = getattr(chunk, "ops", None)
        if ops:
            walk(ops)
    return bases


def _as_delta_targets(kind, base, targets):
    prev = flatten_geom(kind, base)
    out = []
    for target in targets:
        if isinstance(target, dict) and target.get("delta"):
            flat = list(target["values"])
        elif target and isinstance(target, (list, tuple)) and target and isinstance(target[0], int) and kind in (
                KIND_POLYLINE, KIND_POLYGON, KIND_PATH) and not isinstance(target[0], (list, tuple)):
            flat = list(target)
        else:
            if not topology_ok(kind, base, target):
                raise ValueError("morph target topology does not match the base shape")
            cur = flatten_geom(kind, target)
            if len(cur) != len(prev):
                raise ValueError("morph target size does not match the base shape")
            flat = [c - p for p, c in zip(prev, cur)]
            prev = cur
            out.append(flat)
            continue
        # already deltas: advance prev by applying them so later targets stay relative
        if len(flat) != len(prev):
            raise ValueError("morph delta size does not match the base shape")
        prev = [p + d for p, d in zip(prev, flat)]
        out.append(flat)
    return out


def bind_for_encode(doc):
    """Return a shallow-copied doc whose MORPH ops carry wire deltas."""
    if not any(op and op[0] == "MORPH" for chunk in doc for op in (getattr(chunk, "ops", None) or ())):
        return doc
    bases = collect_bases(doc)
    out = []
    for chunk in doc:
        ops = getattr(chunk, "ops", None)
        if chunk.type != "A" or not ops:
            out.append(chunk)
            continue
        new_ops = []
        for op in ops:
            if op and op[0] == "MORPH":
                oid, kind, targets = op[1], op[2], op[3]
                base = bases.get(oid)
                if base and base[0] == kind:
                    try:
                        deltas = _as_delta_targets(kind, base[1], targets)
                        new_ops.append(("MORPH", oid, kind, deltas))
                        continue
                    except ValueError:
                        pass
                # already deltas, or no base: write the lists of ints as stored
                if targets and isinstance(targets[0], (list, tuple)) and targets[0] and isinstance(targets[0][0], int):
                    new_ops.append(op)
                else:
                    new_ops.append(op)
            else:
                new_ops.append(op)
        clone = type(chunk)(chunk.type)
        clone.__dict__.update(chunk.__dict__)
        clone.ops = new_ops
        out.append(clone)
    doc_out = type(doc)(out) if isinstance(doc, list) else out
    if hasattr(doc, "__dict__"):
        doc_out.__dict__.update(doc.__dict__)
    return doc_out


def realize_after_decode(doc):
    """Convert MORPH wire deltas to absolute target geometries when the base exists."""
    bases = collect_bases(doc)
    for chunk in doc:
        if getattr(chunk, "type", None) != "A":
            continue
        ops = getattr(chunk, "ops", None) or []
        new_ops = []
        for op in ops:
            if op and op[0] == "MORPH":
                oid, kind, targets = op[1], op[2], op[3]
                base = bases.get(oid)
                if (base and base[0] == kind and targets
                        and isinstance(targets[0], list)
                        and (not targets[0] or isinstance(targets[0][0], int))):
                    prev = flatten_geom(kind, base[1])
                    abs_targets = []
                    ok = True
                    for flat in targets:
                        if len(flat) != len(prev):
                            ok = False
                            break
                        prev = [p + d for p, d in zip(prev, flat)]
                        abs_targets.append(unflatten_geom(kind, base[1], prev))
                    if ok:
                        new_ops.append(("MORPH", oid, kind, abs_targets))
                        continue
                new_ops.append(op)
            else:
                new_ops.append(op)
        chunk.ops = new_ops
    return doc


def interpolate_shape(kind, base, targets, value):
    """Blend *base* toward *targets* at TRACK morph *value* (1/256 per step)."""
    if not targets:
        return base
    n = len(targets)
    if value <= 0:
        return deepcopy(base)
    if value >= n * MORPH_UNIT:
        return deepcopy(targets[-1])
    step = int(value) // MORPH_UNIT
    frac = (value - step * MORPH_UNIT) / MORPH_UNIT
    a = base if step == 0 else targets[step - 1]
    b = targets[step]
    if not topology_ok(kind, base, b) or (step and not topology_ok(kind, base, a)):
        return deepcopy(base)
    fa, fb = flatten_geom(kind, a), flatten_geom(kind, b)
    mixed = [_lerp_i(x, y, frac) for x, y in zip(fa, fb)]
    return unflatten_geom(kind, base, mixed)


def apply_shape_to_ops(ops, kind, geom):
    """Rewrite the morphable figure in *ops* to *geom*. Returns a new list."""
    found = extract_base(ops)
    if not found:
        return list(ops)
    _, _, (start, end) = found
    head, tail = list(ops[:start]), list(ops[end:])
    mid = []
    if kind == KIND_LINE:
        x0, y0, x1, y1 = geom
        mid = [("MOVE", (x0, y0)), ("LINE", (x1, y1))]
    elif kind == KIND_RECT:
        x, y, w, h = geom
        mid = [("RECT", (x, y), w, h)]
    elif kind == KIND_RRECT:
        x, y, w, h, r = geom
        mid = [("RRECT", (x, y), w, h, r)]
    elif kind == KIND_CIRCLE:
        x, y, r = geom
        mid = [("CIRCLE", (x, y), r)]
    elif kind == KIND_ELLIPSE:
        x, y, rx, ry = geom
        mid = [("ELLIPSE", (x, y), rx, ry)]
    elif kind == KIND_POLYLINE:
        mid = [("MOVE", geom[0]), ("POLYLINE", list(geom[1:]))]
    elif kind == KIND_POLYGON:
        mid = [("MOVE", geom[0]), ("POLYGON", list(geom[1:]))]
    elif kind == KIND_ARC:
        x, y, r, s0, sw = geom
        mid = [("ARC", (x, y), r, s0, sw)]
    elif kind == KIND_PIE:
        x, y, r, s0, sw = geom
        mid = [("PIE", (x, y), r, s0, sw)]
    elif kind == KIND_PATH:
        # Keep the original P_END if the span included it.
        pend = None
        if end > start and ops[end - 1][0] == "P_END":
            pend = ops[end - 1]
        mid = [tuple(cmd) if cmd[0] == "P_CLOSE" else (cmd[0], cmd[1]) for cmd in geom]
        if pend:
            mid.append(pend)
    return head + mid + tail


def lerp_rgba(a, b, u):
    return tuple(_lerp_i(x, y, u) for x, y in zip(a, b))


def resolve_slot(slots, ref):
    if not ref:
        return ("none",)
    slot = slots.get(ref - 1)
    return slot


def paints_compatible(a, b):
    if a is None or b is None:
        return False
    if a[0] == "c" and b[0] == "c":
        return True
    if a[0] in ("lin", "rad") and a[0] == b[0] and len(a[-1]) == len(b[-1]):
        return True
    return False


def interpolate_paint(slots, ref_a, ref_b, u):
    """Return a resolved paint slot tuple, or None to keep the authored paint."""
    a = resolve_slot(slots, ref_a)
    b = resolve_slot(slots, ref_b)
    if ref_a == 0 and ref_b == 0:
        return ("none",)
    if a is None or b is None:
        return None
    if a[0] == "c" and b[0] == "c":
        return ("c", lerp_rgba(a[1], b[1], u))
    if a[0] == "lin" and b[0] == "lin" and len(a[-1]) == len(b[-1]):
        geom = tuple(_lerp_i(x, y, u) for x, y in zip(a[1:5], b[1:5]))
        stops = []
        for (oa, pa), (ob, pb) in zip(a[-1], b[-1]):
            stops.append((_lerp_i(oa, ob, u), pa if u < 0.5 else pb))
        return ("lin", *geom, stops, ("mix", a[-1], b[-1], u))
    if a[0] == "rad" and b[0] == "rad" and len(a[-1]) == len(b[-1]):
        geom = tuple(_lerp_i(x, y, u) for x, y in zip(a[1:4], b[1:4]))
        stops = []
        for (oa, pa), (ob, pb) in zip(a[-1], b[-1]):
            stops.append((_lerp_i(oa, ob, u), pa if u < 0.5 else pb))
        return ("rad", *geom, stops, ("mix", a[-1], b[-1], u))
    return None


def blend_stop_colors(slots, mix, color_of):
    _, stops_a, stops_b, u = mix
    out = []
    for (oa, pa), (ob, pb) in zip(stops_a, stops_b):
        ca = color_of(pa) if pa else (0, 0, 0, 0)
        cb = color_of(pb) if pb else (0, 0, 0, 0)
        out.append((_lerp_i(oa, ob, u) / 255, lerp_rgba(ca, cb, u)))
    return out


def morph_index(targets, value):
    """Return (i, j, u) into [base] + targets for a morph TRACK value."""
    n = len(targets)
    if n == 0 or value <= 0:
        return 0, 0, 0.0
    if value >= n * MORPH_UNIT:
        return n, n, 0.0
    step = int(value) // MORPH_UNIT
    frac = (value - step * MORPH_UNIT) / float(MORPH_UNIT)
    return step, min(step + 1, n), frac
