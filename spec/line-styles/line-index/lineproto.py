"""Reference prototype for ADR 0016 line / shape styles.

Generates geometry from a path or closed outline and emits ordinary SCRIBE ops through the
real Builder (polyline, polygon, circle, DASH, MARKERS ...). New kinds are NOT in the format yet;
this is the behavioural reference the ADR describes. Static by default; motion = explicit speed.
"""
import math

ROUND = 1 | (1 << 2)          # round caps and joins (CAPJOIN)
BUTT_MITER = 0

# ----------------------------------------------------------------- path sampling
class Path:
    def __init__(self, pts, closed=False):
        pts = [tuple(map(float, p)) for p in pts]
        if closed:
            area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
                       for i in range(len(pts))) / 2
            if area < 0:                       # normalise: clockwise on screen (y down)
                pts.reverse()
            pts.append(pts[0])
        self.pts, self.closed = pts, closed
        self.cum = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.cum.append(self.cum[-1] + math.dist(a, b))
        self.L = self.cum[-1]
        self.corners = []                      # arclengths of sharp vertices (turn > 20 deg)
        n = len(pts) - 1 if closed else len(pts)
        for i in range(n):
            if not closed and i in (0, n - 1):
                continue
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % len(pts)] if closed else pts[i + 1]
            if closed and i == 0:
                a = pts[-2]
            t1 = math.atan2(b[1] - a[1], b[0] - a[0]); t2 = math.atan2(c[1] - b[1], c[0] - b[0])
            d = abs((t2 - t1 + math.pi) % (2 * math.pi) - math.pi)
            if d > math.radians(20):
                self.corners.append(self.cum[i])

    def at(self, s):
        if self.closed:
            s %= self.L
        s = min(max(s, 0), self.L)
        lo, hi = 0, len(self.cum) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            if self.cum[m] <= s: lo = m
            else: hi = m
        a, b = self.pts[lo], self.pts[lo + 1]
        seg = (self.cum[lo + 1] - self.cum[lo]) or 1
        f = (s - self.cum[lo]) / seg
        tx, ty = (b[0] - a[0]) / seg, (b[1] - a[1]) / seg
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, tx, ty

    def snap(self, s, half):
        """move s so a footprint of +-half does not straddle a sharp corner (spec: corner snap)"""
        cs = self.corners + ([self.L + c for c in self.corners] if self.closed else [])
        cs = cs + ([c - self.L for c in self.corners] if self.closed else [])
        for c in cs:
            if abs(s - c) < half:
                s = c - half if s < c else c + half
        return s

    def positions(self, spacing, phase=0.0, fit=True):
        if self.closed:
            n = max(1, round(self.L / spacing)) if fit else int(self.L // spacing)
            sp = self.L / n
            return [phase + (k + 0.5) * sp for k in range(n)], sp
        n = int(self.L // spacing)
        off = (self.L - (n - 1) * spacing) / 2 if n else 0
        ph = phase % spacing
        out = [off + k * spacing + ph for k in range(-1, n + 1)]
        return [s for s in out if 0 <= s <= self.L], spacing

def left(tx, ty): return ty, -tx
def side_sign(side, closed, k=0):
    # +1 = left of travel (outside for a clockwise closed shape), -1 = right (inside)
    return {"L": 1, "O": 1, "R": -1, "I": -1, "A": 1 if k % 2 == 0 else -1}.get(side, 1)

def offset_pts(path, d):
    """parallel polyline at distance d (left positive), mitred, same vertex count"""
    P = path.pts; n = len(P); out = []
    for i in range(n):
        if path.closed and i in (0, n - 1):
            a, b, c = P[-2], P[0], P[1]
        elif i == 0:
            a, b, c = P[0], P[0], P[1]
        elif i == n - 1:
            a, b, c = P[-2], P[-1], P[-1]
        else:
            a, b, c = P[i - 1], P[i], P[i + 1]
        t1 = (b[0] - a[0], b[1] - a[1]); t2 = (c[0] - b[0], c[1] - b[1])
        l1 = math.hypot(*t1); l2 = math.hypot(*t2)
        t1 = (t1[0] / l1, t1[1] / l1) if l1 else None; t2 = (t2[0] / l2, t2[1] / l2) if l2 else None
        t1 = t1 or t2; t2 = t2 or t1
        n1 = left(*t1); n2 = left(*t2)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = math.hypot(mx, my) or 1
        mx, my = mx / ml, my / ml
        cosh = max(0.34, mx * n1[0] + my * n1[1])      # miter limit 3
        out.append((b[0] + mx * d / cosh, b[1] + my * d / cosh))
    return out

# ----------------------------------------------------------------- bezier helper
def cubic(p0, p1, p2, p3, n=60):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out

def circle_pts(cx, cy, rx, ry=None, n=96):
    ry = ry or rx
    return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]

def rrect_pts(x, y, w, h, r, n=8):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

# ----------------------------------------------------------------- unit glyphs
def glyph(c, unit, x, y, tx, ty, sgn, size, fill, stroke, w=1.0):
    """unit frame: u = along travel, v = toward the decorated side (apex direction)."""
    ux, uy = tx, ty
    vx, vy = left(tx, ty); vx, vy = vx * sgn, vy * sgn
    W = lambda a, b: (x + a * ux + b * vx, y + a * uy + b * vy)
    s = size
    if unit == "tri":
        c.polygon([W(-s / 2, 0), W(s / 2, 0), W(0, s * .9)], fill=fill, stroke=stroke or None, width=w, capjoin=ROUND)
    elif unit == "tri_o":
        c.polygon([W(-s / 2, 0), W(s / 2, 0), W(0, s * .9)], fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit in ("semi", "semi_o"):
        pts = [W(math.cos(math.pi * i / 16) * s / 2, math.sin(math.pi * i / 16) * s / 2) for i in range(17)]
        c.polygon(pts, fill=fill if unit == "semi" else None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit in ("circle", "circle_o"):
        c.circle(*W(0, 0), s / 2, fill=fill if unit == "circle" else None, stroke=stroke, width=w)
    elif unit == "diamond":
        c.polygon([W(-s / 2, 0), W(0, s / 2), W(s / 2, 0), W(0, -s / 2)], fill=fill, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "square":
        c.polygon([W(-s / 2, -s / 2), W(s / 2, -s / 2), W(s / 2, s / 2), W(-s / 2, s / 2)], fill=fill, stroke=stroke, width=w)
    elif unit == "chevron":
        c.polyline([W(-s / 2, -s / 2), W(s / 2, 0), W(-s / 2, s / 2)], fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "arrow":
        c.polygon([W(-s / 2, -s / 2.2), W(s / 2, 0), W(-s / 2, s / 2.2)], fill=fill, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "tick":
        c.line(*W(0, 0), *W(0, s), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "tick2":
        c.line(*W(0, -s / 2), *W(0, s / 2), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "slash":
        c.line(*W(-s / 3, -s / 2), *W(s / 3, s / 2), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "hatch":
        c.line(*W(-s * .35, 0), *W(s * .35, s), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "x":
        c.line(*W(-s / 2, -s / 2), *W(s / 2, s / 2), fill=None, stroke=stroke, width=w, capjoin=ROUND)
        c.line(*W(-s / 2, s / 2), *W(s / 2, -s / 2), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "plus":
        c.line(*W(-s / 2, 0), *W(s / 2, 0), fill=None, stroke=stroke, width=w, capjoin=ROUND)
        c.line(*W(0, -s / 2), *W(0, s / 2), fill=None, stroke=stroke, width=w, capjoin=ROUND)
    elif unit == "tee":
        c.line(*W(0, 0), *W(0, s), fill=None, stroke=stroke, width=w)
        c.line(*W(-s / 2, s), *W(s / 2, s), fill=None, stroke=stroke, width=w)
    else:
        raise ValueError(unit)

def decorate(c, path, unit, size, spacing, side="L", alt=None, color="black", color2=None,
             unit2=None, phase=0.0, w=1.0, fill=True, every=None):
    """pattern along path. alt: None | 'side' | 'unit' | 'paint'  ('every' = n: each n-th uses unit2)"""
    pos, sp = path.positions(spacing, phase)
    for k, s in enumerate(pos):
        s = path.snap(s, size / 2 + .5)
        x, y, tx, ty = path.at(s)
        u, col = unit, color
        sg = side_sign(side, path.closed)
        if side == "B":
            sides = (1, -1)
        elif side == "C":
            sides = (1,)
        else:
            sides = (sg,)
        if alt == "side":
            sides = (1 if k % 2 == 0 else -1,)
        if alt == "unit" and k % 2 == 1:
            u = unit2
        if alt == "paint" and k % 2 == 1:
            col = color2
        if every and k % every == every - 1:
            u = unit2
        for sgn in sides:
            glyph(c, u, x, y, tx, ty, sgn, size, col if fill else None, col, w)

# ----------------------------------------------------------------- waves
def xorshift(seed):
    x = seed or 1
    while True:
        x ^= (x << 13) & 0xFFFFFFFF; x ^= x >> 17; x ^= (x << 5) & 0xFFFFFFFF
        yield x / 2**32

def wave_value(kind, ph, duty=.5):
    f = ph - math.floor(ph)
    if kind in ("sine", "damped", "am", "fm", "chirp"):
        return math.sin(2 * math.pi * ph)
    if kind == "square":
        return 1.0 if f < duty else -1.0
    if kind == "triangle":
        return 4 * abs(f - .5) - 1 if False else 1 - 4 * abs(((f + .25) % 1) - .5)
    if kind == "saw":
        return 2 * f - 1
    if kind == "pulse":
        return 1.0 if f < duty else 0.0
    raise ValueError(kind)

def wave_pts(path, kind, amp=3.0, wl=14.0, phase=0.0, duty=.5, damp=0.0, depth=.6, modcyc=2.0,
             index=3.0, ratio=3.0, seed=1, side=1):
    """phase in cycles. closed paths use an integer cycle count so the wave closes seamlessly."""
    L = path.L
    cyc = max(1, round(L / wl)) if path.closed else L / wl
    n = max(32, int(cyc * 24))
    rnd = xorshift(seed)
    knots = [(int(rnd.__next__() * 256) - 127.5) / 127.5 for _ in range(int(cyc * 2) + 4)] if kind == "noise" else None  # q = out>>24; v=(q-127.5)/127.5
    pts = []
    for i in range(n + 1):
        f = i / n
        s = f * L
        x, y, tx, ty = path.at(min(s, L - 1e-6) if not path.closed else s % L)
        if kind == "noise":
            u = f * cyc * 2; j = int(u); a = knots[j % len(knots)]; b = knots[(j + 1) % len(knots)]
            v = a + (b - a) * (u - j)
            if path.closed and i == n: v = knots[0]
            v *= 1.0
        elif kind == "damped":
            v = math.sin(2 * math.pi * (cyc * f + phase)) * math.exp(-damp * cyc * f)
        elif kind == "am":
            env = 1 - depth * (0.5 + 0.5 * math.cos(2 * math.pi * modcyc * f))
            v = math.sin(2 * math.pi * (cyc * f + phase)) * env
        elif kind == "fm":
            v = math.sin(2 * math.pi * (cyc * f + phase) + index * math.sin(2 * math.pi * modcyc * f))
        elif kind == "chirp":
            k = (ratio - 1)
            v = math.sin(2 * math.pi * (cyc * (f + k * f * f / 2) / (1 + k / 2) + phase))
        else:
            v = wave_value(kind, cyc * f + phase, duty)
        lx, ly = left(tx, ty)
        pts.append((x + lx * v * amp * side, y + ly * v * amp * side))
    return pts

def sharp_wave(path, kind, **kw):
    """square / pulse / saw need vertical edges: insert duplicate samples at the jumps"""
    amp = kw.get("amp", 3.0); wl = kw.get("wl", 14.0); phase = kw.get("phase", 0.0); duty = kw.get("duty", .5)
    side = kw.get("side", 1)
    L = path.L; cyc = max(1, round(L / wl)) if path.closed else L / wl
    ev = []
    k0 = math.floor(phase) - 1
    for k in range(k0, int(cyc + phase) + 3):
        if kind in ("square", "pulse"):
            ev += [k, k + duty]
        else:
            ev += [k, k + 1 - 1e-9]
    pts = []
    for e in sorted(set(ev)):
        f = (e - phase) / cyc
        if f < -1e-9 or f > 1 + 1e-9: continue
        for eps in (-1e-6, 1e-6):
            ff = min(max(f + eps / cyc, 0), 1 - 1e-9)
            x, y, tx, ty = path.at(ff * L)
            v = wave_value(kind, cyc * ff + phase, duty)
            if kind == "saw" and f > 0 and f < 1: pass
            lx, ly = left(tx, ty)
            pts.append((x + lx * v * amp * side, y + ly * v * amp * side))
    return pts

# ----------------------------------------------------------------- marker types (new 6-13)
def marker(c, mtype, tip, frm, size, col, w):
    dx, dy = tip[0] - frm[0], tip[1] - frm[1]; L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L; px, py = -uy, ux
    P = lambda a, b: (tip[0] + a * ux + b * px, tip[1] + a * uy + b * py)   # a back from tip is negative
    s = size
    if mtype == 6:    c.polyline([P(-s, s * .45), P(0, 0), P(-s, -s * .45)], fill=None, stroke=col, width=w, capjoin=ROUND)
    elif mtype == 7:  c.polygon([P(0, 0), P(-s, s * .45), P(-s * .6, 0), P(-s, -s * .45)], fill=col, stroke=col, width=.5, capjoin=ROUND)
    elif mtype == 8:  c.polygon([P(0, -s * .35), P(-s * .7, -s * .35), P(-s * .7, s * .35), P(0, s * .35)], fill=None, stroke=col, width=w)
    elif mtype == 9:  c.polygon([P(0, -s * .35), P(-s * .7, -s * .35), P(-s * .7, s * .35), P(0, s * .35)], fill=col, stroke=col, width=.5)
    elif mtype == 10: c.line(*P(0, -s * .5), *P(0, s * .5), fill=None, stroke=col, width=w + .5)
    elif mtype == 11: c.polygon([P(0, 0), P(-s, s * .5), P(-s, 0)], fill=col, stroke=col, width=.5, capjoin=ROUND)
    elif mtype == 12: c.polygon([P(0, 0), P(-s, -s * .5), P(-s, 0)], fill=col, stroke=col, width=.5, capjoin=ROUND)
    elif mtype == 13: c.polygon([P(0, 0), P(-s / 2, s * .35), P(-s, 0), P(-s / 2, -s * .35)], fill=col, stroke=col, width=.5, capjoin=ROUND)
