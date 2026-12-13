"""Geometry core of the 0.2 line-style reference implementation (ADR v02-12 section 6.3).

Everything a receiver needs to build the realistic kinds:
  Spine        a path made of cubic Beziers: exact arc length, exact tangent (not chords)
  fit_curve    adaptive Hermite-cubic fit of any analytic f(s) with a bounded error (TOL)
  ribbon       closed Bezier outline between two offset functions (bands, culms, planks)
  tube         multi-layer shaded band: outline, shade, base, light, specular (cylinder look)
  Palette      material ramps (outline, shade, base, light, spec) in colour or mono mode
  unit_rng     deterministic xorshift32 stream keyed by (seed, kind, unit index)
Units live in a local frame: +a along the tangent, +b to the RIGHT of travel (screen y down).
"""
import math
from lineproto import Path
from fcanvas import mix, parse_color, hexc, Grad, circle_segs, rrect_segs, poly_segs, KAPPA

TOL = 0.02          # reference flatness / fit error in grid units (receivers must meet <= 0.05)

# ------------------------------------------------------------------ vector helpers
def add(a, b): return (a[0] + b[0], a[1] + b[1])
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def mul(a, k): return (a[0] * k, a[1] * k)
def dist(a, b): return math.hypot(a[0] - b[0], a[1] - b[1])
def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
            u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1])
def dbez(p0, p1, p2, p3, t):
    u = 1 - t
    return (3 * u * u * (p1[0] - p0[0]) + 6 * u * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]),
            3 * u * u * (p1[1] - p0[1]) + 6 * u * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1]))

# ------------------------------------------------------------------ Spine
class Spine(Path):
    """chain of cubic Beziers [(p0,c1,c2,p3), ...]. Subclasses the ADR 0016 Path so legacy recipes
    still work on its dense polyline; art recipes use the exact at()/pt() below."""
    def __init__(self, cubics):
        self.cubics = cubics
        self._tab = []                      # per cubic: cumulative lengths at N+1 parameters
        N = 160; total = 0.0; self._off = []
        for c in cubics:
            ts = [i / N for i in range(N + 1)]
            pts = [bez(*c, t) for t in ts]
            cum = [0.0]
            for a, b in zip(pts, pts[1:]): cum.append(cum[-1] + dist(a, b))
            self._off.append(total); self._tab.append(cum); total += cum[-1]
        self.Lx = total
        dense = []
        for c in cubics:
            m = max(8, int(sum(dist(c[i], c[i + 1]) for i in range(3)) / 0.5))
            dense += [bez(*c, i / m) for i in range(m + (0 if c is not cubics[-1] else 1))]
        Path.__init__(self, dense)
        self.L = self.Lx

    @classmethod
    def line(cls, a, b):
        return cls([(a, lerp(a, b, 1 / 3), lerp(a, b, 2 / 3), b)])

    def _locate(self, s):
        s = min(max(s, 0.0), self.Lx)
        lo, hi = 0, len(self.cubics) - 1
        while lo < hi:
            m = (lo + hi + 1) // 2
            if self._off[m] <= s: lo = m
            else: hi = m - 1
        cum = self._tab[lo]; r = s - self._off[lo]
        a, b = 0, len(cum) - 1
        while b - a > 1:
            m = (a + b) // 2
            if cum[m] <= r: a = m
            else: b = m
        seg = cum[b] - cum[a] or 1e-9
        t = (a + (r - cum[a]) / seg) / (len(cum) - 1)
        return lo, t

    def at(self, s):
        i, t = self._locate(s)
        c = self.cubics[i]; x, y = bez(*c, t); dx, dy = dbez(*c, t)
        l = math.hypot(dx, dy) or 1.0
        return x, y, dx / l, dy / l

    def pt(self, s, d=0.0):
        """point at arc length s, offset d to the RIGHT of travel (screen right for a left-to-right path)"""
        x, y, tx, ty = self.at(s)
        return (x - ty * d, y + tx * d)

    def ang(self, s):
        x, y, tx, ty = self.at(s); return math.degrees(math.atan2(ty, tx))

    def positions(self, spacing, phase=0.0, fit=True):
        n = int(self.L // spacing)
        off = (self.L - (n - 1) * spacing) / 2 if n else 0
        ph = phase % spacing
        return [s for s in (off + k * spacing + ph for k in range(-1, n + 1)) if 0 <= s <= self.L], spacing

# ------------------------------------------------------------------ adaptive Hermite fit
def _num_d(f, s, h=1e-3):
    a, b = f(s - h), f(s + h)
    return ((b[0] - a[0]) / (2 * h), (b[1] - a[1]) / (2 * h))

def fit_curve(f, s0, s1, tol=TOL, max_step=None, depth=14):
    """segs approximating the analytic curve f(s) on [s0, s1] by Hermite cubics. Each piece is
    split until its cubic is within tol of f at t = 1/8 .. 7/8 (so the error bound is checked,
    not assumed). Returns [('M',p0), ('C',c1,c2,e), ...]."""
    out = [("M", f(s0))]
    def rec(a, b, pa, pb, da, db, d):
        h = b - a
        c1 = (pa[0] + da[0] * h / 3, pa[1] + da[1] * h / 3); c2 = (pb[0] - db[0] * h / 3, pb[1] - db[1] * h / 3)
        ok = d >= depth or all(dist(bez(pa, c1, c2, pb, t), f(a + t * h)) <= tol for t in (.125, .25, .5, .75, .875))
        if ok:
            out.append(("C", c1, c2, pb)); return
        m = (a + b) / 2; pm = f(m); dm = _num_d(f, m)
        rec(a, m, pa, pm, da, dm, d + 1); rec(m, b, pm, pb, dm, db, d + 1)
    step = max_step or (s1 - s0)
    n = max(1, int(math.ceil((s1 - s0) / step)))
    for i in range(n):
        a = s0 + (s1 - s0) * i / n; b = s0 + (s1 - s0) * (i + 1) / n
        rec(a, b, f(a), f(b), _num_d(f, a), _num_d(f, b), 0)
    return out

def offset_curve(sp, d, s0=0.0, s1=None, tol=TOL):
    s1 = sp.L if s1 is None else s1
    f = (lambda s: sp.pt(s, d(s))) if callable(d) else (lambda s: sp.pt(s, d))
    return fit_curve(f, s0, s1, tol, max_step=12.0)

def reverse_segs(segs):
    """reverse a [M, C...] chain"""
    pts = [segs[0][1]]; cs = []
    for sg in segs[1:]:
        if sg[0] == "C": cs.append((pts[-1], sg[1], sg[2], sg[3])); pts.append(sg[3])
        else: cs.append((pts[-1], pts[-1], sg[1], sg[1])); pts.append(sg[1])
    out = [("M", pts[-1])]
    for p0, c1, c2, p3 in reversed(cs): out.append(("C", c2, c1, p0))
    return out

def ribbon(sp, d_left, d_right, s0=0.0, s1=None, tol=TOL, cap=None):
    """closed outline between two offsets (right-of-travel offsets d_a(s) and d_b(s))"""
    s1 = sp.L if s1 is None else s1
    a = offset_curve(sp, d_left, s0, s1, tol); b = reverse_segs(offset_curve(sp, d_right, s0, s1, tol))
    return a + [("L", b[0][1])] + b[1:] + [("Z",)]

def smooth_closed(pts, k=0.5):
    """closed Catmull-Rom through pts as cubic Beziers (true curve through the points)"""
    n = len(pts); out = [("M", pts[0])]
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        out.append(("C", c1, c2, p2))
    return out + [("Z",)]

def smooth_open(pts, k=0.5):
    n = len(pts); out = [("M", pts[0])]
    for i in range(n - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]; p1 = pts[i]; p2 = pts[i + 1]; p3 = pts[i + 2] if i + 2 < n else pts[i + 1]
        c1 = (p1[0] + (p2[0] - p0[0]) * k / 3, p1[1] + (p2[1] - p0[1]) * k / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * k / 3, p2[1] - (p3[1] - p1[1]) * k / 3)
        out.append(("C", c1, c2, p2))
    return out

def xf(segs, fn):
    return [(sg[0],) + tuple(fn(p) for p in sg[1:]) for sg in segs]

# ------------------------------------------------------------------ seeded variation
def unit_rng(seed, kind, k):
    """deterministic stream for unit k (xorshift32 seeded from (SD, kind, k)); independent of where
    the path starts, so zoom, scroll and re-flow never change a unit's look"""
    x = (seed * 0x9E3779B1 + kind * 0x85EBCA6B + (k + 1) * 0xC2B2AE35) & 0xFFFFFFFF or 1
    for _ in range(3):
        x ^= (x << 13) & 0xFFFFFFFF; x ^= x >> 17; x ^= (x << 5) & 0xFFFFFFFF
    while True:
        x ^= (x << 13) & 0xFFFFFFFF; x ^= x >> 17; x ^= (x << 5) & 0xFFFFFFFF
        yield x / 4294967296.0

def noise1(seed, kind, s, wl):
    """smooth seeded 1-D value noise in [-1, 1] (C1 smoothstep between lattice values)"""
    u = s / wl; i = math.floor(u); f = u - i; f = f * f * (3 - 2 * f)
    def v(j): return next(unit_rng(seed, kind, j)) * 2 - 1
    return v(i) * (1 - f) + v(i + 1) * f

# ------------------------------------------------------------------ palette (material ramps)
RAMPS = {   # outline, shade, base, light, spec  (colour mode defaults; themes may override the slots)
    "copper":  ("#5e3212", "#99561f", "#c47a35", "#e6a869", "#fde6c4"),
    "enamel":  ("#5c2208", "#963f14", "#c4602b", "#e88f57", "#ffd7b4"),
    "steel":   ("#2f343b", "#5f6670", "#8f97a2", "#c3c9d1", "#ffffff"),
    "alu":     ("#656d75", "#9aa2aa", "#c3c9cf", "#e3e7ea", "#ffffff"),
    "brick":   ("#4f2119", "#86402e", "#b4573f", "#cf7656", "#eba98b"),
    "mortar":  ("#6e6860", "#a39d92", "#c9c3b8", "#e1ddd3", "#f4f1ea"),
    "bamboo":  ("#43541a", "#7d9232", "#adc455", "#d3e48a", "#f0f7c4"),
    "leaf":    ("#1d5a24", "#2f8334", "#4aa447", "#7cc765", "#c4eea6"),
    "rope":    ("#5a3f1c", "#8d6a38", "#c19a5b", "#e1c488", "#f6e8c3"),
    "wood":    ("#5a3a1c", "#8f6234", "#c39560", "#dfba8a", "#f3dcb8"),
    "asphalt": ("#23262d", "#3a3e47", "#4f545f", "#6b717d", "#9097a3"),
    "road":    ("#3b3f48", "#5b6070", "#767c8b", "#a9aebb", "#e2e5ea"),
    "paper":   ("#9a9690", "#cfcbc2", "#f1eee6", "#fbfaf6", "#ffffff"),
    "gold":    ("#7a5a08", "#b8870d", "#e0ad1e", "#f4cf5c", "#fff3bd"),
    "green":   ("#1e4a22", "#2f6e36", "#3f8a45", "#69b06c", "#b5dcb3"),
    "ice":     ("#3a78a6", "#78b4dc", "#b2dbf2", "#dcf0fb", "#ffffff"),
    "stone":   ("#3c3a36", "#6a665f", "#938e85", "#b7b2a8", "#dedad2"),
    "wire_green": ("#173a1c", "#235a2b", "#2f7a3a", "#4a9a55", "#9fd3a6"),
    "dirt":    ("#5a4326", "#8a6a3c", "#b99461", "#d6b987", "#efdcb4"),
    "grass":   ("#2d6a2c", "#468c3f", "#6aae56", "#8fcb74", "#c6ecaa"),
    "pearl":   ("#a49a92", "#cfc7c0", "#eee9e4", "#faf7f3", "#ffffff"),
    "dark":    ("#101216", "#23262d", "#3a3e47", "#5b6070", "#9097a3"),
    "ginger":  ("#5c3414", "#8e4f1f", "#b8742e", "#d99a52", "#f1c58a"),
    "popcorn": ("#b99a52", "#e3cf93", "#f6ecc6", "#fffaea", "#ffffff"),
    "mud":     ("#3a2f26", "#5a4a3c", "#7a6552", "#9a8670", "#bca98f"),
}
CYCLES = {   # colour-cycling slots (base colour per cycle index)
    "bulb":   ["#e0302a", "#f2c200", "#2e9e44", "#2a6fd6", "#e0701c"],
    "flag":   ["#d02a2a", "#f2c200", "#2a6fd6", "#2e9e44", "#e0568f"],
    "party":  ["#e0302a", "#2a6fd6", "#f2c200", "#2e9e44", "#e0568f", "#7b2fa0"],
    "petal":  ["#e0568f", "#f2c200", "#b06ad8", "#f28c28", "#e0302a"],
    "paper":  ["#e0302a", "#2e9e44", "#f2c200", "#2a6fd6"],
    "note":   ["#1b1f2a", "#6a2c91", "#1b1f2a", "#b0306a"],
    "fish":   ["#3d7fbf", "#f29e4c", "#4fae8a", "#d9625c"],
}

class Palette:
    """Resolves material ramps. line=None: the kind's natural accent colour is used where a kind
    marks a part as accent; a stroke colour overrides accents (ADR v02-12 section 6.1)."""
    def __init__(self, line=None): self.line = line
    def ramp(self, name): return RAMPS[name]
    def cyc(self, name, k):
        c = CYCLES[name][k % len(CYCLES[name])]; return ramp_from(c)
    def accent(self, name_or_color):
        base = self.line or (name_or_color if name_or_color.startswith("#") else RAMPS[name_or_color][2])
        return ramp_from(base)

def ramp_from(c):
    return (mix(c, "#000000", .58), mix(c, "#000000", .3), c, mix(c, "#ffffff", .35), mix(c, "#ffffff", .8))

PAL = Palette()

def mono_resolver(line):
    """mono mode: every colour (and gradient stop) becomes the line colour with the same lightness"""
    L = parse_color(line); yl = .2126 * L[0] + .7152 * L[1] + .0722 * L[2]
    def res(c):
        if c is None: return (0, 0, 0, 0)
        r, g, b, a = parse_color(c); y = .2126 * r + .7152 * g + .0722 * b
        if y <= yl: t = y / yl if yl else 0; k = (L[0] * t, L[1] * t, L[2] * t)
        else:
            t = (y - yl) / (1 - yl); k = (L[0] + (1 - L[0]) * t, L[1] + (1 - L[1]) * t, L[2] + (1 - L[2]) * t)
        return (*k, a)
    return res

# ------------------------------------------------------------------ shaded band (cylinder)
def tube(c, segs, w, ramp, cap=1, layers=8, outline=None, light=-1.0, ends_spec=True):
    """multi-layer shaded stroke along segs: outline, then nested layers shade -> base -> light -> spec,
    each narrower and shifted toward the light side by an offset curve is NOT needed here: the
    shift is applied by the caller through segs_for_layer (see tube_sp). Plain constant-offset-free
    variant: concentric layers (no side shift)."""
    ol = outline if outline is not None else max(0.28, w * 0.07)
    c.style(dash=(), capjoin=cap, fill=None)
    c.path(segs, stroke=ramp[0], width=w)
    iw = w - 2 * ol
    stops = [ramp[1], ramp[2], ramp[3], ramp[4]]
    for i in range(layers):
        t = i / (layers - 1)
        col = _ramp_color(stops, t)
        c.path(segs, stroke=col, width=max(0.05, iw * (1 - 0.82 * t)))

def _ramp_color(stops, t):
    t = min(max(t, 0), 1) * (len(stops) - 1); i = min(int(t), len(stops) - 2)
    return mix(stops[i], stops[i + 1], t - i)

def _od(d):
    return d if callable(d) else (lambda s, _d=d: _d)

def tube_sp(c, sp, w, ramp, s0=0.0, s1=None, cap=1, layers=9, light=-1.0, outline=None, d=0.0):
    """cylinder-shaded band along the spine (optionally along an offset function d(s)): layers narrow toward
    the lit side (light = -1 left, +1 right), so the highlight sits off-centre like a lit tube.
    Every layer is a true curve (adaptive Hermite cubics)."""
    s1 = sp.L if s1 is None else s1
    ol = outline if outline is not None else max(0.28, w * 0.07)
    d = _od(d)
    c.style(dash=(), capjoin=cap, fill=None, alpha=1.0)
    c.path(fit_curve(lambda s: sp.pt(s, d(s)), s0, s1, TOL, 12.0), stroke=ramp[0], width=w)
    iw = w - 2 * ol; stops = [ramp[1], ramp[2], ramp[3], ramp[4]]
    for i in range(layers):
        t = i / (layers - 1)
        lw = max(0.05, iw * (1 - 0.84 * t)); off = light * (iw - lw) / 2 * 0.62
        c.path(fit_curve(lambda s, off=off: sp.pt(s, d(s) + off), s0, s1, TOL, 12.0), stroke=_ramp_color(stops, t), width=lw)

def gloss_sphere(c, x, y, r, ramp, outline=True, spec=True):
    """sphere: radial gradient (light, base, shade) + outline + specular blob"""
    g = c.radgrad(x, y, r * 1.05, [(0, ramp[3]), (.55, ramp[2]), (1, ramp[1])], fx=x - r * .35, fy=y - r * .4)
    c.circle(x, y, r, fill=g, stroke=ramp[0] if outline else None, width=max(.25, r * .09))
    if spec:
        c.ellipse(x - r * .36, y - r * .42, r * .26, r * .16, fill=ramp[4], stroke=None, alpha=.85)

def frame(c, sp, s, rot=0.0, d=0.0):
    """local unit frame at arc length s (offset d to the right): +a tangent, +b right"""
    x, y = sp.pt(s, d)
    return c.group(translate=(x, y), rotate=sp.ang(s) + rot)

def lf(sp, s, a, b):
    """world position of local (a, b) at arc length s (no group)"""
    x, y, tx, ty = sp.at(s); return (x + a * tx - b * ty, y + a * ty + b * tx)

def dashes(c, segs, arr, offset=0.0, **st):
    c.style(dash=arr); c.dash_offset(offset); c.path(segs, **st); c.style(dash=())
