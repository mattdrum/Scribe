"""Native parametric 3D primitives (PROPOSED op) - receiver-generated tessellation with pixel-exact rules.

Coordinates are integers in model units, y up.  All angles are 1/1024 turn.  Tessellation uses integer
arithmetic only: a Q15 sine table (the ADR 0017 table, 1024 entries) so Python and Rust agree bit for bit.

Proposed op  M3_PRIM   (0.2 skippable block, length-prefixed):
    u id, b kind|flags<<4, u paint, u a, u b, u c, [u d] ...
kind: 0 sphere  1 torus  2 box  3 cylinder  4 cone/frustum  5 capsule  6 wedge  7 pyramid  8 wheel
Sizes are in model units.  `segments` (around the axis) and `rings` are chosen by the RECEIVER from fixed
rules (below) so the file carries no tessellation parameters unless overridden by a flag bit.
"""
from __future__ import annotations
import math
import numpy as np

# Q15 sine table, 1024 entries for a full turn (same construction as ADR 0017: round(sin * 32767))
SIN = [int(round(math.sin(2 * math.pi * i / 1024) * 32767)) for i in range(1024)]


def isin(a):
    return SIN[a & 1023]


def icos(a):
    return SIN[(a + 256) & 1023]


def rdiv(n, d):
    """round-half-away-from-zero integer division (matches Rust (n + d/2)/d for n >= 0)"""
    if n >= 0:
        return (n + d // 2) // d
    return -((-n + d // 2) // d)


def ring(radius, y, seg, phase=0):
    """seg points on a horizontal circle, integer"""
    return [(rdiv(radius * icos(phase + (k * 1024) // seg), 32767), y,
             rdiv(radius * isin(phase + (k * 1024) // seg), 32767)) for k in range(seg)]


# ------------------------------------------------------------------ automatic tessellation rules
def auto_segments(radius, lod=0):
    """segments around an axis: the chord error is <= 1 model unit or radius/32, whichever is larger.
    Deterministic: smallest s in {6,8,12,16,24,32,48,64} with r*(1-cos(pi/s)) <= max(1, r/32)."""
    for s in (6, 8, 12, 16, 24, 32, 48, 64):
        if radius * (1 - math.cos(math.pi / s)) <= max(1.0, radius / 32):
            return s
    return 64


# ------------------------------------------------------------------ primitives -> faces with group names
# A face is (points, group-name).  Groups are named per primitive so per-group paint works.

def sphere(r, seg=None, rings=None, sub=0, ico=False):
    seg = seg or auto_segments(r)
    rings = rings or max(3, seg // 2)
    faces = []
    if ico:
        return _icosphere(r, sub)
    grid = []
    for i in range(rings + 1):
        a = 256 - (i * 512) // rings          # from +90deg (top) to -90deg (bottom), 1/1024 turn
        y = rdiv(r * isin(a), 32767)
        rr = rdiv(r * icos(a), 32767)
        grid.append(ring(abs(rr), y, seg) if i not in (0, rings) else [(0, y, 0)] * seg)
    for i in range(rings):
        for k in range(seg):
            k2 = (k + 1) % seg
            quad = [grid[i][k], grid[i][k2], grid[i + 1][k2], grid[i + 1][k]]
            _emit(faces, quad, "surface")
    return faces


def _icosphere(r, sub):
    t = (1 + 5 ** 0.5) / 2
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
          (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
          (8, 6, 7), (9, 8, 1)]
    verts = [np.array(v, float) / np.linalg.norm(v) for v in verts]
    for _ in range(sub):
        cache = {}
        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                m = verts[i] + verts[j]; m = m / np.linalg.norm(m)
                cache[k] = len(verts); verts.append(m)
            return cache[k]
        nf = []
        for a, b, c in fs:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        fs = nf
    out = []
    for a, b, c in fs:
        out.append(([tuple(int(round(x * r)) for x in verts[i]) for i in (a, b, c)], "surface"))
    return out


def _emit(faces, quad, group):
    uniq = []
    for q in quad:
        if not uniq or q != uniq[-1]:
            uniq.append(q)
    if len(uniq) > 1 and uniq[0] == uniq[-1]:
        uniq.pop()
    if len({tuple(q) for q in uniq}) >= 3:
        faces.append((uniq, group))


def torus(R, r, seg=None, tseg=None):
    seg = seg or auto_segments(R + r)
    tseg = tseg or auto_segments(r)
    faces = []
    grid = []
    for i in range(seg):
        a = (i * 1024) // seg
        row = []
        for j in range(tseg):
            b = (j * 1024) // tseg
            rr = R + rdiv(r * icos(b), 32767)
            row.append((rdiv(rr * icos(a), 32767), rdiv(r * isin(b), 32767), rdiv(rr * isin(a), 32767)))
        grid.append(row)
    for i in range(seg):
        i2 = (i + 1) % seg
        for j in range(tseg):
            j2 = (j + 1) % tseg
            _emit(faces, [grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]], "surface")
    return faces


def box(sx, sy, sz, fillet=0):
    """axis-aligned box centred at the origin; optional fillet radius (rounded vertical edges and rims:
    for the prototype a chamfer of size = fillet is cut, 45 degrees)"""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    faces = []
    if not fillet:
        p = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz),
             (-hx, hy, -hz), (hx, hy, -hz), (hx, hy, hz), (-hx, hy, hz)]
        groups = ["bottom", "top", "side", "side", "side", "side"]
        quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        for q, g in zip(quads, groups):
            faces.append(([p[i] for i in q], g))
        return _int(faces)
    f = min(fillet, hx, hz)
    # chamfered vertical edges: octagonal cross-section
    outline = [(-hx + f, -hz), (hx - f, -hz), (hx, -hz + f), (hx, hz - f), (hx - f, hz), (-hx + f, hz),
               (-hx, hz - f), (-hx, -hz + f)]
    top = [(x, hy, z) for x, z in outline]
    bot = [(x, -hy, z) for x, z in outline]
    faces.append((bot[::-1], "bottom")); faces.append((top, "top"))      # bottom before top, as the plain box
    for k in range(8):
        k2 = (k + 1) % 8
        faces.append(([bot[k], bot[k2], top[k2], top[k]], "side"))
    return _int(faces)


def _int(faces):
    return [([tuple(int(round(c)) for c in p) for p in pts], g) for pts, g in faces]


def cylinder(r, h, seg=None, r_top=None, caps=True):
    return _frustum(r, r if r_top is None else r_top, h, seg, caps, "side")


def cone(r_bottom, h, r_top=0, seg=None):
    return _frustum(r_bottom, r_top, h, seg, True, "side")


def _frustum(rb, rt, h, seg, caps, side_group):
    seg = seg or auto_segments(max(rb, rt))
    y0, y1 = -h / 2, h / 2
    bot = ring(rb, y0, seg) if rb > 0 else [(0, y0, 0)] * seg
    top = ring(rt, y1, seg) if rt > 0 else [(0, y1, 0)] * seg
    faces = []
    for k in range(seg):
        k2 = (k + 1) % seg
        _emit(faces, [bot[k], bot[k2], top[k2], top[k]], side_group)
    if caps and rb > 0:
        faces.append((bot[::-1], "bottom"))
    if caps and rt > 0:
        faces.append((top, "top"))
    return _int(faces)


def capsule(r, h, seg=None, rings=None):
    """cylinder of length h with hemispherical caps; total height h + 2r"""
    seg = seg or auto_segments(r)
    rings = rings or max(2, seg // 4)
    faces = []
    # build rings from bottom pole to top pole
    prof = []
    for i in range(rings + 1):       # bottom hemisphere: angle -90 .. 0
        a = -256 + (i * 256) // rings
        prof.append((rdiv(r * icos(a), 32767), -h / 2 + rdiv(r * isin(a), 32767)))
    for i in range(1, rings + 1):    # top hemisphere: 0 .. 90
        a = (i * 256) // rings
        prof.append((rdiv(r * icos(a), 32767), h / 2 + rdiv(r * isin(a), 32767)))
    grid = []
    for rr, y in prof:
        grid.append(ring(rr, y, seg) if rr > 0 else [(0, y, 0)] * seg)
    n = len(grid)
    for i in range(n - 1):
        grp = "cap_bottom" if i < rings else ("side" if i < rings + 1 else "cap_top")
        for k in range(seg):
            k2 = (k + 1) % seg
            _emit(faces, [grid[i][k], grid[i][k2], grid[i + 1][k2], grid[i + 1][k]], grp)
    return _int(faces)


def wedge(sx, sy, sz):
    """triangular prism: ramp rising along +z? Profile in (z, y): right triangle, low at -z"""
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    a = (-hx, -hy, -hz); b = (hx, -hy, -hz); c = (hx, -hy, hz); d = (-hx, -hy, hz)
    e = (-hx, hy, hz); f = (hx, hy, hz)
    faces = [([a, d, c, b], "bottom"), ([a, b, f, e], "slope"), ([d, e, f, c], "back"),
             ([a, e, d], "side"), ([b, c, f], "side")]
    return _int(faces)


def pyramid(sx, h, sz=None, sides=4):
    sz = sx if sz is None else sz
    hx, hz = sx / 2, sz / 2
    if sides == 4:
        b = [(-hx, 0, -hz), (hx, 0, -hz), (hx, 0, hz), (-hx, 0, hz)]
    else:
        b = ring(max(hx, hz), 0, sides)
    apex = (0, h, 0)
    faces = [(b[::-1], "bottom")]
    for k in range(len(b)):
        faces.append(([b[k], b[(k + 1) % len(b)], apex], "side"))
    return _int(faces)


def wheel(R, width, spokes=5, hub=None, tube=None, seg=None):
    """tyre = torus (R - tube, tube), hub disc, spokes 0..N as thin boxes from hub to rim"""
    tube = tube or max(2, R // 4)
    hub = hub or max(2, R // 5)
    seg = seg or auto_segments(R)
    faces = []
    for pts, g in torus(R - tube, tube, seg, auto_segments(tube)):
        faces.append((pts, "tire"))
    # hub: cylinder along z? wheel axis is x (wheel stands in y-z plane)? use axis = x: rotate
    hubf = _frustum(hub, hub, width, auto_segments(hub), True, "hub")
    for pts, g in hubf:
        faces.append(([(p[1], p[0], p[2]) for p in pts], "hub" if g == "side" else "hub"))
    tyre = []
    for pts, g in faces:
        pass
    # rotate torus (axis y) to axis x
    out = []
    for pts, g in faces[:len(faces) - len(hubf)]:
        out.append(([(p[1], p[0], p[2]) for p in pts], g))
    out += faces[len(faces) - len(hubf):]
    for s in range(spokes):
        a = (s * 1024) // max(spokes, 1)
        # spoke along radial direction in y-z plane, from hub radius to inner rim radius
        r_in, r_out = hub, R - 2 * tube
        cy, cz = icos(a), isin(a)
        w = max(1, R // 12)
        p = []
        for rr in (r_in, r_out):
            for sx in (-width / 4, width / 4):
                for sw in (-w / 2, w / 2):
                    y = rdiv(rr * cy, 32767) + rdiv(sw * -isin(a), 32767)
                    z = rdiv(rr * cz, 32767) + rdiv(sw * icos(a), 32767)
                    p.append((sx, y, z))
        # p order: (r_in,-x,-w)(r_in,+x,-w)(r_in,-x,+w)(r_in,+x,+w)(r_out,...)
        idx = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
        for q in idx:
            out.append(([p[i] for i in q], "spokes"))
    return _int(out)
