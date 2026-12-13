"""Reference recipes, part C: craft, nature, textile and trail kinds (ADR v02-11 section 6.3)."""
import math
from art_core import *
from art_core import _ramp_color
from art_a import S, line_at, dash_pieces, rope
from art_b import units, grad_v, grad_h, draw_leaf, leaf_segs, glass, stadium, sag_wire

R = PAL.ramp

# ------------------------------------------------------------------ quilt seam
def quilt_seam(c, sp, mv=0, PS=6.0, PP=7.0, SD=16):
    pa = PAL.accent("#8a63c4"); pw_ = ramp_from("#eac66b"); th = R("dark"); pb = R("paper")
    hw = PS * .78
    for sg, rp, dotc in ((-1, pw_, "#b5532f"), (1, pa, "#e7dcff")):
        segs = ribbon(sp, 0 if sg > 0 else -hw, hw if sg > 0 else 0)
        c.path(segs, fill=rp[2], stroke=None)
        for q in range(int(sp.L / 2.4)):                                  # printed fabric dots, seeded
            rng = unit_rng(SD, 144, q + (0 if sg < 0 else 5000))
            s = next(rng) * sp.L; b = (.12 + .76 * next(rng)) * hw * sg
            x, y = sp.pt(s, b); c.circle(x, y, .36, fill=dotc, stroke=None, alpha=.7)
        S(c, line_at(sp, sg * hw), rp[1], .5, 0, alpha=.7)
    S(c, line_at(sp, 0), th[2], .7, 0, alpha=.4); S(c, line_at(sp, .5), pb[4], .3, 0, alpha=.6)     # seam crease
    for row, off in enumerate((-hw * .5, hw * .5)):
        for k, s in units(sp, PP, mv + row * PP / 2):
            a = sp.pt(s - PP * .36, off); b = sp.pt(s + PP * .36, off)
            S(c, [("M", (a[0] + .2, a[1] + .3)), ("L", (b[0] + .2, b[1] + .3))], th[1], 1.0, 1, alpha=.3)      # thread shadow
            S(c, [("M", a), ("L", b)], "#3b2a55" if row else "#6b3a1d", .8, 1)
            S(c, [("M", (a[0] - .1, a[1] - .15)), ("L", (b[0] - .1, b[1] - .15))], "#ffffff", .22, 1, alpha=.55)

# ------------------------------------------------------------------ picket fence
def picket_fence(c, sp, mv=0, PS=13.0, PP=8.0, SD=17):
    wd = R("wood"); pp = R("paper")
    for fr_ in (-.16, .22):                                             # two rails behind the pickets
        tube_sp(c, sp, 1.5, [wd[0], wd[1], wd[2], wd[3], wd[4]], d=fr_ * PS, cap=0, layers=4, outline=.22)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 145, k); h = PS * (.94 + .1 * next(rng)); w = PP * .66
        with frame(c, sp, s):
            c.rect(-w / 2 + .5, -h / 2 + 1, w, h, 0, fill="#000000", stroke=None, alpha=.12)                        # shadow
            top = [("M", (0, -h / 2 - w * .45)), ("L", (w / 2, -h / 2)), ("L", (w / 2, h / 2)), ("L", (-w / 2, h / 2)), ("L", (-w / 2, -h / 2)), ("Z",)]
            top = [("M", (-h / 2, 0))] if False else top
            # picket points toward the left (up); in the local frame x runs along the line, so the picket is drawn across b
        with frame(c, sp, s, rot=-90):
            base = pp[3]; g = c.lingrad(0, -w / 2, 0, w / 2, [(0, pp[4]), (.5, pp[3]), (1, pp[1])])
            segs = [("M", (-h / 2 - w * .5, 0)), ("L", (-h / 2, -w / 2)), ("L", (h / 2, -w / 2)), ("L", (h / 2, w / 2)), ("L", (-h / 2, w / 2)), ("Z",)]
            c.path(segs, fill=g, stroke=wd[0], width=.3, capjoin=5)
            for gy in (-.18, .12, .3): c.line(-h * .42, w * gy, h * .45, w * gy, stroke=wd[2], width=.14, alpha=.5, capjoin=1)
            c.line(-h / 2 - w * .3, -w * .05, -h / 2 + .4, -w * .42, stroke="#ffffff", width=.22, alpha=.7, capjoin=1)
            for nx_ in (-h * .22, h * .3): c.circle(nx_, 0, .3, fill=wd[1], stroke=None)

# ------------------------------------------------------------------ vine and flowers
def _wobble(sp, SD, amp, wl): return lambda s: amp * noise1(SD, 146, s, wl)

def vine(c, sp, mv=0, PS=8.0, PP=12.0, SD=18):
    g = R("green"); lf_ = R("leaf"); wd = R("wood")
    d = _wobble(sp, SD, 1.5, 18.0)
    tube_sp(c, sp, 1.0, [wd[0], wd[1], g[2], g[3], g[4]], d=d, cap=1, layers=4, outline=.2)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 146, k); side = 1 if k % 2 == 0 else -1
        x, y = sp.pt(s, d(s)); x2, y2, tx, ty = sp.at(s); ang = math.degrees(math.atan2(ty, tx))
        ln = PS * (.85 + .3 * next(rng))
        draw_leaf(c, x, y, ang + side * (62 + 14 * next(rng)), ln, ln * .27, lf_, 3)
        if k % 3 == 1:                                                   # tendril: spiral
            f = lambda t, x=x, y=y, side=side, ang=ang: (lambda r, a: (x + r * math.cos(a) * 1, y + r * math.sin(a)))(0, 0)
            pts = []
            for i in range(40):
                t = i / 39; r = PS * .3 * (1 - t) + .15; a = math.radians(ang) + side * (1.2 + t * 7.0)
                pts.append((x + side * 0 + math.cos(math.radians(ang) - side * 1.57) * t * PS * .4 * -1 + r * math.cos(a) * .6,
                            y + math.sin(math.radians(ang) - side * 1.57) * t * PS * .4 * -1 + r * math.sin(a) * .6))
            S(c, smooth_open(pts[::2]), g[1], .35, 1)

def flower(c, r_, ramp, rot=0.0, n=5):
    for i in range(n):
        with c.group(rotate=rot + i * 360 / n):
            segs = [("M", (0, 0)), ("C", (r_ * .25, -r_ * .55), (r_ * 1.05, -r_ * .5), (r_ * 1.02, 0)), ("C", (r_ * 1.05, r_ * .5), (r_ * .25, r_ * .55), (0, 0)), ("Z",)]
            g = c.lingrad(0, 0, r_, 0, [(0, ramp[1]), (.5, ramp[2]), (1, ramp[3])])
            c.path(segs, fill=g, stroke=ramp[0], width=max(.14, r_ * .045), capjoin=5)
            c.line(r_ * .2, 0, r_ * .8, 0, stroke=ramp[1], width=.14, alpha=.7, capjoin=1)
    gl = c.radgrad(0, 0, r_ * .32, [(0, "#fff3a0"), (.7, "#f2c200"), (1, "#a87800")])
    c.circle(0, 0, r_ * .27, fill=gl, stroke="#7a5400", width=.16)
    for i in range(7):
        a = i * 0.9; c.circle(r_ * .13 * math.cos(a), r_ * .13 * math.sin(a), r_ * .04, fill="#7a5400", stroke=None)

def flowers(c, sp, mv=0, PS=9.0, PP=18.0, SD=19):
    g = R("green"); lf_ = R("leaf")
    tube_sp(c, sp, .9, g, cap=1, layers=4, outline=.2)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 147, k); cr = PAL.cyc("petal", k)
        with frame(c, sp, s):
            side = 1 if k % 2 else -1
            draw_leaf(c, 0, 0, side * (55 + 10 * next(rng)) + 20, PS * .8, PS * .2, lf_, 2)
            with c.group(rotate=-sp.ang(s) + 360 * next(rng)): flower(c, PS * .5, cr, 0, 5 if k % 3 else 6)

# ------------------------------------------------------------------ footprints and paw prints
def sole_segs(L, W):
    return [("M", (0, -L * .5)), ("C", (W * .62, -L * .5), (W * .66, -L * .1), (W * .5, L * .06)), ("C", (W * .4, L * .2), (W * .3, L * .16), (W * .22, L * .24)),
            ("C", (W * .18, L * .36), (W * .3, L * .5), (0, L * .5)), ("C", (-W * .32, L * .5), (-W * .22, L * .34), (-W * .26, L * .24)),
            ("C", (-W * .3, L * .1), (-W * .66, -L * .04), (-W * .6, -L * .24)), ("C", (-W * .56, -L * .44), (-W * .3, -L * .5), (0, -L * .5)), ("Z",)]

def footprints(c, sp, mv=0, PS=8.0, PP=11.0, SD=20):
    m = R("mud")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 148, k); side = 1 if k % 2 == 0 else -1
        with frame(c, sp, s, rot=90 + (next(rng) - .5) * 14, d=side * PS * .28):
            ball = [("M", (0, -PS * .5)), ("C", (PS * .3, -PS * .5), (PS * .34, -PS * .1), (PS * .26, PS * .02)), ("C", (PS * .2, PS * .1), (-PS * .2, PS * .1), (-PS * .28, PS * .0)),
                    ("C", (-PS * .34, -PS * .15), (-PS * .3, -PS * .5), (0, -PS * .5)), ("Z",)]
            heel = [("M", (0, PS * .22)), ("C", (PS * .17, PS * .22), (PS * .2, PS * .44), (0, PS * .5)), ("C", (-PS * .2, PS * .44), (-PS * .17, PS * .22), (0, PS * .22)), ("Z",)]
            for seg in (ball, heel):
                g = c.radgrad(0, 0, PS * .5, [(0, m[2]), (1, m[1])]); c.path(seg, fill=g, stroke=m[0], width=.28, capjoin=5, alpha=.92)
            for yy in (-.34, -.2, -.06): c.line(-PS * .2, PS * yy, PS * .2, PS * yy, stroke=m[0], width=.2, alpha=.5, capjoin=1)

def paw_prints(c, sp, mv=0, PS=8.0, PP=14.0, SD=21):
    m = R("mud")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 149, k); side = 1 if k % 2 == 0 else -1
        with frame(c, sp, s, rot=90 + (next(rng) - .5) * 16, d=side * PS * .3):
            pad = [("M", (0, -PS * .08)), ("C", (PS * .2, -PS * .08), (PS * .34, PS * .14), (PS * .22, PS * .3)), ("C", (PS * .14, PS * .4), (-PS * .14, PS * .4), (-PS * .22, PS * .3)),
                   ("C", (-PS * .34, PS * .14), (-PS * .2, -PS * .08), (0, -PS * .08)), ("Z",)]
            g = c.radgrad(-PS * .06, PS * .12, PS * .4, [(0, m[3]), (.6, m[2]), (1, m[1])])
            c.path(pad, fill=g, stroke=m[0], width=.28, capjoin=5)
            for ang, dx, dy, rx, ry in ((-58, -PS * .3, -PS * .3, PS * .09, PS * .13), (-18, -PS * .12, -PS * .5, PS * .09, PS * .14),
                                        (18, PS * .12, -PS * .5, PS * .09, PS * .14), (58, PS * .3, -PS * .3, PS * .09, PS * .13)):
                with c.group(translate=(dx, dy), rotate=ang):
                    g2 = c.radgrad(0, 0, ry * 1.2, [(0, m[3]), (1, m[1])]); c.ellipse(0, 0, rx, ry, fill=g2, stroke=m[0], width=.24)

# ------------------------------------------------------------------ tire tracks
def tire_tracks(c, sp, mv=0, PS=3.6, PP=4.5, GAP=10.0, SD=22):
    m = R("mud")
    for sg in (-1, 1):
        S(c, line_at(sp, sg * GAP / 2), m[2], PS * 1.9, 0, alpha=.2)
        for e in (-1, 1): S(c, line_at(sp, sg * GAP / 2 + e * PS * .95), m[1], .3, 0, alpha=.45)
        for k, s in units(sp, PP, mv):
            rng = unit_rng(SD, 150, k + (0 if sg < 0 else 9000)); a = .5 + .5 * next(rng)
            x, y = sp.pt(s, sg * GAP / 2)
            for e in (-1, 1):                                              # herringbone: two angled blocks
                p0 = lf(sp, s, -PP * .22, sg * GAP / 2 + e * PS * .9); p1 = lf(sp, s, PP * .2, sg * GAP / 2 + e * .12)
                S(c, [("M", p0), ("L", p1)], m[0], PP * .38, 0, alpha=.45 + .4 * a)
                S(c, [("M", (p0[0] - .12, p0[1] - .12)), ("L", (p1[0] - .12, p1[1] - .12))], m[3], .2, 0, alpha=.5)

# ------------------------------------------------------------------ lightning
def lightning(c, sp, mv=0, PS=5.0, PP=18.0, SD=23):
    pts = []; s = -((mv) % PP); k = 0
    while s < sp.L + PP:
        rng = unit_rng(SD, 151, k)
        for ds, v in ((0, 0), (.42, 1.0), (.3, -.75), (.82, 1.25), (1.0, 0)):
            q = min(max(s + ds * PP, 0), sp.L); jit = (next(rng) - .5) * .5
            pts.append(sp.pt(q, (v + jit) * PS))
        s += PP; k += 1
    # strict zigzag with sharp corners: bolts are polylines by nature (no smoothing)
    segs = poly_segs(pts)
    for w, col, a in ((PS * 1.1, "#ffd23a", .2), (PS * .6, "#ffc21a", .38), (1.9, "#f0a000", 1.0), (.9, "#fff6c0", 1.0)):
        S(c, segs, col, w, 0, alpha=a, join=0)
    for i in range(2, len(pts) - 1, 5):                                     # small forks
        a_, b_ = pts[i], pts[i + 1]
        e = (a_[0] + (b_[0] - a_[0]) * .8 + (b_[1] - a_[1]) * .45, a_[1] + (b_[1] - a_[1]) * .8 - (b_[0] - a_[0]) * .45)
        S(c, [("M", a_), ("L", e)], "#ffd23a", .5, 1)

# ------------------------------------------------------------------ music notes
def note(c, ramp, size, flag=False, stem_len=None):
    r = size * .2; sl = stem_len or size * .95
    with c.group(rotate=-22):
        g = c.radgrad(-r * .3, -r * .3, r * 1.6, [(0, ramp[3]), (1, ramp[0])]); c.ellipse(0, 0, r * 1.25, r * .88, fill=g, stroke=ramp[0], width=.2)
    c.line(r * 1.05, -r * .2, r * 1.05, -sl, stroke=ramp[0], width=.5, capjoin=0)
    if flag:
        c.path([("M", (r * 1.05, -sl)), ("C", (r * 1.9, -sl + r * 1.4), (r * 3.2, -sl + r * 2), (r * 2.6, -sl + r * 4.2)), ("C", (r * 2.8, -sl + r * 2.4), (r * 1.6, -sl + r * 1.8), (r * 1.05, -sl + r * 2.2)), ("Z",)],
               fill=ramp[0], stroke=ramp[0], width=.2, capjoin=1)

def music_notes(c, sp, mv=0, PS=10.0, PP=17.0, SD=24):
    items = units(sp, PP, mv)
    for k, s in items:
        cr = PAL.cyc("note", k // 2)
        if k % 2 == 0: continue
        with frame(c, sp, s): note(c, cr, PS * .9, False)
    for k, s in items:
        if k % 2: continue
        cr = PAL.cyc("note", k // 2); r = PS * .9 * .2
        with frame(c, sp, s):
            note(c, cr, PS * .9)
        k2 = k + 1; s2 = [t for kk, t in items if kk == k2]
        if s2:                                                            # beam to the next note (stem tops)
            a = lf(sp, s, r * 1.05, -PS * .9 * .95); b = lf(sp, s2[0], r * 1.05, -PS * .9 * .95)
            S(c, [("M", a), ("L", b)], cr[0], PS * .12, 0)

# ------------------------------------------------------------------ confetti
def confetti(c, sp, mv=0, PS=3.0, PP=7.0, SD=25):
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 153, k); cr = PAL.cyc("party", k); off = (next(rng) - .5) * PS * 2.8; a = next(rng) * 180; kind = int(next(rng) * 4)
        x, y = sp.pt(s + (next(rng) - .5) * PP * .8, off)
        with c.group(translate=(x, y), rotate=a):
            if kind == 0: c.circle(0, 0, PS * .36, fill=cr[2], stroke=cr[0], width=.14); c.circle(-PS * .1, -PS * .1, PS * .1, fill=cr[4], stroke=None, alpha=.8)
            elif kind == 1:
                g = c.lingrad(0, -PS * .2, 0, PS * .2, [(0, cr[3]), (1, cr[1])]); c.rect(-PS * .7, -PS * .16, PS * 1.4, PS * .32, fill=g, stroke=cr[0], width=.12)
            elif kind == 2: c.rect(-PS * .3, -PS * .3, PS * .6, PS * .6, fill=cr[2], stroke=cr[0], width=.12); c.line(-PS * .3, -PS * .3, PS * .3, -PS * .3, stroke=cr[4], width=.14, alpha=.8)
            else: S(c, [("M", (-PS, 0)), ("C", (-PS * .5, -PS * .7), (PS * .1, PS * .7), (PS, 0))], cr[2], PS * .24, 1); S(c, [("M", (-PS, 0)), ("C", (-PS * .5, -PS * .7), (PS * .1, PS * .7), (PS, 0))], cr[3], PS * .09, 1)

# ------------------------------------------------------------------ ribbon with bows
def bow(c, S_, ramp):
    for sg in (-1, 1):                                                    # two loops
        segs = [("M", (0, 0)), ("C", (sg * S_ * .15, -S_ * .62), (sg * S_ * .85, -S_ * .55), (sg * S_ * .78, 0)), ("C", (sg * S_ * .85, S_ * .55), (sg * S_ * .15, S_ * .62), (0, 0)), ("Z",)]
        g = c.lingrad(0, 0, sg * S_ * .8, 0, [(0, ramp[1]), (.6, ramp[2]), (1, ramp[3])])
        c.path(segs, fill=g, stroke=ramp[0], width=.3, capjoin=5)
        c.path([("M", (sg * S_ * .12, 0)), ("C", (sg * S_ * .3, -S_ * .3), (sg * S_ * .55, -S_ * .3), (sg * S_ * .66, 0)), ("C", (sg * S_ * .55, S_ * .3), (sg * S_ * .3, S_ * .3), (sg * S_ * .12, 0))], fill=None, stroke=ramp[1], width=.25, alpha=.6)
        c.path([("M", (sg * S_ * .15, -S_ * .16)), ("C", (sg * S_ * .3, -S_ * .42), (sg * S_ * .55, -S_ * .44), (sg * S_ * .7, -S_ * .12))], fill=None, stroke=ramp[4], width=.4, alpha=.6, capjoin=1)
    for sg in (-1, 1):                                                    # tails
        t = [("M", (0, S_ * .05)), ("C", (sg * S_ * .1, S_ * .4), (sg * S_ * .4, S_ * .7), (sg * S_ * .55, S_ * .92)), ("L", (sg * S_ * .42, S_ * .78)), ("L", (sg * S_ * .36, S_ * .98)),
             ("C", (sg * S_ * .15, S_ * .6), (sg * S_ * .02, S_ * .4), (-sg * S_ * .06, S_ * .05)), ("Z",)]
        c.path(t, fill=ramp[2], stroke=ramp[0], width=.28, capjoin=5)
    g = c.radgrad(-.3, -.3, S_ * .2, [(0, ramp[3]), (1, ramp[1])]); c.circle(0, 0, S_ * .13, fill=g, stroke=ramp[0], width=.28)

def ribbon_bow(c, sp, mv=0, PS=14.0, PP=40.0, GAP=5.0):
    r = PAL.accent("#e0568f")
    segs = ribbon(sp, -GAP / 2, GAP / 2)
    S(c, line_at(sp, 0), r[0], GAP, 0)
    S(c, line_at(sp, 0), r[1], GAP - .5, 0)
    S(c, line_at(sp, -GAP * .12), r[2], GAP * .55, 0); S(c, line_at(sp, -GAP * .2), r[3], GAP * .22, 0); S(c, line_at(sp, -GAP * .25), r[4], GAP * .08, 0, alpha=.8)
    for k, s in units(sp, PP, mv):
        with frame(c, sp, s): bow(c, PS, r)

# ------------------------------------------------------------------ zipper
def zipper(c, sp, mv=0, PS=8.0, PP=4.0):
    st = R("steel"); dk = R("dark")
    tape = PS * .34; ti = PS / 2 - tape           # inner edge of each tape
    for sg in (-1, 1):
        S(c, line_at(sp, sg * (PS / 2 - tape / 2)), dk[2], tape, 0); S(c, line_at(sp, sg * (PS / 2 - tape / 2)), dk[3], tape - .4, 0)
        dash_pieces(c, sp, sg * (PS / 2 - .6), (.9, .9), dk[1], .3, 0, 0, .8)                       # woven edge
    sl = sp.L * .22
    for k, s in units(sp, PP, mv):
        opened = s > sl
        for sg in (-1, 1):
            if not opened and (sg > 0) != (k % 2 == 0): continue
            tip = (-sg * PS * .05) if not opened else sg * (ti - PS * .17)
            with frame(c, sp, s):
                g = c.lingrad(0, 0, 0, 1, [(0, st[4]), (.5, st[2]), (1, st[1])]) if False else st[2]
                y0, y1 = sorted((sg * (ti - .1), tip))
                c.path(rrect_segs(-PP * .42, y0, PP * .84, y1 - y0, PP * .22), fill=g, stroke=st[0], width=.22, capjoin=5)
                c.path(rrect_segs(-PP * .3, y0 + .15, PP * .22, max(.1, y1 - y0 - .3), PP * .1), fill=st[4], stroke=None, alpha=.85)
    with frame(c, sp, sl):                                                    # slider with pull tab
        g = c.lingrad(0, -PS * .4, 0, PS * .4, [(0, st[4]), (.5, st[2]), (1, st[1])])
        c.path([("M", (-PP * 1.1, -PS * .38)), ("L", (PP * 1.0, -PS * .26)), ("L", (PP * 1.0, PS * .26)), ("L", (-PP * 1.1, PS * .38)), ("Z",)], fill=g, stroke=st[0], width=.3, capjoin=5)
        c.path(rrect_segs(-PP * .45, -PS * .13, PP * 1.6, PS * .26, PS * .1), fill=dk[2], stroke=dk[0], width=.2)
        c.path(rrect_segs(-PP * 2.4, -PS * .1, PP * 1.9, PS * .2, PS * .09), fill=g, stroke=st[0], width=.26)
        c.circle(-PP * 2.0, 0, PS * .05, fill=dk[2], stroke=None)

# ------------------------------------------------------------------ cobblestone
def cobblestone(c, sp, mv=0, PS=7.0, PP=8.0, GAP=12.0, SD=26):
    st = R("stone"); mo = R("dark")
    mt = mix(st[1], st[0], .35)
    S(c, line_at(sp, 0), st[0], GAP + .6, 0); S(c, line_at(sp, 0), mt, GAP, 0)
    rows = max(2, int(round(GAP / (PS * .9))))
    rh = GAP / rows
    for row in range(rows):
        b = -GAP / 2 + rh * (row + .5)
        for k, s in units(sp, PP, mv + (PP / 2 if row % 2 else 0)):
            rng = unit_rng(SD, 156, k * 7 + row)
            w = PP * (.9 + .09 * next(rng)) / 2; h = rh * (.88 + .08 * next(rng)) / 2
            pts = []
            for q in range(8):
                a = q * math.pi / 4 + .3; rr = 1 - .18 * next(rng)
                pts.append((w * rr * math.cos(a) * 1.05, h * rr * math.sin(a) * 1.05))
            x, y, tx, ty = sp.at(s); X, Y = sp.pt(s, b + (next(rng) - .5) * .4)
            tone = next(rng)
            with c.group(translate=(X, Y), rotate=math.degrees(math.atan2(ty, tx))):
                base = mix(st[2], st[3] if tone > .5 else st[1], abs(tone - .5) * .9)
                gr = c.radgrad(-w * .35, -h * .45, w * 1.3, [(0, mix(base, st[4], .35)), (.6, base), (1, mix(base, st[0], .45))])
                c.path(smooth_closed(pts), fill=gr, stroke=st[0], width=.26, capjoin=5)
                c.path([("M", (-w * .55, -h * .45)), ("C", (-w * .3, -h * .78), (w * .1, -h * .82), (w * .35, -h * .62))], fill=None, stroke=st[4], width=.28, alpha=.6, capjoin=1)

# ------------------------------------------------------------------ wood grain plank
def wood_plank(c, sp, mv=0, PS=14.0, PP=60.0, SD=27):
    wd = R("wood")
    kn = []
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 157, k); kn.append((s + (next(rng) - .5) * 14, (next(rng) - .5) * PS * .45, 1.4 + next(rng) * 1.2))
    def disp(s, b):                                                              # grain flows around knots
        d = 0.0
        for ks, kb, kr in kn:
            dx = s - ks; dy = b - kb
            d += kr * 1.6 * math.exp(-(dx * dx) / (2 * (kr * 5) ** 2)) * (1 if dy > 0 else -1) * math.exp(-(dy * dy) / (2 * (kr * 2.6) ** 2))
        return d
    c.path(ribbon(sp, -PS / 2, PS / 2), fill=wd[2], stroke=None)
    with c.clip_path(ribbon(sp, -PS / 2, PS / 2)):
        S(c, line_at(sp, -PS * .36), wd[3], PS * .3, 0, alpha=.45); S(c, line_at(sp, PS * .38), wd[1], PS * .28, 0, alpha=.4)
        n = 11
        for i in range(n):
            b0 = -PS / 2 + PS * (i + .5) / n
            f = lambda s, b0=b0, i=i: sp.pt(s, b0 + disp(s, b0) + .35 * noise1(SD + i, 157, s, 23.0))
            S(c, fit_curve(f, 0, sp.L, TOL, 10.0), wd[1] if i % 3 else wd[0], .18 + .08 * (i % 3), 1, alpha=.55)
        for ks, kb, kr in kn:
            for q in range(4):
                x, y = sp.pt(ks, kb)
                with c.group(translate=(x, y), rotate=sp.ang(ks)):
                    c.ellipse(0, 0, kr * (3.0 - q * .55), kr * (1.35 - q * .24), fill=wd[0] if q == 3 else None, stroke=wd[0], width=.22, alpha=.8 - q * .1)
    S(c, line_at(sp, -PS / 2 + .25), wd[4], .35, 0, alpha=.7)                       # bevelled top edge
    S(c, line_at(sp, PS / 2 - .2), wd[0], .5, 0, alpha=.7)
    for sg in (-1, 1): S(c, line_at(sp, sg * PS / 2), wd[0], .5, 0)
    for s in (2.6, sp.L - 2.6):                                                  # nail heads
        for b in (-PS * .28, PS * .28):
            x, y = sp.pt(s, b); g = c.radgrad(x - .2, y - .2, .8, [(0, "#e8ecf1"), (1, "#6b7280")]); c.circle(x, y, .55, fill=g, stroke=wd[0], width=.15)

# ------------------------------------------------------------------ fish and waves
def fish(c, S_, ramp, k):
    body = [("M", (S_ * .55, 0)), ("C", (S_ * .35, -S_ * .34), (-S_ * .15, -S_ * .34), (-S_ * .38, -S_ * .04)), ("L", (-S_ * .62, -S_ * .26)), ("C", (-S_ * .5, -S_ * .08), (-S_ * .5, S_ * .08), (-S_ * .62, S_ * .26)),
            ("L", (-S_ * .38, S_ * .04)), ("C", (-S_ * .15, S_ * .34), (S_ * .35, S_ * .34), (S_ * .55, 0)), ("Z",)]
    g = c.lingrad(0, -S_ * .3, 0, S_ * .3, [(0, ramp[3]), (.5, ramp[2]), (1, ramp[1])])
    c.path(body, fill=g, stroke=ramp[0], width=.3, capjoin=5)
    c.path([("M", (-S_ * .05, -S_ * .3)), ("C", (S_ * .05, -S_ * .5), (S_ * .2, -S_ * .48), (S_ * .22, -S_ * .27))], fill=ramp[1], stroke=ramp[0], width=.25, capjoin=5)   # dorsal fin
    for q in range(5):                                                             # scales
        x = -S_ * .25 + q * S_ * .13
        c.path([("M", (x, -S_ * .08)), ("C", (x + S_ * .06, -S_ * .02), (x + S_ * .06, S_ * .08), (x, S_ * .14))], fill=None, stroke=ramp[1], width=.18, alpha=.7)
    c.path([("M", (S_ * .3, -S_ * .22)), ("C", (S_ * .24, -S_ * .05), (S_ * .24, S_ * .05), (S_ * .3, S_ * .22))], fill=None, stroke=ramp[0], width=.22, alpha=.6)           # gill
    c.circle(S_ * .36, -S_ * .08, S_ * .055, fill="#ffffff", stroke=ramp[0], width=.15); c.circle(S_ * .375, -S_ * .08, S_ * .028, fill="#101216", stroke=None)

def fish_waves(c, sp, mv=0, PS=10.0, PP=32.0, SD=28):
    bl = R("ice")
    for off, col, w, a in ((-PS * .82, bl[1], .9, 1.0), (PS * .82, bl[1], .9, 1.0), (-PS * .82 - 1.1, bl[3], .5, .9), (PS * .82 - 1.1, bl[3], .5, .9)):
        phase = 0 if off < 0 or True else 0
        f = lambda s, off=off: sp.pt(s, off + 1.6 * math.sin(2 * math.pi * (s - mv) / 16.0))
        S(c, fit_curve(f, 0, sp.L, TOL, 4.0), col, w, 1, alpha=a)
    for k, s in units(sp, PP, mv):
        cr = PAL.cyc("fish", k)
        with frame(c, sp, s): fish(c, PS, cr, k)

# ------------------------------------------------------------------ existing kinds redrawn: beads, railroad, chain, stitches, hearts, stars
def beads(c, sp, mv=0, PS=5.0, PP=9.0, SD=29):
    S(c, line_at(sp, 0), "#6b7079", .4, 1)
    for k, s in units(sp, PP, mv):
        x, y = sp.pt(s, 0); r = PS / 2; cr = ramp_from(["#2a6fd6", "#e0302a", "#f2c200", "#2e9e44"][k % 4]) if False else R("dark")
        g = c.radgrad(x, y, r * 1.05, [(0, cr[4]), (.5, cr[2]), (1, cr[0])], fx=x - r * .35, fy=y - r * .38)
        c.circle(x, y, r, fill=g, stroke=cr[0], width=.2)
        c.ellipse(x - r * .38, y - r * .42, r * .26, r * .15, fill="#ffffff", stroke=None, alpha=.85)

def railroad(c, sp, mv=0, PS=9.0, PP=7.0, SD=30):
    wd = R("wood"); st = R("steel"); gv = R("stone")
    S(c, line_at(sp, 0), gv[3], PS * 1.15, 0, alpha=.35)
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 20, k); tn = (next(rng) - .5) * .3
        a = sp.pt(s, -PS / 2 * 1.02); b = sp.pt(s, PS / 2 * 1.02)
        with frame(c, sp, s, rot=0):
            g = c.lingrad(0, -PS / 2, 0, PS / 2, [(0, mix(wd[3], wd[1], .5 + tn)), (1, mix(wd[2], wd[0], .3 + tn))])
            c.path(rrect_segs(-PP * .2, -PS / 2, PP * .4, PS, .3), fill=g, stroke=wd[0], width=.2)
            c.line(-PP * .05, -PS * .45, -PP * .05, PS * .45, stroke=wd[4], width=.15, alpha=.5)
    for sg in (-1, 1):
        tube_sp(c, sp, 1.0, st, d=sg * PS * .3, cap=0, layers=5, outline=.18)
        S(c, line_at(sp, sg * PS * .3 - .1), st[4], .2, 0, alpha=.8)

def chain(c, sp, mv=0, PS=9.0, PP=8.0, SD=31):
    st = R("steel"); items = units(sp, PP, mv)
    W, H = PP * 1.05, PS * .62
    def face(k, s):
        with frame(c, sp, s):
            g = c.lingrad(0, -H / 2, 0, H / 2, [(0, st[4]), (.4, st[3]), (1, st[1])])
            c.path(stadium(W + 1.6, H + 1.0, (H + 1.0) / 2) + stadium(W - 2.0, H - 2.2, (H - 2.2) / 2), fill=g, stroke=st[0], width=.3, capjoin=5, evenodd=True)
            c.path(stadium(W - 2.0, H - 2.2, (H - 2.2) / 2), fill=None, stroke=st[0], width=.2, alpha=.8)
            c.line(-W * .3, -H / 2 - .2, W * .3, -H / 2 - .2, stroke="#ffffff", width=.3, capjoin=1, alpha=.8)
    def edge(k, s, clip=None):
        with frame(c, sp, s):
            if clip: cm = c.clip_rect(*clip); cm.__enter__()
            h = H * .34
            g = c.lingrad(0, -h / 2, 0, h / 2, [(0, st[4]), (.5, st[2]), (1, st[0])])
            c.path(stadium(W + 1.6, h + .6, (h + .6) / 2), fill=g, stroke=st[0], width=.28, capjoin=5)
            if clip: cm.__exit__(None, None, None)
    for k, s in items:
        (face if k % 2 == 0 else edge)(k, s)
    for k, s in items:                                          # the edge-on link passes over its left neighbour
        if k % 2: edge(k, s, clip=(-W / 2 - 1.0, -H, 2.6, 2 * H))

def stitches(c, sp, mv=0, PS=6.0, PP=8.0, SD=32):
    th = R("dark")
    for k, s in units(sp, PP, mv):
        rng = unit_rng(SD, 102, k); j = (next(rng) - .5) * .6
        a = sp.pt(s - PS / 2, 0); b = sp.pt(s + PS / 2, 0)
        S(c, [("M", (a[0], a[1] + .35)), ("L", (b[0], b[1] + .35))], "#000000", 1.0, 1, alpha=.18)
        S(c, [("M", a), ("C", (a[0] + PS * .3, a[1] + j), (b[0] - PS * .3, b[1] - j), b)], th[1], .9, 1)
        S(c, [("M", (a[0] + .3, a[1] - .2)), ("L", (b[0] - .3, b[1] - .2))], th[4], .2, 1, alpha=.8)

def heart_segs(S_):
    return [("M", (0, S_ * .38)), ("C", (-S_ * .15, S_ * .26), (-S_ * .5, S_ * .08), (-S_ * .5, -S_ * .16)), ("C", (-S_ * .5, -S_ * .42), (-S_ * .12, -S_ * .5), (0, -S_ * .22)),
            ("C", (S_ * .12, -S_ * .5), (S_ * .5, -S_ * .42), (S_ * .5, -S_ * .16)), ("C", (S_ * .5, S_ * .08), (S_ * .15, S_ * .26), (0, S_ * .38)), ("Z",)]

def hearts(c, sp, mv=0, PS=8.0, PP=14.0, SD=33):
    rd = PAL.accent("#d02a2a")
    for k, s in units(sp, PP, mv):
        with frame(c, sp, s, rot=90 * 0):
            g = c.radgrad(-PS * .12, -PS * .12, PS * .6, [(0, rd[4]), (.35, rd[3]), (.75, rd[2]), (1, rd[1])], fx=-PS * .2, fy=-PS * .18)
            c.path(heart_segs(PS), fill=g, stroke=rd[0], width=max(.25, PS * .04), capjoin=5)
            c.path([("M", (-PS * .33, -PS * .24)), ("C", (-PS * .38, -PS * .36), (-PS * .22, -PS * .4), (-PS * .12, -PS * .3))], fill=None, stroke="#ffffff", width=PS * .05, alpha=.8, capjoin=1)

def star_segs(S_, inner=.45, rr=.0):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5; r = S_ * (.5 if i % 2 == 0 else .5 * inner)
        pts.append((r * math.cos(a), r * math.sin(a)))
    return pts

def stars(c, sp, mv=0, PS=8.0, PP=14.0, SD=34):
    gd = PAL.accent("#e8b800")
    for k, s in units(sp, PP, mv):
        with frame(c, sp, s, rot=90):
            pts = star_segs(PS)
            g = c.radgrad(0, 0, PS * .55, [(0, gd[4]), (.4, gd[3]), (.8, gd[2]), (1, gd[1])], fx=-PS * .12, fy=-PS * .15)
            c.polygon(pts, fill=g, stroke=gd[0], width=max(.28, PS * .035), capjoin=5)
            for i in range(5):                                           # facet creases
                a = -math.pi / 2 + i * 2 * math.pi / 5
                c.line(0, 0, PS * .5 * math.cos(a), PS * .5 * math.sin(a), stroke=gd[1], width=.18, alpha=.55, capjoin=1)
            c.circle(-PS * .1, -PS * .12, PS * .05, fill="#ffffff", stroke=None, alpha=.8)

ART_C = {"quilt_seam": quilt_seam, "picket_fence": picket_fence, "vine": vine, "flowers": flowers, "footprints": footprints, "paw_prints": paw_prints,
         "tire_tracks": tire_tracks, "lightning": lightning, "music_notes": music_notes, "confetti": confetti, "ribbon_bow": ribbon_bow, "zipper": zipper,
         "cobblestone": cobblestone, "wood_plank": wood_plank, "fish_waves": fish_waves, "beads": beads, "railroad": railroad, "chain": chain,
         "stitches": stitches, "hearts": hearts, "stars": stars}
