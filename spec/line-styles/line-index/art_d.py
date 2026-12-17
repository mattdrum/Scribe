"""Reference recipes, part D: fences, trees and shrubs, coins and treasure, and more novelty kinds (ids 168 to 197).
Every recipe: fn(c, sp, mv=0, **params). PS = pattern size, PP = spacing, GAP/WD = kind-specific; WIDTH never changes pattern size.
Units stand on the line (up = -y in the unit frame), are placed by arc length with the curve tangent, and use layered
shading (shadow, base, shade, highlight, outline, specular) with palette-slot ramps. Seeded variation: unit_rng(SD, kind, k)."""
import math
from art_core import *
from art_core import _ramp_color
from art_a import S, line_at, dash_pieces
from art_b import units, grad_v, grad_h, draw_leaf, leaf_segs, glass, stadium, sag_wire

R = PAL.ramp
_tube_sp = tube_sp
def tube_sp(c, sp, w, ramp, s0=0.0, s1=None, *a, **k):
    s0 = max(0.0, s0); s1 = sp.L if s1 is None else min(sp.L, s1)
    if s1 - s0 < .05: return
    return _tube_sp(c, sp, w, ramp, s0, s1, *a, **k)
RAMPS.setdefault("silver", ("#4d565f", "#8a949e", "#c3cad1", "#e8ecef", "#ffffff"))
RAMPS.setdefault("cactus", ("#1f4a32", "#2f6b46", "#46905b", "#78b985", "#c4e6c6"))
RAMPS.setdefault("bark", ("#3a2514", "#5d3d22", "#7d5632", "#a37a4c", "#cba579"))
RAMPS.setdefault("cloud", ("#8aa0b8", "#bccbdd", "#e6eef7", "#f8fbff", "#ffffff"))
RAMPS.setdefault("sea", ("#0e3b5c", "#1c6a94", "#2f94c0", "#6cc3e3", "#d6f3fb"))
RAMPS.setdefault("bill", ("#2a4a2c", "#4d7a4f", "#86ad7e", "#bcd5ae", "#e9f2dc"))
CYCLES.update({
    "autumn": ["#c8321e", "#e8821c", "#e0b422", "#9a5a22", "#b83a1e"],
    "gem": ["#d0203c", "#2a5fd6", "#1f9a5a", "#8a3fc0", "#f0b020", "#cfe6f5"],
    "candy": ["#e0302a", "#2a8fd6", "#f2c200", "#2e9e44", "#e0568f"],
    "fletch": ["#d02a2a", "#2a6fd6", "#f2c200", "#2e9e44"],
    "feather": ["#f4efe6", "#a8744a", "#3d87c4", "#c43a3a", "#4a4a52"],
    "shell": ["#f2b8b0", "#f0e2c6", "#f29a52", "#d9b7e0"],
})
COIN = ["gold", "silver", "copper"]

def ground(c, sp, col="#3a2a18", w=.5, alpha=.5): S(c, line_at(sp, 0), col, w, 1, alpha=alpha)
def vg(c, y0, y1, r): return grad_v(c, y0, y1, [(0, r[3]), (.5, r[2]), (1, r[1])])
def hg(c, x0, x1, r): return grad_h(c, x0, x1, [(0, r[3]), (.45, r[2]), (1, r[1])])
def shadow(c, x, y, rx, ry, a=.25): c.ellipse(x, y, rx, ry, fill=c.radgrad(x, y, rx, [(0, "#000000"), (1, "#00000000")]) if False else "#000000", stroke=None, alpha=a)
def rr(c, x, y, w, h, r, fill, stroke, sw=.3): c.path(rrect_segs(x, y, w, h, r), fill=fill, stroke=stroke, width=sw, capjoin=5)
def blob(c, x, y, r, rp, sw=None): gloss_sphere(c, x, y, r, rp, True, False)
def ang(p, q): return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
def tone(base, rng, amt=.25): return mix(base, "#ffffff" if rng > .5 else "#000000", abs(rng - .5) * amt * 2)

# ------------------------------------------------------------------ fences
def _post(c, x, h, w, rp, cap="flat", base=.05):
    g = hg(c, x - w / 2, x + w / 2, rp)
    if cap == "point":
        c.path([("M", (x - w / 2, base * h)), ("L", (x - w / 2, -h + w * .5)), ("L", (x, -h)), ("L", (x + w / 2, -h + w * .5)), ("L", (x + w / 2, base * h)), ("Z",)], fill=g, stroke=rp[0], width=.3, capjoin=5)
    elif cap == "round":
        c.path([("M", (x - w / 2, base * h)), ("L", (x - w / 2, -h + w * .45)), ("C", (x - w / 2, -h - w * .1), (x + w / 2, -h - w * .1), (x + w / 2, -h + w * .45)), ("L", (x + w / 2, base * h)), ("Z",)], fill=g, stroke=rp[0], width=.3, capjoin=5)
    else:
        rr(c, x - w / 2, -h, w, h * (1 + base), .2, g, rp[0], .3)
        c.line(x - w * .12, -h + .3, x - w * .12, -.3, stroke=rp[4], width=.25, alpha=.45, capjoin=1)

def split_rail(c, sp, mv=0, PS=14.0, PP=24.0, SD=40):
    w = R("wood"); pos = units(sp, PP, mv); rw = PS * .14
    for k, s in pos:                                              # upper rail runs behind the posts
        rng = unit_rng(SD, 168, k)
        tube_sp(c, sp, rw, w, s - PP * .05, s + PP * 1.05, 0, 6, -1.0, d=-PS * .72)
    for k, s in pos:
        with frame(c, sp, s): _post(c, 0, PS, PS * .2, w, "round")
    for k, s in pos:                                              # lower rail passes in front
        tube_sp(c, sp, rw, w, s - PP * .05, s + PP * 1.05, 0, 6, -1.0, d=-PS * .3)
        with frame(c, sp, s + PP): c.ellipse(0, -PS * .3, rw * .25, rw * .5, fill=w[1], stroke=w[0], width=.2)
    ground(c, sp)

def post_rail(c, sp, mv=0, PS=14.0, PP=30.0, SD=41):
    w = R("wood"); pp = R("paper")
    for k, s in units(sp, PP, mv):
        with frame(c, sp, s):
            _post(c, 0, PS, PS * .17, w, "flat")
            c.path([("M", (-PS * .1, -PS)), ("L", (0, -PS - PS * .08)), ("L", (PS * .1, -PS)), ("Z",)], fill=w[3], stroke=w[0], width=.25, capjoin=5)
    for d in (-PS * .88, -PS * .6, -PS * .32): tube_sp(c, sp, PS * .13, pp, 0, None, 0, 6, -1.0, outline=.4, d=d)
    ground(c, sp)

def chain_link(c, sp, mv=0, PS=14.0, PP=36.0, SD=42):
    st = R("steel"); H = PS; m = H / 3.6
    c.path(ribbon(sp, -H, 0), fill=st[3], stroke=None, alpha=.10)
    with c.clip_path(ribbon(sp, -H, 0)):
        for dirn in (1, -1):
            i = -int(H / m) - 2
            while i * m - (mv % m) < sp.L + H:
                s0 = i * m - (mv % m) + (H if dirn < 0 else 0)
                f = lambda t, s0=s0, dirn=dirn: sp.pt(s0 + dirn * H * t, -H * t)
                segs = fit_curve(f, 0, 1, TOL, .25)
                S(c, segs, st[1], .62, 1); S(c, segs, st[3], .3, 1, alpha=.9); i += 1
    tube_sp(c, sp, H * .09, st, 0, None, 1, 6, -1.0, d=-H)
    for k, s in units(sp, PP, mv):
        with frame(c, sp, s):
            _post(c, 0, H + 1.2, H * .11, st, "round")
            blob(c, 0, -H - 1.0, H * .075, st)

def wrought_iron(c, sp, mv=0, PS=16.0, PP=5.0, SD=43):
    dk = R("dark"); gd = R("gold")
    for d in (-PS * .14, -PS * .74): tube_sp(c, sp, PS * .055, dk, 0, None, 1, 6, -1.0, d=d)
    pos = units(sp, PP, mv)
    for k, s in pos:
        if k % 3 == 1:                                         # scroll ring between bars
            with frame(c, sp, s + PP / 2):
                for rad, col, w in ((PS * .15, dk[0], PS * .05), (PS * .15, dk[3], PS * .03)):
                    c.circle(0, -PS * .44, rad, fill=None, stroke=col, width=w)
                c.circle(0, -PS * .44, PS * .045, fill=dk[3], stroke=dk[0], width=.15)
    for k, s in pos:
        with frame(c, sp, s):
            post = k % 6 == 0; h = PS if post else PS * .86; w = PS * (.1 if post else .045)
            rr(c, -w / 2, -h, w, h + 1, w / 2, hg(c, -w / 2, w / 2, dk), dk[0], .2)
            if post: blob(c, 0, -h - PS * .07, PS * .08, gd)
            else:
                c.path([("M", (0, -h - PS * .16)), ("C", (PS * .06, -h - PS * .06), (PS * .05, -h), (0, -h + .2)), ("C", (-PS * .05, -h), (-PS * .06, -h - PS * .06), (0, -h - PS * .16)), ("Z",)], fill=hg(c, -PS * .05, PS * .05, dk), stroke=dk[0], width=.2, capjoin=5)
    ground(c, sp, "#1c1c1c")

def stone_wall(c, sp, mv=0, PS=14.0, PP=9.0, SD=44):
    st = R("stone"); rows = max(2, int(round(PS / 5.0))); rh = PS / rows
    c.path(ribbon(sp, -PS, 0), fill=st[0], stroke=None)
    with c.clip_path(ribbon(sp, -PS - .8, .6)):
        for r in range(rows):
            rng = unit_rng(SD, 172, r); s = -PP * next(rng) - (mv % PP); n = 0
            while s < sp.L + PP:
                rg = unit_rng(SD, 172, 1000 + r * 400 + n + int(mv // PP) * 0)
                l = PP * (.62 + .7 * next(rg)); h = rh * (.84 + .14 * next(rg)); y1 = -r * rh - (rh - h) * .5; y0 = y1 - h
                gap = .45; a, b = s + gap, s + l - gap
                pts = []
                for q, (u, v) in enumerate(((0, .12), (.5, 0), (1, .1), (1.03, .5), (1, .92), (.5, 1.02), (0, .9), (-.03, .5))):
                    j = (next(rg) - .5) * .12
                    pts.append(sp.pt(a + (b - a) * (u + j), y0 + h * (v + j)))
                base = tone(st[2], next(rg), .45); top = sp.pt((a + b) / 2, y0); bot = sp.pt((a + b) / 2, y1)
                gr = c.lingrad(top[0], top[1], bot[0], bot[1], [(0, mix(base, st[4], .35)), (.55, base), (1, mix(base, st[0], .4))])
                c.path(smooth_closed(pts), fill=gr, stroke=st[0], width=.35, capjoin=5)
                x0, y0p = sp.pt(a + (b - a) * .2, y0 + h * .2); x1, y1p = sp.pt(a + (b - a) * .55, y0 + h * .12)
                c.path([("M", (x0, y0p)), ("L", (x1, y1p))], fill=None, stroke=st[4], width=.35, alpha=.6, capjoin=1)
                s += l; n += 1
    for sg, col, w in ((-PS, st[1], .5), (0, st[0], .6)): S(c, line_at(sp, sg), col, w, 0, alpha=.5)

def hedge(c, sp, mv=0, PS=10.0, PP=3.0, SD=45):
    g = R("leaf"); n0 = int(mv // PP)
    c.path(ribbon(sp, -PS + 1.2, 0), fill=g[0], stroke=None)
    for pas, (col, rad, dy) in enumerate(((g[0], 1.0, 0), (g[1], .85, -.15), (g[2], .7, -.28), (g[3], .45, -.5))):
        for k, s in units(sp, PP, mv):
            rng = unit_rng(SD, 173, k * 4 + pas); m = 2 if pas == 3 else 3
            for q in range(m):
                d = -(PS * .1 + next(rng) * (PS - PS * .1 - PP)) - PP * .5 + (0 if pas < 3 else -PP * .2)
                d = max(-PS + PP * .55, min(-PP * .5, d))
                r = PP * (.5 + .4 * next(rng)) * rad * 1.3
                x, y = sp.pt(s + (next(rng) - .5) * PP, d + dy * PP * 1.2)
                c.circle(x, y, r, fill=col, stroke=(g[0] if pas == 0 else None), width=.2, alpha=1.0)
    for k, s in units(sp, PP * 3.4, mv):                     # a few pale leaf glints
        rng = unit_rng(SD, 1730, k); x, y = sp.pt(s, -PS * (.3 + .6 * next(rng))); c.ellipse(x, y, .45, .25, fill=g[4], stroke=None, alpha=.55)
    S(c, line_at(sp, 0), g[0], .5, 1, alpha=.6)

def electric_fence(c, sp, mv=0, PS=14.0, PP=30.0, SD=46):
    st = R("steel"); pos = units(sp, PP, mv); hs = (.34, .62, .9)
    ss = [s for _, s in pos]
    for hh in hs:
        pts = [-PP] + ss + [sp.L + PP]
        for a, b in zip(pts, pts[1:]):
            a2, b2 = max(a, 0.0), min(b, sp.L)
            if b2 - a2 < .1: continue
            f = lambda s, a=a, b=b, hh=hh: sp.pt(s, -PS * hh + PS * .035 * 4 * ((s - a) / (b - a)) * (1 - (s - a) / (b - a)))
            segs = fit_curve(f, a2, b2, TOL, 6.0); S(c, segs, st[0], .75, 1); S(c, segs, st[2], .45, 1); S(c, segs, st[4], .18, 1, alpha=.9)
    for k, s in pos:
        with frame(c, sp, s):
            c.path(rrect_segs(-PS * .035, -PS - 1, PS * .07, PS + 1.5, .15), fill=hg(c, -PS * .035, PS * .035, st), stroke=st[0], width=.25)
            for hh in hs: rr(c, -PS * .06, -PS * hh - PS * .05, PS * .12, PS * .1, PS * .04, "#f5c518", "#8a6a00", .22)
            if k % 2 == 0:
                x0, y0 = 0, -PS * 1.08
                rr(c, x0 - PS * .2, y0 - PS * .24, PS * .4, PS * .24, PS * .04, "#ffd21f", "#1b1f2a", .3)
                c.polygon([(x0 + PS * .02, y0 - PS * .22), (x0 - PS * .07, y0 - PS * .09), (x0 - PS * .01, y0 - PS * .09), (x0 - PS * .04, y0 - PS * .02), (x0 + PS * .07, y0 - PS * .14), (x0 + PS * .01, y0 - PS * .14)], fill="#1b1f2a", stroke=None)
            if k % 3 == 0:                                         # a spark between wire and post
                c.polyline([(PS * .1, -PS * .62), (PS * .2, -PS * .56), (PS * .17, -PS * .66), (PS * .3, -PS * .6)], stroke="#bfe6ff", width=.45, capjoin=1)
                c.circle(PS * .2, -PS * .61, PS * .09, fill=c.radgrad(PS * .2, -PS * .61, PS * .09, [(0, "#ffffffcc"), (1, "#7fc8ff00")]), stroke=None)
    ground(c, sp)

def privacy_fence(c, sp, mv=0, PS=14.0, PP=4.6, SD=47):
    w = R("wood")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 175, k); h = PS * (1 + (next(rng) - .5) * .04); bw = PP - .3
        base = tone(w[2], next(rng), .3)
        rp = (mix(base, "#000000", .55), mix(base, "#000000", .25), base, mix(base, "#ffffff", .3), mix(base, "#ffffff", .6))
        with frame(c, sp, s):
            rr(c, -bw / 2, -h, bw, h + .8, .15, hg(c, -bw / 2, bw / 2, rp), rp[0], .22)
            for gx in (-.22, .15): c.line(bw * gx, -h + .8, bw * gx + (next(rng) - .5) * .3, -1, stroke=rp[1], width=.16, alpha=.6, capjoin=1)
            for hh in (.2, .8): c.circle(bw * .26, -h * hh, .17, fill=rp[0], stroke=None, alpha=.8)
            c.line(-bw / 2 + .2, -h + .2, bw / 2 - .2, -h + .2, stroke=rp[4], width=.18, alpha=.6, capjoin=1)
    tube_sp(c, sp, PS * .1, w, 0, None, 0, 6, -1.0, d=-PS - PS * .02)
    ground(c, sp)

def lattice(c, sp, mv=0, PS=12.0, PP=5.0, SD=48):
    pp = R("paper"); H = PS
    c.path(ribbon(sp, -H, 0), fill="#00000010", stroke=None)
    with c.clip_path(ribbon(sp, -H + .5, -.5)):
        for dirn in (1, -1):
            i = -int(H / PP) - 2
            while i * PP - (mv % PP) < sp.L + H:
                s0 = i * PP - (mv % PP) + (H if dirn < 0 else 0)
                f = lambda t, s0=s0, dirn=dirn: sp.pt(s0 + dirn * H * t, -H * t)
                segs = fit_curve(f, 0, 1, TOL, .25)
                S(c, segs, "#00000050", 2.0, 0, alpha=1.0) if dirn < 0 else None
                S(c, segs, "#6f6a60", 1.7, 0); S(c, segs, pp[2], 1.25, 0); S(c, segs, pp[4], .4, 0, alpha=.9); i += 1
    for d in (-H, -.6): tube_sp(c, sp, 1.2, pp, 0, None, 0, 5, -1.0, d=d)


# ------------------------------------------------------------------ trees and shrubs
def _canopy(c, cx, cy, r, base, rng_v, n=5, spread=.55):
    rp = ramp_from(base)
    pts = []
    for q in range(n):
        a = rng_v() * 6.283; rr_ = r * spread * rng_v()
        pts.append((cx + math.cos(a) * rr_ * 1.2, cy + math.sin(a) * rr_ * .7 - r * .05 * q, r * (.55 + .3 * rng_v())))
    pts.sort(key=lambda p: -p[1])
    for x, y, rad in pts:                                           # shade pass, then body, then light
        c.circle(x + rad * .08, y + rad * .1, rad, fill=rp[1], stroke=None)
    for x, y, rad in pts:
        g = c.radgrad(x, y, rad, [(0, rp[3]), (.6, rp[2]), (1, rp[1])], fx=x - rad * .35, fy=y - rad * .4)
        c.circle(x, y, rad * .96, fill=g, stroke=rp[0], width=.25)
    for x, y, rad in pts:
        for q in range(3):
            a = rng_v() * 6.283; d = rad * .5 * rng_v()
            c.ellipse(x - rad * .25 + math.cos(a) * d, y - rad * .3 + math.sin(a) * d * .6, rad * .16, rad * .09, fill=rp[4], stroke=None, alpha=.45)

def deciduous_row(c, sp, mv=0, PS=22.0, PP=24.0, SD=50):
    bk = R("bark")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 177, k); rv = lambda: next(rng); H = PS * (.85 + .3 * rv()); lean = (rv() - .5) * .08 * H
        with frame(c, sp, s):
            shadow(c, 0, .5, H * .3, H * .045)
            tw = H * .07
            c.path([("M", (-tw, 0)), ("C", (-tw * .8, -H * .2), (-tw * .55 + lean, -H * .4), (-tw * .45 + lean, -H * .6)), ("L", (tw * .45 + lean, -H * .6)),
                    ("C", (tw * .55 + lean, -H * .4), (tw * .8, -H * .2), (tw, 0)), ("Z",)], fill=hg(c, -tw, tw, bk), stroke=bk[0], width=.3, capjoin=5)
            for sg in (-1, 1): S(c, [("M", (lean + sg * tw * .3, -H * .45)), ("C", (lean + sg * H * .1, -H * .55), (lean + sg * H * .14, -H * .62), (lean + sg * H * .2, -H * .72))], bk[1], tw * .45, 1)
            hue = mix("#3f9a45", "#8aa83a" if rv() > .5 else "#2f8a5a", rv() * .6)
            _canopy(c, lean, -H * .72, H * .36, hue, rv, 6, .62)
    ground(c, sp)

def conifer_row(c, sp, mv=0, PS=22.0, PP=18.0, SD=51):
    gr = R("green"); bk = R("bark")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 178, k); H = PS * (.82 + .3 * next(rng)); tiers = 4 + int(next(rng) * 2); wmax = H * .3
        with frame(c, sp, s):
            shadow(c, 0, .4, wmax, H * .04)
            rr(c, -H * .035, -H * .16, H * .07, H * .17, .2, hg(c, -H * .035, H * .035, bk), bk[0], .25)
            for t in range(tiers):                                  # bottom tier first
                f0 = t / tiers; yb = -H * (.1 + .8 * f0 * .62); ya = yb - H * (.9 / tiers) * 1.55; w = wmax * (1 - f0 * .72)
                base = mix(gr[2], gr[3], f0 * .4)
                g = c.lingrad(-w, 0, w, 0, [(0, mix(base, "#ffffff", .3)), (.5, base), (1, mix(base, "#000000", .38))])
                c.path([("M", (0, ya)), ("C", (-w * .35, ya + (yb - ya) * .45), (-w * .85, yb - (yb - ya) * .1), (-w, yb)), ("C", (-w * .6, yb + w * .12), (-w * .25, yb - w * .05), (0, yb + w * .1)),
                        ("C", (w * .25, yb - w * .05), (w * .6, yb + w * .12), (w, yb)), ("C", (w * .85, yb - (yb - ya) * .1), (w * .35, ya + (yb - ya) * .45), (0, ya)), ("Z",)], fill=g, stroke=gr[0], width=.28, capjoin=5)
                for q in range(2): c.polyline([(-w * (.2 + .25 * q), yb - (yb - ya) * (.25 + .2 * q)), (-w * (.5 + .1 * q), yb - (yb - ya) * (.1 + .08 * q))], stroke=gr[4], width=.25, alpha=.35, capjoin=1)
    ground(c, sp)

def palm_row(c, sp, mv=0, PS=24.0, PP=26.0, SD=52):
    bk = R("rope"); lf = R("leaf")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 179, k); rv = lambda: next(rng); H = PS * (.85 + .3 * rv()); lean = (rv() - .5) * H * .5
        with frame(c, sp, s):
            shadow(c, lean * .3, .4, H * .24, H * .035)
            P = lambda t: (lean * t * t, -H * .72 * t); W = lambda t: H * .055 * (1 - .35 * t)
            L_, Rr = [], []
            for i in range(21):
                t = i / 20; x, y = P(t); dx, dy = lean * 2 * t, -H * .72; l = math.hypot(dx, dy); nx, ny = -dy / l, dx / l
                L_.append((x + nx * W(t), y + ny * W(t))); Rr.append((x - nx * W(t), y - ny * W(t)))
            segs = smooth_open(L_) + [("L", Rr[-1])] + reverse_segs(smooth_open(Rr))[1:] + [("Z",)]
            c.path(segs, fill=hg(c, -H * .06, H * .06, bk), stroke=bk[0], width=.3, capjoin=5)
            for i in range(1, 12):
                t = i / 12; x, y = P(t); w = W(t); c.path([("M", (x - w, y + .1)), ("Q" if False else "C", (x - w * .4, y + w * .35), (x + w * .4, y + w * .35), (x + w, y + .1))], fill=None, stroke=bk[0], width=.25, alpha=.55, capjoin=1)
            cx, cy = P(1.0)
            for q in range(3): blob(c, cx + (q - 1) * H * .035, cy + H * .035, H * .03, R("dirt"))
            n = 8
            for q in range(n):
                a = math.radians(-170 + 160 * q / (n - 1) + (rv() - .5) * 12); Lf = H * (.34 + .08 * rv())
                ex, ey = cx + math.cos(a) * Lf, cy + math.sin(a) * Lf * .55 + Lf * .35 * abs(math.cos(a))
                mx, my = cx + math.cos(a) * Lf * .55, cy + math.sin(a) * Lf * .9 - Lf * .12
                rib = lambda t: ((1 - t) ** 2 * cx + 2 * (1 - t) * t * mx + t * t * ex, (1 - t) ** 2 * cy + 2 * (1 - t) * t * my + t * t * ey)
                for i in range(1, 15):
                    t = i / 15; x, y = rib(t); x2, y2 = rib(t + .02); dx, dy = x2 - x, y2 - y; l = math.hypot(dx, dy) or 1; nx, ny = -dy / l, dx / l
                    ll = Lf * .2 * (1 - t * .7)
                    for sg in (-1, 1): c.path([("M", (x, y)), ("C", (x + nx * sg * ll * .5 + dx / l * ll * .3, y + ny * sg * ll * .5 + dy / l * ll * .3 + ll * .15), (x + nx * sg * ll * .9 + dx / l * ll * .6, y + ny * sg * ll * .9 + dy / l * ll * .6 + ll * .4), (x + nx * sg * ll + dx / l * ll * .7, y + ny * sg * ll + dy / l * ll * .7 + ll * .6))], fill=None, stroke=lf[2] if (i + q) % 2 else lf[1], width=.5, capjoin=1)
                c.path([("M", (cx, cy)), ("Q" if False else "C", ((cx + mx) / 2, (cy + my) / 2), (mx, my), (ex, ey))], fill=None, stroke=lf[0], width=.45, capjoin=1)
    ground(c, sp)

def round_shrubs(c, sp, mv=0, PS=9.0, PP=12.0, SD=53):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 180, k); rv = lambda: next(rng); r = PS * (.45 + .1 * rv())
        with frame(c, sp, s):
            shadow(c, 0, .3, r * 1.1, r * .12)
            base = mix("#3f9a45", "#6aa83f" if rv() > .5 else "#2a7a50", rv() * .7)
            _canopy(c, 0, -r * .85, r * 1.25, base, rv, 5, .75)
            if k % 3 == 0:
                for q in range(5):
                    x, y = (rv() - .5) * r * 1.5, -r * (.6 + rv() * .9); gloss_sphere(c, x, y, r * .11, R("brick") if False else ramp_from("#d8262c"), True, True)
            elif k % 3 == 1:
                for q in range(4):
                    x, y = (rv() - .5) * r * 1.5, -r * (.6 + rv() * .9)
                    for p in range(5):
                        a = p * 1.2566; c.ellipse(x + math.cos(a) * r * .1, y + math.sin(a) * r * .1, r * .07, r * .07, fill="#fff6f0", stroke="#d8b0b0", width=.12)
                    c.circle(x, y, r * .05, fill="#f2c200", stroke=None)
    ground(c, sp)

def grass_tufts(c, sp, mv=0, PS=8.0, PP=6.0, SD=54):
    gr = R("grass")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 181, k); n = 6 + int(next(rng) * 4)
        with frame(c, sp, s):
            blades = sorted(((next(rng) - .5) * PP * .9, PS * (.45 + .6 * next(rng)), (next(rng) - .5) * PS * .6, next(rng)) for _ in range(n))
            for q, (xb, h, lean, t) in enumerate(sorted(blades, key=lambda b: abs(b[0]))[::-1]):
                w = PS * .055 + .15; tip = (xb + lean, -h)
                g = grad_v(c, -h, 0, [(0, gr[3] if t > .5 else gr[2]), (1, gr[0] if t > .5 else gr[1])])
                c.path([("M", (xb - w, .2)), ("C", (xb - w * .7, -h * .4), (xb + lean * .4, -h * .75), tip), ("C", (xb + lean * .6 + w * .4, -h * .7), (xb + w * .7, -h * .35), (xb + w, .2)), ("Z",)], fill=g, stroke=gr[0], width=.15, capjoin=5)
                c.path([("M", (xb, 0)), ("C", (xb + lean * .1, -h * .4), (xb + lean * .4, -h * .75), tip)], fill=None, stroke=gr[4], width=.12, alpha=.5, capjoin=1)
    ground(c, sp, "#3a5a28")

def cactus_row(c, sp, mv=0, PS=20.0, PP=28.0, SD=55):
    cp = R("cactus")
    def trunk(c, segs, w): tube(c, segs, w, cp, 1, 7)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 182, k); rv = lambda: next(rng); H = PS * (.8 + .35 * rv())
        with frame(c, sp, s):
            shadow(c, 0, .4, H * .22, H * .035)
            if k % 3 == 2:                                          # prickly pear
                pads = [(0, -H * .22, H * .2, H * .16, 0), (-H * .16, -H * .5, H * .16, H * .12, -.4), (H * .17, -H * .46, H * .15, H * .12, .5), (-H * .02, -H * .7, H * .13, H * .1, .1)]
                for x, y, rx, ry, rot in pads:
                    with c.group(translate=(x, y), rotate=math.degrees(rot)):
                        g = c.radgrad(0, 0, rx, [(0, cp[3]), (.6, cp[2]), (1, cp[1])], fx=-rx * .3, fy=-ry * .4)
                        c.ellipse(0, 0, rx, ry, fill=g, stroke=cp[0], width=.3)
                        for q in range(7):
                            px, py = (rv() - .5) * rx * 1.5, (rv() - .5) * ry * 1.4; c.line(px, py, px + .5, py - .5, stroke="#f4f0d0", width=.18, capjoin=1)
                for x, y in ((-H * .16, -H * .62), (H * .17, -H * .57)): gloss_sphere(c, x, y, H * .035, ramp_from("#d63a6a"), True, True)
            else:
                tw = H * .2; top = -H * .92
                trunk(c, [("M", (0, 0)), ("L", (0, top + tw * .5))], tw)
                for ax, ay, ln in ((-1, -H * .38, H * .27), (1, -H * .55, H * .22)) if k % 2 == 0 else ((1, -H * .36, H * .26), (-1, -H * .52, H * .2)):
                    aw = tw * .58
                    trunk(c, [("M", (ax * tw * .3, ay)), ("C", (ax * ln * .8, ay + 1), (ax * ln, ay - 1), (ax * ln, ay - ln * 1.1))], aw)
                for q in (-.28, 0, .28):
                    S(c, [("M", (q * tw, -1)), ("L", (q * tw * .9, top + tw * .5))], cp[1], .3, 1, alpha=.7)
                    S(c, [("M", (q * tw, -1)), ("L", (q * tw * .9, top + tw * .5))], "#f4f0d0", .35, 0, dash=(.25, 1.6), alpha=.9)
                if rv() > .4: gloss_sphere(c, 0, top - H * .01, H * .035, ramp_from("#f0b020"), True, True)
    ground(c, sp, "#8a6a3c")


# ------------------------------------------------------------------ coins and treasure
def _coin_face(c, x, y, r, rp, sq=1.0, emb=True):
    with c.group(translate=(x, y), scale=(sq, 1.0)):
        c.circle(.35, .5, r, fill="#000000", stroke=None, alpha=.22)
        g = c.radgrad(0, 0, r * 1.1, [(0, rp[3]), (.55, rp[2]), (1, rp[1])], fx=-r * .35, fy=-r * .4)
        c.circle(0, 0, r, fill=g, stroke=rp[0], width=max(.25, r * .08))
        for q in range(28):
            a = q * 6.2832 / 28; c.line(math.cos(a) * r * .9, math.sin(a) * r * .9, math.cos(a) * r * .97, math.sin(a) * r * .97, stroke=rp[1], width=.18, alpha=.6, capjoin=1)
        c.circle(0, 0, r * .78, fill=None, stroke=rp[4], width=max(.18, r * .05), alpha=.5)
        c.circle(0, .12, r * .74, fill=None, stroke=rp[0], width=max(.15, r * .035), alpha=.5)
        if emb:
            pts = [(math.cos(-1.5708 + i * 1.2566 * 2) * r * .46, math.sin(-1.5708 + i * 1.2566 * 2) * r * .46) for i in range(5)]
            c.polygon([(px + r * .04, py + r * .05) for px, py in pts], fill=rp[0], stroke=None, alpha=.45)
            c.polygon(pts, fill=rp[3], stroke=rp[1], width=max(.12, r * .03), capjoin=5)
        c.path([("M", (-r * .6, -r * .5)), ("C", (-r * .35, -r * .82), (r * .2, -r * .88), (r * .55, -r * .62))], fill=None, stroke=rp[4], width=max(.2, r * .07), alpha=.8, capjoin=1)

def coin_row(c, sp, mv=0, PS=9.0, PP=11.0, SD=56):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 183, k); rp = R(COIN[k % 3]); sq = .86 + .14 * next(rng)
        with frame(c, sp, s, rot=(next(rng) - .5) * 40): _coin_face(c, 0, 0, PS / 2, rp, sq)

def coin_stack(c, sp, mv=0, PS=8.0, PP=14.0, SD=57):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 184, k); n = 2 + int(next(rng) * 5); rp = R(COIN[k % 3]); r = PS / 2; t = PS * .2
        with frame(c, sp, s):
            c.ellipse(.3, .3, r * 1.05, r * .3, fill="#000000", stroke=None, alpha=.22)
            for i in range(n):
                y = -i * t; dx = (next(rng) - .5) * .5
                g = grad_h(c, -r, r, [(0, rp[1]), (.28, rp[3]), (.5, rp[2]), (1, rp[0])])
                c.path([("M", (dx - r, y - t)), ("L", (dx - r, y)), ("C", (dx - r, y + r * .3), (dx + r, y + r * .3), (dx + r, y)), ("L", (dx + r, y - t)), ("Z",)], fill=g, stroke=rp[0], width=.25, capjoin=5)
                for q in range(-5, 6): c.line(dx + q * r * .17, y - t + .2, dx + q * r * .17, y + r * .24 * (1 - (q / 5.5) ** 2) - .1, stroke=rp[0], width=.15, alpha=.35, capjoin=1)
            ytop = -(n - 1) * t - t; dx = 0
            g = c.radgrad(0, ytop, r, [(0, rp[3]), (.6, rp[2]), (1, rp[1])], fx=-r * .3, fy=ytop - r * .08)
            c.ellipse(dx, ytop, r, r * .3, fill=g, stroke=rp[0], width=.3)
            c.ellipse(dx, ytop, r * .72, r * .2, fill=None, stroke=rp[4], width=.2, alpha=.6)
            c.ellipse(dx - r * .3, ytop - r * .08, r * .25, r * .06, fill=rp[4], stroke=None, alpha=.8)
    ground(c, sp, "#3a2a18", .35, .35)

def _gem(c, kind, r, rp):
    def shade(i, n): return mix(rp[1], rp[4], .5 + .5 * math.sin(i * 2.1 + 1.0)) if i % 3 == 0 else (rp[3] if i % 3 == 1 else rp[2])
    if kind == 0:                                                # round brilliant, top view: table + star + crown facets
        n = 8; outer = [(math.cos(i * 6.2832 / n + .3927) * r, math.sin(i * 6.2832 / n + .3927) * r) for i in range(n)]
        inner = [(math.cos(i * 6.2832 / n + .3927) * r * .55, math.sin(i * 6.2832 / n + .3927) * r * .55) for i in range(n)]
        c.polygon(outer, fill=rp[2], stroke=rp[0], width=.3, capjoin=5)
        for i in range(n):
            a, b = outer[i], outer[(i + 1) % n]; ia, ib = inner[i], inner[(i + 1) % n]
            c.polygon([a, b, ib, ia], fill=shade(i, n), stroke=rp[0], width=.15, capjoin=5, alpha=.95)
            mid = (inner[i][0] * .5 + inner[(i + 1) % n][0] * .5, inner[i][1] * .5 + inner[(i + 1) % n][1] * .5)
            c.polygon([ia, ib, (0, 0)], fill=shade(i + 1, n), stroke=rp[0], width=.12, capjoin=5, alpha=.9)
    elif kind == 1:                                              # emerald cut: stepped rectangle
        w, h = r * 1.35, r * .95; cut = r * .3
        o = [(-w + cut, -h), (w - cut, -h), (w, -h + cut), (w, h - cut), (w - cut, h), (-w + cut, h), (-w, h - cut), (-w, -h + cut)]
        c.polygon(o, fill=rp[2], stroke=rp[0], width=.3, capjoin=5)
        for q, f in enumerate((.72, .5)):
            ww, hh, cc = w * f, h * f, cut * f
            oo = [(-ww + cc, -hh), (ww - cc, -hh), (ww, -hh + cc), (ww, hh - cc), (ww - cc, hh), (-ww + cc, hh), (-ww, hh - cc), (-ww, -hh + cc)]
            c.polygon(oo, fill=rp[3] if q == 0 else rp[4], stroke=rp[1], width=.2, capjoin=5, alpha=.55 if q == 0 else .5)
        c.polygon([(-w * .9, -h * .85), (-w * .3, -h * .85), (-w * .55, -h * .3)], fill=rp[4], stroke=None, alpha=.45)
    else:                                                        # marquise
        w, h = r * 1.5, r * .8
        o = [("M", (-w, 0)), ("C", (-w * .4, -h * 1.5), (w * .4, -h * 1.5), (w, 0)), ("C", (w * .4, h * 1.5), (-w * .4, h * 1.5), (-w, 0)), ("Z",)]
        c.path(o, fill=rp[2], stroke=rp[0], width=.3, capjoin=5)
        with c.clip_path(o):
            for i in range(-3, 4):
                c.polygon([(-w, 0), (i * w * .3, -h * 1.1), ((i + 1) * w * .3, -h * 1.1)], fill=shade(i, 7), stroke=rp[1], width=.12, capjoin=5, alpha=.9)
                c.polygon([(w, 0), (i * w * .3, h * 1.1), ((i + 1) * w * .3, h * 1.1)], fill=shade(i + 2, 7), stroke=rp[1], width=.12, capjoin=5, alpha=.8)

def gems(c, sp, mv=0, PS=8.0, PP=12.0, SD=58):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 185, k); rp = PAL.cyc("gem", k); gp = ramp_from(CYCLES["gem"][k % 6]) if k % 6 == 5 else rp
        with frame(c, sp, s, rot=(next(rng) - .5) * 50):
            c.ellipse(.3, .5, PS * .55, PS * .4, fill="#000000", stroke=None, alpha=.15)
            _gem(c, k % 3, PS / 2, gp)
            if k % 2 == 0:
                x, y, q = -PS * .2, -PS * .22, PS * .14
                c.path([("M", (x, y - q)), ("C", (x, y - q * .2), (x + q * .2, y), (x + q, y)), ("C", (x + q * .2, y), (x, y + q * .2), (x, y + q)), ("C", (x, y + q * .2), (x - q * .2, y), (x - q, y)), ("C", (x - q * .2, y), (x, y - q * .2), (x, y - q)), ("Z",)], fill="#ffffff", stroke=None, alpha=.95)

def banknotes(c, sp, mv=0, PS=8.0, PP=13.0, SD=59):
    bl = R("bill"); w = PS * 2.2
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 186, k); rot = (next(rng) - .5) * 14; dy = (next(rng) - .5) * PS * .12
        with frame(c, sp, s, rot=rot):
            x0, y0 = -w / 2, -PS / 2 + dy
            c.path(rrect_segs(x0 + .3, y0 + .4, w, PS, PS * .06), fill="#000000", stroke=None, alpha=.2)
            g = c.lingrad(x0, y0, x0 + w, y0 + PS, [(0, bl[3]), (.5, bl[2]), (1, mix(bl[2], bl[1], .6))])
            c.path(rrect_segs(x0, y0, w, PS, PS * .06), fill=g, stroke=bl[0], width=.3, capjoin=5)
            c.path(rrect_segs(x0 + PS * .09, y0 + PS * .09, w - PS * .18, PS - PS * .18, PS * .03), fill=None, stroke=bl[1], width=.25)
            for q in range(5): c.line(x0 + PS * .15, y0 + PS * (.22 + q * .14), x0 + w * .3, y0 + PS * (.22 + q * .14), stroke=bl[1], width=.1, alpha=.5, capjoin=1)
            c.ellipse(0, y0 + PS / 2, PS * .3, PS * .36, fill=bl[4], stroke=bl[1], width=.3)
            c.path(circle_segs(0, y0 + PS * .43, PS * .1) , fill=bl[2], stroke=None); c.path([("M", (-PS * .17, y0 + PS * .78)), ("C", (-PS * .12, y0 + PS * .55), (PS * .12, y0 + PS * .55), (PS * .17, y0 + PS * .78)), ("Z",)], fill=bl[2], stroke=None)
            for sx in (x0 + PS * .26, x0 + w - PS * .26): c.text(sx, y0 + PS * .66, "$", size=PS * .46, tcolor=bl[0], width=.2, align=1)

def pebbles(c, sp, mv=0, PS=5.0, PP=7.0, SD=60):
    cols = ["#8d8a84", "#a89c8a", "#6f7580", "#b4a58e", "#7c6f64", "#9ba3a5"]
    for k, s in units(sp, PP / 2, mv):
        rng = unit_rng(SD, 187, k); rv = lambda: next(rng)
        r = PS * (.35 + .4 * rv()) / 2 * 1.4; d = (rv() - .5) * PS * .9; base = tone(cols[int(rv() * 6)], rv(), .4); rp = ramp_from(base)
        x, y = sp.pt(s + (rv() - .5) * PP * .4, d); a = rv() * 360
        with c.group(translate=(x, y), rotate=a):
            pts = [(math.cos(i * .7854) * r * (1 + (rv() - .5) * .22), math.sin(i * .7854) * r * .72 * (1 + (rv() - .5) * .22)) for i in range(8)]
            c.path(smooth_closed([(px + .25, py + .35) for px, py in pts]), fill="#000000", stroke=None, alpha=.2)
            gr = c.radgrad(-r * .3, -r * .3, r * 1.2, [(0, rp[3]), (.55, rp[2]), (1, rp[1])])
            c.path(smooth_closed(pts), fill=gr, stroke=rp[0], width=.25, capjoin=5)
            for q in range(4): c.circle((rv() - .5) * r, (rv() - .5) * r * .6, .12, fill=rp[0], stroke=None, alpha=.45)
            c.ellipse(-r * .35, -r * .3, r * .28, r * .12, fill=rp[4], stroke=None, alpha=.5)

def _scallop(c, r, rp):
    n = 9; pts = []
    c.path([("M", (0, r * .55)), ("L", (-r * 1.05, -r * .35)), ("C", (-r * 1.1, -r * 1.15), (r * 1.1, -r * 1.15), (r * 1.05, -r * .35)), ("Z",)], fill=c.radgrad(0, r * .4, r * 1.7, [(0, rp[1]), (.6, rp[2]), (1, rp[3])]), stroke=rp[0], width=.3, capjoin=5)
    for i in range(n):
        a = math.radians(-180 + 180 * (i + .5) / n - 0) ; ex, ey = math.cos(a) * r * 1.08, math.sin(a) * r * 1.0 - r * .03
        c.line(0, r * .5, ex, ey, stroke=rp[1], width=.35, alpha=.75, capjoin=1); c.line(.25, r * .5, ex + .25, ey + .1, stroke=rp[4], width=.2, alpha=.5, capjoin=1)
    rr(c, -r * .3, r * .4, r * .6, r * .25, r * .1, rp[2], rp[0], .3)

def _spiral(c, r, rp):
    c.ellipse(0, 0, r * 1.05, r * .85, fill=c.radgrad(-r * .3, -r * .3, r * 1.4, [(0, rp[4]), (.45, rp[3]), (1, rp[1])]), stroke=rp[0], width=.3)
    pts = [(math.cos(t) * r * (.9 - t * .09) * 1.0, math.sin(t) * r * (.75 - t * .075)) for t in [i * .25 for i in range(0, 22)]]
    c.path(smooth_open(pts), fill=None, stroke=rp[0], width=.4, alpha=.85, capjoin=1)
    for q in range(7):
        t = 1.0 + q * .75; c.line(math.cos(t) * r * (.9 - t * .09), math.sin(t) * r * (.75 - t * .075), math.cos(t) * r * .98, math.sin(t) * r * .8, stroke=rp[1], width=.25, alpha=.6, capjoin=1)
    c.ellipse(-r * .4, -r * .4, r * .3, r * .12, fill="#ffffff", stroke=None, alpha=.55)

def _starfish(c, r, rp):
    pts = []
    for i in range(10):
        a = -1.5708 + i * .6283; rad = r * (1.05 if i % 2 == 0 else .42); pts.append((math.cos(a) * rad, math.sin(a) * rad))
    c.path(smooth_closed(pts, .38), fill=c.radgrad(-r * .2, -r * .3, r * 1.3, [(0, rp[3]), (.6, rp[2]), (1, rp[1])]), stroke=rp[0], width=.3, capjoin=5)
    for i in range(0, 10, 2):
        a = -1.5708 + i * .6283
        for t in (.3, .5, .7, .88): c.circle(math.cos(a) * r * t, math.sin(a) * r * t, .22, fill=rp[4], stroke=rp[0], width=.1)

def sea_shells(c, sp, mv=0, PS=9.0, PP=14.0, SD=61):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 188, k); rp = PAL.cyc("shell", k)
        with frame(c, sp, s, rot=(next(rng) - .5) * 60):
            sh = k % 3
            c.ellipse(.3, .6, PS * .5, PS * .15, fill="#000000", stroke=None, alpha=.15)
            (_scallop, _spiral, _starfish)[sh](c, PS / 2 * (.9 + .2 * next(rng)), rp)

def _maple(c, r, rp, rot):
    pts = []
    for i in range(0, 360, 2):
        t = math.radians(i); rad = (1 + math.sin(t)) * (1 + .9 * math.cos(8 * t)) * (1 + .1 * math.cos(24 * t)) * (.9 + .05 * math.cos(200 * t))
        rad = rad / 3.9 * r; pts.append((rad * math.cos(t), -rad * math.sin(t) + r * .2))
    with c.group(rotate=rot):
        c.polygon([(x + .25, y + .3) for x, y in pts], fill="#000000", stroke=None, alpha=.18)
        g = c.radgrad(0, -r * .2, r * 1.2, [(0, rp[3]), (.55, rp[2]), (1, rp[1])], fx=-r * .2, fy=-r * .5)
        c.polygon(pts, fill=g, stroke=rp[0], width=.25, capjoin=5)
        c.line(0, r * .15, 0, -r * .85, stroke=rp[0], width=.3, alpha=.8, capjoin=1)
        for a in (-60, -30, 30, 60):
            t = math.radians(a - 90) ; c.line(0, -r * .2, math.cos(t) * r * .6, math.sin(t) * r * .6 - r * .15, stroke=rp[0], width=.2, alpha=.6, capjoin=1)
        c.line(0, r * .15, 0, r * .55, stroke=rp[0], width=.45, capjoin=1)

def autumn_leaves(c, sp, mv=0, PS=12.0, PP=11.0, SD=62):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 189, k); rp = PAL.cyc("autumn", k + int(next(rng) * 2))
        x, y = sp.pt(s, (next(rng) - .5) * PS * .5)
        with c.group(translate=(x, y)): _maple(c, PS * (.4 + .12 * next(rng)), rp, next(rng) * 360)

def mushrooms(c, sp, mv=0, PS=10.0, PP=14.0, SD=63):
    caps = ["#d6322b", "#a0693a", "#e7d9b8", "#d6322b"]
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 190, k); rv = lambda: next(rng); H = PS * (.8 + .4 * rv()); lean = (rv() - .5) * H * .15; cp = ramp_from(caps[k % 4]); st = R("paper")
        with frame(c, sp, s):
            shadow(c, 0, .3, H * .45, H * .06)
            sw = H * .17
            c.path([("M", (-sw, 0)), ("C", (-sw * .7, -H * .25), (-sw * .6 + lean, -H * .4), (-sw * .75 + lean, -H * .56)), ("L", (sw * .75 + lean, -H * .56)), ("C", (sw * .6 + lean, -H * .4), (sw * .7, -H * .25), (sw, 0)), ("Z",)], fill=hg(c, -sw, sw, st), stroke=st[0], width=.3, capjoin=5)
            c.ellipse(lean, -H * .56, sw * 1.35, H * .055, fill=mix(st[1], "#000000", .15), stroke=st[0], width=.25)
            cw = H * .62; cy = -H * .56
            c.path([("M", (lean - cw, cy)), ("C", (lean - cw * 1.02, cy - H * .5), (lean + cw * 1.02, cy - H * .5), (lean + cw, cy)), ("C", (lean + cw * .5, cy + H * .1), (lean - cw * .5, cy + H * .1), (lean - cw, cy)), ("Z",)],
                   fill=c.radgrad(lean - cw * .3, cy - H * .3, cw * 1.6, [(0, cp[3]), (.55, cp[2]), (1, cp[1])]), stroke=cp[0], width=.35, capjoin=5)
            if k % 4 != 1:
                for q in range(6):
                    px = lean + (rv() - .5) * cw * 1.4; py = cy - H * (.08 + .3 * rv()) * (1 - abs(px - lean) / cw * .6)
                    c.ellipse(px, py, H * (.045 + .04 * rv()), H * .035, fill="#fffaf0", stroke=cp[0], width=.12)
            c.path([("M", (lean - cw * .75, cy - H * .12)), ("C", (lean - cw * .45, cy - H * .4), (lean - cw * .1, cy - H * .46), (lean + cw * .2, cy - H * .44))], fill=None, stroke="#ffffff", width=.4, alpha=.45, capjoin=1)
    ground(c, sp, "#3a5a28", .4, .5)

def candy(c, sp, mv=0, PS=8.0, PP=13.0, SD=64):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 191, k); cp = PAL.cyc("candy", k // 2); r = PS / 2
        with frame(c, sp, s, rot=(next(rng) - .5) * 40):
            c.ellipse(.3, .5, r * 1.6, r * .6, fill="#000000", stroke=None, alpha=.14)
            if k % 2 == 0:                                       # wrapped sweet: body + two twisted wrapper ends
                for sg in (-1, 1):
                    x = sg * r * 1.0
                    c.path([("M", (x, 0)), ("C", (x + sg * r * .5, -r * .15), (x + sg * r * .8, -r * .75), (x + sg * r * 1.35, -r * .8)), ("L", (x + sg * r * 1.45, 0)), ("L", (x + sg * r * 1.35, r * .8)), ("C", (x + sg * r * .8, r * .75), (x + sg * r * .5, r * .15), (x, 0)), ("Z",)],
                           fill=c.lingrad(x, 0, x + sg * r * 1.45, 0, [(0, cp[2] + "cc"), (1, "#ffffffdd")]), stroke=cp[0], width=.25, capjoin=5, alpha=.9)
                    for q in range(3): c.line(x + sg * r * (.3 + q * .3), -r * (.12 + q * .15), x + sg * r * (.3 + q * .3), r * (.12 + q * .15), stroke=cp[1], width=.15, alpha=.6, capjoin=1)
                c.ellipse(0, 0, r * 1.05, r * .72, fill=c.radgrad(-r * .3, -r * .3, r * 1.4, [(0, cp[3]), (.6, cp[2]), (1, cp[1])]), stroke=cp[0], width=.3)
                c.path([("M", (-r * .7, -r * .25)), ("C", (-r * .4, -r * .6), (r * .1, -r * .62), (r * .4, -r * .45))], fill=None, stroke="#ffffff", width=.5, alpha=.7, capjoin=1)
            else:                                                # peppermint swirl
                c.circle(.2, .3, r, fill="#000000", stroke=None, alpha=.2)
                c.circle(0, 0, r, fill="#fbf7f1", stroke=cp[0], width=.3)
                with c.clip_path(circle_segs(0, 0, r * .96)):
                    for q in range(8):
                        a0 = q * .7854
                        c.path([("M", (0, 0))] + [("L", (math.cos(a0 + t * .35 + (r * .06) * 0) * r * 1.3 * (t / 6 + .0), math.sin(a0 + t * .35) * r * 1.3 * (t / 6))) for t in range(0, 7)] + [("L", (math.cos(a0 + .39 + 2.1) * r * 1.3, math.sin(a0 + .39 + 2.1) * r * 1.3)), ("Z",)], fill=cp[2], stroke=None) if False else None
                    for q in range(4):
                        a0 = q * 1.5708; pts = [(0, 0)] + [(math.cos(a0 + t * .12 - .0) * r * 1.2 * (t / 8), math.sin(a0 + t * .12) * r * 1.2 * (t / 8)) for t in range(1, 9)]
                        pts += [(math.cos(a0 + t * .12 + .7) * r * 1.2 * (t / 8), math.sin(a0 + t * .12 + .7) * r * 1.2 * (t / 8)) for t in range(8, 0, -1)]
                        c.polygon(pts, fill=cp[2], stroke=None)
                c.circle(0, 0, r * .96, fill=c.radgrad(-r * .35, -r * .4, r * 1.1, [(0, "#ffffff77"), (.5, "#ffffff00"), (1, "#00000033")]), stroke=None)
                c.circle(0, 0, r, fill=None, stroke=cp[0], width=.3)

PIPS = {0: [], 1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}
def dominoes(c, sp, mv=0, PS=7.0, PP=15.0, SD=65):
    iv = R("paper")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 192, k); a, b = int(next(rng) * 7), int(next(rng) * 7); w = PP - 1.2; h = PS
        with frame(c, sp, s):
            c.path(rrect_segs(-w / 2 + .3, -h / 2 + .45, w, h, h * .14), fill="#000000", stroke=None, alpha=.22)
            g = c.lingrad(0, -h / 2, 0, h / 2, [(0, "#fffdf6"), (.6, iv[2]), (1, "#d9d3c2")])
            c.path(rrect_segs(-w / 2, -h / 2, w, h, h * .14), fill=g, stroke="#6d675a", width=.35, capjoin=5)
            c.path(rrect_segs(-w / 2 + .5, -h / 2 + .5, w - 1, h - 1, h * .1), fill=None, stroke="#ffffff", width=.3, alpha=.8)
            c.line(0, -h * .36, 0, h * .36, stroke="#3a3a3a", width=.4, capjoin=1); c.circle(0, 0, .35, fill="#b8943a", stroke="#5a4210", width=.1)
            for half, n in ((-1, a), (1, b)):
                cx = half * w * .25; u = h * .22
                for px, py in PIPS[n]:
                    c.circle(cx + px * u * .95, py * u, h * .075, fill=c.radgrad(cx + px * u * .95, py * u, h * .075, [(0, "#4a4a4a"), (1, "#0e0e0e")]), stroke=None)

def _lathe(c, pts, h, w, rp, x0=0):
    """symmetric turned piece: half profile pts (x in 0..1 of half width w, y in 0..1 of height h, bottom = 0)"""
    right = [(x0 + px * w, -py * h) for px, py in pts]; left = [(x0 - px * w, -py * h) for px, py in pts]
    segs = smooth_open(right) + [("L", left[-1])] + reverse_segs(smooth_open(left))[1:] + [("Z",)]
    c.path(segs, fill=c.lingrad(x0 - w, 0, x0 + w, 0, [(0, rp[4]), (.22, rp[3]), (.55, rp[2]), (1, rp[1])]), stroke=rp[0], width=.3, capjoin=5)

PROF = {
    "pawn": [(.62, 0), (.62, .07), (.34, .12), (.2, .3), (.3, .42), (.24, .46), (.42, .5), (.4, .6), (.3, .68), (.3, .8), (.0, .92)],
    "rook": [(.7, 0), (.7, .09), (.46, .14), (.4, .6), (.58, .66), (.58, .96), (.38, .96), (.38, .88), (.0, .88)],
    "bishop": [(.66, 0), (.66, .08), (.36, .13), (.2, .34), (.36, .44), (.22, .5), (.46, .56), (.42, .7), (.28, .84), (.0, .96)],
    "queen": [(.72, 0), (.72, .08), (.4, .14), (.22, .38), (.4, .5), (.24, .56), (.6, .66), (.62, .8), (.5, .88), (.24, .86), (.0, .9)],
    "king": [(.72, 0), (.72, .08), (.4, .14), (.22, .38), (.4, .5), (.24, .56), (.56, .66), (.5, .8), (.28, .86), (.0, .86)],
}
def chess_pieces(c, sp, mv=0, PS=14.0, PP=13.0, SD=66):
    order = ["pawn", "rook", "bishop", "queen", "king", "pawn"]
    for k, s in units(sp, PP, mv):
        name = order[k % 6]; white = (k // 6) % 2 == 0 or k % 2 == 0
        rp = ramp_from("#efe6d0") if white else ramp_from("#2c2f36")
        if not white: rp = ("#0a0b0e", "#15171c", "#2a2d35", "#4c515e", "#8a92a3")
        else: rp = ("#8a7f66", "#bdb299", "#e9e0c9", "#faf5e6", "#ffffff")
        H = PS * {"pawn": .78, "rook": .85, "bishop": .98, "queen": 1.08, "king": 1.15}[name]
        with frame(c, sp, s):
            shadow(c, .5, .3, PS * .42, PS * .06)
            _lathe(c, PROF[name], H, PS * .36, rp)
            if name == "rook":
                for q in (-1, 1): c.line(q * PS * .12, -H * .96, q * PS * .12, -H * .88, stroke=rp[0], width=.3, capjoin=1)
            if name == "bishop":
                c.path([("M", (-PS * .05, -H * .78)), ("L", (PS * .1, -H * .7))], fill=None, stroke=rp[0], width=.45, capjoin=1); blob(c, 0, -H * 1.0, PS * .07, rp)
            if name == "queen":
                for q in range(-2, 3): blob(c, q * PS * .12, -H * (.93 - abs(q) * .02) , PS * .05, rp)
            if name == "king":
                c.line(0, -H * 1.02, 0, -H * 1.2, stroke=rp[0], width=PS * .08, capjoin=1); c.line(-PS * .08, -H * 1.12, PS * .08, -H * 1.12, stroke=rp[0], width=PS * .08, capjoin=1)
                c.line(0, -H * 1.02, 0, -H * 1.2, stroke=rp[2], width=PS * .055, capjoin=1); c.line(-PS * .08, -H * 1.12, PS * .08, -H * 1.12, stroke=rp[2], width=PS * .055, capjoin=1)
            c.path([("M", (-PS * .22, -H * .55)), ("C", (-PS * .24, -H * .4), (-PS * .22, -H * .25), (-PS * .2, -H * .12))], fill=None, stroke="#ffffff", width=.5, alpha=.4 if white else .3, capjoin=1)
    ground(c, sp, "#3a2a18", .35, .35)

def arrows(c, sp, mv=0, PS=24.0, PP=32.0, SD=67):
    wd = R("wood"); st = R("steel")
    for k, s in units(sp, PP, mv):
        cp = PAL.cyc("fletch", k); a, b = s - PS / 2, s + PS / 2
        tube_sp(c, sp, PS * .06 + .3, wd, a + PS * .1, b - PS * .1, 1, 5, -1.0)
        with frame(c, sp, b - PS * .02):                                    # steel head
            c.path([("M", (PS * .12, 0)), ("L", (-PS * .1, -PS * .06)), ("L", (-PS * .04, 0)), ("L", (-PS * .1, PS * .06)), ("Z",)], fill=hg(c, -PS * .1, PS * .12, st), stroke=st[0], width=.25, capjoin=5)
        for q in range(3):                                                  # vanes
            with frame(c, sp, a + PS * (.04 + q * .075)):
                for sg in (-1, 1):
                    c.path([("M", (0, 0)), ("C", (-PS * .02, sg * PS * .02), (-PS * .06, sg * PS * .07), (-PS * .09, sg * PS * .075)), ("L", (PS * .04, sg * PS * .075)), ("C", (PS * .05, sg * PS * .04), (PS * .035, sg * PS * .015), (PS * .06, 0)), ("Z",)], fill=cp[2], stroke=cp[0], width=.2, capjoin=5, alpha=.95)
        with frame(c, sp, a + PS * .02): c.ellipse(0, 0, PS * .02, PS * .028, fill=wd[1], stroke=wd[0], width=.2)
    ground(c, sp, "#3a2a18", .3, .25)

def feathers(c, sp, mv=0, PS=18.0, PP=15.0, SD=68):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 195, k); rv = lambda: next(rng); L_ = PS * (.8 + .35 * rv()); W_ = L_ * .2; rp = PAL.cyc("feather", k)
        with frame(c, sp, s, rot=-72 + (rv() - .5) * 26):
            sp_ = lambda t: (L_ * t, W_ * .35 * math.sin(t * 2.4) * (-1))
            def vane(sg):
                top = [(L_ * (t / 12), sp_(t / 12)[1] + sg * W_ * math.sin(math.pi * (t / 12) ** .8) * (1 - (t / 12) ** 3) ** .6) for t in range(0, 13)]
                return top
            up, dn = vane(-1), vane(1)
            body = smooth_open(up) + [("L", dn[-1])] + reverse_segs(smooth_open(dn))[1:] + [("Z",)]
            c.path(body, fill=c.lingrad(0, -W_, 0, W_, [(0, rp[3]), (.5, rp[2]), (1, rp[1])]), stroke=rp[0], width=.3, capjoin=5)
            for q in range(1, 34):
                t = q / 34; x, y = L_ * t, sp_(t)[1]; wv = W_ * math.sin(math.pi * t ** .8) * (1 - t ** 3) ** .6
                for sg in (-1, 1): c.path([("M", (x, y)), ("C", (x + L_ * .02, y + sg * wv * .5), (x + L_ * .05, y + sg * wv * .85), (x + L_ * .09, y + sg * wv))], fill=None, stroke=rp[1] if q % 2 else rp[0], width=.16, alpha=.55, capjoin=1)
            S(c, [("M", (-L_ * .12, -W_ * .05)), ("L", (0, 0))] + [("L", sp_(t / 12)) for t in range(1, 13)], rp[0], .45, 1)
            S(c, [("M", sp_(.05))] + [("L", sp_(t / 12)) for t in range(1, 13)], rp[4], .18, 1, alpha=.8)
    ground(c, sp, "#3a2a18", .25, .0)

def clouds(c, sp, mv=0, PS=14.0, PP=26.0, SD=69):
    cp = R("cloud")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 196, k); rv = lambda: next(rng); W_ = PS * (1.4 + .5 * rv()); H = PS * (.55 + .2 * rv())
        puffs = [(-W_ * .32, -H * .28, H * .36), (-W_ * .1, -H * .5, H * .46), (W_ * .14, -H * .45, H * .4), (W_ * .33, -H * .25, H * .32), (-W_ * .45, -H * .12, H * .22), (W_ * .45, -H * .1, H * .2)]
        puffs = [(x, y, r * (.9 + .2 * rv())) for x, y, r in puffs]
        with frame(c, sp, s):
            c.ellipse(.3, H * .1, W_ * .5, H * .14, fill=cp[1], stroke=None, alpha=.25)
            for x, y, r in puffs: c.circle(x, y, r + .45, fill=cp[0], stroke=cp[0], width=.3)
            c.path(rrect_segs(-W_ * .45, -H * .3, W_ * .9, H * .3, H * .15), fill=cp[0], stroke=None)
            for x, y, r in puffs: c.circle(x, y, r, fill=c.radgrad(x, y, r * 1.1, [(0, cp[4]), (.5, cp[3]), (1, cp[2])], fx=x - r * .3, fy=y - r * .45), stroke=None)
            c.path(rrect_segs(-W_ * .44, -H * .3, W_ * .88, H * .26, H * .13), fill=c.lingrad(0, -H * .3, 0, 0, [(0, cp[3] + "00"), (1, cp[1])]), stroke=None)
            for x, y, r in puffs[:3]: c.ellipse(x - r * .3, y - r * .45, r * .3, r * .15, fill="#ffffff", stroke=None, alpha=.8)
    ground(c, sp, "#6c9ec7", .25, .0)

def ocean_waves(c, sp, mv=0, PS=8.0, PP=22.0, SD=70):
    sea = R("sea"); A = PS * .3
    def top(ph, amp): return lambda s: sp.pt(s, -PS * .55 - amp * math.sin(2 * math.pi * ((s - mv) / PP + ph)) - amp * .35 * math.sin(4 * math.pi * ((s - mv) / PP + ph) + 1.0))
    for ph, amp, col, bot in ((.5, A * .75, sea[1], PS * .3), (0.0, A, sea[2], 0.0)):
        t = fit_curve(top(ph, amp), 0, sp.L, TOL, PP / 4)
        c.path(t + [("L", sp.pt(sp.L, bot))] + reverse_segs(line_at(sp, bot))[1:] + [("Z",)], fill=c.lingrad(*sp.pt(sp.L / 2, -PS * 1.2), *sp.pt(sp.L / 2, bot), [(0, mix(col, sea[3], .6)), (.45, col), (1, mix(col, sea[0], .55))]), stroke=sea[0], width=.3, capjoin=5)
        S(c, t, sea[4], .7, 1, alpha=.9)
    t = top(0.0, A)                                           # foam crests and spray
    for k, s in units(sp, PP / 2, mv):
        rng = unit_rng(SD, 197, k); x, y = t(s)
        for q in range(4): c.circle(x + (next(rng) - .5) * 2.2, y - .3 - next(rng) * 1.4, .18 + .22 * next(rng), fill=sea[4], stroke=None, alpha=.85)
    S(c, fit_curve(lambda s: t(s) if False else sp.pt(s, -PS * .55 - A * math.sin(2 * math.pi * ((s - mv) / PP)) - A * .35 * math.sin(4 * math.pi * ((s - mv) / PP) + 1.0) + .55), 0, sp.L, TOL, PP / 4), sea[4], .5, 1, alpha=.55)

ART_D = {"split_rail": split_rail, "post_rail": post_rail, "chain_link": chain_link, "wrought_iron": wrought_iron, "stone_wall": stone_wall, "hedge": hedge, "electric_fence": electric_fence, "privacy_fence": privacy_fence, "lattice": lattice, "deciduous_row": deciduous_row, "conifer_row": conifer_row, "palm_row": palm_row, "round_shrubs": round_shrubs, "grass_tufts": grass_tufts, "cactus_row": cactus_row,
         "coin_row": coin_row, "coin_stack": coin_stack, "gems": gems, "banknotes": banknotes, "pebbles": pebbles, "sea_shells": sea_shells, "autumn_leaves": autumn_leaves, "mushrooms": mushrooms, "candy": candy, "dominoes": dominoes, "chess_pieces": chess_pieces, "arrows": arrows, "feathers": feathers, "clouds": clouds, "ocean_waves": ocean_waves}
