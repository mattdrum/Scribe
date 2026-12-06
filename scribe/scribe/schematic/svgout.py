"""Compact hand-optimised SVG of a schematic (fair baseline: <defs> symbols + <use>,
integer coordinates, one CSS rule, <text> labels). Brotli is applied by the caller."""
import math
from .. import themes
from .expand import Expander
from .schem import junctions


def _n(v):
    v = round(v, 1)
    return str(int(v)) if v == int(v) else str(v)


def body_svg(ops):
    out, pen, fill, path = [], (0, 0), 0, []
    for op in ops:
        n, a = op[0], op[1:]
        f = ' class="f"' if fill else ""
        if n == "FILL":
            fill = a[0]
        elif n == "MOVE":
            pen = a[0]
        elif n == "LINE":
            out.append(f'<path d="M{_n(pen[0])} {_n(pen[1])}L{_n(a[0][0])} {_n(a[0][1])}"/>'); pen = a[0]
        elif n in ("POLYLINE", "POLYGON"):
            pts = [pen] + list(a[0])
            d = "M" + "L".join(f"{_n(x)} {_n(y)}" for x, y in pts) + ("Z" if n == "POLYGON" else "")
            out.append(f'<path{f} d="{d}"/>'); pen = pts[-1]
        elif n in ("RECT", "RRECT"):
            (x, y), w, h = a[0], a[1], a[2]
            rr = f' rx="{a[3]}"' if n == "RRECT" else ""
            out.append(f'<rect{f} x="{x}" y="{y}" width="{w}" height="{h}"{rr}/>')
        elif n == "CIRCLE":
            out.append(f'<circle{f} cx="{a[0][0]}" cy="{a[0][1]}" r="{a[1]}"/>')
        elif n == "ELLIPSE":
            out.append(f'<ellipse cx="{a[0][0]}" cy="{a[0][1]}" rx="{a[1]}" ry="{a[2]}"/>')
        elif n == "ARC":
            (cx, cy), r, st, sw = a
            a0, a1 = st / 1024 * 2 * math.pi, (st + sw) / 1024 * 2 * math.pi
            p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0)); p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
            large = 1 if abs(sw) > 512 else 0
            sweep = 1 if sw > 0 else 0
            out.append(f'<path d="M{_n(p0[0])} {_n(p0[1])}A{r} {r} 0 {large} {sweep} {_n(p1[0])} {_n(p1[1])}"/>')
        elif n == "P_MOVE":
            path = [f"M{a[0][0]} {a[0][1]}"]; pen = a[0]
        elif n == "P_CUBIC":
            c1, c2, e = a[0]
            path.append(f"C{c1[0]} {c1[1]} {c2[0]} {c2[1]} {e[0]} {e[1]}")
        elif n == "P_QUAD":
            c, e = a[0]
            path.append(f"Q{c[0]} {c[1]} {e[0]} {e[1]}")
        elif n == "P_END":
            out.append(f'<path d="{"".join(path)}"/>'); path = []
    return "".join(out)


def schematic_svg(s, w, h, extra_texts=(), *, theme=None):
    e = Expander(s)
    ops = e.ops()                      # also routes wires / dots
    k = e.k
    defs, uses = {}, []
    for p in s.parts:
        key = (p.sym.name, repr(p.param))
        d = p.sym.build(s.style, p.param)
        if key not in defs:
            defs[key] = (f"s{len(defs)}", body_svg(d.ops))
        sid = defs[key][0]
        cx, cy = e.c(p.x, p.y)
        tf = f"translate({_n(cx)} {_n(cy)})"
        if p.rot:
            tf += f"rotate({90 * p.rot})"
        tf += f"scale({'-' if p.mirror else ''}{_n(k)}{(' ' + _n(k)) if p.mirror else ''})"
        uses.append(f'<use href="#{sid}" transform="{tf}"/>')
    sw = round(0.11 * s.step, 2)
    ink = themes.get(theme or "modern")["colors"]["ink"]
    scheme = f":root{{color:{ink}}}"
    if theme is None:
        dark = themes.get("dark")["colors"]["ink"]
        scheme += f"@media(prefers-color-scheme:dark){{:root{{color:{dark}}}}}"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">',
             f"<style>{scheme}*{{fill:none;stroke:currentColor;stroke-width:{sw}px;stroke-linecap:round;stroke-linejoin:round}}"
             f".f{{fill:currentColor}}text{{fill:currentColor;stroke:none;font:{e.ts * 1.4:.0f}px sans-serif}}</style><defs>"]
    for sid, body in defs.values():
        # bodies are in symbol units; stroke width is compensated with vector-effect
        parts.append(f'<g id="{sid}" style="stroke-width:{_n(sw / k)}px">{body}</g>')
    parts.append("</defs>")
    parts += uses
    for wpts in e.wires:
        pts = [e.c(*q) for q in wpts]
        d = f"M{_n(pts[0][0])} {_n(pts[0][1])}"
        for a, b in zip(pts, pts[1:]):
            d += f"H{_n(b[0])}" if a[1] == b[1] else (f"V{_n(b[1])}" if a[0] == b[0] else f"L{_n(b[0])} {_n(b[1])}")
        parts.append(f'<path d="{d}"/>')
    for q in e.dots:
        c = e.c(*q)
        parts.append(f'<circle class="f" cx="{_n(c[0])}" cy="{_n(c[1])}" r="{round(0.3 * s.step)}"/>')
    anchors = {0: "", 1: ' text-anchor="middle"', 2: ' text-anchor="end"'}
    texts = []
    for p in s.parts:
        texts += e.labels(p)[0]
        d = p.sym.build(s.style, p.param)
        for x, y, t, size, al in d.utext:
            X, Y = e.part_xy(p, x, y)
            texts.append((X, Y + size * k / 2, t, al & 3, size * k))
    for x, y, t, al, sz in list(texts) + list(extra_texts):
        fs = f' font-size="{sz * 1.4:.0f}"' if abs(sz - e.ts) > 0.5 else ""
        t = t.replace("&", "&amp;").replace("<", "&lt;")
        parts.append(f'<text x="{_n(x)}" y="{_n(y)}"{anchors[al & 3]}{fs}>{t}</text>')
    parts.append("</svg>")
    return "".join(parts)
