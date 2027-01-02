"""LBOX: parametric label boxes (docs/adr/proposed-label-box.md).

Numbering (0.2 plan, decided Q6):
  * XOP extension id 70 carries LBOX in the alpha grammar. Every decoder skips an unknown XOP by length.
  * Native 0xD1 is the 0.2 code, in the skippable block 0xB0-0xDF (`code u len body`). In the alpha
    grammar 0xD1 is IMAGE, so the native form is only recorded here, not emitted or decoded.
  * Advisory capability bit 2^20, unset by default.
"""
from __future__ import annotations

import math

from dataclasses import dataclass, replace

EXT_ID = 70
NATIVE_02 = 0xD1
CAPABILITY_BIT = 1 << 20

SHAPES = {"none": 0, "rect": 1, "rounded": 2, "pill": 3, "ellipse": 4, "circle": 5, "tag": 6}
POINTERS = {None: 0, "none": 0, "tail": 1, "leader": 2, "elbow": 3}
ANCHORS = {"auto": 0, "c": 1, "e": 2, "ne": 3, "n": 4, "nw": 5, "w": 6, "sw": 7, "s": 8, "se": 9}
LIMIT = 32767


@dataclass(frozen=True)
class LBox:
    shape: int = 0
    ink: bool = False
    once: int | None = None
    pointer: int = 0
    target: tuple[int, int] | None = None
    pad: tuple[int, int] | None = None       # tenths of text size, (across, down)
    radius: int | None = None
    minw: int | None = None
    icon: int | None = None                  # (symbol id << 1) | trailing
    anchor: int = 0
    offset: tuple[int, int] | None = None
    nosym: bool = False
    inkpaint: int | None = None

    @property
    def active(self) -> bool:
        return self.shape != 0


def _name(table, v, default=0):
    if v is None:
        return default
    return table[v] if isinstance(v, str) else v


def encode(shape="pill", ink=False, once=None, pointer=None, target=None, pad=None, radius=None,
           minw=None, icon=None, icon_trailing=False, anchor="auto", offset=None, nosym=False,
           inkpaint=None) -> bytes:
    """LBOX payload (without the XOP envelope)."""
    from .format import W
    w = W()
    shape = _name(SHAPES, shape)
    pointer = _name(POINTERS, pointer)
    anchor = _name(ANCHORS, anchor)
    if not 0 <= shape <= 15 or not 0 <= pointer <= 3 or not 0 <= anchor <= 15:
        raise ValueError("LBOX field out of range")
    if once is not None and not 1 <= once <= 16:
        raise ValueError("LBOX once must be 1..16")
    head = shape | (16 if ink else 0)
    opts = pointer
    opts2 = anchor
    tail = W()
    if once is not None:
        head |= 32
        tail.u(once)
    if target is not None:
        opts |= 4
    if pad is not None:
        if not (0 <= pad[0] <= 15 and 0 <= pad[1] <= 15):
            raise ValueError("LBOX pad nibbles are 0..15")
        opts |= 8
    if radius is not None:
        opts |= 16
    if minw is not None:
        opts |= 32
    if icon is not None:
        opts |= 64
    if offset is not None:
        opts2 |= 16
    if nosym:
        opts2 |= 32
    if inkpaint is not None:
        opts2 |= 64
    if opts2:
        opts |= 128
    if opts:
        head |= 64
    if pad is not None:
        tail.u8((pad[0] << 4) | pad[1])
    if radius is not None:
        tail.u(radius)
    if minw is not None:
        tail.u(minw)
    if icon is not None:
        tail.u((icon << 1) | (1 if icon_trailing else 0))
    if target is not None:
        tail.s(target[0]); tail.s(target[1])
    if offset is not None:
        tail.s(offset[0]); tail.s(offset[1])
    if inkpaint is not None:
        tail.u(inkpaint)
    w.u8(head)
    if head & 64:
        w.u8(opts)
        if opts & 128:
            w.u8(opts2)
    w.raw(bytes(tail.b))
    return bytes(w.b)


def decode(data) -> LBox | None:
    """Parse an LBOX payload. None means the op is ignored whole (truncated known fields, n out of 1..16).
    Trailing unknown bytes are ignored."""
    from .format import R
    if not isinstance(data, (bytes, bytearray, memoryview)):
        return None
    r = R(bytes(data))
    try:
        head = r.u8()
        opts = opts2 = 0
        if head & 64:
            opts = r.u8()
            if opts & 128:
                opts2 = r.u8()
        box = LBox(shape=head & 15, ink=bool(head & 16))
        if head & 32:
            n = r.u()
            if not 1 <= n <= 16:
                return None
            box = replace(box, once=n)
        if opts & 8:
            p = r.u8()
            box = replace(box, pad=(p >> 4, p & 15))
        if opts & 16:
            box = replace(box, radius=min(r.u(), LIMIT))
        if opts & 32:
            box = replace(box, minw=min(r.u(), LIMIT))
        if opts & 64:
            box = replace(box, icon=r.u())
        target = None
        if opts & 4:
            target = (r.s(), r.s())
        if target is not None:
            if all(abs(v) <= LIMIT for v in target):
                box = replace(box, target=target)
            # a target out of range: draw without the pointer
        anchor = opts2 & 15
        box = replace(box, pointer=opts & 3 if (box.target is not None or not opts & 4) else 0,
                      anchor=anchor if anchor <= 9 else 0, nosym=bool(opts2 & 32))
        if opts2 & 16:
            off = (r.s(), r.s())
            box = replace(box, offset=tuple(max(-LIMIT, min(LIMIT, v)) for v in off))
        if opts2 & 64:
            box = replace(box, inkpaint=r.u())
    except (ValueError, IndexError):
        return None
    return box


def xop(payload: bytes):
    """The alpha carrier: ("XOP", 70, payload)."""
    return ("XOP", EXT_ID, bytes(payload))


# ------------------------------------------------------------------ geometry (ADR section 6)
SQRT2 = math.sqrt(2)


def baseline(y, size, talign):
    va = (talign >> 2) & 3
    return y + (size / 2 if va == 1 else size if va == 2 else 0)


def text_extent(x, y, width, size, talign):
    """(x0, top, x1, baseline) of one run: cap line to baseline, height = size."""
    ha = talign & 3
    x0 = x - (width / 2 if ha == 1 else width if ha == 2 else 0)
    b = baseline(y, size, talign)
    return (x0, b - size, x0 + width, b)


def layout(runs, box: LBox, tag_dir=1):
    """runs: list of (x0, top, x1, bottom, size, talign) in the box's user space; the first run gives s and the
    the alignment. Returns a dict with the outline path, pointer, icon slot and text ink shift."""
    s = runs[0][4]
    ha = runs[0][5] & 3
    ax = 0.0 if ha == 0 else 0.5 if ha == 1 else 1.0
    tx0 = min(r[0] for r in runs)
    ty0 = min(r[1] for r in runs)
    tx1 = max(r[2] for r in runs)
    ty1 = max(r[3] for r in runs)
    nx, ny = box.pad if box.pad is not None else (4, 3)
    px, py = nx / 10 * s, ny / 10 * s
    x0, y0, x1, y1 = tx0 - px, ty0 - py, tx1 + px, ty1 + py
    icon = box.icon
    slot = 1.5 * s if icon is not None else 0.0
    trailing = bool(icon is not None and icon & 1)
    if icon is not None:
        if trailing:
            x1 += slot
        else:
            x0 -= slot
    h = y1 - y0
    shape = box.shape if box.shape <= 6 else 1
    if shape == 3:                      # pill
        x0 -= h / 8
        x1 += h / 8
    tip = h / 2 if shape == 6 else 0.0
    if box.minw:
        total = (x1 - x0) + tip
        if total < box.minw:
            extra = box.minw - total
            x0 -= extra * ax
            x1 += extra * (1 - ax)
    g = {"shape": shape, "s": s, "layout": (x0, y0, x1, y1), "tip": tip, "tipdir": tag_dir}
    if shape in (4, 5):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        a, bb = SQRT2 * (x1 - x0) / 2, SQRT2 * (y1 - y0) / 2
        if shape == 5:
            a = bb = max(a, bb)
        x0, y0, x1, y1 = cx - a, cy - bb, cx + a, cy + bb
        g["ell"] = (cx, cy, a, bb)
    # bounding rectangle of the outline (tag point included)
    bx0, bx1 = x0, x1
    if tip:
        if tag_dir > 0:
            bx1 += tip
        else:
            bx0 -= tip
    g["box"] = (bx0, y0, bx1, y1)
    if icon is not None:
        icx = (x1 - px - 0.6 * s) if trailing else (x0 + px + 0.6 * s)
        g["icon"] = (icx, (y0 + y1) / 2, 1.2 * s, icon >> 1)
    return g


KAPPA = 0.5522847498307936


def _arc(cx, cy, r, a0, a1):
    """Quarter-or-less arc as cubic, continuing from the current point (no move)."""
    d = a1 - a0
    k = 4 / 3 * math.tan(d / 4)
    p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
    p3 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
    c1 = (p0[0] - k * r * math.sin(a0), p0[1] + k * r * math.cos(a0))
    c2 = (p3[0] + k * r * math.sin(a1), p3[1] - k * r * math.cos(a1))
    return ("C", c1, c2, p3)


def outline(g, box: LBox):
    """Closed outline path of the box (canvas user space), or None for shape 0."""
    shape = g["shape"]
    x0, y0, x1, y1 = g["layout"]
    if shape == 0:
        return None
    if shape in (4, 5):
        cx, cy, a, b = g["ell"]
        kx, ky = a * KAPPA, b * KAPPA
        return [("M", (cx + a, cy)), ("C", (cx + a, cy + ky), (cx + kx, cy + b), (cx, cy + b)),
                ("C", (cx - kx, cy + b), (cx - a, cy + ky), (cx - a, cy)),
                ("C", (cx - a, cy - ky), (cx - kx, cy - b), (cx, cy - b)),
                ("C", (cx + kx, cy - b), (cx + a, cy - ky), (cx + a, cy)), ("Z",)]
    h = y1 - y0
    if shape == 2:
        r = box.radius if box.radius is not None else 0.25 * h
    elif shape == 3:
        r = h / 2
    else:
        r = 0
    r = max(0.0, min(r, (x1 - x0) / 2, h / 2))
    tip = g["tip"]
    d = g["tipdir"]
    cy = (y0 + y1) / 2
    hp = math.pi / 2
    if r <= 0:
        if tip and d > 0:
            return [("M", (x0, y0)), ("L", (x1, y0)), ("L", (x1 + tip, cy)), ("L", (x1, y1)), ("L", (x0, y1)), ("Z",)]
        if tip:
            return [("M", (x1, y0)), ("L", (x0, y0)), ("L", (x0 - tip, cy)), ("L", (x0, y1)), ("L", (x1, y1)), ("Z",)]
        return [("M", (x0, y0)), ("L", (x1, y0)), ("L", (x1, y1)), ("L", (x0, y1)), ("Z",)]
    s = [("M", (x0 + r, y0)), ("L", (x1 - r, y0)), _arc(x1 - r, y0 + r, r, -hp, 0)]
    if tip and d > 0:
        s += [("L", (x1, cy)), ("L", (x1 + tip, cy)), ("L", (x1, cy)), ("L", (x1, y1 - r))]
    else:
        s += [("L", (x1, y1 - r))]
    s += [_arc(x1 - r, y1 - r, r, 0, hp), ("L", (x0 + r, y1)), _arc(x0 + r, y1 - r, r, hp, 2 * hp)]
    if tip and d < 0:
        s += [("L", (x0, cy)), ("L", (x0 - tip, cy)), ("L", (x0, cy)), ("L", (x0, y0 + r))]
    else:
        s += [("L", (x0, y0 + r))]
    s += [_arc(x0 + r, y0 + r, r, 2 * hp, 3 * hp), ("Z",)]
    return s


def pointer(g, box: LBox, target):
    """Pointer geometry from the box to absolute target T. Returns ("tail", triangle) or
    ("line", points) or None (no pointer, or T inside the box)."""
    if not box.pointer or target is None:
        return None
    bx0, by0, bx1, by1 = g["box"]
    tx, ty = target
    if bx0 <= tx <= bx1 and by0 <= ty <= by1:
        return None
    w, h = bx1 - bx0, by1 - by0
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    dx, dy = tx - cx, ty - cy
    horiz = abs(dx) / max(w / 2, 1e-9) >= abs(dy) / max(h / 2, 1e-9)
    if box.pointer == 1:
        base = 0.6 * h
        clear = 0.3 * h
        if horiz:
            ex = bx1 if dx > 0 else bx0
            lo, hi = by0 + base / 2 + clear, by1 - base / 2 - clear
            ey = cy if lo > hi else min(max(ty, lo), hi)
            return ("tail", [(ex, ey - base / 2), (ex, ey + base / 2), (tx, ty)])
        ey = by1 if dy > 0 else by0
        lo, hi = bx0 + base / 2 + clear, bx1 - base / 2 - clear
        ex = cx if lo > hi else min(max(tx, lo), hi)
        return ("tail", [(ex - base / 2, ey), (ex + base / 2, ey), (tx, ty)])
    if horiz:
        p0 = (bx1 if dx > 0 else bx0, cy)
        if box.pointer == 2:
            return ("line", [p0, (tx, ty)])
        return ("line", [p0, (tx, cy), (tx, ty)])
    p0 = (cx, by1 if dy > 0 else by0)
    if box.pointer == 2:
        return ("line", [p0, (tx, ty)])
    return ("line", [p0, (cx, ty), (tx, ty)])


def ink_colour(fill_rgba):
    """Auto ink (ADR 6.6): black or white for a solid fill with alpha >= 128, else None."""
    if fill_rgba is None:
        return None
    r, gg, b, a = fill_rgba
    if a < 128:
        return None
    return (0, 0, 0) if (299 * r + 587 * gg + 114 * b) // 1000 >= 150 else (255, 255, 255)


# ------------------------------------------------------------------ renderer hook (Python reference renderer)
_LABEL_OPS = ("TEXT", "FIELD", "MTEXT", "GEOMARK", "MWPT")
_GROUP_STATE_OPS = frozenset({
    "FILL", "STROKE", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR", "CAPJOIN", "DASH", "SHIFT", "ALPHA",
    "SSTYLE", "LSTYLE", "MARKERS", "DASHOFF", "COLOR", "COLORA", "LINGRAD", "RADGRAD", "CONIC", "PFX", "HATCH",
    "PUSH", "POP", "TRANSLATE", "SCALE", "ROTATE", "MATRIX", "NOP",
})
_BLACK = ("solid", (0, 0, 0, 255))
_WHITE = ("solid", (255, 255, 255, 255))


def _payload(v):
    if isinstance(v, dict) and "$hex" in v:
        try:
            return bytes.fromhex(v["$hex"])
        except ValueError:
            return None
    return v


def _is_lbox(op):
    return isinstance(op, (tuple, list)) and len(op) > 1 and op[0] == "XOP" and op[1] == EXT_ID


def before_op(it, ops, i, st, fields):
    """Called before op i of a body runs. Applies LBOX and draws one-shot group boxes."""
    op = ops[i]
    if not isinstance(op, (tuple, list)) or not op:
        return st
    n = op[0]
    grp = getattr(it, "_lbox_group", None)
    if grp is not None and grp["body"] is ops and i not in grp["suppress"]:
        if _is_lbox(op) or (n not in _LABEL_OPS and n not in _GROUP_STATE_OPS):
            it._lbox_group = None          # a group member ends it for later ops only
    if _is_lbox(op) and len(op) > 2:
        box = decode(_payload(op[2]))
        if box is None:
            return st
        it._lbox_group = None
        if box.once is not None:
            _start_group(it, ops, i, st, fields, box)
        else:
            st = dict(st)
            st["lbox"] = box if box.active else None
    return st


def suppressed(it, ops, i):
    """True when op i is a member of a one-shot group whose single box was already drawn."""
    grp = getattr(it, "_lbox_group", None)
    return grp is not None and grp["body"] is ops and i in grp["suppress"]


def _label_of(it, op, st, fields):
    """(point, text, kind) of a label-bearing op, or None."""
    n = op[0]
    a = op[1:]
    try:
        if n == "TEXT":
            return a[0], a[1], "canvas"
        if n == "FIELD":
            if fields is None or a[1] >= len(fields):
                return None
            return a[0], fields[a[1]], "canvas"
    except (IndexError, TypeError):
        return None
    return None


def _invert(m):
    a, b, c, d, e, f = m
    det = a * d - b * c
    if det == 0 or not math.isfinite(det):
        return None
    return (d / det, -b / det, -c / det, a / det, (c * f - d * e) / det, (b * e - a * f) / det)


def _measure(it, st, s):
    from . import hershey
    glyphs = hershey.font(st["font"] if st["font"] < 64 else 0).all_glyphs
    if any(ch not in glyphs for ch in s) and hasattr(it.be, "ctx"):
        try:
            c = it.be.ctx
            c.save()
            c.select_font_face("Noto Sans CJK JP")
            c.set_font_size(st["tsize"] / 0.72)
            w = c.text_extents(s.replace("\x00", ""))[4]
            c.restore()
            return w
        except Exception:
            pass
    return hershey.advance_width(st["font"], s, st["tsize"])


def _apply_simple_state(st, op, stack):
    from .render import mul
    n = op[0]
    a = op[1:]
    st = dict(st)
    if n in ("FILL", "STROKE", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR", "CAPJOIN", "DASH", "SHIFT"):
        key = {"TSIZE": "tsize", "TALIGN": "talign", "TCOLOR": "tcolor", "CAPJOIN": "capjoin"}.get(n, n.lower())
        st[key] = a[0]
    elif n == "ALPHA":
        st["alpha"] = int(a[0] * st.get("object_opacity", 1.0))
    elif n == "MARKERS":
        st["markers"] = tuple(a)
    elif n == "PUSH":
        stack.append(st)
    elif n == "POP":
        if stack:
            st = dict(stack.pop())
    elif n == "TRANSLATE":
        st["m"] = mul(st["m"], (1, 0, 0, 1, a[0], a[1]))
    elif n == "SCALE":
        st["m"] = mul(st["m"], (a[0] / 256, 0, 0, a[1] / 256, 0, 0))
    elif n == "ROTATE":
        t = a[0] / 1024 * 2 * math.pi
        st["m"] = mul(st["m"], (math.cos(t), math.sin(t), -math.sin(t), math.cos(t), 0, 0))
    elif n == "MATRIX":
        st["m"] = mul(st["m"], (a[0] / 1024, a[1] / 1024, a[2] / 1024, a[3] / 1024, a[4], a[5]))
    return st


def _start_group(it, ops, i, st, fields, box):
    """Look ahead for the next `once` label ops (state ops may sit between them), draw one box."""
    from .render import apply
    runs = []
    stack = []
    members = set()
    cur = dict(st)
    j = i + 1
    left = box.once
    base_m = None
    first = None
    while j < len(ops) and left > 0:
        op = ops[j]
        j += 1
        if not isinstance(op, (tuple, list)) or not op:
            break
        n = op[0]
        if n == "XOP" and len(op) > 1 and op[1] == EXT_ID:
            break
        if n in ("TEXT", "FIELD"):
            lab = _label_of(it, op, cur, fields)
            left -= 1
            members.add(j - 1)
            if lab is None or not lab[1]:
                continue
            if base_m is None:
                base_m = cur["m"]
                inv = _invert(base_m)
                first = (dict(cur), tuple(lab[0]), lab[1])
            p = apply(cur["m"], tuple(lab[0]))
            if inv is not None:
                p = apply(inv, p)
            w = _measure(it, cur, lab[1])
            e = text_extent(p[0], p[1], w, cur["tsize"], cur["talign"])
            runs.append(e + (cur["tsize"], cur["talign"]))
            continue
        if n in ("MTEXT", "GEOMARK", "MWPT"):
            left -= 1          # map labels: the map handler draws its own box
            members.add(j - 1)
            continue
        if n in _GROUP_STATE_OPS:
            try:
                cur = _apply_simple_state(cur, op, stack)
            except Exception:
                break
            continue
        break
    it._lbox_group = {"body": ops, "left": left, "suppress": members, "box": box}
    if not runs:
        return
    fst, fpt, ftext = first
    draw_box(it, fst, box, runs, anchor_point=fpt)


def active_box(it, ops, i, st):
    """The LBOX that applies to label op i: a one-shot group box, else the modal state."""
    grp = getattr(it, "_lbox_group", None)
    if grp is not None and grp["body"] is ops and i in grp["suppress"]:
        return grp["box"], True
    return st.get("lbox"), False


def draw_for_text(it, st, x, y, s, box=None, grouped=False):
    """Box for one canvas TEXT/FIELD (drawn before the text)."""
    if box is None or not s or st.get("hidden"):
        return
    if grouped:
        return          # the one-shot group box was drawn at the LBOX op
    w = _measure(it, st, s)
    e = text_extent(x, y, w, st["tsize"], st["talign"])
    draw_box(it, st, box, [e + (st["tsize"], st["talign"])], anchor_point=(x, y))


def _tag_dir(box, g, target):
    if target is not None:
        cx = (g["box"][0] + g["box"][2]) / 2
        return 1 if target[0] >= cx else -1
    return 1


def draw_box(it, st, box: LBox, runs, anchor_point, target_abs=None):
    """Draw box, pointer and icon (not the text) in st's user space."""
    target = target_abs
    if target is None and box.target is not None:
        target = (anchor_point[0] + box.target[0], anchor_point[1] + box.target[1])
    g = layout(runs, box, 1)
    if g["shape"] == 6 and target is not None:
        g = layout(runs, box, _tag_dir(box, g, target))
    if g["shape"] == 0:
        return g            # halo: drawn by the text path
    ptr = pointer(g, box, target) if box.shape != 6 else None
    path = outline(g, box)
    if path is not None:
        it.shape(st, path, True, True)
    if ptr is not None:
        if ptr[0] == "tail":
            t = ptr[1]
            it.shape(st, [("M", t[0]), ("L", t[1]), ("L", t[2]), ("Z",)], True, True)
        else:
            pts = ptr[1]
            it.shape(st, [("M", pts[0])] + [("L", p) for p in pts[1:]], False, True, open_=True)
    if "icon" in g:
        icx, icy, isz, sid = g["icon"]
        _draw_icon(it, st, sid, icx, icy, isz, box)
    return g


def _draw_icon(it, st, sid, cx, cy, size, box):
    from .render import mul

    body = it.symbols.get(sid)
    if body is None:
        return
    sub = dict(st)
    sc = size / 32.0
    sub["m"] = mul(st["m"], (sc, 0, 0, sc, cx, cy))
    ink = ink_paint(it, st, box)
    if ink is not None:
        sub["stroke"] = ink
    sub.pop("lbox", None)
    it.exec_ops(body, sub)


def ink_paint(it, st, box):
    """Paint ref for text/icon under the ink rules, or None to keep TCOLOR."""
    if box.inkpaint is not None:
        return box.inkpaint
    if not box.ink:
        return None
    ref = st["fill"]
    slot = it.slots.get(ref - 1) if ref else None
    if not slot or slot[0] != "c":
        return None
    c = slot[1]
    alpha = c[3] * st.get("alpha", 255) / 255
    k = ink_colour((c[0], c[1], c[2], alpha))
    if k is None:
        return None
    if k == (0, 0, 0):
        return 1
    if k == (255, 255, 255):
        return 2
    for idx, slot in it.slots.items():
        if slot[0] == "c" and tuple(slot[1][:3]) == k and slot[1][3] == 255:
            return idx + 1
    return None


def text_state(it, st, box):
    """State for drawing the label text: ink rules, and the shape-0 halo."""
    if box is None:
        return st
    ink = ink_paint(it, st, box)
    if ink is None:
        return st
    st = dict(st)
    st["tcolor"] = ink
    return st
