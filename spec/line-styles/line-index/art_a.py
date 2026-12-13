"""Reference recipes, part A: realistic wires, cordage and roads (ADR v02-11 section 6.3).
Every recipe: fn(c, sp, mv=0, **params). Pattern size and spacing are parameters in grid units and never
follow the stroke width. Colours come from material ramps (PAL) so themes and mono mode can swap them."""
import math
from art_core import *

R = PAL.ramp

def S(c, segs, col, w, cap=1, dash=(), off=0.0, alpha=1.0, join=1):
    c.style(dash=dash, capjoin=cap | (join << 2), fill=None, alpha=alpha)
    if dash: c.dash_offset(off)
    c.path(segs, stroke=col, width=w)
    c.style(dash=(), alpha=1.0)

def line_at(sp, d, s0=0.0, s1=None):
    return offset_curve(sp, d, s0, sp.L if s1 is None else s1)

def dash_pieces(c, sp, d, arr, col, w, mv=0.0, cap=0, alpha=1.0, s0=0.0, s1=None):
    """dashes laid by arc length of the spine (not of the offset curve), each a true curve piece"""
    s1 = sp.L if s1 is None else s1
    per = sum(arr); s = s0 - (mv % per); i = 0
    while s < s1:
        for k, ln in enumerate(arr):
            if k % 2 == 0:
                a, b = max(s, s0), min(s + ln, s1)
                if b > a + 1e-6: S(c, offset_curve(sp, d, a, b), col, w, cap, alpha=alpha)
            s += ln

def stroke_pts(c, pts, col, w, cap=1, alpha=1.0):
    S(c, smooth_open(pts) if len(pts) > 2 else poly_segs(pts), col, w, cap, alpha=alpha)

# ------------------------------------------------------------------ wires
def strands(c, sp, n, bundle, pitch, ramp, mv=0.0, tw=None):
    """n helical strands. Back half-turns are painted first, front half-turns last, so the strands pass
    over and under each other. Returns (strand width, amplitude, phase fn) for the twist grooves."""
    sw = bundle / (2.155 if n == 3 else 2.0) if tw is None else tw
    A = (bundle - sw) / 2
    th = lambda s, j: 2 * math.pi * ((s - mv) / pitch + j / n)
    half = pitch / 2
    for front in (False, True):
        for j in range(n):
            # sign changes of cos(theta) at theta = pi/2 + k pi
            k0 = int(math.floor(((0 - mv) / pitch + j / n - .25) * 2)) - 1
            k = k0
            while True:
                sa = ((k + .5) / 2 + 0 - j / n) * pitch + mv + 0   # theta = pi/2 + k*pi -> s
                sa = (( (k * .5 + .25) - j / n) * pitch) + mv
                sb = sa + half
                if sa > sp.L: break
                a, b = max(sa, 0), min(sb, sp.L)
                if b - a > 1e-3:
                    mid = (sa + sb) / 2
                    if (math.cos(th(mid, j)) > 0) == front:
                        tube_sp(c, sp, sw, ramp, a, b, 1, 7, -1.0, d=lambda s, j=j: A * math.sin(th(s, j)))
                k += 1
    return sw, A, th

def copper_solid(c, sp, mv=0, PS=6.0):
    tube_sp(c, sp, PS, R("copper"))

def copper_stranded(c, sp, mv=0, PS=5.2, PP=11.0):
    strands(c, sp, 3, PS, PP, R("copper"), mv)

def steel_wire(c, sp, mv=0, PS=3.6):
    tube_sp(c, sp, PS, R("steel"))

def aluminum_wire(c, sp, mv=0, PS=6.0):
    r = R("alu"); tube_sp(c, sp, PS, r)
    for off in (-.18, .12, .3):                                  # extrusion marks
        S(c, line_at(sp, off * PS, PS * .5, sp.L - PS * .5), r[1], .2, 0, alpha=.35)

def magnet_wire(c, sp, mv=0, PS=5.6):
    r = R("enamel"); cu = R("copper")
    tube_sp(c, sp, PS, r)
    S(c, line_at(sp, PS * .23, PS * .5, sp.L - PS * .5), r[0], PS * .12, 0, alpha=.25)     # enamel thickness shading
    e = min(sp.L, PS * 1.5)                                      # stripped bare end
    tube_sp(c, sp, PS * .8, cu, 0, e, 1, 7)
    S(c, [("M", sp.pt(e, -PS * .42)), ("L", sp.pt(e, PS * .42))], r[0], .35, 0)

def _rib_curve(sp, s_i, delta, w, t0=0.0, t1=1.0):
    f = lambda t: sp.pt(s_i + delta * t, -w / 2 + w * t)
    return fit_curve(f, t0, t1, TOL, .25)

def _rib(c, sp, s_i, delta, w, rw, ramp, t0=0.0, t1=1.0, shade=True):
    segs = _rib_curve(sp, s_i, delta, w, t0, t1)
    S(c, segs, ramp[0], rw + .5, 0)
    S(c, segs, ramp[2], rw, 0)
    f2 = lambda t: sp.pt(s_i + delta * t - rw * .12, -w / 2 + w * t)
    S(c, fit_curve(f2, t0, t1, TOL, .25), ramp[3], rw * .42, 0)
    if shade: S(c, fit_curve(lambda t: sp.pt(s_i + delta * t + rw * .3, -w / 2 + w * t), t0, t1, TOL, .25), ramp[1], rw * .22, 0, alpha=.7)

def steel_cable(c, sp, mv=0, PS=9.0, PP=4.0):
    r = R("steel"); delta = PP * 2.6
    S(c, line_at(sp, 0), r[0], PS, 0)
    with c.clip_path(ribbon(sp, -PS / 2, PS / 2)):
        i0 = int(-delta / PP) - 1
        for i in range(i0, int(sp.L / PP) + 2):
            _rib(c, sp, i * PP - (mv % PP), delta, PS, PP * .8, r)
        S(c, line_at(sp, PS * .27), r[0], PS * .34, 0, alpha=.35)      # core shadow on the unlit side
        S(c, line_at(sp, -PS * .27), r[4], PS * .16, 0, alpha=.4)
    for sg in (-1, 1): S(c, line_at(sp, sg * (PS / 2 - .15)), r[0], .5, 0)

def braided_shield(c, sp, mv=0, PS=10.0, PP=5.0):
    r = R("steel"); delta = PP * 2.2; rw = PP * .62
    S(c, line_at(sp, 0), r[0], PS, 0); S(c, line_at(sp, 0), r[1], PS - 1.0, 0)
    n0, n1 = int(-delta / PP) - 1, int(sp.L / PP) + 2
    half = PP / (4 * delta)
    def over_pieces(i, odd):
        # rib i crosses the opposite set at t_m = .5 + m * PP / (2 delta); redraw where it is the upper strand
        out = []
        for m in range(-40, 41):
            if (m % 2 == 1) == odd:
                t = .5 + m * PP / (2 * delta)
                a, b = max(0, t - half), min(1, t + half)
                if b > a: out.append((a, b))
        return out
    with c.clip_path(ribbon(sp, -PS / 2, PS / 2)):
        for i in range(n0, n1):                                  # set B (one lay), then set A on top
            _rib_b = lambda t, i=i: sp.pt(i * PP - (mv % PP) + delta * (1 - t), -PS / 2 + PS * t)
            segs = fit_curve(_rib_b, 0, 1, TOL, .25)
            S(c, segs, r[0], rw + .5, 0); S(c, segs, r[2], rw, 0)
            S(c, fit_curve(lambda t, i=i: sp.pt(i * PP - (mv % PP) + delta * (1 - t) - rw * .12, -PS / 2 + PS * t), 0, 1, TOL, .25), r[3], rw * .4, 0)
        for i in range(n0, n1): _rib(c, sp, i * PP - (mv % PP), delta, PS, rw, r)
        for i in range(n0, n1):                                  # B ribs back on top at the odd crossings
            for a, b in over_pieces(i, True):
                f = lambda t, i=i: sp.pt(i * PP - (mv % PP) + delta * (1 - t), -PS / 2 + PS * t)
                segs = fit_curve(f, a, b, TOL, .25)
                S(c, segs, r[0], rw + .5, 0); S(c, segs, r[2], rw, 0)
                S(c, fit_curve(lambda t, i=i: sp.pt(i * PP - (mv % PP) + delta * (1 - t) - rw * .12, -PS / 2 + PS * t), a, b, TOL, .25), r[3], rw * .4, 0)
        S(c, line_at(sp, PS * .28), r[0], PS * .3, 0, alpha=.3)
    for sg in (-1, 1): S(c, line_at(sp, sg * (PS / 2 - .15)), r[0], .5, 0)

def _needle(c, a, b, w, ramp):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L * w / 2, dx / L * w / 2
    c.polygon([(a[0] + nx, a[1] + ny), (b[0], b[1]), (a[0] - nx, a[1] - ny)], fill=ramp[2], stroke=ramp[0], width=.25, capjoin=5)
    c.line(a[0] + nx * .35, a[1] + ny * .35, a[0] + dx * .75 + nx * .1, a[1] + dy * .75 + ny * .1, stroke=ramp[4], width=.2, capjoin=1)

def barbed_steel(c, sp, mv=0, PS=13.0, PP=22.0):
    r = R("steel")
    strands(c, sp, 2, 3.2, 10.0, r, mv)
    pos, _ = sp.positions(PP, mv)
    for s in pos:
        x, y, tx, ty = sp.at(s); ang = sp.ang(s)
        with c.group(translate=(x, y), rotate=ang):
            sx = PS * .2
            for sg in (1, -1):                                   # two barb wires crossing, four points
                _needle(c, (-sx * sg * .3, 0), (-sx * sg, -PS / 2), 1.3, r)
                _needle(c, (sx * sg * .3, 0), (sx * sg, PS / 2), 1.3, r)
            c.ellipse(0, 0, 1.5, 2.3, fill=r[2], stroke=r[0], width=.35)     # wrap around the strands
            c.line(-1.0, -1.2, 1.0, 1.2, stroke=r[4], width=.3, capjoin=1)

# ------------------------------------------------------------------ rope (3-ply twisted)
def rope(c, sp, mv=0, PS=4.4, PP=8.0, s0=0.0, s1=None):
    """three strands, each a lay of twisted yarn: shaded tube plus twist grooves across the strand"""
    r = R("rope"); n = 3
    sw = PS / 1.85; A = (PS - sw) / 2
    th = lambda s, j: 2 * math.pi * ((s - mv) / PP + j / n)
    s1 = sp.L if s1 is None else s1
    for front in (False, True):
        for j in range(n):
            k = int(math.floor(((s0 - mv) / PP + j / n - .25) * 2)) - 1
            while True:
                sa = ((k * .5 + .25) - j / n) * PP + mv; sb = sa + PP / 2
                if sa > s1: break
                a, b = max(sa, s0), min(sb, s1)
                if b - a > 1e-3 and (math.cos(th((sa + sb) / 2, j)) > 0) == front:
                    d = lambda s, j=j: A * math.sin(th(s, j))
                    tube_sp(c, sp, sw, r, a, b, 1, 6, -1.0, d=d, outline=max(.25, sw * .1))
                    if front:                                    # twist grooves perpendicular to the yarn direction
                        g = sw * .5; s = a + g * .6
                        while s < b - g * .3:
                            gd = A * 2 * math.pi / PP * math.cos(th(s, j)); nl = math.hypot(gd, 1)
                            ca = d(s); pa = sp.pt(s - sw * .5 * gd / nl * .9, ca - sw * .5 / nl * .9 * 1.0)
                            pb = sp.pt(s + sw * .5 * gd / nl * .9, ca + sw * .5 / nl * .9 * 1.0)
                            S(c, [("M", pa), ("L", pb)], r[0], .26, 0, alpha=.5)
                            s += g
                k += 1

# ------------------------------------------------------------------ roads
def road_core(c, sp, W, fill, casing, cw=.55, cap=0):
    S(c, line_at(sp, 0), casing, W + 2 * cw, cap); S(c, line_at(sp, 0), fill, W, cap)

def edges(c, sp, W, col, inset=.9, w=.5, alpha=1.0, mv=0, dash=None):
    for sg in (-1, 1):
        if dash: dash_pieces(c, sp, sg * (W / 2 - inset), dash, col, w, mv, 0, alpha)
        else: S(c, line_at(sp, sg * (W / 2 - inset)), col, w, 0, alpha=alpha)

def freeway(c, sp, mv=0, GAP=18.0, PP=8.0):
    a = R("asphalt"); r = R("road"); g = R("grass"); y = PAL.accent("#e8b800")
    road_core(c, sp, GAP, a[2], a[0])
    S(c, line_at(sp, 0), g[2], 3.0, 0); S(c, line_at(sp, 0), g[3], 1.2, 0, alpha=.6)           # grass median
    for sg in (-1, 1):
        S(c, line_at(sp, sg * 1.5), y[2], .55, 0)                                         # median edge lines
        S(c, line_at(sp, sg * (GAP / 2 - 1.0)), r[4], .55, 0)                              # shoulder lines
        dash_pieces(c, sp, sg * (1.5 + (GAP / 2 - 2.5) / 2 + .2), (PP, PP * .75), r[4], .55, mv)  # lane divider

def highway(c, sp, mv=0, PS=8.0, PP=6.0, GAP=6.0):
    red = PAL.accent("#c8372d"); r = R("road")
    S(c, line_at(sp, 0), red[0], GAP + 1.2, 0); S(c, line_at(sp, 0), red[2], GAP, 0)
    S(c, line_at(sp, -GAP * .22), red[3], GAP * .22, 0, alpha=.5)
    dash_pieces(c, sp, 0, (PS, PP), r[4], .6, mv)

def two_lane(c, sp, mv=0, GAP=11.0, PS=8.0, PP=6.0):
    a = R("asphalt"); r = R("road"); y = PAL.accent("#e8b800")
    road_core(c, sp, GAP, a[2], a[0]); edges(c, sp, GAP, r[4], .9, .5)
    dash_pieces(c, sp, 0, (PS, PP), y[2], .6, mv)

def double_yellow(c, sp, mv=0, GAP=12.0):
    a = R("asphalt"); r = R("road"); y = PAL.accent("#e8b800")
    road_core(c, sp, GAP, a[2], a[0]); edges(c, sp, GAP, r[4], .9, .5)
    for sg in (-1, 1): S(c, line_at(sp, sg * .6), y[2], .55, 0)

def dirt_road(c, sp, mv=0, GAP=7.0, PP=5.0, SD=9):
    d = R("dirt")
    nl = lambda s: -GAP / 2 + .55 * noise1(SD, 118, s, 9.0); nr = lambda s: GAP / 2 + .55 * noise1(SD + 1, 118, s, 11.0)
    S(c, offset_curve(sp, nl, 0, sp.L), d[1], .7, 0)
    c.path(ribbon(sp, nl, nr), fill=d[2], stroke=None)
    S(c, offset_curve(sp, nl, 0, sp.L), d[0], .5, 0, alpha=.8); S(c, offset_curve(sp, nr, 0, sp.L), d[0], .5, 0, alpha=.8)
    for sg in (-1, 1):                                          # wheel ruts
        S(c, offset_curve(sp, lambda s, sg=sg: sg * GAP * .24 + .25 * noise1(SD + 3 + sg, 118, s, 7.0), 0, sp.L), d[1], .7, 0, alpha=.55)
    pos, _ = sp.positions(PP, mv)
    for k, s in enumerate(pos):                                  # gravel: seeded per unit index, stable under scrolling
        rng = unit_rng(SD, 118, k + int(mv // PP))
        for q in range(3):
            a = (next(rng) - .5) * PP; b = (next(rng) - .5) * (GAP - 1.2); rr = .22 + next(rng) * .3
            x, y = lf(sp, s, a, b)
            c.circle(x, y, rr, fill=d[3] if q == 1 else d[0], stroke=None, alpha=.8)

def unpaved_track(c, sp, mv=0, GAP=8.0, PS=6.0, PP=4.0):
    d = R("dirt")
    S(c, line_at(sp, 0), d[4], GAP, 0, alpha=.55)
    for sg in (-1, 1): dash_pieces(c, sp, sg * GAP / 2, (PS, PP), d[1], .8, mv)

def one_way(c, sp, mv=0, GAP=11.0, PS=7.0, PP=30.0):
    a = R("asphalt"); r = R("road")
    road_core(c, sp, GAP, a[2], a[0]); edges(c, sp, GAP, r[4], .9, .5)
    pos, _ = sp.positions(PP, mv)
    for s in pos:
        with frame(c, sp, s):
            h = PS * .09
            c.polygon([(-PS / 2, -h), (PS * .12, -h), (PS * .12, -PS * .24), (PS / 2, 0), (PS * .12, PS * .24), (PS * .12, h), (-PS / 2, h)],
                      fill=r[4], stroke=None)

def construction(c, sp, mv=0, GAP=11.0, PS=5.0, PP=5.0):
    a = R("asphalt"); r = R("road"); o = PAL.accent("#e8741c")
    road_core(c, sp, GAP, a[2], a[0])
    for sg in (-1, 1):
        S(c, line_at(sp, sg * (GAP / 2 - .8)), r[4], 1.1, 0)
        dash_pieces(c, sp, sg * (GAP / 2 - .8), (PS, PP), o[2], 1.1, mv)
    pos, _ = sp.positions(PP * 7, mv)
    for s in pos:                                                # traffic cones
        with frame(c, sp, s):
            c.rect(-1.2, -1.2, 2.4, 2.4, fill=a[0], stroke=None)
            c.polygon([(-.95, .6), (.95, .6), (.3, -1.6), (-.3, -1.6)], fill=o[2], stroke=o[0], width=.18, capjoin=5)
            c.polygon([(-.72, -.25), (.72, -.25), (.52, -.7), (-.52, -.7)], fill=r[4], stroke=None)

def bridge(c, sp, mv=0, GAP=10.0, PS=5.0):
    a = R("asphalt"); r = R("road"); L = sp.L; s0, s1 = L * .12, L * .88
    for (u0, u1) in ((0, s0), (s1, L)):                         # approach roads
        S(c, offset_curve(sp, 0, u0, u1), a[0], GAP * .7 + 1.1, 0); S(c, offset_curve(sp, 0, u0, u1), a[2], GAP * .7, 0)
    for sg in (-1, 1):                                           # parapets (double casing) and deck
        S(c, offset_curve(sp, sg * (GAP / 2 + .55), s0, s1), a[0], 1.1, 0)
    S(c, offset_curve(sp, 0, s0, s1), r[3], GAP, 0)
    for sg in (-1, 1):
        S(c, offset_curve(sp, sg * (GAP / 2 - .6), s0, s1), a[0], .45, 0)
        k = s0
        while k <= s1:                                           # railing posts
            S(c, [("M", sp.pt(k, sg * (GAP / 2 + 1.0))), ("L", sp.pt(k, sg * (GAP / 2 - .2)))], a[0], .5, 0); k += PS
    dash_pieces(c, sp, 0, (6, 5), r[1], .5, mv, 0, 1.0, s0, s1)
    for u, sgn in ((s0, 1), (s1, -1)):                           # abutments with splayed wing walls
        S(c, [("M", sp.pt(u, -GAP / 2 - 1.4)), ("L", sp.pt(u, GAP / 2 + 1.4))], a[0], 1.6, 0)
        for sg in (-1, 1):
            S(c, [("M", sp.pt(u, sg * (GAP / 2 + 1.4))), ("L", lf_pt(sp, u, -sgn * 3.6, sg * (GAP / 2 + 4.2)))], a[0], 1.0, 0)

def lf_pt(sp, s, a, b): return lf(sp, s, a, b)

def ramp_road(c, sp, mv=0, GAP=7.0, PS=5.0, PP=24.0):
    a = R("asphalt"); r = R("road")
    road_core(c, sp, GAP, a[2], a[0]); edges(c, sp, GAP, r[4], .8, .45)
    pos, _ = sp.positions(PP, mv)
    for s in pos:
        with frame(c, sp, s):
            c.polyline([(-PS * .45, -PS * .55), (PS * .45, 0), (-PS * .45, PS * .55)], stroke=r[4], width=.8, capjoin=5)

def bike_lane(c, sp, mv=0, GAP=5.0, PS=8.0, PP=34.0):
    g = PAL.accent("#2e9a46"); w = R("paper")
    S(c, line_at(sp, 0), g[0], GAP + .9, 0); S(c, line_at(sp, 0), g[2], GAP, 0)
    S(c, line_at(sp, -GAP * .2), g[3], GAP * .3, 0, alpha=.45)
    for sg in (-1, 1): dash_pieces(c, sp, sg * (GAP / 2 - .5), (4, 3), w[4], .45, mv)
    pos, _ = sp.positions(PP, mv)
    for s in pos:
        with frame(c, sp, s):
            k = PS / 8.0; rr = 1.55 * k
            for x0 in (-2.6 * k, 2.6 * k): c.circle(x0, .6 * k, rr, fill=None, stroke=w[4], width=.42)
            c.polyline([(-2.6 * k, .6 * k), (-.7 * k, -.9 * k), (1.4 * k, -.9 * k), (2.6 * k, .6 * k)], stroke=w[4], width=.42, capjoin=5)
            c.polyline([(-.7 * k, -.9 * k), (0, .6 * k), (-2.6 * k, .6 * k)], stroke=w[4], width=.42, capjoin=5)
            c.polyline([(1.4 * k, -.9 * k), (1.8 * k, -1.8 * k), (2.5 * k, -1.8 * k)], stroke=w[4], width=.42, capjoin=5)

def footpath(c, sp, mv=0, GAP=4.4, PS=3.0, PP=3.0):
    d = R("dirt")
    S(c, line_at(sp, 0), d[4], GAP, 0, alpha=.7)
    for sg in (-1, 1): dash_pieces(c, sp, sg * GAP / 2, (PS, PP), d[1], .8, mv)

def road_cased(c, sp, mv=0, GAP=8.0, PP=14.0, PS=8.0):
    p = R("paper"); k = R("dark"); o = PAL.accent("#d9791c")
    S(c, line_at(sp, 0), k[2], GAP + 1.1, 0); S(c, line_at(sp, 0), p[3], GAP, 0)
    dash_pieces(c, sp, 0, (PS, PP), o[2], .7, mv)

def tunnel(c, sp, mv=0, GAP=6.0, PS=6.0, PP=10.0):
    p = R("paper"); k = R("dark")
    S(c, line_at(sp, 0), p[3], GAP, 0, alpha=.8)
    for sg in (-1, 1): dash_pieces(c, sp, sg * GAP / 2, (PS, PP), k[2], .9, mv)

def cartoon_road(c, sp, mv=0, GAP=20.0, PS=12.0, PP=9.0):
    k = R("dark"); r = R("road"); y = PAL.accent("#f2c200")
    S(c, line_at(sp, 1.4), "#000000", GAP + 2.8, 1, alpha=.22)                                # drop shadow
    S(c, line_at(sp, 0), k[0], GAP + 2.8, 1); S(c, line_at(sp, 0), "#505665", GAP, 1)
    S(c, line_at(sp, -GAP * .2), "#ffffff", GAP * .3, 1, alpha=.12)                        # sheen
    for sg in (-1, 1): S(c, line_at(sp, sg * (GAP / 2 - 1.5)), r[4], .9, 0)                     # kerb lines
    dash_pieces(c, sp, 0, (PS, PP), y[2], 1.9, mv, 1)
    dash_pieces(c, sp, -.4, (PS, PP), y[3], .5, mv, 1)

ART_A = {
    "copper_solid": copper_solid, "copper_stranded": copper_stranded, "steel_wire": steel_wire, "steel_cable": steel_cable,
    "braided_shield": braided_shield, "magnet_wire": magnet_wire, "aluminum_wire": aluminum_wire, "barbed_steel": barbed_steel,
    "freeway": freeway, "highway": highway, "two_lane": two_lane, "double_yellow": double_yellow, "dirt_road": dirt_road,
    "unpaved_track": unpaved_track, "one_way": one_way, "construction": construction, "bridge": bridge, "ramp": ramp_road,
    "bike_lane": bike_lane, "footpath": footpath, "cartoon_road": cartoon_road, "road_cased": road_cased, "tunnel": tunnel,
    "rope": rope,
}
