"""Registry of built-in line kinds for ADR 0016 and their prototype drawing functions."""
import math
from lineproto import *

INK = "#1b1f2a"; BLUE = "#1f5fd0"; RED = "#d02a2a"; PURPLE = "#7b2fa0"; BROWN = "#8a5a2b"
ORANGE = "#d9791c"; GRAY = "#7c8594"; YEL = "#f2c200"; CYAN = "#00a9bd"

def dashoff(c, arr, mv):
    per = sum(arr) or 1
    c.dash_offset(int(round((-mv) % per)))

def fit(path, arr):
    if not path.closed: return tuple(arr)
    per = sum(arr); n = max(1, round(path.L / per)); k = path.L / (n * per)
    return tuple(max(1, round(a * k)) for a in arr)        # integer grid dashes in the prototype

def line(c, p, col=INK, w=1.4, dash=(), mv=0, cap=ROUND, pts=None):
    c.style(dash=dash, capjoin=cap)
    if dash: dashoff(c, dash, mv)
    c.polyline(pts or p.pts, fill=None, stroke=col, width=w)

def rails(c, p, gap, n=2, col=INK, w=1.0, dash=(), mv=0):
    offs = [(-gap / 2 + gap * i / (n - 1)) for i in range(n)] if n > 1 else [0]
    for d in offs:
        line(c, p, col, w, dash, mv, pts=offset_pts(p, d))

def rungs(c, p, gap, pitch, col=INK, w=1.0, mv=0):
    pos, _ = p.positions(pitch, mv)
    for s in pos:
        s = p.snap(s, .8)
        x, y, tx, ty = p.at(s); lx, ly = left(tx, ty)
        c.style(dash=(), capjoin=0)
        c.line(x + lx * gap / 2, y + ly * gap / 2, x - lx * gap / 2, y - ly * gap / 2, fill=None, stroke=col, width=w)

def deco(c, p, unit, size, sp, side="C", mv=0, col=INK, w=1.0, **kw):
    c.style(dash=(), capjoin=ROUND)
    decorate(c, p, unit, size, sp, side=side, color=col, w=w, phase=mv, **kw)

def wavedraw(c, p, kind, col=INK, w=1.3, mv=0, **kw):
    kw = dict(kw); kw["phase"] = kw.get("phase", 0.0) - mv
    if kind in ("square", "pulse", "saw"):
        pts = sharp_wave(p, kind, **kw)
    else:
        kw.pop("duty", None) if kind not in ("square", "pulse") else None
        pts = wave_pts(p, kind, **kw)
    c.style(dash=(), capjoin=BUTT_MITER if kind in ("square", "pulse", "saw") else ROUND)
    c.polyline(pts, fill=None, stroke=col, width=w)

def custom_wave(c, p, fn, amp, wl, col, w=1.3, side=1, mv=0):
    """fn(u) with u in [0,1) per cycle -> value; used for coil humps"""
    cyc = max(1, round(p.L / wl)) if p.closed else p.L / wl
    n = max(40, int(cyc * 20)); pts = []
    for i in range(n + 1):
        f = i / n; x, y, tx, ty = p.at(min(f * p.L, p.L - 1e-6)); lx, ly = left(tx, ty)
        u = (cyc * f - mv) % 1.0
        v = fn(u) * amp * side
        pts.append((x + lx * v, y + ly * v))
    c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke=col, width=w)

def loops(c, p, wl, col, w=1.3, mv=0):
    r = wl / (2 * math.pi); d = 1.9 * r
    n_cyc = max(1, round(p.L / wl)); pts = []
    for i in range(n_cyc * 28 + 1):
        t = 2 * math.pi * i / 28 - 2 * math.pi * mv
        s = r * t - d * math.sin(t); v = -d * math.cos(t)
        x, y, tx, ty = p.at(min(max(s + 0.0, 0), p.L - 1e-6)); lx, ly = left(tx, ty)
        pts.append((x + lx * v, y + ly * v))
    c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke=col, width=w)

def stationary(c, p, mv=0):
    base = fit(p, (16, 16)); line(c, p, RED, 1.4); line(c, p, BLUE, 1.4, base, mv)
    pos, _ = p.positions(16, mv)
    for k, s in enumerate(pos):
        s = p.snap(s, 5); x, y, tx, ty = p.at(s)
        if k % 2 == 0: glyph(c, "tri", x, y, tx, ty, 1, 8, BLUE, BLUE, 1.0)
        else: glyph(c, "semi", x, y, tx, ty, -1, 8, RED, RED, 1.0)

# kind id -> (name, family, drawfn(c,p,mv))
K = {}
def reg(i, name, fam, fn): K[i] = (name, fam, fn)

reg(1, "long dash", "basic", lambda c, p, mv: line(c, p, INK, 1.4, fit(p, (14, 6)), mv))
reg(2, "short dash", "basic", lambda c, p, mv: line(c, p, INK, 1.4, fit(p, (7, 5)), mv))
def _dots(c, p, mv, PS=2.0, PP=6.0):                       # kind 3: circles of diameter PS at spacing PP, independent of WIDTH
    pos, _ = p.positions(PP, mv)
    for s in pos:
        x, y, *_ = p.at(s); c.circle(x, y, PS / 2, fill=INK, stroke=None)
reg(3, "dot", "basic", _dots)
reg(4, "dash-dot", "basic", lambda c, p, mv: line(c, p, INK, 1.4, fit(p, (14, 5, 1, 5)), mv))
reg(5, "dash-dot-dot (boundary)", "basic", lambda c, p, mv: line(c, p, INK, 1.4, fit(p, (14, 5, 1, 5, 1, 5)), mv))
def _ladder(c, p, mv):
    rails(c, p, 7, 2, INK, 1.1); rungs(c, p, 7, 8, INK, 1.0, mv)
reg(6, "ladder line", "basic", _ladder)
reg(7, "double line", "basic", lambda c, p, mv: rails(c, p, 4.5, 2, INK, 1.2))
reg(8, "triple line", "basic", lambda c, p, mv: rails(c, p, 7, 3, INK, 1.1))
reg(9, "centre line", "basic", lambda c, p, mv: line(c, p, INK, 1.2, fit(p, (22, 4, 5, 4)), mv))
reg(10, "phantom line", "basic", lambda c, p, mv: line(c, p, INK, 1.2, fit(p, (22, 4, 5, 4, 5, 4)), mv))
reg(11, "hidden line", "basic", lambda c, p, mv: line(c, p, INK, 1.2, fit(p, (4, 3)), mv))
def _tape(c, p, mv):
    line(c, p, INK, 5.0, (), cap=BUTT_MITER); line(c, p, YEL, 5.0, fit(p, (6, 6)), mv, cap=BUTT_MITER)
reg(12, "hazard tape (two-tone)", "basic", _tape)

def _base_deco(unit, size, sp, side="C", col=INK, w=1.0, bw=1.0, **kw):
    def f(c, p, mv):
        line(c, p, col, bw); deco(c, p, unit, size, sp, side, mv, col, w, **kw)
    return f
reg(13, "beads", "marks", _base_deco("circle", 5, 9))
reg(14, "diamonds", "marks", _base_deco("diamond", 7, 13))
reg(15, "chevrons", "marks", _base_deco("chevron", 7, 11, bw=.8, w=1.2))
reg(16, "arrows along line", "marks", _base_deco("arrow", 8, 20, bw=.9))
reg(17, "ticks", "marks", _base_deco("tick", 5, 6, "O", w=1.0))
reg(18, "hatching", "marks", _base_deco("hatch", 7, 5, "O", w=.9))
reg(19, "crosses", "marks", _base_deco("plus", 6, 13, w=1.0, bw=.8))

reg(20, "railroad", "infrastructure", _base_deco("tick2", 9, 7, "C", w=1.0, bw=1.6))
reg(21, "fence (x)", "infrastructure", _base_deco("x", 5, 10, "C", w=.9))
reg(22, "fence (o)", "infrastructure", _base_deco("circle_o", 5, 10, "C", w=.9))
def _power(c, p, mv):
    line(c, p, INK, 1.0); deco(c, p, "tick2", 9, 24, "C", mv, INK, 1.0); deco(c, p, "circle", 3.4, 24, "C", mv, INK, 1.0)
reg(23, "power line", "infrastructure", _power)
def _pipe(c, p, mv):
    rails(c, p, 5, 2, INK, 1.2); deco(c, p, "tick2", 9, 26, "C", mv, INK, 1.4)
reg(24, "pipeline", "infrastructure", _pipe)
def _road(c, p, mv):
    rails(c, p, 8, 2, INK, 1.1); line(c, p, ORANGE, .8, fit(p, (8, 6)), mv, cap=0)
reg(25, "road (cased)", "infrastructure", _road)
reg(26, "tunnel", "infrastructure", lambda c, p, mv: (rails(c, p, 6, 2, INK, 1.0, fit(p, (6, 4)), mv)))
def _wall(c, p, mv):
    rails(c, p, 5, 2, INK, 1.2); deco(c, p, "slash", 5, 5, "C", mv, INK, .7)
reg(27, "wall", "infrastructure", _wall)
def _levee(c, p, mv):
    line(c, p, INK, 1.2); deco(c, p, "tick", 5, 5, "O", mv, INK, .9); line(c, p, INK, .6, pts=offset_pts(p, 5))
reg(28, "levee / embankment", "infrastructure", _levee)
def _cliff(c, p, mv):
    line(c, p, INK, 1.2); deco(c, p, "tick", 9, 12, "O", mv, INK, 1.0); deco(c, p, "tick", 4.5, 12, "O", mv + 6, INK, 1.0)
reg(29, "cliff / escarpment", "infrastructure", _cliff)
reg(30, "contour (intermediate)", "infrastructure", lambda c, p, mv: line(c, p, BROWN, .8))
reg(31, "contour (index)", "infrastructure", lambda c, p, mv: line(c, p, BROWN, 2.0))

reg(32, "cold front", "weather", lambda c, p, mv: (line(c, p, BLUE, 1.6), deco(c, p, "tri", 9, 17, "O", mv, BLUE, 1.0)))
reg(33, "warm front", "weather", lambda c, p, mv: (line(c, p, RED, 1.6), deco(c, p, "semi", 9, 17, "O", mv, RED, 1.0)))
def _occl(c, p, mv):
    line(c, p, PURPLE, 1.6); c.style(dash=(), capjoin=ROUND)
    decorate(c, p, "tri", 9, 15, "O", alt="unit", unit2="semi", color=PURPLE, phase=mv, w=1.0)
reg(34, "occluded front", "weather", _occl)
reg(35, "stationary front", "weather", lambda c, p, mv: stationary(c, p, mv))
reg(36, "trough", "weather", lambda c, p, mv: line(c, p, BROWN, 1.8, fit(p, (13, 6)), mv, cap=0))
reg(37, "dry line", "weather", lambda c, p, mv: (line(c, p, ORANGE, 1.4), deco(c, p, "semi", 7, 11, "O", mv, ORANGE, 1.0)))
reg(38, "squall line", "weather", lambda c, p, mv: line(c, p, RED, 2.4, fit(p, (14, 5, 2, 5, 2, 5)), mv, cap=0))

reg(39, "coax", "cable", lambda c, p, mv: (rails(c, p, 5.5, 2, INK, 1.3), line(c, p, GRAY, .9)))
def _tw(c, p, mv):
    wavedraw(c, p, "sine", ORANGE, 1.3, mv, amp=2.6, wl=12); wavedraw(c, p, "sine", BLUE, 1.3, mv, amp=2.6, wl=12, phase=.5)
reg(40, "twisted pair", "cable", _tw)
def _shield(c, p, mv):
    line(c, p, INK, 1.2); rails(c, p, 8, 2, GRAY, .9, fit(p, (5, 3)), mv)
reg(41, "shielded cable", "cable", _shield)
reg(42, "bus (with slash)", "cable", _base_deco("slash", 9, 28, "C", w=1.2, bw=2.6))
def _harn(c, p, mv):
    rails(c, p, 6, 3, INK, 1.0); deco(c, p, "tick2", 12, 30, "C", mv, INK, 2.0)
reg(43, "harness bundle", "cable", _harn)
def _fiber(c, p, mv):
    rails(c, p, 4, 2, "#6f93b8", .8); line(c, p, CYAN, 1.1, fit(p, (3, 4)), mv, cap=0)
reg(44, "fibre", "cable", _fiber)

reg(45, "zigzag", "coil", lambda c, p, mv: wavedraw(c, p, "triangle", INK, 1.2, mv, amp=4, wl=9))
reg(46, "spring", "coil", lambda c, p, mv: custom_wave(c, p, lambda u: max(-1, min(1, 1.7 * (1 - 4 * abs(((u + .25) % 1) - .5)))), 5, 10, INK, 1.3, 1, mv))
reg(47, "coil (inductor humps)", "coil", lambda c, p, mv: custom_wave(c, p, lambda u: math.sqrt(max(0, 1 - (2 * u - 1) ** 2)), 5, 10, INK, 1.4, 1, mv))
reg(48, "loops", "coil", lambda c, p, mv: loops(c, p, 12, INK, 1.2, mv))

W = lambda kind, col, **kw: (lambda c, p, mv: wavedraw(c, p, kind, col, 1.3, mv, **kw))
reg(49, "sine", "waveform", W("sine", INK, amp=4, wl=14))
reg(50, "square", "waveform", W("square", INK, amp=4, wl=16))
reg(51, "triangle", "waveform", W("triangle", INK, amp=4, wl=14))
reg(52, "sawtooth", "waveform", W("saw", INK, amp=4, wl=14))
reg(53, "pulse (duty 25%)", "waveform", W("pulse", INK, amp=7, wl=16, duty=.25))
reg(54, "damped sine", "waveform", W("damped", INK, amp=6, wl=12, damp=1.4))
reg(55, "AM (carrier + envelope)", "waveform", W("am", INK, amp=5, wl=6, depth=.85, modcyc=2.5))
reg(56, "FM (deviation)", "waveform", W("fm", INK, amp=4, wl=9, index=4.0, modcyc=1.5))
reg(57, "chirp", "waveform", W("chirp", INK, amp=4, wl=12, ratio=4.0))
reg(58, "noise (seed 7)", "waveform", W("noise", INK, amp=4, wl=10, seed=7))

def lstyle_id(kind): return 63 + kind
def lstyle_bytes(kind):
    """Complete LSTYLE selection: opcode followed by an unsigned LEB128 id."""
    return 1 + max(1, (lstyle_id(kind).bit_length() + 6) // 7)

def v02_lstyle_bytes(kind):
    """ADR v02-12: skippable LSTYLE 0xDF = code + len + varint kind (the kind itself)."""
    return 2 + max(1, (kind.bit_length() + 6) // 7)
FAMILIES = ["basic", "marks", "infrastructure", "weather", "cable", "coil", "waveform"]
