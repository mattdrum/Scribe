"""Receiver side of the SCHEM record: Schematic -> plain SCRIBE drawing ops (normative
for symbols, labels, junction dots; wires from the reference router are informative)."""
from __future__ import annotations
import math
from .. import textlayout
from .schem import (Schematic, value_text, junctions, crossings, simplify, nodes, SIDES)
from .router import route, _unmetered

WIRE_W = 0.11     # wire / symbol line width as a fraction of the grid step
TEXT_W = 0.09


def _rot_side(p, side):
    vx, vy = SIDES[side]
    if p.flip:
        vx, vy = -vx, -vy
    vx, vy = p.tf(vx, vy)
    vx, vy = round(vx), round(vy)
    return {v: k for k, v in SIDES.items()}[(vx, vy)]


class Expander:
    def __init__(self, s: Schematic, *, charge=_unmetered):
        self.s = s
        self.charge = charge
        self.k = s.step / 8
        self.ts = s.tsize or round(1.2 * s.step)
        s.assign_refs()

    def c(self, gx, gy):
        ox, oy = self.s.origin
        return (ox + gx * self.s.step, oy + gy * self.s.step)

    def part_xy(self, p, px, py):
        tx, ty = p.tf(px, py)
        cx, cy = self.c(p.x, p.y)
        return (cx + tx * self.k, cy + ty * self.k)

    def bbox_canvas(self, p):
        d = p.sym.build(self.s.style, p.param)
        x0, y0, x1, y1 = d.bbox()
        pts = [self.part_xy(p, x, y) for x in (x0, x1) for y in (y0, y1)]
        return (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))

    # ------------------------------------------------------------------ labels
    def labels(self, p):
        """-> list of (x, y, text, talign, size), list of canvas boxes"""
        s, ts = self.s, self.ts
        sy = p.sym
        d = sy.build(s.style, p.param)
        if d.label_side is None or sy.klass == "anno":
            return [], []
        ref = "" if (s.hide_ref or sy.klass != "part") else p.refname
        val = "" if (s.hide_val and sy.klass == "part") else value_text(p, s.rkm)
        if sy.name == "block" and val:          # block text goes inside the box
            cx, cy = self.c(p.x, p.y)
            out = [(cx, cy, val, 1 | 4, ts)]
            return out, []
        lines = [t for t in (ref, val) if t]
        if not lines:
            return [], []
        p_flip = p.flip
        p.flip = False
        side0 = _rot_side(p, d.label_side)
        p.flip = p_flip
        split_ok = (side0 in ("n", "s") and len(lines) == 2 and sy.klass == "part" and len(p.pins()) == 2
                    and {q[3] for q in p.pins()} == {"L", "R"})
        side = side0 if split_ok else _rot_side(p, d.label_side)
        x0, y0, x1, y1 = self.bbox_canvas(p)
        gap = 0.35 * s.step
        lh = ts * 1.45
        cx, cy = self.c(p.x, p.y)
        out = []
        if sy.klass == "label" and sy.name == "net_label":
            out.append((cx + 0.3 * s.step, cy - 0.35 * s.step, val, 0, ts))
        elif split_ok and not p.flip:
            # two-terminal part lying horizontally: reference on one side, value on the other
            a, b = (lines[0], lines[1]) if side == "n" else (lines[1], lines[0])
            out.append(((x0 + x1) / 2, y0 - gap, a, 1, ts))
            out.append(((x0 + x1) / 2, y1 + gap + ts, b, 1, ts))
        elif side == "n":
            for i, t in enumerate(reversed(lines)):
                out.append(((x0 + x1) / 2, y0 - gap - i * lh, t, 1, ts))
        elif side == "s":
            for i, t in enumerate(lines):
                out.append(((x0 + x1) / 2, y1 + gap + ts + i * lh, t, 1, ts))
        else:
            n = len(lines)
            yc = cy if sy.klass == "part" else cy
            top = yc - (n * lh - (lh - ts)) / 2 + ts
            for i, t in enumerate(lines):
                if side == "e":
                    out.append((x1 + gap, top + i * lh, t, 0, ts))
                else:
                    out.append((x0 - gap, top + i * lh, t, 2, ts))
        boxes = []
        for x, y, t, al, sz in out:
            w = textlayout.advance(0, t, sz, self.charge)
            xa = x - (w / 2 if al & 3 == 1 else w if al & 3 == 2 else 0)
            boxes.append((xa, y - sz, xa + w, y))
        return out, boxes

    # ------------------------------------------------------------------ wires
    def all_wires(self):
        s = self.s
        self.charge(len(s.wires) + sum(map(len, s.wires)))
        wires = [simplify(w) for w in s.wires]
        warn = []
        if s.nets:
            todo = s.nets
            if wires:
                self.charge(2 * len(wires) * sum(map(len, wires)))
                groups = nodes(s, wires, use_nets=False)
                where = {}
                for gi, g in enumerate(groups):
                    for pr in g:
                        where[pr] = gi
                todo = [n for n in s.nets if len({where.get(tuple(p)) for p in n[1]}) > 1]
            boxes = []
            for p in s.parts:
                for b in self.labels(p)[1]:
                    boxes.append(tuple(v / s.step for v in (b[0] - s.origin[0], b[1] - s.origin[1],
                                                            b[2] - s.origin[0], b[3] - s.origin[1])))
            boxes = [(math.floor(b[0]), math.floor(b[1]), math.ceil(b[2]), math.ceil(b[3])) for b in boxes]
            rw, warn = route(s, todo, extra_wires=wires, label_boxes=boxes, charge=self.charge)
            wires = wires + rw
        return wires, warn

    # ------------------------------------------------------------------ ops
    def ops(self, ink=1):
        s, k = self.s, self.k
        wc = WIRE_W * s.step
        ops = [("PUSH",), ("CAPJOIN", 5), ("STROKE", ink), ("FILL", 0)]
        ops.append(("WIDTH", max(1, round(2 * wc / k))))
        texts = []
        for p in s.parts:
            self.charge(1 + len(p.pins()))
            d = p.sym.build(s.style, p.param)
            cx, cy = self.c(p.x, p.y)
            ops.append(("PUSH",))
            ops.append(("TRANSLATE", round(cx), round(cy)))
            if p.rot:
                ops.append(("ROTATE", 256 * p.rot))
            sc = round(k * 256)
            ops.append(("SCALE", -sc if p.mirror else sc, sc))
            self.charge(len(d.ops) + len(d.utext))
            if ink != 1 and p.sym.idx not in s.symdefs:
                # Stock filled arrowheads and dots carry the same ink as the centreline.
                ops.extend(("FILL", ink) if op == ("FILL", 1) else op for op in d.ops)
            else:
                ops.extend(d.ops)
            ops.append(("POP",))
            for x, y, t, size, al in d.utext:
                X, Y = self.part_xy(p, x, y)
                texts.append((X, Y, t, al, max(3, round(size * k))))
            if p.sym.name == "ic" and p.pinnames:
                for (nm, px, py, dr), t in zip(p.pins(), p.pinnames):
                    if not t:
                        continue
                    inset = {"L": (2.6, 0), "R": (-2.6, 0), "U": (0, 2.6), "D": (0, -2.6)}[dr]
                    X, Y = self.part_xy(p, px + inset[0] * 8, py + inset[1] * 8)
                    vx, vy = p.tf(*{"L": (1, 0), "R": (-1, 0), "U": (0, 1), "D": (0, -1)}[dr])
                    al = (0 if vx > 0.5 else 2 if vx < -0.5 else 1) | 4
                    texts.append((X - vx * 0.2 * s.step, Y, t, al, max(3, round(self.ts * 0.8))))
        lab = []
        for p in s.parts:
            lab += self.labels(p)[0]
        wires, warn = self.all_wires()
        self.warn = warn
        self.wires = wires
        ops.append(("WIDTH", max(1, round(2 * wc))))
        npoints = sum(map(len, wires))
        self.charge((2 * len(wires) + 1) * npoints)
        if s.hops:
            self.charge(npoints * npoints)
        dots = junctions(s, wires)
        cross = crossings(wires, set(dots)) if s.hops else []
        cross_set = set(cross)
        for w in wires:
            pts = [self.c(*q) for q in w]
            if cross_set:
                self._hop_wire(ops, w)
                continue
            ops.append(("MOVE", _ip(pts[0])))
            ops.append(("POLYLINE", [_ip(q) for q in pts[1:]]))
        if dots:
            ops.append(("FILL", ink))
            r = max(1, round(0.3 * s.step))
            for q in dots:
                ops.append(("CIRCLE", _ip(self.c(*q)), r))
            ops.append(("FILL", 0))
        ops.append(("WIDTH", max(1, round(2 * TEXT_W * s.step))))
        cur = (None, None)
        for X, Y, t, al, size in texts + lab:
            if cur != (al, size):
                ops.append(("TALIGN", al)); ops.append(("TSIZE", size)); cur = (al, size)
            ops.append(("TEXT", _ip((X, Y)), t))
        ops.append(("POP",))
        self.dots = dots
        return ops

    def _hop_wire(self, ops, w):
        s = self.s
        cross = set(crossings(self.wires, set(junctions(s, self.wires))))
        r = 0.5
        self.charge(len(w) * (len(cross) + 1))
        for a, b in zip(w, w[1:]):
            if a[1] == b[1]:
                sgn = 1 if b[0] > a[0] else -1
                xs = sorted((x for (x, y) in cross if y == a[1] and min(a[0], b[0]) < x < max(a[0], b[0])),
                            key=lambda x: sgn * x)
                cur = a
                for x in xs:
                    p0 = self.c(x - sgn * r, a[1]); ops.append(("MOVE", _ip(self.c(*cur)))); ops.append(("LINE", _ip(p0)))
                    cx, cy = self.c(x, a[1])
                    ops.append(("ARC", _ip((cx, cy)), round(r * s.step), 512 if sgn > 0 else 0, 512 if sgn > 0 else -512))
                    cur = (x + sgn * r, a[1])
                ops.append(("MOVE", _ip(self.c(*cur)))); ops.append(("LINE", _ip(self.c(*b))))
            else:
                ops.append(("MOVE", _ip(self.c(*a)))); ops.append(("LINE", _ip(self.c(*b))))


def _ip(p):
    return (int(round(p[0])), int(round(p[1])))


def expand(s: Schematic, *, ink=1):
    e = Expander(s)
    ops = e.ops(ink)
    return ops, e
