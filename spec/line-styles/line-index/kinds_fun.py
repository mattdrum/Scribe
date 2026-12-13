"""Fun (seasonal / novelty) line kinds and road kinds for ADR v02-11, added Dec 13, 2026.

Prototype drawings only. Pattern size and spacing are absolute grid units and never follow
the stroke width. Bulb, pennant and similar colours cycle through the style's tones
(palette-driven); the prototype shows a default cycle.
"""
import math
from lineproto import *
from kinds import line, rails, wavedraw, fit, INK, BLUE, RED, GRAY, BROWN as SEPIA, YEL, ORANGE
import kinds_v02 as kv
from kinds_v02 import units, fnwave

GREEN = "#2e8b3a"; LGREEN = "#6fbf5a"; PINK = "#e0568f"; GOLD = "#e0a800"; BROWN = "#8a5a2b"
BULBS = ["#e0302a", "#f2c200", "#2e9e44", "#2a6fd6", "#e0701c"]
PENN = ["#d02a2a", "#f2c200", "#2a6fd6", "#2e9e44", "#e0568f"]
ROAD = "#4a4f5a"; ASPH = "#5b6070"

def frame(p, s):
    x, y, tx, ty = p.at(min(max(s, 0), p.L - 1e-6))
    lx, ly = left(tx, ty)
    return (x, y, tx, ty, lx, ly)

def W_(fr, a, b):
    x, y, tx, ty, lx, ly = fr
    return (x + a * tx + b * lx, y + a * ty + b * ly)

def poly(c, fr, pts, fill=None, stroke=INK, w=1.0, close=True):
    P = [W_(fr, a, b) for a, b in pts]
    if close: c.polygon(P, fill=fill, stroke=stroke, width=w, capjoin=ROUND)
    else: c.polyline(P, fill=None, stroke=stroke, width=w, capjoin=ROUND)

def seg(c, fr, a, b, d, e, col=INK, w=1.0):
    c.line(*W_(fr, a, b), *W_(fr, d, e), fill=None, stroke=col, width=w, capjoin=ROUND)

def circ(c, fr, a, b, r, fill=None, stroke=INK, w=1.0):
    c.circle(*W_(fr, a, b), r, fill=fill, stroke=stroke, width=w)

def positions(p, sp, mv=0, centered=False):
    pos, _ = p.positions(sp, mv)
    return pos

def each(p, sp, mv=0):
    for k, s in enumerate(positions(p, sp, mv)):
        yield k, frame(p, p.snap(s, sp * .3))

def star_pts(R, r=None, n=5):
    r = R * 0.42 if r is None else r
    out = []
    for i in range(2 * n):
        a = math.pi / 2 + i * math.pi / n
        rr = R if i % 2 == 0 else r
        out.append((rr * math.cos(a), rr * math.sin(a)))
    return out

def droop_wire(c, p, sp, depth, col=GREEN, w=1.0, mv=0):
    """wire that sags between supports every sp"""
    n = max(60, int(p.L * 2)); pts = []
    for i in range(n + 1):
        s = p.L * i / n
        x, y, tx, ty = p.at(min(s, p.L - 1e-6)); lx, ly = left(tx, ty)
        u = ((s + mv) % sp) / sp
        d = -depth * 4 * u * (1 - u)   # sag to the right side (down for a left-to-right line)
        pts.append((x + lx * d, y + ly * d))
    c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke=col, width=w)
    return pts

def sag_at(p, s, sp, depth, mv=0):
    u = ((s + mv) % sp) / sp
    return -depth * 4 * u * (1 - u)

# ------------------------------------------------------------------ Fun kinds
def christmas_lights(c, p, mv=0):
    sp = 16
    droop_wire(c, p, sp, 5, "#2f5d34", 1.0, mv)
    for k, s in enumerate(positions(p, sp, mv)):
        fr = frame(p, s); d = sag_at(p, s, sp, 5, mv)
        col = BULBS[k % len(BULBS)]
        seg(c, fr, 0, d, 0, d - 2.2, "#2f5d34", .8)
        # bulb: small cap plus teardrop body
        seg(c, fr, -1.4, d - 2.2, 1.4, d - 2.2, "#555", 1.6)
        pts = []
        for i in range(20):
            a = 2 * math.pi * i / 20
            pts.append((2.6 * math.cos(a) * (1 if math.sin(a) > -0.3 else .8), d - 5.2 + 3.0 * math.sin(a)))
        poly(c, fr, pts, col, "#333", .4)

def bamboo(c, p, mv=0):
    rails(c, p, 7, 2, "#7a8f2a", 1.4)
    line(c, p, "#c9d98a", 4.6)
    rails(c, p, 7, 2, "#6b7f24", 1.2)
    for k, fr in each(p, 26, mv):
        seg(c, fr, -1.2, -4.6, -1.2, 4.6, "#4f6018", 1.4); seg(c, fr, 1.2, -4.2, 1.2, 4.2, "#4f6018", 1.0)
        # leaf sprig at every other node
        if k % 2 == 0:
            poly(c, fr, [(0, 4), (5, 9), (9, 8), (4, 5)], LGREEN, GREEN, .5)
            poly(c, fr, [(0, 4), (-4, 10), (-8, 10), (-3, 5)], LGREEN, GREEN, .5)

def bricks(c, p, mv=0):
    h = 5
    rails(c, p, 2 * h, 2, "#7a3b2e", 1.0)
    line(c, p, "#c8674a", 2 * h - .6)
    rails(c, p, 2 * h, 2, "#7a3b2e", 1.0)
    line(c, p, "#f3d9c8", .6)   # mortar course line
    bl = 14
    for k, fr in each(p, bl, mv):
        seg(c, fr, 0, 0, 0, h, "#f3d9c8", .8)
    for k, s in enumerate(positions(p, bl, mv + bl / 2)):
        fr = frame(p, s); seg(c, fr, 0, -h, 0, 0, "#f3d9c8", .8)

def rope_knots(c, p, mv=0):
    kv._rope(c, p, 0)
    for k, fr in each(p, 34, mv):
        # overhand knot: fat rounded loop with two crossing strands and a shadow line
        pts = [(6.5 * math.cos(2 * math.pi * i / 28), 5.2 * math.sin(2 * math.pi * i / 28)) for i in range(29)]
        c.polygon([W_(fr, a_, b_) for a_, b_ in pts], fill="#e2c48f", stroke=SEPIA, width=1.3, capjoin=ROUND)
        poly(c, fr, [(-4.6, -3.4), (-1.5, -0.6), (1.5, 1.2), (4.6, 3.6)], None, "#6b4420", 1.3, False)
        poly(c, fr, [(-4.6, 3.4), (-1.2, 0.4), (1.2, -1.4), (4.6, -3.6)], None, "#6b4420", 1.3, False)
        poly(c, fr, [(-2.5, 3.6), (0, 4.4), (2.5, 3.4)], None, "#f4e2bd", .9, False)

def tinsel(c, p, mv=0):
    line(c, p, "#b8860b", 1.0)
    for k, fr in each(p, 3.2, mv):
        a = 3.5 + (k % 3)
        sg = 1 if k % 2 == 0 else -1
        seg(c, fr, -1, 0, 1.2, sg * a, GOLD if k % 3 else "#f6dc6a", .8)

def candy_cane(c, p, mv=0):
    line(c, p, "#c9c9c9", 9.0, cap=ROUND)
    line(c, p, "#ffffff", 8.0, cap=ROUND)
    n = int(p.L / 7) + 2
    for i in range(n):
        s0 = i * 7.0 - mv
        pts_a, pts_b = [], []
        for j in range(9):
            v = -4 + j
            ss = s0 + (v + 4) * 0.55
            if 0 <= ss <= p.L:
                fr = frame(p, ss); pts_a.append(W_(fr, 0, v))
        if len(pts_a) >= 2:
            c.polyline(pts_a, fill=None, stroke="#d8262c", width=2.6, capjoin=0)
    line(c, p, "#c9c9c9", 0.0) if False else None

def holly(c, p, mv=0):
    line(c, p, "#3b6b2a", 1.0)
    for k, fr in each(p, 24, mv):
        for sg in (1, -1):
            leaf = [(0, 0), (2, sg * 3), (6, sg * 2.2), (8, sg * 4.5), (11, sg * 2), (13, sg * 3.2), (15, 0)]
            poly(c, fr, leaf, "#2f7d32", "#1d5520", .5)
        for dx, dy in ((-1.5, 1.2), (1.5, 1.2), (0, -1.4)):
            circ(c, fr, dx, dy, 1.5, RED, "#8a1414", .4)

def snowflake(c, fr, R, col="#4a90c8"):
    for i in range(6):
        a = i * math.pi / 3
        dx, dy = math.cos(a), math.sin(a)
        seg(c, fr, 0, 0, R * dx, R * dy, col, .8)
        for f in (.55, .8):
            for sg in (-1, 1):
                b = a + sg * math.pi / 3.2
                seg(c, fr, R * f * dx, R * f * dy, R * f * dx + R * .32 * math.cos(b), R * f * dy + R * .32 * math.sin(b), col, .6)

def snowflakes(c, p, mv=0):
    for k, fr in each(p, 18, mv):
        snowflake(c, fr, 5.5 if k % 2 == 0 else 4)

def icicles(c, p, mv=0):
    line(c, p, "#7fb3dc", 1.6)
    for k, fr in each(p, 9, mv):
        L = [10, 6, 13, 8][k % 4]
        poly(c, fr, [(-3.2, 0), (3.2, 0), (0, -L)], "#cfe8f7", "#6aa4cf", .6)
        seg(c, fr, -1, -1.5, -.3, -L * .6, "#ffffff", .6)

def gingerbread(c, p, mv=0):
    line(c, p, "#a8662a", 6.0, cap=0)
    for k, fr in each(p, 7, mv):
        circ(c, fr, 0, 0, 1.5, "#ffffff", "#ffffff", .3)
    line(c, p, "#ffffff", .0) if False else None

def ornaments(c, p, mv=0):
    droop_wire(c, p, 44, 3, "#555", .8, mv)
    cols = ["#d8262c", "#e0a800", "#2a6fd6", "#8e44ad"]
    for k, s in enumerate(positions(p, 22, mv)):
        fr = frame(p, s); d = sag_at(p, s, 44, 3, mv)
        col = cols[k % len(cols)]
        seg(c, fr, 0, d, 0, d - 3, "#777", .7)
        seg(c, fr, -1.3, d - 3, 1.3, d - 3, GOLD, 1.4)
        circ(c, fr, 0, d - 7.2, 4.0, col, "#333", .4)
        seg(c, fr, -2, d - 6, 1.5, d - 8.5, "#ffffff", .6)

def bunting(c, p, mv=0):
    line(c, p, "#444", 1.0)
    sp = 16
    for k, s in enumerate(positions(p, sp, mv)):
        fr = frame(p, s)
        poly(c, fr, [(-6.5, 0), (6.5, 0), (0, -13)], PENN[k % len(PENN)], "#333", .4)

def balloons(c, p, mv=0):
    cols = ["#e0302a", "#f2c200", "#2a6fd6", "#e0568f", "#2e9e44"]
    pts = []
    n = max(60, int(p.L * 2))
    for i in range(n + 1):
        s = p.L * i / n; x, y, tx, ty = p.at(min(s, p.L - 1e-6)); lx, ly = left(tx, ty)
        d = 1.2 * math.sin(s / 5)
        pts.append((x + lx * d, y + ly * d))
    c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke="#777", width=.7)
    for k, fr in each(p, 30, mv):
        col = cols[k % len(cols)]
        seg(c, fr, 0, 0, 1.5, 5, "#777", .6)
        body = [(4.2 * math.cos(2 * math.pi * i / 24), 6 + 5.2 * math.sin(2 * math.pi * i / 24)) for i in range(24)]
        poly(c, fr, body, col, "#333", .4)
        poly(c, fr, [(-1, 1.2), (1, 1.2), (0, 2.6)], col, "#333", .3)
        seg(c, fr, -2, 8.5, -1.2, 6.5, "#ffffff", .7)

def paper_chain(c, p, mv=0):
    cols = ["#e0302a", "#2e9e44", "#f2c200", "#2a6fd6"]
    for k, fr in each(p, 11, mv):
        col = cols[k % len(cols)]
        if k % 2 == 0:
            pts = [(6.5 * math.cos(2 * math.pi * i / 28), 3.6 * math.sin(2 * math.pi * i / 28)) for i in range(29)]
            c.polyline([W_(fr, a, b) for a, b in pts], fill=None, stroke=col, width=1.8, capjoin=ROUND)
        else:
            seg(c, fr, -4.5, 0, 4.5, 0, col, 2.2)

def popcorn(c, p, mv=0):
    line(c, p, "#999", .6)
    for k, fr in each(p, 8, mv):
        for dx, dy, r in ((0, 0, 2.6), (-1.8, 1.4, 1.8), (1.7, 1.2, 1.9), (.2, -2, 1.7)):
            circ(c, fr, dx + (k % 2) * .6, dy, r, "#fff6d8", "#c9b27a", .5)

def pearls(c, p, mv=0):
    for k, fr in each(p, 7.5, mv):
        circ(c, fr, 0, 0, 3.4, "#f4efe6", "#b9b0a0", .6)
        circ(c, fr, -1.1, 1.1, 1.0, "#ffffff", "#ffffff", .2)

def quilt_seam(c, p, mv=0):
    line(c, p, "#c9b8d8", .6)
    for off in (2.2, -2.2):
        for k, s in enumerate(positions(p, 7, mv)):
            fr = frame(p, s)
            seg(c, fr, -2.2, off + .7, 2.2, off - .7, "#5b3f8a", 1.0)

def picket_fence(c, p, mv=0):
    for yy in (3.0, -2.0):
        line(c, p, "#b9a27a", 1.0, pts=offset_pts(p, yy))
    for k, fr in each(p, 8, mv):
        poly(c, fr, [(-2.2, -6), (2.2, -6), (2.2, 5), (0, 7.5), (-2.2, 5)], "#f7f2e6", "#8a7a5a", .6)

def leaf(c, fr, a0, ln_, side, col=LGREEN, edge=GREEN):
    dx, dy = math.cos(a0), math.sin(a0); px, py = -dy, dx
    tip = (a0 and 0, 0)
    pts = [(0, 0), (dx * ln_ * .5 + px * ln_ * .28 * side, dy * ln_ * .5 + py * ln_ * .28 * side),
           (dx * ln_, dy * ln_), (dx * ln_ * .5 - px * ln_ * .28 * side, dy * ln_ * .5 - py * ln_ * .28 * side)]
    poly(c, fr, pts, col, edge, .5)

def vine(c, p, mv=0):
    wavedraw(c, p, "sine", GREEN, 1.1, 0, amp=1.5, wl=24)
    for k, fr in each(p, 12, mv):
        sg = 1 if k % 2 == 0 else -1
        leaf(c, fr, sg * math.pi / 3 if sg > 0 else -math.pi / 3 + math.pi, 8, 1)
        # curl
        if k % 3 == 1:
            pts = [((2.2 - 2.2 * i / 16) * math.cos(i / 16 * 4 * math.pi) + 3, -sg * (3 + (2.2 - 2.2 * i / 16) * math.sin(i / 16 * 4 * math.pi))) for i in range(17)]
            poly(c, fr, pts, None, GREEN, .6, False)

def flowers(c, p, mv=0):
    line(c, p, GREEN, .9)
    cols = [PINK, "#f2c200", "#b06ad8", "#f28c28"]
    for k, fr in each(p, 18, mv):
        col = cols[k % len(cols)]
        leaf(c, fr, -math.pi / 4 if k % 2 else math.pi + math.pi / 4, 6, 1)
        for i in range(5):
            a = 2 * math.pi * i / 5
            circ(c, fr, 2.8 * math.cos(a), 2.8 * math.sin(a), 2.0, col, col, .3)
        circ(c, fr, 0, 0, 1.5, GOLD, "#a87800", .3)

def footprints(c, p, mv=0):
    for k, fr in each(p, 11, mv):
        sg = 1 if k % 2 == 0 else -1
        b = sg * 2.6
        body = [(1.6 * math.cos(2 * math.pi * i / 18), b + 2.8 * math.sin(2 * math.pi * i / 18)) for i in range(18)]
        poly(c, fr, body, "#6b5a4a", "#6b5a4a", .3)
        heel = [(1.3 * math.cos(2 * math.pi * i / 14), b - 3.6 + 1.5 * math.sin(2 * math.pi * i / 14)) for i in range(14)]
        poly(c, fr, heel, "#6b5a4a", "#6b5a4a", .3)

def paw_prints(c, p, mv=0):
    for k, fr in each(p, 14, mv):
        sg = 1 if k % 2 == 0 else -1
        b = sg * 3
        pad = [(2.8 * math.cos(2 * math.pi * i / 18), b + 2.2 * math.sin(2 * math.pi * i / 18) - .8) for i in range(18)]
        poly(c, fr, pad, "#4a3b30", "#4a3b30", .3)
        for dx, dy in ((-2.6, 2.2), (-.9, 3.2), (1.0, 3.2), (2.7, 2.2)):
            circ(c, fr, dx, b + dy, 1.1, "#4a3b30", "#4a3b30", .2)

def tire_tracks(c, p, mv=0):
    for off in (5, -5):
        q = offset_pts(p, off)
        for k, s in enumerate(positions(p, 4.5, mv)):
            fr = frame(p, s)
            seg(c, fr, -1.2, off - 1.8, 1.2, off + 1.8, "#3a3a3a", 1.6)

def lightning(c, p, mv=0):
    n = max(1, int(p.L / 22)); pts = []
    steps = 60
    for i in range(steps + 1):
        s = p.L * i / steps
        x, y, tx, ty = p.at(min(s, p.L - 1e-6)); lx, ly = left(tx, ty)
        u = (s / 22) % 1
        v = (u * 8 - 2) if u < .5 else ((u - .5) * 8 - 2)
        if u < .5: v = -2 + 8 * u
        else: v = 2 - 8 * (u - .5) if u < .55 else -2 + 8 * (u - .55) * 0 + 4 * (u - .55) / .45 - 0
        pts.append((x + lx * v, y + ly * v))
    c.style(dash=(), capjoin=0); c.polyline(pts, fill=None, stroke="#e0a800", width=1.8)

def lightning2(c, p, mv=0):
    pts = []; step = 18
    s = 0
    while s < p.L:
        for (ds, v) in ((0, 0), (step * .45, 4), (step * .35, -1.5), (step * .8, 5), (step, 0)):
            ss = min(s + ds, p.L - 1e-6)
            x, y, tx, ty = p.at(ss); lx, ly = left(tx, ty)
            pts.append((x + lx * v, y + ly * v))
        s += step
    c.style(dash=(), capjoin=0); c.polyline(pts, fill=None, stroke="#d99a00", width=1.8)

def music_notes(c, p, mv=0):
    cols = ["#1b1f2a", "#6a2c91", "#1b1f2a", "#b0306a"]
    ks = list(each(p, 17, mv))
    for k, fr in ks:
        col = cols[k % len(cols)]
        head = [(2.4 * math.cos(2 * math.pi * i / 18), 1.6 * math.sin(2 * math.pi * i / 18) - 4) for i in range(18)]
        poly(c, fr, head, col, col, .3)
        seg(c, fr, 2.2, -3.6, 2.2, 6, col, 1.0)
        if k % 2 == 1:
            poly(c, fr, [(2.2, 6), (6, 4.5), (6, 2), (2.2, 3.4)], col, col, .3)
        else:
            poly(c, fr, [(2.2, 6), (6.5, 3.5), (5.5, 2.4), (2.2, 4.4)], col, col, .3)
    # beam joining pairs
    for j in range(0, len(ks) - 1, 2):
        f1 = ks[j][1]; f2 = ks[j + 1][1]
        c.line(*W_(f1, 2.2, 6), *W_(f2, 2.2, 6), fill=None, stroke=INK, width=1.6, capjoin=0)

def confetti(c, p, mv=0):
    cols = ["#e0302a", "#2a6fd6", "#f2c200", "#2e9e44", "#e0568f", "#7b2fa0"]
    for k, fr in each(p, 7, mv):
        col = cols[k % len(cols)]
        off = [3, -4, 1, -2, 4, -1][k % 6]
        a = (k * 0.9) % math.pi
        dx, dy = math.cos(a) * 2, math.sin(a) * 2
        if k % 3 == 0: circ(c, fr, 0, off, 1.3, col, col, .2)
        elif k % 3 == 1: seg(c, fr, -dx, off - dy, dx, off + dy, col, 1.6)
        else: poly(c, fr, [(-1.5, off - 1.5), (1.5, off - 1.5), (1.5, off + 1.5), (-1.5, off + 1.5)], col, col, .2)

def ribbon_bow(c, p, mv=0):
    rails(c, p, 5, 2, "#c0306a", .9)
    line(c, p, "#f28cb4", 4.2)
    rails(c, p, 5, 2, "#c0306a", .9)
    for k, fr in each(p, 40, mv):
        poly(c, fr, [(0, 0), (-7, 5), (-7, -5)], "#e0568f", "#a02a60", .6)
        poly(c, fr, [(0, 0), (7, 5), (7, -5)], "#e0568f", "#a02a60", .6)
        poly(c, fr, [(-2, -1), (-5, -9), (-1.5, -8)], "#e0568f", "#a02a60", .5)
        poly(c, fr, [(2, -1), (5, -9), (1.5, -8)], "#e0568f", "#a02a60", .5)
        circ(c, fr, 0, 0, 1.8, "#c0306a", "#a02a60", .4)

def zipper(c, p, mv=0):
    rails(c, p, 8, 2, "#555", .9)
    for k, s in enumerate(positions(p, 4, mv)):
        fr = frame(p, s)
        if k % 2 == 0: seg(c, fr, -1.6, 3.2, 1.2, 0.3, "#888", 1.4)
        else: seg(c, fr, -1.6, -3.2, 1.2, -0.3, "#888", 1.4)
    # slider near the start
    fr = frame(p, min(p.L * .2, p.L))
    poly(c, fr, [(-4, -3), (4, -3), (3, 3), (-3, 3)], "#cccccc", "#444", .7)
    seg(c, fr, 0, -3, 0, -8, "#777", 1.2)

def cobblestone(c, p, mv=0):
    rails(c, p, 12, 2, "#6b6b6b", 1.0)
    for row, off in enumerate((3, -3)):
        for k, s in enumerate(positions(p, 8, mv + row * 4)):
            fr = frame(p, s)
            pts = [(3.4 * math.cos(2 * math.pi * i / 14), off + 2.5 * math.sin(2 * math.pi * i / 14)) for i in range(14)]
            poly(c, fr, pts, "#b9b3a8" if (k + row) % 2 else "#a39d92", "#5a554c", .5)

def wood_plank(c, p, mv=0):
    rails(c, p, 14, 2, "#7a5230", 1.0)
    line(c, p, "#d9b382", 13)
    rails(c, p, 14, 2, "#7a5230", 1.0)
    for off in (4.5, 1.5, -2.5, -5):
        pts = []
        n = int(p.L)
        for i in range(n + 1):
            s = p.L * i / n; x, y, tx, ty = p.at(min(s, p.L - 1e-6)); lx, ly = left(tx, ty)
            d = off + .6 * math.sin(s / 9 + off)
            pts.append((x + lx * d, y + ly * d))
        c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke="#a8774a", width=.6)
    for k, fr in each(p, 60, mv):
        pts = [(3 * math.cos(2 * math.pi * i / 16), 1.5 + 1.6 * math.sin(2 * math.pi * i / 16)) for i in range(17)]
        poly(c, fr, pts, None, "#8a5a2b", .6, False)

def fish(c, fr, col):
    body = [(5 * math.cos(2 * math.pi * i / 20), 2.6 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    poly(c, fr, body, col, "#1f4f7a", .5)
    poly(c, fr, [(-4.5, 0), (-8, 3), (-8, -3)], col, "#1f4f7a", .5)
    circ(c, fr, 2.8, .7, .6, "#ffffff", "#1f4f7a", .3)

def fish_waves(c, p, mv=0):
    wavedraw(c, p, "sine", "#5aa0d8", 1.2, mv, amp=2.2, wl=16)
    pts = wave_pts(p, "sine", amp=2.2, wl=16, phase=.5 - mv, side=1)
    c.polyline(pts, fill=None, stroke="#9cc8ea", width=1.0)
    for k, fr in each(p, 32, mv):
        fish(c, fr, "#3d7fbf" if k % 2 == 0 else "#f29e4c")

def cartoon_road(c, p, mv=0):
    rails(c, p, 20, 2, "#222", 1.4)
    line(c, p, ASPH, 19)
    rails(c, p, 20, 2, "#222", 1.4)
    line(c, p, "#f6f1d8", .7, pts=offset_pts(p, 8.4))
    line(c, p, "#f6f1d8", .7, pts=offset_pts(p, -8.4))
    line(c, p, "#f2c200", 1.8, fit(p, (12, 9)), mv, cap=0)

# ------------------------------------------------------------------ roads (maps)
def casing(c, p, width, col=ROAD, fill=None):
    rails(c, p, width, 2, col, 1.1)

def freeway(c, p, mv=0):
    casing(c, p, 18)
    rails(c, p, 3, 2, "#c9a227", .9)          # median
    for off in (5.5, -5.5):
        line(c, p, "#ffffff", .8, fit(p, (8, 6)), mv, cap=0, pts=offset_pts(p, off))

def highway(c, p, mv=0):
    line(c, p, "#b0302a", 6.0, cap=0)
    line(c, p, "#ffffff", .8, fit(p, (8, 6)), mv, cap=0)

def two_lane(c, p, mv=0):
    casing(c, p, 11)
    line(c, p, "#f2f2f2", 10)
    casing(c, p, 11)
    line(c, p, "#444", .8, fit(p, (8, 6)), mv, cap=0)

def double_yellow(c, p, mv=0):
    casing(c, p, 12)
    line(c, p, "#f2f2f2", 11)
    casing(c, p, 12)
    line(c, p, "#e0b000", .9, pts=offset_pts(p, .9))
    line(c, p, "#e0b000", .9, pts=offset_pts(p, -.9))

def dirt_road(c, p, mv=0):
    line(c, p, "#b08a55", 7, cap=0)
    rnd = xorshift(9)
    for k, s in enumerate(positions(p, 5, mv)):
        fr = frame(p, s); off = (next(rnd) - .5) * 5
        circ(c, fr, 0, off, .6 + next(rnd) * .5, "#7a5a30", "#7a5a30", .2)

def unpaved_track(c, p, mv=0):
    rails(c, p, 8, 2, "#8a6a3a", .9, fit(p, (6, 4)), mv)

def one_way(c, p, mv=0):
    casing(c, p, 11)
    line(c, p, "#f2f2f2", 10)
    casing(c, p, 11)
    units(c, p, "arrow", 7, 30, "C", mv, "#333", .8)

def construction(c, p, mv=0):
    casing(c, p, 11)
    line(c, p, "#f4e6c8", 10)
    casing(c, p, 11)
    line(c, p, ORANGE, 1.6, fit(p, (5, 5)), mv, cap=0)

def bridge(c, p, mv=0):
    casing(c, p, 10)
    line(c, p, "#ffffff", 9)
    casing(c, p, 10)
    L = p.L
    for s0, sg in ((L * .12, 1), (L * .88, -1)):
        fr = frame(p, s0)
        for off in (5, -5):
            seg(c, fr, 0, off, sg * 5, off + (3 if off > 0 else -3), ROAD, 1.2)

def ramp(c, p, mv=0):
    rails(c, p, 7, 2, ROAD, .9)
    units(c, p, "chevron", 5, 24, "C", mv, ROAD, .8)

def bike_lane(c, p, mv=0):
    line(c, p, GREEN, 5, cap=0)
    for k, fr in each(p, 34, mv):
        for dx in (-3.2, 3.2):
            pts = [(1.8 * math.cos(2 * math.pi * i / 14), 1.8 * math.sin(2 * math.pi * i / 14)) for i in range(15)]
            c.polyline([W_(fr, a + dx, b) for a, b in pts], fill=None, stroke="#ffffff", width=.7)
        poly(c, fr, [(-3.2, 0), (-1, 3), (2, 3), (3.2, 0), (-.5, 0), (-1, 3)], None, "#ffffff", .6, False)

def footpath(c, p, mv=0):
    line(c, p, "#8a8f99", .8, fit(p, (3, 3)), mv, cap=0, pts=offset_pts(p, 2.2))
    line(c, p, "#8a8f99", .8, fit(p, (3, 3)), mv, cap=0, pts=offset_pts(p, -2.2))

FUN = {
    "christmas_lights": christmas_lights, "bamboo": bamboo, "bricks": bricks, "rope_knots": rope_knots,
    "tinsel": tinsel, "candy_cane": candy_cane, "holly": holly, "snowflakes": snowflakes, "icicles": icicles,
    "gingerbread": gingerbread, "ornaments": ornaments, "bunting": bunting, "balloons": balloons,
    "paper_chain": paper_chain, "popcorn": popcorn, "pearls": pearls, "quilt_seam": quilt_seam,
    "picket_fence": picket_fence, "vine": vine, "flowers": flowers, "footprints": footprints,
    "paw_prints": paw_prints, "tire_tracks": tire_tracks, "lightning": lightning2, "music_notes": music_notes,
    "confetti": confetti, "ribbon_bow": ribbon_bow, "zipper": zipper, "cobblestone": cobblestone,
    "wood_plank": wood_plank, "fish_waves": fish_waves, "cartoon_road": cartoon_road,
}
ROADS = {
    "freeway": freeway, "highway": highway, "two_lane": two_lane, "double_yellow": double_yellow,
    "dirt_road": dirt_road, "unpaved_track": unpaved_track, "one_way": one_way, "construction": construction,
    "bridge": bridge, "ramp": ramp, "bike_lane": bike_lane, "footpath": footpath,
}


# ------------------------------------------------------------------ realistic wires
CU = "#b87333"; CU_D = "#7a4a1e"; CU_L = "#e0a86a"
STEEL = "#8d939c"; STEEL_D = "#4d535b"; STEEL_L = "#d5d9de"
ALU = "#b9c0c7"

def _band(c, p, width, col, cap=ROUND):
    line(c, p, col, width, cap=cap)

def copper_solid(c, p, mv=0):
    _band(c, p, 6.0, CU_D)
    _band(c, p, 4.8, CU)
    line(c, p, CU_L, 1.2, pts=offset_pts(p, 1.2))

def _helix_pair(c, p, cols, amp, wl, w, mv=0, n_strands=2):
    for j in range(n_strands):
        pts = wave_pts(p, "sine", amp=amp, wl=wl, phase=j / n_strands - mv, side=1)
        c.style(dash=(), capjoin=ROUND); c.polyline(pts, fill=None, stroke=cols[j % len(cols)], width=w)

def copper_stranded(c, p, mv=0):
    _helix_pair(c, p, [CU_D, CU, CU_L], 2.6, 11, 1.8, mv, 3)

def steel_wire(c, p, mv=0):
    _band(c, p, 3.6, STEEL_D)
    _band(c, p, 2.6, STEEL)
    line(c, p, STEEL_L, .7, pts=offset_pts(p, .7))

def steel_cable(c, p, mv=0):
    # laid cable: diagonal strand bands between two edges, slight twist
    _band(c, p, 9.0, STEEL_D)
    _band(c, p, 7.8, STEEL)
    n = int(p.L / 4) + 2
    for i in range(n):
        s0 = i * 4.0 - mv
        pts = []
        for j in range(9):
            v = -3.9 + j * 0.975
            ss = s0 + (v + 3.9) * 0.6
            if 0 <= ss <= p.L:
                pts.append(W_(frame(p, ss), 0, v))
        if len(pts) >= 2:
            c.polyline(pts, fill=None, stroke=STEEL_D if i % 2 == 0 else STEEL_L, width=1.0, capjoin=0)
    line(c, p, STEEL_L, .8, pts=offset_pts(p, 2.6))

def braided_shield(c, p, mv=0):
    _band(c, p, 10.0, STEEL_D)
    _band(c, p, 8.8, "#a7adb5")
    n = int(p.L / 5) + 2
    for i in range(n):
        s0 = i * 5.0 - mv
        for direction in (1, -1):
            pts = []
            for j in range(9):
                v = -4.4 + j * 1.1
                ss = s0 + direction * (v + 4.4) * 0.7
                if 0 <= ss <= p.L:
                    pts.append(W_(frame(p, ss), 0, v))
            if len(pts) >= 2:
                c.polyline(pts, fill=None, stroke=STEEL_L if direction > 0 else STEEL_D, width=.8, capjoin=0)

def magnet_wire(c, p, mv=0):
    _band(c, p, 5.6, "#8a3b12")
    _band(c, p, 4.4, "#c4622d")
    line(c, p, "#f0a060", 1.0, pts=offset_pts(p, 1.1))

def aluminum_wire(c, p, mv=0):
    _band(c, p, 6.0, "#7d858d")
    _band(c, p, 4.8, ALU)
    line(c, p, "#f1f3f5", 1.3, pts=offset_pts(p, 1.1))

def barbed_steel(c, p, mv=0):
    # two twisted steel strands with 4-point barbs
    _helix_pair(c, p, [STEEL_D, STEEL], 1.8, 10, 1.3, mv, 2)
    for k, fr in each(p, 22, mv):
        for sg in (1, -1):
            seg(c, fr, -2.6, sg * 0.5, 2.2, sg * 6.5, STEEL_D, 1.0)
            seg(c, fr, 2.6, sg * 0.5, -2.2, sg * 6.5, STEEL_D, 1.0)
        circ(c, fr, 0, 0, 1.3, STEEL, STEEL_D, .5)

WIRES = {
    "copper_solid": copper_solid, "copper_stranded": copper_stranded, "steel_wire": steel_wire,
    "steel_cable": steel_cable, "braided_shield": braided_shield, "magnet_wire": magnet_wire,
    "aluminum_wire": aluminum_wire, "barbed_steel": barbed_steel,
}
