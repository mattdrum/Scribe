"""Widened catalogue for ADR v02-12 (0.2 line styles): kinds 59+ appended after ADR 0016's 58.

Prototype only. Each kind is drawn from the existing lineproto primitives plus a few extra
unit glyphs and piecewise waveforms defined here. Pattern size and spacing are absolute
grid units and never scale with the stroke width (Matthew, Dec 13, 2026).
"""
import math
from lineproto import *
from kinds import *
from kinds import K, reg

WBLUE = "#2a6fd6"; SEPIA = "#9a6a3a"; PENCIL = "#5a5f6a"; MAGENTA = "#c026a0"

# ------------------------------------------------------------ extra unit glyphs
_base_glyph = glyph
def glyph(c, unit, x, y, tx, ty, sgn, size, fill, stroke, w=1.0):  # noqa: F811
    ux, uy = tx, ty
    vx, vy = left(tx, ty); vx, vy = vx * sgn, vy * sgn
    W = lambda a, b: (x + a * ux + b * vx, y + a * uy + b * vy)
    s = size
    def poly(pts, filled=True, close=True):
        P = [W(a, b) for a, b in pts]
        if close: c.polygon(P, fill=fill if filled else None, stroke=stroke, width=w, capjoin=ROUND)
        else: c.polyline(P, fill=None, stroke=stroke, width=w, capjoin=ROUND)
    def ln(a, b, d, e):
        c.line(*W(a, b), *W(d, e), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    if unit == "star":
        pts = []
        for i in range(10):
            r = s / 2 if i % 2 == 0 else s / 5
            a = math.pi / 2 + i * math.pi / 5
            pts.append((r * math.cos(a), r * math.sin(a)))
        poly(pts, fill is not None)
    elif unit == "star_o":
        pts = []
        for i in range(10):
            r = s / 2 if i % 2 == 0 else s / 5
            a = math.pi / 2 + i * math.pi / 5
            pts.append((r * math.cos(a), r * math.sin(a)))
        poly(pts, False)
    elif unit == "heart":
        pts = []
        for i in range(32):
            t = 2 * math.pi * i / 32
            hx = 16 * math.sin(t) ** 3
            hy = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
            pts.append((hx / 32 * s, hy / 32 * s))
        poly(pts, fill is not None)
    elif unit == "bolt":   # lightning bolt, centred on the path
        poly([(-.15 * s, .5 * s), (.12 * s, .08 * s), (-.04 * s, .08 * s), (.15 * s, -.5 * s),
              (-.12 * s, -.08 * s), (.04 * s, -.08 * s)], fill is not None)
    elif unit == "earth":  # ground symbol: three decreasing bars on the side
        ln(-.5 * s, .15 * s, .5 * s, .15 * s); ln(-.32 * s, .42 * s, .32 * s, .42 * s); ln(-.15 * s, .68 * s, .15 * s, .68 * s)
    elif unit == "barb":   # short slanted barb
        ln(-.35 * s, -.1 * s, .35 * s, .9 * s)
    elif unit == "link":   # chain link: open oval stretched along the path
        pts = [(math.cos(2 * math.pi * i / 24) * s * .55, math.sin(2 * math.pi * i / 24) * s * .3) for i in range(24)]
        poly(pts, False)
    elif unit == "stitch":
        ln(-.1 * s, -.5 * s, .1 * s, .5 * s)
    elif unit == "jag":    # torn-edge tooth
        poly([(-.5 * s, 0), (-.1 * s, .8 * s), (.15 * s, .25 * s), (.5 * s, 0)], False, False)
    elif unit == "square_o":
        poly([(-s / 2, -s / 2), (s / 2, -s / 2), (s / 2, s / 2), (-s / 2, s / 2)], False)
    elif unit == "cloud":  # cloud bump: two overlapping arcs as a polyline
        pts = []
        for i in range(13):
            a = math.pi * (1 - i / 12); pts.append((-.25 * s + .3 * s * math.cos(a), .3 * s * math.sin(a)))
        for i in range(13):
            a = math.pi * (1 - i / 12); pts.append((.25 * s + .32 * s * math.cos(a), .32 * s * math.sin(a)))
        poly(pts, False, False)
    else:
        _base_glyph(c, unit, x, y, tx, ty, sgn, size, fill, stroke, w)

import lineproto
lineproto.glyph = glyph

def units(c, p, unit, size, sp, side="C", mv=0, col=INK, w=1.0, **kw):
    c.style(dash=(), capjoin=ROUND)
    lineproto.decorate(c, p, unit, size, sp, side=side, color=col, w=w, phase=mv, **kw)

# ------------------------------------------------------------ piecewise waveforms
def fnwave(c, p, fn, amp, wl, col=INK, w=1.3, mv=0, per_cycle=24, side=1):
    """fn(u, k) -> displacement in units of amp; u in [0,1) within cycle k."""
    cyc = max(1, round(p.L / wl)) if p.closed else p.L / wl
    n = max(60, int(cyc * per_cycle)); pts = []
    for i in range(n + 1):
        t = cyc * i / n - mv
        k = math.floor(t); u = t - k
        s = min(p.L * i / n, p.L - 1e-6) if not p.closed else (p.L * i / n) % p.L
        x, y, tx, ty = p.at(s); lx, ly = left(tx, ty)
        v = fn(u, k) * amp * side
        pts.append((x + lx * v, y + ly * v))
    c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke=col, width=w)

def jagged(c, p, amp, spacing, seed, col, w=1.2, mv=0, smooth=False):
    rnd = xorshift(seed); vals = [(next(rnd) - .5) * 2 for _ in range(int(p.L / spacing) + 4)]
    def f(u, k):
        a = vals[k % len(vals)]; b = vals[(k + 1) % len(vals)]
        if smooth: u = u * u * (3 - 2 * u)
        return a + (b - a) * u
    fnwave(c, p, f, amp, spacing, col, w, mv)

ECG = [(0, 0), (.12, 0), (.17, .18), (.22, 0), (.30, 0), (.33, -.15), (.37, 1.0), (.41, -.35), (.45, 0),
       (.55, 0), (.62, .3), (.72, 0), (1, 0)]
def ecg(u, k):
    for (a, va), (b, vb) in zip(ECG, ECG[1:]):
        if a <= u <= b: return va + (vb - va) * (u - a) / (b - a)
    return 0

BITS = [1, 0, 1, 1, 0, 0, 1, 0]
def step_fn(points):
    """points: list of (u, v) step starts; returns fn with vertical edges via near-steps"""
    def f(u, k):
        v = points[0][1]
        for a, b in points:
            if u >= a: v = b
        return v
    return f

def nrz(u, k): return 1.0 if BITS[k % len(BITS)] else -1.0
def manchester(u, k):
    b = BITS[k % len(BITS)]
    return (1.0 if u < .5 else -1.0) if b else (-1.0 if u < .5 else 1.0)
def stairs(n=4):
    def f(u, k): return -1 + 2 * min(n - 1, int(u * n)) / (n - 1)
    return f
def pwm(u, k):
    d = [.25, .5, .75, .5][k % 4]
    return 1.0 if u < d else 0.0

# ------------------------------------------------------------ new kinds
# Boundaries, routes and emergency (map / EmComm)
def _intl(c, p, mv):
    line(c, p, INK, 1.6, fit(p, (16, 10)), mv, cap=0); units(c, p, "plus", 6, 26, "C", mv + 13, INK, 1.0)
reg(59, "international boundary", "routes", _intl)
reg(60, "state / province boundary", "routes", lambda c, p, mv: line(c, p, INK, 1.4, fit(p, (18, 4, 4, 4)), mv, cap=0))
reg(61, "property line", "routes", lambda c, p, mv: (line(c, p, SEPIA, 1.0, fit(p, (16, 8)), mv, cap=0), units(c, p, "circle_o", 4, 24, "C", mv + 12, SEPIA, .8)))
reg(62, "river / stream", "routes", lambda c, p, mv: wavedraw(c, p, "sine", WBLUE, 1.4, mv, amp=1.6, wl=26))
reg(63, "shoreline", "routes", lambda c, p, mv: (line(c, p, WBLUE, 1.4), units(c, p, "tick", 3, 5, "R", mv, "#8fc0ee", .7)))
reg(64, "depth contour", "routes", lambda c, p, mv: line(c, p, WBLUE, .9, fit(p, (8, 4)), mv, cap=0))
def _lane(c, p, mv):
    line(c, p, MAGENTA, 1.0, fit(p, (10, 6)), mv, cap=0); units(c, p, "arrow", 7, 40, "C", mv, MAGENTA, .8)
reg(65, "shipping lane", "routes", _lane)
def _airway(c, p, mv):
    line(c, p, "#3b4a6b", 1.1); units(c, p, "chevron", 6, 30, "C", mv, "#3b4a6b", 1.0)
reg(66, "airway", "routes", _airway)
def _restr(c, p, mv):
    line(c, p, RED, 1.4, fit(p, (8, 4)), mv, cap=0); units(c, p, "hatch", 6, 6, "R", mv, RED, .8)
reg(67, "restricted airspace", "routes", _restr)
def _flight(c, p, mv):
    line(c, p, INK, 1.2, fit(p, (12, 5)), mv, cap=0); units(c, p, "arrow", 8, 34, "C", mv, INK, .8)
reg(68, "flight path", "routes", _flight)
def _evac(c, p, mv):
    line(c, p, "#1f9a4a", 2.2); units(c, p, "chevron", 8, 14, "C", mv, "#1f9a4a", 1.4)
reg(69, "evacuation route", "routes", _evac)

# Wires, cordage and hand-drawn strokes
def _barb(c, p, mv):
    line(c, p, INK, 1.1); units(c, p, "barb", 5, 10, "L", mv, INK, .9); units(c, p, "barb", 5, 10, "R", mv + 5, INK, .9)
reg(70, "barbed wire", "craft", _barb)
def _chain(c, p, mv):
    """interlocking chain: flat oval links joined by edge-on links drawn as narrow bars passing through them"""
    c.style(dash=(), capjoin=ROUND)
    sp = 11
    def oval(x, y, tx, ty, A, B):
        lx, ly = left(tx, ty)
        return [(x + tx * A * math.cos(2 * math.pi * i / 32) + lx * B * math.sin(2 * math.pi * i / 32),
                 y + ty * A * math.cos(2 * math.pi * i / 32) + ly * B * math.sin(2 * math.pi * i / 32)) for i in range(33)]
    # edge-on links between flat links
    pos, _ = p.positions(sp, mv + sp / 2)
    for s_ in pos:
        x, y, tx, ty = p.at(s_); lx, ly = left(tx, ty)
        ring = oval(x, y, tx, ty, 4.6, 1.5)
        c.polygon(ring, fill="#b8bdc6", stroke="#3f444d", width=.7, capjoin=ROUND)
        c.polygon(oval(x, y, tx, ty, 3.2, 0.55), fill="#ffffff", stroke="#3f444d", width=.4, capjoin=ROUND)
    # flat links
    pos, _ = p.positions(sp, mv)
    for s_ in pos:
        x, y, tx, ty = p.at(s_)
        c.polygon(oval(x, y, tx, ty, 7.2, 4.2), fill="#c9ced6", stroke="#3f444d", width=.8, capjoin=ROUND)
        c.polygon(oval(x, y, tx, ty, 4.6, 1.9), fill="#ffffff", stroke="#3f444d", width=.6, capjoin=ROUND)
        lx, ly = left(tx, ty)
        c.line(x - tx * 4.5 + lx * 2.6, y - ty * 4.5 + ly * 2.6, x - tx * 1.5 + lx * 3.1, y - ty * 1.5 + ly * 3.1, fill=None, stroke="#ffffff", width=.8, capjoin=ROUND)
reg(71, "chain", "craft", _chain)
def _rope(c, p, mv):
    wavedraw(c, p, "sine", SEPIA, 1.2, mv, amp=2.2, wl=8); wavedraw(c, p, "sine", "#c9a06a", 1.0, mv, amp=2.2, wl=8, phase=.5)
reg(72, "rope (twisted)", "craft", _rope)
reg(73, "stitches", "craft", lambda c, p, mv: units(c, p, "stitch", 6, 8, "C", mv, INK, 1.2))
reg(74, "sketchy pencil", "craft", lambda c, p, mv: jagged(c, p, 1.0, 7, 11, PENCIL, 1.0, mv, smooth=True))
reg(75, "brush", "craft", lambda c, p, mv: [line(c, p, INK, w, pts=offset_pts(p, d)) for d, w in ((-1.2, .8), (0, 2.2), (1.3, .6))])
reg(76, "chalk", "craft", lambda c, p, mv: jagged(c, p, .9, 3, 5, "#8d93a0", 2.2, mv))
def _dwave(c, p, mv):
    for d in (2.0, -2.0): wavedraw(c, p, "sine", INK, 1.1, mv, amp=1.6, wl=14, side=1)
    # second wave offset to the other side of the centre
reg(77, "double wave", "craft", lambda c, p, mv: (wavedraw(c, p, "sine", INK, 1.1, mv, amp=1.5, wl=14, side=1),
                                                     wavedraw_off(c, p, mv)))
def wavedraw_off(c, p, mv):
    pts = wave_pts(p, "sine", amp=1.5, wl=14, phase=-mv, side=-1)
    c.polyline(pts, fill=None, stroke=INK, width=1.1)
reg(78, "hearts", "craft", lambda c, p, mv: units(c, p, "heart", 8, 14, "C", mv, RED, .8))
reg(79, "stars", "craft", lambda c, p, mv: units(c, p, "star_o", 11, 17, "C", mv, "#d9a400", .9))
reg(80, "scalloped", "craft", lambda c, p, mv: units(c, p, "semi_o", 8, 8, "O", mv, INK, 1.0))
reg(81, "cloud outline", "craft", lambda c, p, mv: units(c, p, "cloud", 10, 10, "O", mv, "#6b7a90", 1.0))
reg(82, "torn edge", "craft", lambda c, p, mv: jagged(c, p, 2.2, 5, 3, INK, 1.0, mv))

# Engineering drawing
def _cut(c, p, mv):
    line(c, p, INK, 2.4, fit(p, (18, 3, 3, 3, 3, 3)), mv, cap=0)
    x, y, tx, ty = p.at(0); marker_arrow(c, (x, y), (x - tx, y - ty))
reg(83, "cutting plane", "engineering", _cut)
def marker_arrow(c, tip, frm):
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]; L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    c.polygon([tip, (tip[0] - 8 * ux + 3 * -uy, tip[1] - 8 * uy + 3 * ux), (tip[0] - 8 * ux - 3 * -uy, tip[1] - 8 * uy - 3 * ux)], fill=INK, stroke=INK, width=.5)
def _dim(c, p, mv):
    P = p.pts; c.style(dash=(), capjoin=ROUND); c.polyline(P, fill=None, stroke=INK, width=.8)
    marker(c, 1, P[0], P[3], 7, INK, .8); marker(c, 1, P[-1], P[-4], 7, INK, .8)
reg(84, "dimension line", "engineering", _dim)
def _ext(c, p, mv):
    P = p.pts; n = len(P); a = P[int(n * .06)]; b = P[-1]
    c.style(dash=(), capjoin=0); c.polyline([a] + P[int(n * .06) + 1:], fill=None, stroke=INK, width=.8)
reg(85, "extension line", "engineering", _ext)
def _lead(c, p, mv):
    P = p.pts; c.style(dash=(), capjoin=ROUND); c.polyline(P, fill=None, stroke=INK, width=.8)
    marker(c, 1, P[-1], P[-4], 7, INK, .8)
reg(86, "leader line", "engineering", _lead)
def _break(c, p, mv):
    P = p.pts; n = len(P); m = n // 2
    c.style(dash=(), capjoin=ROUND)
    c.polyline(P[:m - 4], fill=None, stroke=INK, width=1.2); c.polyline(P[m + 4:], fill=None, stroke=INK, width=1.2)
    x, y, tx, ty = p.at(p.L * .5); lx, ly = left(tx, ty)
    zz = [(x - tx * 6 - lx * 0, y - ty * 6), (x - tx * 3 + lx * 2, y - ty * 3 + ly * 2), (x - tx * 1 - lx * 6, y - ty * 1 - ly * 6),
          (x + tx * 1 + lx * 6, y + ty * 1 + ly * 6), (x + tx * 3 - lx * 2, y + ty * 3 - ly * 2), (x + tx * 6, y + ty * 6)]
    c.polyline(zz, fill=None, stroke=INK, width=1.0, capjoin=ROUND)
reg(87, "break line (short)", "engineering", _break)
reg(88, "construction line", "engineering", lambda c, p, mv: line(c, p, "#9aa3b2", .6, fit(p, (20, 3, 2, 3)), mv, cap=0))

# Piping, HVAC and conduit
def pipe_tag(tag, col=INK):
    def f(c, p, mv):
        rails(c, p, 5, 2, col, 1.1)
        pos, _ = p.positions(44, mv)
        for s in pos:
            x, y, tx, ty = p.at(s)
            c.style(dash=(), capjoin=0); c.rect(x - 5, y - 5, 10, 10, fill="#ffffff", stroke=None, width=.5)
            label_at(c, x, y, tag, col)
    return f
def label_at(c, x, y, t, col):
    c.style(dash=(), capjoin=ROUND)
    c.text(x - 2.2 * len(t), y + 3, t, size=8, tcolor=col, width=.6)
reg(89, "piping: hot water (HWS)", "piping", pipe_tag("HWS", RED))
reg(90, "piping: cold water (CWS)", "piping", pipe_tag("CWS", WBLUE))
reg(91, "piping: gas (G)", "piping", pipe_tag("G", ORANGE))
reg(92, "piping: steam (ST)", "piping", pipe_tag("ST", PURPLE))
reg(93, "piping: drain (D)", "piping", pipe_tag("D", SEPIA))
def _duct(c, p, mv):
    rails(c, p, 12, 2, INK, 1.2); line(c, p, GRAY, .7, fit(p, (10, 4, 1, 4)), mv, cap=0)
reg(94, "HVAC duct", "piping", _duct)
def _conduit(c, p, mv):
    line(c, p, INK, 1.3, fit(p, (16, 7)), mv, cap=0); units(c, p, "circle", 3, 23, "C", mv + 11, INK, .8)
reg(95, "conduit", "piping", _conduit)

# Electrical and RF
def _waveguide(c, p, mv):
    rails(c, p, 8, 2, INK, 1.4); units(c, p, "slash", 8, 12, "C", mv, INK, .8)
reg(96, "waveguide", "electrical", _waveguide)
reg(97, "ground / earth bus", "electrical", lambda c, p, mv: (line(c, p, "#1f8a3a", 1.4), units(c, p, "earth", 7, 22, "R", mv, "#1f8a3a", 1.0)))
def _hv(c, p, mv):
    line(c, p, RED, 1.6); units(c, p, "bolt", 8, 26, "C", mv, RED, .8)
reg(98, "high-voltage line", "electrical", _hv)
def _ant(c, p, mv):
    line(c, p, INK, 3.0, cap=0)
reg(99, "antenna element", "electrical", _ant)
def _datalink(c, p, mv):
    line(c, p, BLUE, 1.1, fit(p, (6, 5)), mv, cap=0); units(c, p, "bolt", 8, 36, "C", mv, BLUE, .8)
reg(100, "data link / wireless", "electrical", _datalink)

# More waveforms
reg(101, "reverse sawtooth", "waveform", lambda c, p, mv: fnwave(c, p, lambda u, k: 1 - 2 * u, 4, 14, INK, 1.3, mv, 60))
reg(102, "half-wave rectified", "waveform", lambda c, p, mv: fnwave(c, p, lambda u, k: max(0, math.sin(2 * math.pi * u)), 6, 14, INK, 1.3, mv, 40))
reg(103, "full-wave rectified", "waveform", lambda c, p, mv: fnwave(c, p, lambda u, k: abs(math.sin(math.pi * u)), 6, 14, INK, 1.3, mv, 40))
reg(104, "staircase", "waveform", lambda c, p, mv: fnwave(c, p, stairs(4), 4, 24, INK, 1.3, mv, 80))
reg(105, "exponential decay", "waveform", lambda c, p, mv: fnwave(c, p, lambda u, k: 2 * math.exp(-4 * u) - 1 if u > .001 else 1, 5, 22, INK, 1.3, mv, 40))
reg(106, "exponential charge", "waveform", lambda c, p, mv: fnwave(c, p, lambda u, k: 1 - 2 * math.exp(-4 * u), 5, 22, INK, 1.3, mv, 40))
reg(107, "PWM (duty varies per cycle)", "waveform", lambda c, p, mv: fnwave(c, p, pwm, 6, 16, INK, 1.3, mv, 80))
reg(108, "Gaussian pulse", "waveform", lambda c, p, mv: fnwave(c, p, lambda u, k: math.exp(-((u - .5) ** 2) / (2 * .12 ** 2)), 7, 26, INK, 1.3, mv, 60))
reg(109, "heartbeat / ECG", "waveform", lambda c, p, mv: fnwave(c, p, ecg, 7, 40, INK, 1.2, mv, 80))
reg(110, "digital bit stream (NRZ)", "waveform", lambda c, p, mv: fnwave(c, p, nrz, 4, 12, INK, 1.3, mv, 60))
reg(111, "digital bit stream (Manchester)", "waveform", lambda c, p, mv: fnwave(c, p, manchester, 4, 12, INK, 1.3, mv, 60))

import kinds as _k
FAMILIES_V02 = _k.FAMILIES + ["routes", "craft", "engineering", "piping", "electrical"]
