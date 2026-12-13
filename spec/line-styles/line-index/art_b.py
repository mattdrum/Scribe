"""Reference recipes, part B: seasonal and craft kinds (ADR v02-12 section 6.3).
Local unit frame: +x along the tangent, +y to the right of travel. Layer order per unit: shadow, base,
shade, highlight, outline, specular. Seeded variation uses unit_rng(SD, kind, unit index)."""
import math
from art_core import *
from art_core import _ramp_color
from art_a import S, line_at, dash_pieces, rope, stroke_pts

R = PAL.ramp
WIDTH = 1.0     # WIDTH multiplier of the carrier stroke (wire, mortar); 1.0 = the catalogue default look
def grad_v(c, y0, y1, stops, x=0.0): return c.lingrad(x, y0, x, y1, stops)
def grad_h(c, x0, x1, stops, y=0.0): return c.lingrad(x0, y, x1, y, stops)
def units(sp, PP, mv=0.0):
    pos, _ = sp.positions(PP, mv); base = int(mv // PP)
    return [(k + base, s) for k, s in enumerate(pos)]

def sag_wire(c, sp, supports, depth, col, w, hi=None, side=1):
    """wire sagging between supports (parabola, true curve per span); straight stubs to the ends"""
    pts = [0.0] + [s for s in supports if 0 < s < sp.L] + [sp.L]
    for a, b in zip(pts, pts[1:]):
        sup = (a in supports or a == 0.0) and (b in supports or b == sp.L)
        d = (lambda s, a=a, b=b: side * depth * 4 * ((s - a) / (b - a)) * (1 - (s - a) / (b - a))) if sup and (a in supports and b in supports) else 0.0
        segs = fit_curve(lambda s, d=d: sp.pt(s, d(s) if callable(d) else d), a, b, TOL, 8.0)
        S(c, segs, col, w, 1)
        if hi: S(c, fit_curve(lambda s, d=d: sp.pt(s, (d(s) if callable(d) else d) - w * .25), a, b, TOL, 8.0), hi, w * .3, 1, alpha=.7)

def bulb_segs(w, h):
    n = w * .28; k = w / 2
    return [("M", (-n, 0)), ("L", (n, 0)), ("C", (n, h * .16), (k, h * .26), (k, h * .55)), ("C", (k, h * .86), (w * .27, h), (0, h)),
            ("C", (-w * .27, h), (-k, h * .86), (-k, h * .55)), ("C", (-k, h * .26), (-n, h * .16), (-n, 0)), ("Z",)]

def glass(c, segs, cx, cy, r, ramp, ol=None):
    g = c.radgrad(cx, cy, r, [(0, ramp[3]), (.5, ramp[2]), (1, ramp[1])], fx=cx - r * .3, fy=cy - r * .25)
    c.path(segs, fill=g, stroke=ramp[0], width=ol if ol else max(.22, r * .07), capjoin=5)

def leaf_segs(L, W):
    return [("M", (0, 0)), ("C", (L * .2, -W * 1.05), (L * .72, -W * .9), (L, 0)), ("C", (L * .72, W * .9), (L * .2, W * 1.05), (0, 0)), ("Z",)]

def draw_leaf(c, x, y, ang, L, W, ramp, veins=3):
    with c.group(translate=(x, y), rotate=ang):
        g = grad_v(c, -W, W, [(0, ramp[3]), (.5, ramp[2]), (1, ramp[1])])
        c.path(leaf_segs(L, W), fill=g, stroke=ramp[0], width=max(.2, L * .035), capjoin=5)
        c.line(0, 0, L * .92, 0, stroke=ramp[0], width=max(.18, L * .03), capjoin=1)
        for i in range(veins):
            t = .25 + i * .22
            for sg in (-1, 1): c.line(L * t, 0, L * (t + .16), sg * W * .62 * (1 - t * .6), stroke=ramp[1], width=max(.12, L * .02), capjoin=1)

# ------------------------------------------------------------------ Christmas lights
def christmas_lights(c, sp, mv=0, PS=6.0, PP=16.0, SD=1):
    wg = R("wire_green"); pos = units(sp, PP, mv)
    sag_wire(c, sp, [s for _, s in pos], PP * .22, wg[1], .85 * WIDTH, wg[3])
    for k, s in pos:
        cr = PAL.cyc("bulb", k)
        with frame(c, sp, s):
            h = PS * 1.55; y0 = PS * .62
            c.circle(0, y0 + h * .5, PS * 1.25, fill=c.radgrad(0, y0 + h * .5, PS * 1.25, [(0, cr[3] + "88"), (1, cr[3] + "00")]), stroke=None)   # glow
            with c.group(translate=(0, y0)):
                glass(c, bulb_segs(PS * .9, h), 0, h * .55, h * .55, cr)
                c.ellipse(-PS * .17, h * .45, PS * .09, PS * .26, fill="#ffffff", stroke=None, alpha=.8)        # glass reflection
                c.ellipse(PS * .2, h * .78, PS * .12, PS * .06, fill="#ffffff", stroke=None, alpha=.35)
                c.polyline([(-PS * .13, h * .28), (0, h * .55), (PS * .13, h * .28)], stroke=cr[0], width=.16, capjoin=5, alpha=.5)   # filament
            g = grad_h(c, -PS * .3, PS * .3, [(0, wg[3]), (.5, wg[2]), (1, wg[0])])             # socket
            c.rect(-PS * .27, 0, PS * .54, y0 + .25, 0.5, fill=g, stroke=wg[0], width=.25)
            for yy in (PS * .2, PS * .38): c.line(-PS * .27, yy, PS * .27, yy, stroke=wg[0], width=.18)
            c.circle(0, 0, .45, fill=wg[3], stroke=wg[0], width=.15)

# ------------------------------------------------------------------ bamboo
def bamboo(c, sp, mv=0, PS=7.0, PP=26.0, SD=2):
    b = R("bamboo"); lf_ = R("leaf")
    tube_sp(c, sp, PS, b, cap=0)
    for off in (-.28, .12, .33): S(c, line_at(sp, off * PS), b[0], .16, 0, alpha=.22, dash=(5, 7), off=off * 40)
    pos = units(sp, PP, mv)
    for k, s in pos:
        rng = unit_rng(SD, 129, k)
        for (w_, col, a) in ((1.55, b[0], 1), (.95, b[3], 1)):
            S(c, [("M", sp.pt(s, -PS * .56)), ("L", sp.pt(s, PS * .56))], col, w_, 1)
        S(c, [("M", sp.pt(s - .6, -PS * .46)), ("L", sp.pt(s - .6, PS * .46))], b[4], .25, 1, alpha=.8)
        S(c, [("M", sp.pt(s + .9, -PS * .5)), ("L", sp.pt(s + .9, PS * .5))], b[1], .3, 1, alpha=.7)
    for k, s in pos:
        if k % 2: continue
        rng = unit_rng(SD, 129, k + 1000); side = 1 if (k // 2) % 2 == 0 else -1
        with frame(c, sp, s):
            ang0 = 55 if side > 0 else -55
            c.line(0, side * PS * .5, 1.4, side * PS * .95, stroke=b[0], width=.6, capjoin=1)
            for i, a in enumerate((-30, 8, 46)):
                L = PS * (1.15 + .35 * next(rng)); aa = (80 + a) * side if side > 0 else -(80 + a)
                draw_leaf(c, 1.4, side * PS * .95, aa + (0 if side > 0 else 0), L, L * .15, lf_, 2)

# ------------------------------------------------------------------ bricks
def bricks(c, sp, mv=0, PS=10.0, PP=14.0, SD=3):
    br = PAL.accent(R("brick")[2]); mo = R("mortar"); g = .8 * WIDTH
    c.path(ribbon(sp, -PS / 2, PS / 2), fill=mo[2], stroke=None)
    for ci in (0, 1):
        b0 = -PS / 2 + ci * PS / 2 + g / 2; b1 = b0 + PS / 2 - g
        k0 = int(-PP / PP) - 1
        for k in range(-2, int(sp.L / PP) + 2):
            sa = k * PP + (PP / 2 if ci else 0) - (mv % PP) + g / 2; sb = sa + PP - g
            a, b = max(sa, 0.0), min(sb, sp.L)
            if b - a < .6: continue
            rng = unit_rng(SD, 130, k * 2 + ci); j = next(rng) * 2 - 1
            base = mix(br[2], br[1] if j < 0 else br[3], abs(j) * .55)
            top = offset_curve(sp, b0, a, b); bot = reverse_segs(offset_curve(sp, b1, a, b))
            segs = top + [("L", bot[0][1])] + bot[1:] + [("Z",)]
            p0 = sp.pt((a + b) / 2, b0); p1 = sp.pt((a + b) / 2, b1)
            gr = c.lingrad(p0[0], p0[1], p1[0], p1[1], [(0, mix(base, br[4], .22)), (.5, base), (1, mix(base, br[0], .35))])
            c.path(segs, fill=gr, stroke=br[0], width=.28, capjoin=5, alpha=1.0)
            S(c, offset_curve(sp, b0 + .35, a + .3, b - .3), br[4], .22, 0, alpha=.5)
            for q in range(3):                                   # fired-clay speckle
                x, y = sp.pt(a + next(rng) * (b - a), b0 + next(rng) * (b1 - b0))
                c.circle(x, y, .16, fill=br[0], stroke=None, alpha=.35)
    for sg in (-1, 1): S(c, line_at(sp, sg * PS / 2), mo[0], .35, 0)

# ------------------------------------------------------------------ rope with knots
def trefoil(PS):
    k = PS / 5.4
    return lambda t: (k * (math.sin(t) + 2 * math.sin(2 * t)), k * (math.cos(t) - 2 * math.cos(2 * t)) * .62 + k * .55)

def _crossings(f, n=420):
    pts = [f(2 * math.pi * i / n) for i in range(n)]
    def inter(a, b, c_, d):
        x1, y1 = a; x2, y2 = b; x3, y3 = c_; x4, y4 = d
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12: return False
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den; u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den
        return 0 <= t <= 1 and 0 <= u <= 1
    ev = []
    for i in range(n):
        for j in range(i + 3, n):
            if i == 0 and j >= n - 2: continue
            if inter(pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]): ev += [i / n * 2 * math.pi, j / n * 2 * math.pi]
    return sorted(ev)

def tube_curve(c, f, t0, t1, w, ramp, cap=1, layers=7):
    segs = fit_curve(f, t0, t1, TOL, .4)
    ol = max(.26, w * .09); c.style(dash=(), capjoin=cap, fill=None, alpha=1.0)
    c.path(segs, stroke=ramp[0], width=w)
    iw = w - 2 * ol; stops = [ramp[1], ramp[2], ramp[3], ramp[4]]
    for i in range(layers):
        t = i / (layers - 1)
        c.path(segs, stroke=_ramp_color(stops, t), width=max(.05, iw * (1 - .8 * t)))

_KNOT_CACHE = {}
def knot(c, PS, ramp):
    f = trefoil(PS); ev = _KNOT_CACHE.setdefault(PS, _crossings(f))
    w = PS * .3
    tube_curve(c, f, 0, 2 * math.pi, w, ramp, 1)
    for i, t in enumerate(ev):
        if i % 2 == 0:                                          # over strand: redraw a butt-ended piece on top
            d = (w * 1.05) / (PS * 1.4) * 2 * math.pi / 2
            tube_curve(c, f, t - d, t + d, w, ramp, 0)
    for t in [2 * math.pi * i / 22 for i in range(22)]:         # twist grooves on the knot body
        x, y = f(t); x2, y2 = f(t + .02); dx, dy = x2 - x, y2 - y; l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l, dx / l
        if any(abs(((t - e + math.pi) % (2 * math.pi)) - math.pi) < .35 for e in ev): continue
        c.line(x - nx * w * .38 - dx / l * .3, y - ny * w * .38 - dy / l * .3, x + nx * w * .38 + dx / l * .3, y + ny * w * .38 + dy / l * .3, stroke=ramp[0], width=.22, alpha=.55, capjoin=1)

# ------------------------------------------------------------------ rope with knots (knot made of the rope's own strands)
_KN = {}
def _knot_local(PS, flip=1):
    """local curve of one loose overhand knot (rope direction +x, tails on the baseline y = 0, knot body above it).
    Returns (f, A): f(u), u in [0, 3] = entry tail, trefoil arc, exit tail; A = half chord."""
    k = PS / 2.6; A = 2.05 * PS; t0 = 1.445; eps = .30
    T = lambda t: (-k * (math.sin(t) + 2 * math.sin(2 * t)), k * (.62 * (math.cos(t) - 2 * math.cos(2 * t)) + .55))
    yP = T(t0)[1]
    L = lambda t: (T(t)[0], (T(t)[1] - yP) * -1.0 if False else T(t)[1] - yP)
    dT = lambda t: (lambda a, b: (a[0] - b[0], a[1] - b[1]))(L(t + 1e-4), L(t - 1e-4))
    S0 = L(t0 + eps); E0 = L(t0 + 2 * math.pi - eps)
    def unit(v):
        l = math.hypot(*v) or 1; return (v[0] / l, v[1] / l)
    dS = unit(dT(t0 + eps)); dE = unit(dT(t0 + 2 * math.pi - eps))
    h = A * .55
    ent = ((-A, 0.0), (-A + h, 0.0), (S0[0] - dS[0] * h, S0[1] - dS[1] * h), S0)
    ext = (E0, (E0[0] + dE[0] * h, E0[1] + dE[1] * h), (A - h, 0.0), (A, 0.0))
    def f(u):
        if u <= 1: p = bez(*ent, u)
        elif u <= 2: p = L(t0 + eps + (u - 1) * (2 * math.pi - 2 * eps))
        else: p = bez(*ext, u - 2)
        return (p[0], p[1] * flip)
    return f, A

def _knot_events(PS):
    """over/under crossing parameters of the local knot (alternating), cached per size"""
    if PS in _KN: return _KN[PS]
    f, A = _knot_local(PS); n = 900
    us = [3.0 * i / n for i in range(n + 1)]; P = [f(u) for u in us]
    def inter(a, b, c_, d):
        x1, y1 = a; x2, y2 = b; x3, y3 = c_; x4, y4 = d
        den = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        if abs(den) < 1e-12: return None
        t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / den; u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / den
        return (t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None
    ev = []
    for i in range(n):
        for j in range(i + 4, n):
            r = inter(P[i], P[i + 1], P[j], P[j + 1])
            if r: ev += [us[i] + r[0] * 3.0 / n, us[j] + r[1] * 3.0 / n]
    ev.sort(); _KN[PS] = ev; return ev

def knotted_spine(sp, PS, PP, mv=0.0):
    """the rope's centre line with each knot's detour spliced in (one continuous Spine); returns (spine, knots)
    where knots = [(arc start, arc end, local f, crossing events (u, over?))]"""
    A = _knot_local(PS)[1]
    pos = [s for k, s in units(sp, PP, mv) if s - A > 0 and s + A < sp.L]
    cubics = []; marks = []; cur = 0.0
    def add(segs):
        p = segs[0][1]
        for sg in segs[1:]:
            cubics.append((p, sg[1], sg[2], sg[3])); p = sg[3]
    for n, s_k in enumerate(pos):
        add(fit_curve(lambda s: sp.pt(s, 0), cur, s_k - A, TOL, 12.0))
        flip = 1 if n % 2 == 0 else -1
        f, _ = _knot_local(PS, flip); i0 = len(cubics)
        g = lambda u, f=f, s_k=s_k: sp.pt(s_k + f(u)[0], f(u)[1])
        for a, b in ((0, 1), (1, 2), (2, 3)): add(fit_curve(g, a, b, TOL, .5))
        marks.append((i0, f, s_k, flip)); cur = s_k + A
    add(fit_curve(lambda s: sp.pt(s, 0), cur, sp.L, TOL, 12.0))
    comp = Spine(cubics); knots = []
    for i0, f, s_k, flip in marks:
        a = comp._off[i0]; ev = _knot_events(PS)
        us = [3.0 * i / 300 for i in range(301)]; cum = [0.0]
        pts = [f(u) for u in us]
        for p, q in zip(pts, pts[1:]): cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        arc = lambda u: cum[min(300, max(0, int(round(u / 3.0 * 300))))]
        knots.append((a, a + cum[-1], [(a + arc(u), i % 2 == 0) for i, u in enumerate(ev)], flip))
    return comp, knots

def rope_knots(c, sp, mv=0, PS=10.0, PP=34.0, SD=4):
    r = R("rope"); W = 4.4 * WIDTH; PY = 8.0
    comp, knots = knotted_spine(sp, PS, PP, mv)
    for a, b, ev, fl in knots:                                     # soft contact shadow under each knot
        x, y = comp.pt((a + b) / 2, -fl * PS * .55)
        c.circle(x + .4, y + .6, PS * 1.1, fill=c.radgrad(x + .4, y + .6, PS * 1.1, [(0, "#00000040"), (1, "#00000000")]), stroke=None)
    rope(c, comp, 0, W, PY)
    for a, b, ev, fl in knots:
        for s_e, over in ev:
            if not over: continue
            S(c, offset_curve(comp, 0, max(a, s_e - W * 1.15), min(b, s_e + W * 1.15)), "#000000", W + 1.0, 1, alpha=.30)   # shadow cast on the strand below
            rope(c, comp, 0, W, PY, max(a - 1, s_e - W * 1.0), min(b + 1, s_e + W * 1.0))

# ------------------------------------------------------------------ tinsel / garland
def tinsel(c, sp, mv=0, PS=5.0, PP=2.2, SD=5):
    g = R("gold"); sv = R("steel")
    tube_sp(c, sp, .9, g, layers=4)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 132, k); side = 1 if k % 2 else -1
        L = PS * (.6 + .5 * next(rng)); a = (65 + 35 * next(rng)) * math.pi / 180; bend = (next(rng) - .5) * 1.2
        x, y, tx, ty = sp.at(s); nx, ny = -ty, tx
        e = (x + side * nx * L * math.sin(a) + tx * L * math.cos(a), y + side * ny * L * math.sin(a) + ty * L * math.cos(a))
        m = (x + side * nx * L * .5 * math.sin(a) + tx * (L * .5 * math.cos(a) + bend), y + side * ny * L * .5 * math.sin(a) + ty * (L * .5 * math.cos(a) + bend))
        col = g[2] if k % 3 else g[3]
        c.path([("M", (x, y)), ("C", (x + (m[0] - x) * .9, y + (m[1] - y) * .9), (m[0] + (e[0] - m[0]) * .3, m[1] + (e[1] - m[1]) * .3), e)],
               fill=None, stroke=g[1], width=.9, capjoin=1)
        c.path([("M", (x, y)), ("C", (x + (m[0] - x) * .9, y + (m[1] - y) * .9), (m[0] + (e[0] - m[0]) * .3, m[1] + (e[1] - m[1]) * .3), e)],
               fill=None, stroke=col, width=.55, capjoin=1)
        if k % 5 == 0: c.circle(e[0], e[1], .22, fill=g[4], stroke=None)

# ------------------------------------------------------------------ candy cane
def candy_cane(c, sp, mv=0, PS=8.0, PP=7.0):
    red = PAL.accent("#d8262c"); pp = R("paper")
    S(c, line_at(sp, 0), pp[0], PS, 0); S(c, line_at(sp, 0), pp[3], PS - .6, 0)
    delta = PS * .9
    with c.clip_path(ribbon(sp, -PS / 2 + .3, PS / 2 - .3)):
        i = -4
        while i * PP - delta < sp.L + PP:
            s_i = i * PP - (mv % PP)
            f = lambda t, s_i=s_i: sp.pt(s_i + delta * t, -PS / 2 + PS * t)
            S(c, fit_curve(f, 0, 1, TOL, .25), red[2], PP * .48, 0); i += 1
    S(c, line_at(sp, PS * .28), red[0], PS * .34, 1, alpha=.28)          # shade
    S(c, line_at(sp, -PS * .22), pp[4], PS * .16, 1, alpha=.7)           # gloss
    S(c, line_at(sp, 0), red[0], .35, 1, alpha=0)
    for sg in (-1, 1): S(c, line_at(sp, sg * (PS / 2 - .1)), red[0], .22, 1, alpha=.45)

# ------------------------------------------------------------------ holly
def holly_leaf(c, ramp, L, W, rot):
    n = 7; top = []; bot = []
    for i in range(n + 1):
        t = i / n; w = W * math.sin(math.pi * t ** .85) * (1.0 if i % 2 == 0 else 1.0)
        spike = 1.0 if i % 2 == 1 else .62
        top.append((L * t, -w * spike)); bot.append((L * t, w * spike))
    pts = top + bot[::-1]
    with c.group(rotate=rot):
        g = grad_v(c, -W, W, [(0, ramp[3]), (.5, ramp[2]), (1, ramp[1])])
        c.polygon(pts, fill=g, stroke=ramp[0], width=.3, capjoin=5)
        c.line(0, 0, L * .94, 0, stroke=ramp[0], width=.3, capjoin=1)
        for t in (.25, .5, .72):
            for sg in (-1, 1): c.line(L * t, 0, L * (t + .12), sg * W * .55, stroke=ramp[1], width=.18, capjoin=1)

def holly(c, sp, mv=0, PS=9.0, PP=24.0, SD=6):
    lf_ = R("leaf"); wd = R("wood"); red = R("brick")
    S(c, line_at(sp, 0), wd[0], 1.1, 1); S(c, line_at(sp, 0), wd[2], .7, 1)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 134, k)
        with frame(c, sp, s):
            for sg in (-1, 1):
                a = sg * (48 + 12 * next(rng))
                with c.group(rotate=a): holly_leaf(c, lf_, PS * 1.05, PS * .3, 0)
            for dx, dy in ((-1.0, .5), (1.0, .5), (0, -.85)):
                r = PS * .13; g = c.radgrad(dx - r * .3, dy - r * .3, r * 1.2, [(0, "#ff8a80"), (.5, "#d02a2a"), (1, "#7a1010")])
                c.circle(dx, dy, r, fill=g, stroke="#5e0c0c", width=.18)
                c.circle(dx - r * .35, dy - r * .35, r * .22, fill="#ffffff", stroke=None, alpha=.8)

# ------------------------------------------------------------------ snowflakes
def snowflake(c, R_, ramp, rot=0.0):
    c.style(dash=(), capjoin=1, fill=None)
    for layer, (col, w) in enumerate(((ramp[0], max(.5, R_ * .13)), (ramp[3], max(.28, R_ * .07)), (ramp[4], max(.15, R_ * .035)))):
        for i in range(6):
            with c.group(rotate=rot + i * 60):
                c.line(0, 0, R_, 0, stroke=col, width=w)
                for f_, l_ in ((.38, .3), (.62, .4), (.82, .24)):
                    for sg in (-1, 1): c.line(R_ * f_, 0, R_ * (f_ + l_ * .6), sg * R_ * l_ * .85, stroke=col, width=w * .85)
                c.line(R_ * .98, 0, R_ * 1.08, 0, stroke=col, width=w * .6)
    c.polygon([(R_ * .14 * math.cos(math.radians(60 * i + rot)), R_ * .14 * math.sin(math.radians(60 * i + rot))) for i in range(6)],
              fill=ramp[4], stroke=ramp[2], width=.18)

def snowflakes(c, sp, mv=0, PS=11.0, PP=18.0, SD=7):
    ice = R("ice")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 135, k); sz = PS * .5 * (1 if k % 2 == 0 else .72)
        with frame(c, sp, s): snowflake(c, sz, [ice[0], ice[1], ice[1], ice[2], ice[3]], 30 * next(rng))

# ------------------------------------------------------------------ icicles
def icicles(c, sp, mv=0, PS=10.0, PP=9.0, SD=8):
    ice = R("ice")
    S(c, line_at(sp, 0), ice[1], 1.6, 0); S(c, line_at(sp, -.3), ice[4], .5, 0, alpha=.8)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 136, k); L = PS * (.45 + .8 * next(rng)); w = PP * (.34 + .1 * next(rng)); lean = (next(rng) - .5) * .8
        with frame(c, sp, s):
            segs = [("M", (-w, 0)), ("C", (-w * .85, L * .45), (-w * .3 + lean, L * .85), (lean, L)), ("C", (w * .3 + lean, L * .85), (w * .85, L * .45), (w, 0)), ("Z",)]
            g = grad_h(c, -w, w, [(0, ice[4]), (.45, ice[3]), (1, ice[1])])
            c.path(segs, fill=g, stroke=ice[0], width=.3, capjoin=5)
            c.path([("M", (-w * .45, .6)), ("C", (-w * .38, L * .4), (-w * .1 + lean * .6, L * .65), (lean * .5 - w * .02, L * .8))], fill=None, stroke="#ffffff", width=.4, capjoin=1, alpha=.9)
            if next(rng) > .62:                                   # drip
                c.path([("M", (lean, L + .9)), ("C", (lean + .5, L + 1.7), (lean + .6, L + 2.2), (lean, L + 2.4)), ("C", (lean - .6, L + 2.2), (lean - .5, L + 1.7), (lean, L + .9))],
                       fill=ice[3], stroke=ice[1], width=.18, capjoin=1)

# ------------------------------------------------------------------ gingerbread
def gingerbread(c, sp, mv=0, PS=6.0, PP=7.0, SD=9):
    g = R("ginger"); w = R("paper")
    tube_sp(c, sp, PS, g, cap=0, layers=7, outline=.3)
    for k, s in units(sp, PP, mv):                                 # icing scallops on both edges and a centre dot
        for sg in (-1, 1):
            S(c, fit_curve(lambda u, s=s, sg=sg: sp.pt(s + u * PP - PP / 2, sg * (PS / 2 - .7) + sg * .0 - sg * 1.2 * math.sin(math.pi * u)), 0, 1, TOL, 1), w[3], .75, 1)
        x, y = sp.pt(s, 0)
        gl = c.radgrad(x - .2, y - .2, .9, [(0, "#ffffff"), (1, w[2])]); c.circle(x, y, .72, fill=gl, stroke=w[0], width=.15)
    S(c, line_at(sp, PS * .26), g[0], PS * .12, 0, alpha=.25)

# ------------------------------------------------------------------ ornaments
def ornaments(c, sp, mv=0, PS=8.0, PP=22.0, SD=10):
    gd = R("gold"); pos = units(sp, PP, mv)
    sag_wire(c, sp, [s for _, s in pos], PP * .12, "#5b616b", .5, "#c3c9d1")
    for k, s in pos:
        cr = PAL.cyc("bulb", k + 1); rng = unit_rng(SD, 138, k); kind = int(next(rng) * 3)
        with frame(c, sp, s):
            hang = PS * .7
            c.line(0, 0, 0, hang, stroke="#8e949e", width=.3, capjoin=1)
            g = grad_h(c, -PS * .22, PS * .22, [(0, gd[3]), (.5, gd[2]), (1, gd[0])])
            c.rect(-PS * .2, hang, PS * .4, PS * .22, .3, fill=g, stroke=gd[0], width=.2)
            c.circle(0, hang - .25, .55, fill=None, stroke=gd[1], width=.28)
            cy = hang + PS * .22 + PS * .5
            glass(c, circle_segs(0, cy, PS * .5), 0, cy, PS * .5, cr, .25)
            if kind == 1:                                          # stripe
                with c.clip_path(circle_segs(0, cy, PS * .5)):
                    c.path([("M", (-PS * .6, cy - PS * .07)), ("C", (-PS * .2, cy + PS * .18), (PS * .2, cy + PS * .18), (PS * .6, cy - PS * .07))], fill=None, stroke=gd[4], width=PS * .1, alpha=.8)
            elif kind == 2:                                        # glitter dots
                for q in range(9):
                    a = next(rng) * 6.28; rr = next(rng) * PS * .38
                    c.circle(rr * math.cos(a), cy + rr * math.sin(a), .22, fill="#ffffff", stroke=None, alpha=.8)
            c.path([("M", (-PS * .32, cy - PS * .06)), ("C", (-PS * .3, cy - PS * .3), (-PS * .1, cy - PS * .4), (PS * .08, cy - PS * .42))], fill=None, stroke="#ffffff", width=PS * .07, capjoin=1, alpha=.85)

# ------------------------------------------------------------------ bunting
def bunting(c, sp, mv=0, PS=13.0, PP=16.0, SD=11):
    pos = units(sp, PP, mv); sup = [s for _, s in pos[::4]]
    seg_pts = [0.0] + [s for s in sup if 0 < s < sp.L] + [sp.L]
    def dfun(s):
        for a, b in zip(seg_pts, seg_pts[1:]):
            if a <= s <= b: u = (s - a) / (b - a); return PS * .22 * 4 * u * (1 - u)
        return 0.0
    for a, b in zip(seg_pts, seg_pts[1:]):
        S(c, fit_curve(lambda s: sp.pt(s, dfun(s)), a, b, TOL, 8.0), "#3b3f48", .6, 1)
    for k, s in pos:
        cr = PAL.cyc("flag", k); d = dfun(s)
        x, y, tx, ty = sp.at(s)
        with c.group(translate=sp.pt(s, d), rotate=math.degrees(math.atan2(ty, tx))):
            w = PS * .52; h = PS * .86
            segs = [("M", (-w / 2, 0)), ("L", (w / 2, 0)), ("C", (w * .38, h * .35), (w * .12, h * .75), (.0, h)), ("C", (-w * .12, h * .75), (-w * .38, h * .35), (-w / 2, 0)), ("Z",)]
            g = c.lingrad(-w / 2, 0, w / 2, h * .7, [(0, cr[3]), (.55, cr[2]), (1, cr[1])])
            c.path(segs, fill=g, stroke=cr[0], width=.26, capjoin=5)
            c.line(-w * .35, h * .08, w * .35, h * .08, stroke=cr[0], width=.3, capjoin=1, alpha=1)        # hem
            c.line(-w * .35, h * .16, w * .35, h * .16, stroke=cr[4], width=.18, capjoin=1, alpha=.0)
            c.path([("M", (-w * .1, h * .2)), ("C", (-w * .05, h * .45), (0, h * .6), (.0, h * .8))], fill=None, stroke=cr[4], width=.25, alpha=.35, capjoin=1)   # fold highlight
            c.path([("M", (-w * .46, .35)), ("L", (w * .46, .35))], fill=None, stroke=cr[4], width=.2, dash=(.7, .5), alpha=.7)                          # stitching

# ------------------------------------------------------------------ balloons
def balloons(c, sp, mv=0, PS=10.0, PP=30.0, SD=12):
    S(c, fit_curve(lambda s: sp.pt(s, 1.0 * math.sin(s / 6.0)), 0, sp.L, TOL, 6.0), "#7a808a", .45, 1)
    for k, s in units(sp, PP, mv):
        cr = PAL.cyc("bulb", k + 2); rng = unit_rng(SD, 140, k); sway = (next(rng) - .5) * 22
        with frame(c, sp, s):
            top = -PS * 1.0; cy = -PS * 1.55
            rot = sway
            with c.group(translate=(0, -PS * .5), rotate=rot):
                w, h = PS * .52, PS * .66
                segs = [("M", (0, 0)), ("C", (-w * .22, -h * .1), (-w * 1.02, -h * .55), (-w * 1.0, -h * 1.05)), ("C", (-w * .98, -h * 1.7), (-w * .35, -h * 2.12), (0, -h * 2.12)),
                        ("C", (w * .35, -h * 2.12), (w * .98, -h * 1.7), (w * 1.0, -h * 1.05)), ("C", (w * 1.02, -h * .55), (w * .22, -h * .1), (0, 0)), ("Z",)]
                shadow = c.radgrad(0, -h * 1.05, h * 1.2, [(0, cr[3]), (.55, cr[2]), (1, cr[1])], fx=-w * .35, fy=-h * 1.45)
                c.path(segs, fill=shadow, stroke=cr[0], width=.3, capjoin=5)
                c.polygon([(0, 0), (-.8, 1.0), (.8, 1.0)], fill=cr[1], stroke=cr[0], width=.2, capjoin=5)       # knot
                c.ellipse(-w * .45, -h * 1.55, w * .15, h * .3, fill="#ffffff", stroke=None, alpha=.7, )
                c.path([("M", (0, 1.0)), ("C", (-1.5, PS * .25), (1.5, PS * .35), (0, PS * .5))], fill=None, stroke="#6b7079", width=.3, capjoin=1)
            c.path([("M", (math.sin(math.radians(rot)) * 0, -PS * .5 + PS * .5)), ("L", (0, 0))], fill=None, stroke="#6b7079", width=.3, capjoin=1)

# ------------------------------------------------------------------ paper chain
def stadium(w, h, r=None):
    r = h / 2 if r is None else r; x = w / 2; y = h / 2
    k = KAPPA * r
    return [("M", (-x + r, -y)), ("L", (x - r, -y)), ("C", (x - r + k, -y), (x, -y + r - k), (x, -y + r)), ("L", (x, y - r)),
            ("C", (x, y - r + k), (x - r + k, y), (x - r, y)), ("L", (-x + r, y)), ("C", (-x + r - k, y), (-x, y - r + k), (-x, y - r)),
            ("L", (-x, -y + r)), ("C", (-x, -y + r - k), (-x + r - k, -y), (-x + r, -y)), ("Z",)]

def paper_chain(c, sp, mv=0, PS=7.0, PP=11.0, SD=13):
    """alternating face-on rings and edge-on links; each edge-on link passes over one neighbour and under the other"""
    items = units(sp, PP, mv); W = PP * 1.8; band = PS * .26
    def ring(k, s):
        cr = PAL.cyc("paper", k)
        with frame(c, sp, s):
            g = grad_v(c, -PS / 2, PS / 2, [(0, cr[3]), (.55, cr[2]), (1, cr[1])])
            c.path(stadium(W, PS) + stadium(W - 2 * band, PS - 2 * band), fill=g, stroke=cr[0], width=.3, capjoin=5, evenodd=True)
            c.path(stadium(W - 2 * band, PS - 2 * band), fill=None, stroke=cr[0], width=.22, capjoin=5, alpha=.8)
            c.line(-W * .3, -PS / 2 + band * .35, W * .3, -PS / 2 + band * .35, stroke=cr[4], width=.25, capjoin=1, alpha=.6)
    def bar(k, s, clip=None):
        cr = PAL.cyc("paper", k)
        with frame(c, sp, s):
            h = PS * .3
            if clip is not None:
                cm = c.clip_rect(*clip)
                cm.__enter__()
            g = grad_v(c, -h / 2, h / 2, [(0, cr[3]), (.5, cr[2]), (1, cr[1])])
            c.path(stadium(W, h, h * .5), fill=g, stroke=cr[0], width=.3, capjoin=5)
            if clip is not None: cm.__exit__(None, None, None)
    for k, s in items:
        if k % 2: bar(k, s)
    for k, s in items:
        if k % 2 == 0: ring(k, s)
    for k, s in items:
        if k % 2: bar(k, s, clip=(-W / 2 - 1, -PS, band * 1.5 + 1, 2 * PS))        # left end of the edge-on link lies over its left neighbour

# ------------------------------------------------------------------ popcorn
def popcorn(c, sp, mv=0, PS=6.0, PP=8.0, SD=14):
    p = R("popcorn"); wd = R("wood")
    S(c, line_at(sp, 0), "#8c8f96", .5, 1)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 142, k)
        with frame(c, sp, s):
            lobes = [(0, 0, .5)]
            for q in range(6):
                a = next(rng) * 6.283; rr = PS * (.18 + .12 * next(rng)); lobes.append((rr * math.cos(a), rr * math.sin(a), .22 + .18 * next(rng)))
            for dx, dy, r in sorted(lobes, key=lambda t: t[1]):
                rr = r * PS * .9
                g = c.radgrad(dx - rr * .3, dy - rr * .3, rr * 1.3, [(0, p[4]), (.6, p[2]), (1, p[1])])
                c.circle(dx, dy, rr, fill=g, stroke=p[0], width=.2)
            if next(rng) > .5: c.ellipse(PS * .1, PS * .05, PS * .1, PS * .07, fill=wd[1], stroke=None, alpha=.8)       # hull fleck

# ------------------------------------------------------------------ pearls
def pearls(c, sp, mv=0, PS=6.8, PP=7.5, SD=15):
    pr = R("pearl")
    S(c, line_at(sp, 0), "#b9a7a0", .35, 1)
    for k, s in units(sp, PP, mv):
        x, y = sp.pt(s, 0); r = PS / 2
        g = c.radgrad(x, y, r * 1.05, [(0, "#ffffff"), (.4, "#f1ebe9"), (.78, "#cdc1c1"), (1, "#9a8c93")], fx=x - r * .32, fy=y - r * .35)
        c.circle(x + .25, y + .3, r, fill="#000000", stroke=None, alpha=.12)                 # contact shadow
        c.circle(x, y, r, fill=g, stroke="#8e8087", width=.22)
        c.ellipse(x - r * .38, y - r * .42, r * .24, r * .14, fill="#ffffff", stroke=None, alpha=.9)
        c.path(circle_segs(x, y, r * .8), fill=None, stroke="#e8c8ff", width=r * .08, alpha=.25)     # iridescence

ART_B = {"christmas_lights": christmas_lights, "bamboo": bamboo, "bricks": bricks, "rope_knots": rope_knots, "tinsel": tinsel,
         "candy_cane": candy_cane, "holly": holly, "snowflakes": snowflakes, "icicles": icicles, "gingerbread": gingerbread,
         "ornaments": ornaments, "bunting": bunting, "balloons": balloons, "paper_chain": paper_chain, "popcorn": popcorn, "pearls": pearls}
