"""Small SVG chart library for the ADR 0017 index. Tick rule = ADR A.4 (1/2/5 x 10^n); label rounding half away from zero."""
import math
from svgkit import esc, text, FONT

PAL = ["#1f6feb", "#e8710a", "#2da44e", "#8250df", "#cf222e", "#0a8f9c"]
INK = "#24292f"; GRID = "#d0d7de"; MUTED = "#6e7781"

def nice_step(span, target=5):
    raw = span / target
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 5, 10):
        if m * mag >= raw - 1e-12: return m * mag
def nice_range(lo, hi, target=5):
    st = nice_step(hi - lo if hi > lo else 1, target)
    return math.floor(lo / st + 1e-9) * st, math.ceil(hi / st - 1e-9) * st, st
def rhaz(x, nd=0):          # half away from zero
    m = 10 ** nd; return math.copysign(math.floor(abs(x) * m + 0.5), x) / m
def fnum(v, step=None):
    if step is None: nd = 0
    else:
        nd = 0
        while step * 10 ** nd < 0.999 and nd < 6: nd += 1
    v = rhaz(v, nd)
    s = f"{v:.{nd}f}"
    return "0" if float(s) == 0 and s.startswith("-") else s
def si(v):
    if abs(v) < 1000 and v == int(v): return str(int(v))
    for lim, suf in ((1e9, "G"), (1e6, "M"), (1e3, "k")):
        if abs(v) >= lim: return fnum(v / lim, 0.1 if v / lim < 10 else 1) .rstrip("0").rstrip(".") + suf
    return fnum(v, 1 if abs(v) >= 1 else 0.1)

class Plot:
    """cartesian frame. xs/ys: ('lin'|'log'|'log2', lo, hi)"""
    def __init__(s, w, h, title, xs, ys, xlab="", ylab="", pad=(40, 24, 10, 28), xfmt=None, yfmt=None,
                 xticks=None, yticks=None, y2=None, grid=True, minor=False, xtitle="", ytitle=""):
        s.w, s.h = w, h; s.l, s.t, s.r, s.b = pad[0], pad[1], pad[2], pad[3]
        s.x0, s.x1, s.y0, s.y1 = s.l, w - s.r, s.t, h - s.b
        s.xs, s.ys = xs, ys; s.o = []
        s.o.append(text(w / 2, 12, title, 10, INK, "middle", "bold"))
        s.xfmt, s.yfmt = xfmt or si, yfmt or si
        s.xticks, s.yticks = xticks, yticks
        s.grid = grid; s.minor = minor
        s.axes(xtitle, ytitle)
    def _t(s, sc, v):
        k, lo, hi = sc
        if k == "lin": return (v - lo) / (hi - lo)
        if k == "log": return (math.log10(v) - math.log10(lo)) / (math.log10(hi) - math.log10(lo))
        return (math.log2(v) - math.log2(lo)) / (math.log2(hi) - math.log2(lo))
    def X(s, v): return s.x0 + s._t(s.xs, v) * (s.x1 - s.x0)
    def Y(s, v): return s.y1 - s._t(s.ys, v) * (s.y1 - s.y0)
    def ticks(s, sc, given):
        k, lo, hi = sc
        if given is not None: return given, []
        if k == "lin":
            st = nice_step(hi - lo); a = math.ceil(lo / st - 1e-9); b = math.floor(hi / st + 1e-9)
            return [i * st for i in range(a, b + 1)], []
        if k == "log":
            a, b = round(math.log10(lo)), round(math.log10(hi))
            mj = [10 ** e for e in range(a, b + 1)]
            mn = [m * 10 ** e for e in range(a, b) for m in range(2, 10)]
            return mj, mn
        a, b = round(math.log2(lo)), round(math.log2(hi)); return [2 ** e for e in range(a, b + 1)], []
    def axes(s, xt, yt):
        o = s.o
        xm, xn = s.ticks(s.xs, s.xticks); ym, yn = s.ticks(s.ys, s.yticks)
        if s.grid:
            for v in xm: o.append(f'<line x1="{s.X(v):.1f}" x2="{s.X(v):.1f}" y1="{s.y0}" y2="{s.y1}" stroke="{GRID}" stroke-width=".6"/>')
        for v in ym: o.append(f'<line x1="{s.x0}" x2="{s.x1}" y1="{s.Y(v):.1f}" y2="{s.Y(v):.1f}" stroke="{GRID}" stroke-width=".6"/>')
        if s.minor:
            for v in xn: o.append(f'<line x1="{s.X(v):.1f}" x2="{s.X(v):.1f}" y1="{s.y0}" y2="{s.y1}" stroke="{GRID}" stroke-width=".3" stroke-dasharray="1 2"/>')
            for v in yn: o.append(f'<line x1="{s.x0}" x2="{s.x1}" y1="{s.Y(v):.1f}" y2="{s.Y(v):.1f}" stroke="{GRID}" stroke-width=".3" stroke-dasharray="1 2"/>')
        o.append(f'<rect x="{s.x0}" y="{s.y0}" width="{s.x1-s.x0}" height="{s.y1-s.y0}" fill="none" stroke="#8c959f" stroke-width=".8"/>')
        for i, v in enumerate(xm): o.append(text(s.X(v), s.y1 + 10, s.xfmt(v), 7.5, MUTED, "middle"))
        for v in ym: o.append(text(s.x0 - 3, s.Y(v) + 2.7, s.yfmt(v), 7.5, MUTED, "end"))
        if xt: o.append(text((s.x0 + s.x1) / 2, s.h - 3, xt, 8, INK, "middle"))
        if yt: o.append(text(8, (s.y0 + s.y1) / 2, yt, 8, INK, "middle", extra=f'transform="rotate(-90 8 {(s.y0+s.y1)/2})"'))
    def clip(s):
        s.cid = f"c{abs(hash((id(s), s.w)))%10**7}"
        return f'<clipPath id="{s.cid}"><rect x="{s.x0}" y="{s.y0}" width="{s.x1-s.x0}" height="{s.y1-s.y0}"/></clipPath>'
    def line(s, xs, ys, col, w=1.4, dash="", area=False, op=1.0):
        pts = [(s.X(x), s.Y(y)) for x, y in zip(xs, ys) if y is not None]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        if area:
            s.o.append(f'<path d="{d} L{pts[-1][0]:.1f},{s.y1} L{pts[0][0]:.1f},{s.y1} Z" fill="{col}" fill-opacity=".25"/>')
        s.o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round" opacity="{op}"'
                   + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def hline(s, v, col="#cf222e", dash="3 2", label=""):
        y = s.Y(v); s.o.append(f'<line x1="{s.x0}" x2="{s.x1}" y1="{y:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width=".9" stroke-dasharray="{dash}"/>')
        if label: s.o.append(text(s.x1 - 2, y - 2, label, 7, col, "end"))
    def vline(s, v, col="#cf222e", dash="3 2", label=""):
        x = s.X(v); s.o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{s.y0}" y2="{s.y1}" stroke="{col}" stroke-width=".9" stroke-dasharray="{dash}"/>')
        if label: s.o.append(text(x + 2, s.y0 + 8, label, 7, col))
    def dots(s, xs, ys, col, r=2.2):
        for x, y in zip(xs, ys): s.o.append(f'<circle cx="{s.X(x):.1f}" cy="{s.Y(y):.1f}" r="{r}" fill="{col}" fill-opacity=".8"/>')
    def legend(s, items, x=None, y=None, horiz=True):
        x = s.x0 + 4 if x is None else x; y = s.y0 + 5 if y is None else y
        for i, (nm, col) in enumerate(items):
            xx = x + (i * 36 if horiz else 0); yy = y + (0 if horiz else i * 10)
            s.o.append(f'<rect x="{xx}" y="{yy-4}" width="8" height="5" fill="{col}"/>' + text(xx + 11, yy + 1, nm, 7.5, INK))
    def svg(s): return "".join(s.o)

def ramp(t, kind="seq"):
    t = max(0, min(1, t))
    stops = [(0, (252, 252, 215)), (.25, (253, 224, 140)), (.5, (244, 144, 66)), (.75, (190, 55, 60)), (1, (80, 20, 100))] if kind == "seq" else \
            [(0, (10, 20, 70)), (.3, (30, 90, 170)), (.55, (40, 170, 160)), (.8, (240, 220, 80)), (1, (255, 255, 240))]
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if t <= b:
            u = (t - a) / (b - a); return "#%02x%02x%02x" % tuple(round(ca[i] + (cb[i] - ca[i]) * u) for i in range(3))
    return "#ffffff"

def heat(p, rows, cols, fn, labels_r=None, labels_c=None, kind="seq", numbers=False, vmax=1.0):
    cw = (p.x1 - p.x0) / cols; rh = (p.y1 - p.y0) / rows
    for r in range(rows):
        for c in range(cols):
            v = fn(r, c)
            p.o.append(f'<rect x="{p.x0+c*cw:.2f}" y="{p.y0+r*rh:.2f}" width="{cw+.3:.2f}" height="{rh+.3:.2f}" fill="{ramp(v/vmax, kind)}"/>')
            if numbers: p.o.append(text(p.x0 + (c + .5) * cw, p.y0 + (r + .5) * rh + 2.5, str(round(v)), 7, "#fff" if v / vmax > .55 else "#222", "middle"))
    if labels_r:
        for r, l in enumerate(labels_r): p.o.append(text(p.x0 - 3, p.y0 + (r + .5) * rh + 2.5, l, 7.5, MUTED, "end"))
    if labels_c:
        for c, l in labels_c: p.o.append(text(p.x0 + (c + .5) * cw, p.y1 + 10, l, 7.5, MUTED, "middle"))
    p.o.append(f'<rect x="{p.x0}" y="{p.y0}" width="{p.x1-p.x0}" height="{p.y1-p.y0}" fill="none" stroke="#8c959f" stroke-width=".8"/>')

def hasher(a):
    x = (a * 2654435761) & 0xFFFFFFFF; x ^= x >> 15; x = (x * 0x2c1b3c6d) & 0xFFFFFFFF; x ^= x >> 12
    return (x & 0xFFFF) / 65535.0
