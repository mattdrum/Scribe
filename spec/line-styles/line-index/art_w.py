"""Reference recipes, part W: analytic waveforms and hand-drawn kinds (ADR v02-12 section 6.3).

Smooth waves (sine, damped, AM, FM, chirp, Gaussian, rectified, exponential) are generated analytically
and fitted with Hermite cubics to TOL; piecewise-linear waves (triangle, saw, square, pulse, staircase,
NRZ, Manchester, ECG, noise lattice) are exact polylines whose slanted pieces follow the spine as true
curves and whose edges are exact normals to the spine (so square waves stay square on curves)."""
import math
from art_core import *
from art_a import S, line_at, barbed_steel, strands
from art_b import units

R = PAL.ramp
INK = "#1b1f2a"

def _join(pieces):
    out = []
    for p in pieces:
        if not p: continue
        if out and p[0][0] == "M": out.append(("L", p[0][1])); out += p[1:]
        else: out += p
    return out

def smooth(sp, g, amp, wl, phase=0.0, mv=0.0, side=1):
    return fit_curve(lambda s: sp.pt(s, side * amp * g(s)), 0.0, sp.L, TOL, max(1.0, wl / 4))

def pieces_cycles(sp, cyc, amp, wl, phase=0.0, mv=0.0, side=1, cycles_per=1):
    """one fitted piece per cycle; cyc(u) -> value for u in [0, 1]; adjacent pieces joined by exact normals"""
    segs = []; k = math.floor(phase) - 2
    while True:
        s0 = (k - phase) * wl + mv
        if s0 > sp.L: break
        a, b = max(s0, 0.0), min(s0 + wl, sp.L)
        if b - a > 1e-6:
            segs.append(fit_curve(lambda s, s0=s0: sp.pt(s, side * amp * cyc((s - s0) / wl)), a, b, TOL, max(1.0, wl / 4)))
        k += 1
    return _join(segs)

def pw(sp, verts, amp, wl, phase=0.0, mv=0.0, side=1):
    """verts: [(cycle position, value)] over all cycles, ascending; exact polyline with curved slanted pieces"""
    pts = [((u - phase) * wl + mv, side * amp * v) for u, v in verts]
    segs = []
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if s1 < 0 or s0 > sp.L: continue
        if s1 - s0 < 1e-7:
            if 0 <= s0 <= sp.L: segs.append([("M", sp.pt(s0, v0)), ("L", sp.pt(s0, v1))])
            continue
        t0 = max(0.0, (0 - s0) / (s1 - s0)); t1 = min(1.0, (sp.L - s0) / (s1 - s0))
        if t1 <= t0: continue
        segs.append(fit_curve(lambda t: sp.pt(s0 + (s1 - s0) * t, v0 + (v1 - v0) * t), t0, t1, TOL, .25 if (s1 - s0) > 3 else 1))
    return _join(segs)

def cycle_verts(sp, wl, phase, mv, cyc_list):
    out = []; k = math.floor(phase) - 2
    while (k - phase) * wl + mv < sp.L + wl:
        for du, v in cyc_list: out.append((k + du, v))
        k += 1
    return out

WIDTH = 1.3
def draw(c, segs, w=None, col=INK, cap=1, join=1):
    w = WIDTH if w is None else w
    S(c, segs, col, w, cap, join=join)

PRESET = dict(amp=4.0, wl=14.0, phase=0.0)

def sine(c, sp, mv=0, PS=4.0, PP=14.0, PH=0.0):
    draw(c, smooth(sp, lambda s: math.sin(2 * math.pi * ((s - mv) / PP + PH)), PS, PP))
def wavy(c, sp, mv=0, PS=2.0, PP=20.0, PH=0.0): sine(c, sp, mv, PS, PP, PH)
def damped(c, sp, mv=0, PS=6.0, PP=12.0, PH=0.0, DA=1.4):
    draw(c, smooth(sp, lambda s: math.sin(2 * math.pi * ((s - mv) / PP + PH)) * math.exp(-DA * s / PP), PS, PP))
def am(c, sp, mv=0, PS=5.0, PP=6.0, PH=0.0, DP=.85, MC=2.5):
    draw(c, smooth(sp, lambda s: math.sin(2 * math.pi * ((s - mv) / PP + PH)) * (1 - DP * (.5 + .5 * math.cos(2 * math.pi * MC * s / sp.L))), PS, PP))
def fm(c, sp, mv=0, PS=4.0, PP=9.0, PH=0.0, DP=4.0, MC=1.5):
    draw(c, smooth(sp, lambda s: math.sin(2 * math.pi * ((s - mv) / PP + PH) + DP * math.sin(2 * math.pi * MC * s / sp.L)), PS, PP))
def chirp(c, sp, mv=0, PS=4.0, PP=12.0, PH=0.0, RT=4.0):
    """wavelength grows linearly from PP at the start to PP x RT at the end (RT = end/start wavelength ratio)"""
    Lm = sp.L
    if abs(RT - 1) < 1e-9: ph = lambda s: s / PP
    else: ph = lambda s: Lm / (PP * (RT - 1)) * math.log(1 + (RT - 1) * s / Lm)
    draw(c, smooth(sp, lambda s: math.sin(2 * math.pi * (ph(max(0.0, s - mv)) + PH)), PS, PP / max(1.0, RT)))
def gaussian(c, sp, mv=0, PS=7.0, PP=26.0, PH=0.0, DU=.12):
    draw(c, pieces_cycles(sp, lambda u: math.exp(-((u - .5) ** 2) / (2 * DU ** 2)), PS, PP, PH, mv))
def halfwave(c, sp, mv=0, PS=6.0, PP=14.0, PH=0.0):
    draw(c, pieces_cycles(sp, lambda u: max(0.0, math.sin(2 * math.pi * u)), PS, PP, PH, mv))
def fullwave(c, sp, mv=0, PS=6.0, PP=14.0, PH=0.0):
    draw(c, pieces_cycles(sp, lambda u: abs(math.sin(math.pi * u)), PS, PP, PH, mv))
def expdecay(c, sp, mv=0, PS=5.0, PP=22.0, PH=0.0, DA=4.0):
    draw(c, pieces_cycles(sp, lambda u: 2 * math.exp(-DA * u) - 1, PS, PP, PH, mv))
def expcharge(c, sp, mv=0, PS=5.0, PP=22.0, PH=0.0, DA=4.0):
    draw(c, pieces_cycles(sp, lambda u: 1 - 2 * math.exp(-DA * u), PS, PP, PH, mv))

def _pw(cyc_list, PS, PP, PH, w=None, cap=0, join=0):
    def f(c, sp, mv=0, PS=PS, PP=PP, PH=PH, **k):
        draw(c, pw(sp, cycle_verts(sp, PP, PH, mv, cyc_list), PS, PP, PH, mv), w, INK, cap, join)
    return f
triangle = _pw([(0, 0), (.25, 1), (.75, -1)], 4.0, 14.0, 0.0, cap=1, join=1)
zigzag = _pw([(0, 0), (.25, 1), (.75, -1)], 4.0, 9.0, 0.0, cap=1, join=1)
sawtooth = _pw([(0, -1), (1, 1)], 4.0, 14.0, 0.0)
revsaw = _pw([(0, 1), (1, -1)], 4.0, 14.0, 0.0)
def square(c, sp, mv=0, PS=4.0, PP=16.0, PH=0.0, DU=.5):
    draw(c, pw(sp, cycle_verts(sp, PP, PH, mv, [(0, 1), (DU, 1), (DU, -1), (1, -1)]), PS, PP, PH, mv), None, INK, 0, 0)
def pulse(c, sp, mv=0, PS=7.0, PP=16.0, PH=0.0, DU=.25):
    draw(c, pw(sp, cycle_verts(sp, PP, PH, mv, [(0, 1), (DU, 1), (DU, 0), (1, 0)]), PS, PP, PH, mv), None, INK, 0, 0)
def staircase(c, sp, mv=0, PS=4.0, PP=24.0, PH=0.0, ST=4):
    cl = []
    for i in range(ST):
        lv = -1 + 2 * i / (ST - 1); cl += [(i / ST, lv), ((i + 1) / ST, lv)]
    draw(c, pw(sp, cycle_verts(sp, PP, PH, mv, cl), PS, PP, PH, mv), None, INK, 0, 0)
def pwm(c, sp, mv=0, PS=6.0, PP=16.0, PH=0.0):
    out = []; k = math.floor(PH) - 2
    while (k - PH) * PP + mv < sp.L + PP:
        d = [.25, .5, .75, .5][k % 4]; out += [(k, 1), (k + d, 1), (k + d, 0), (k + 1, 0)]; k += 1
    draw(c, pw(sp, out, PS, PP, PH, mv), None, INK, 0, 0)
BITS = [1, 0, 1, 1, 0, 0, 1, 0]
def nrz(c, sp, mv=0, PS=4.0, PP=12.0, PH=0.0):
    out = []; k = math.floor(PH) - 2
    while (k - PH) * PP + mv < sp.L + PP:
        v = 1 if BITS[k % 8] else -1; out += [(k, v), (k + 1, v)]; k += 1
    draw(c, pw(sp, out, PS, PP, PH, mv), None, INK, 0, 0)
def manchester(c, sp, mv=0, PS=4.0, PP=12.0, PH=0.0):
    out = []; k = math.floor(PH) - 2
    while (k - PH) * PP + mv < sp.L + PP:
        b = BITS[k % 8]; a, z = (1, -1) if b else (-1, 1); out += [(k, a), (k + .5, a), (k + .5, z), (k + 1, z)]; k += 1
    draw(c, pw(sp, out, PS, PP, PH, mv), None, INK, 0, 0)
ECG = [(0, 0), (.12, 0), (.17, .18), (.22, 0), (.30, 0), (.33, -.15), (.37, 1.0), (.41, -.35), (.45, 0), (.55, 0), (.62, .3), (.72, 0), (1, 0)]
def ecg(c, sp, mv=0, PS=7.0, PP=40.0, PH=0.0):
    draw(c, pw(sp, cycle_verts(sp, PP, PH, mv, ECG[:-1]), PS, PP, PH, mv), None, INK, 1, 0)
def noise(c, sp, mv=0, PS=4.0, PP=10.0, SD=7):
    rnd = unit_rng(SD, 58, 0); n = int(sp.L / PP * 2) + 6
    kn = [(next(rnd) * 255 // 1 - 127.5) / 127.5 for _ in range(n)]
    verts = [(j / 2, kn[j % n]) for j in range(n)]
    draw(c, pw(sp, verts, PS, PP, 0, mv), None, INK, 1, 1)

# ------------------------------------------------------------------ hand-drawn kinds (seeded)
def sketchy(c, sp, mv=0, PS=1.0, PP=7.0, SD=11):
    for i, (w, a, col) in enumerate(((.85, .9, "#2b2f3a"), (.5, .5, "#4a4f5c"), (.35, .35, "#6b7080"))):
        f = lambda s, i=i: sp.pt(s, PS * (noise1(SD + i * 7, 110, s, PP) + .35 * noise1(SD + i * 7 + 3, 110, s, PP / 2.6)))
        S(c, fit_curve(f, 0, sp.L, TOL, PP / 2), col, w, 1, alpha=a)

def brush(c, sp, mv=0, PS=3.6, SD=0):
    w = lambda s: PS / 2 * (.72 + .28 * noise1(SD + 5, 111, s, 17.0)) * min(1, math.sin(math.pi * min(1, max(.04, s / sp.L))) * 2.5) ** .6
    c.path(ribbon(sp, lambda s: -w(s), lambda s: w(s)), fill="#1b1f2a", stroke=None)
    for i in range(-3, 4):                                                  # bristle streaks
        f = lambda s, i=i: sp.pt(s, i * PS * .11 + .2 * noise1(SD + 20 + i, 111, s, 9.0))
        S(c, fit_curve(f, sp.L * .03, sp.L * .97, TOL, 6.0), "#ffffff", .12, 1, alpha=.28)

def chalk(c, sp, mv=0, PS=.9, PP=3.0, WD=2.2, SD=5):
    base = "#7f8794"
    for i in range(3):
        f = lambda s, i=i: sp.pt(s, (i - 1) * WD * .28 + PS * noise1(SD + i, 112, s, PP * 3))
        S(c, fit_curve(f, 0, sp.L, TOL, PP * 2), base, WD * .55, 1, alpha=.55)
    n = int(sp.L * 2.4)
    for q in range(n):
        rng = unit_rng(SD, 112, q); s = next(rng) * sp.L; b = (next(rng) - .5) * WD * 1.5
        x, y = sp.pt(s, b); c.circle(x, y, .12 + .12 * next(rng), fill="#ffffff", stroke=None, alpha=.55)
        if next(rng) > .7: c.circle(x, y + .1, .1, fill="#4a4f5c", stroke=None, alpha=.5)

def torn(c, sp, mv=0, PS=2.2, PP=5.0, SD=3):
    n = int(sp.L / PP * 2) + 4; verts = []
    for j in range(n):
        rng = unit_rng(SD, 113, j); verts.append((j / 2, (next(rng) - .5) * 2))
    segs = pw(sp, verts, PS, PP, 0, 0)
    back = reverse_segs(offset_curve(sp, -PS * 3))          # inner edge: constant depth along the curve normal, so the strip keeps its width on curves
    c.path(segs + [("L", back[0][1])] + back[1:] + [("Z",)], fill="#f1eee6", stroke=None, alpha=.8)
    S(c, segs, "#1b1f2a", 1.0, 1, join=0)
    verts2 = [(u, v * .8 - .45) for u, v in verts]
    S(c, pw(sp, verts2, PS, PP, 0, 0), "#9aa0ac", .4, 1, alpha=.6, join=0)

def barbed_wire(c, sp, mv=0, PS=5.0, PP=10.0):
    r = R("steel")
    strands(c, sp, 2, 3.0, 9.0, r, mv)
    for k, s in units(sp, PP, mv):
        with frame(c, sp, s):
            sg = 1 if k % 2 else -1
            c.ellipse(0, 0, 1.0, 1.7, fill=r[2], stroke=r[0], width=.3)
            for dx in (-1, 1):
                c.polygon([(0, 0), (dx * PS * .38, sg * PS * .5), (dx * PS * .3, sg * PS * .42)], fill=r[1], stroke=r[0], width=.3, capjoin=5)

def dots(c, sp, mv=0, PS=2.0, PP=6.0):
    """kind 3: filled circles of diameter PS at spacing PP (not round-capped dashes), independent of WIDTH"""
    pos, _ = sp.positions(PP, mv)
    for s in pos:
        x, y, *_ = sp.at(s); c.circle(x, y, PS / 2, fill="#1b1f2a", stroke=None)

ART_W = {3: dots, 8: zigzag, 9: sine, 7: wavy, 50: square, 51: triangle, 52: sawtooth, 53: pulse, 54: damped, 55: am, 56: fm, 57: chirp, 58: noise,
         79: revsaw, 80: halfwave, 81: fullwave, 82: staircase, 83: expdecay, 84: expcharge, 85: pwm, 86: gaussian, 87: ecg, 88: nrz, 89: manchester,
         110: sketchy, 111: brush, 112: chalk, 113: torn, 108: barbed_wire}
