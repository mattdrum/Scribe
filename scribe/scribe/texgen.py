"""Integer texture fields and RGBA ramps from ADR 0017 section C.

The field takes signed Q16.16 coordinates. Only the mapping from output pixel
centres to canvas coordinates uses the renderer's floating-point scale.
"""
import json
import math

import numpy as np

from .resources import RESOURCE_ROOT
from .textures import sample_grid, variant_row

M32 = np.uint64(0xFFFFFFFF)
SIN = np.array(json.loads((RESOURCE_ROOT / "spec/v02/sin1024.json").read_bytes()),
               dtype=np.int64)


def lb(x):
    x = np.asarray(x).astype(np.uint64) & M32
    x ^= x >> np.uint64(16)
    x = (x * np.uint64(0x7FEB352D)) & M32
    x ^= x >> np.uint64(15)
    x = (x * np.uint64(0x846CA68B)) & M32
    x ^= x >> np.uint64(16)
    return x


def H(a, b, c, d):
    """H(a,b,c,d) = lowbias32(a*K1 + lowbias32(b*K2 + lowbias32(c*K3 + lowbias32(d + K4)))) mod 2^32"""
    a = np.asarray(a, dtype=np.int64).astype(np.uint64) & M32
    b = np.asarray(b, dtype=np.int64).astype(np.uint64) & M32
    c = np.asarray(c, dtype=np.int64).astype(np.uint64) & M32
    d = np.asarray(d, dtype=np.int64).astype(np.uint64) & M32
    t = lb((d + np.uint64(0x165667B1)) & M32)
    t = lb((((c * np.uint64(0xC2B2AE3D)) & M32) + t) & M32)
    t = lb((((b * np.uint64(0x85EBCA77)) & M32) + t) & M32)
    t = lb((((a * np.uint64(0x9E3779B1)) & M32) + t) & M32)
    return t


def h16(a, b, c, d):
    return (H(a, b, c, d) >> np.uint64(16)).astype(np.int64)


def h8(a, b, c, d):
    return (H(a, b, c, d) >> np.uint64(24)).astype(np.int64)


def wfun(f):
    return (f * f * (196608 - 2 * f)) >> 32


def vnoise(u, v, seed, salt):
    i = u >> 16; j = v >> 16
    fu = u & 0xFFFF; fv = v & 0xFFFF
    n00 = h16(i, j, seed, salt); n10 = h16(i + 1, j, seed, salt)
    n01 = h16(i, j + 1, seed, salt); n11 = h16(i + 1, j + 1, seed, salt)
    wu = wfun(fu); wv = wfun(fv)
    a = n00 + (((n10 - n00) * wu) >> 16)
    b = n01 + (((n11 - n01) * wu) >> 16)
    return a + (((b - a) * wv) >> 16)


def fbm(u, v, seed, salt, octaves=3, aspect=16, warp=0, mode="smooth"):
    v = (v * aspect) >> 4
    if warp:
        n = vnoise((u >> 1) + (101 << 16), v >> 1, seed, 77)
        u = u + ((warp * (n - 32768)) >> 15)
    acc = np.zeros_like(u)
    for k in range(octaves):
        acc = acc + (vnoise(u << k, v << k, seed, salt + k) >> (k + 1))
    res = np.minimum(65535, (acc * 65536) // (65536 - (65536 >> octaves)))
    if mode == "ridged":
        res = 65535 - np.abs(2 * res - 65535)
    elif mode == "turb":
        res = np.abs(2 * res - 65535)
    return res


_integer_sqrt = np.frompyfunc(math.isqrt, 1, 1)


def isqrt(x):
    return np.asarray(_integer_sqrt(np.maximum(x, 0)), dtype=np.int64)


def clamp(x, lo=0, hi=65535):
    return np.minimum(hi, np.maximum(lo, x))


def curve(v, power=1, gain=16, bias=0):
    """contrast (gain in 1/16) about the mid value, then power (repeated multiply); integer only"""
    if gain != 16 or bias:
        v = clamp(((v - 32768 - bias) * gain >> 4) + 32768)
    for _ in range(power - 1):
        v = (v * v) >> 16
    return v


def tri(p):                       # p Q16 fraction -> triangle 0..65535
    return 65535 - np.abs(2 * (p & 0xFFFF) - 65535)


def sine_prof(p):
    return (SIN[((p & 0xFFFF) >> 6) & 1023] + 32768).clip(0, 65535)


# ---------------------------------------------------------------- families
def f_N(u, v, seed, P):
    iso = P.get("iso")
    n = fbm(u, v, seed, P.get("salt", 0), P.get("oct", 3), P.get("aspect", 16), P.get("warp", 0), P.get("mode", "smooth"))
    if P.get("gain", 16) != 16 or P.get("bias", 0) or P.get("power", 1) > 1:
        n = curve(n, P.get("power", 1), P.get("gain", 16), P.get("bias", 0))
    if iso:
        lv = iso["levels"]; lw = iso["lw"]
        t = n * lv
        frac = t & 0xFFFF; idx = t >> 16
        w = np.where(idx % 5 == 0, 2 * lw, lw)
        cov = np.where(frac < w, 65535, 0)
        return cov, (idx * 8 & 255), np.zeros_like(u)
    if P.get("post"):
        k = P["post"]
        b = (n * k) >> 16
        return n, np.minimum(b, k - 1), np.zeros_like(u)
    return n, np.zeros_like(u), np.zeros_like(u)


def cell_core(u, v, seed, jit):
    i = u >> 16; j = v >> 16
    f1 = np.full(u.shape, 1 << 40, dtype=np.int64); f2 = f1.copy()
    ci = np.zeros_like(u); cj = np.zeros_like(u)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a = i + di; b = j + dj
            jx = (h16(a, b, seed, 0) * jit) >> 16
            jy = (h16(a, b, seed, 1) * jit) >> 16
            px = (a << 16) + jx; py = (b << 16) + jy
            d2 = (u - px) ** 2 + (v - py) ** 2
            better = d2 < f1
            f2 = np.where(better, f1, np.minimum(f2, d2))
            ci = np.where(better, a, ci); cj = np.where(better, b, cj)
            f1 = np.where(better, d2, f1)
    return isqrt(f1), isqrt(f2), ci, cj


def f_C(u, v, seed, P):
    jit = P.get("jit", 58982)
    F1, F2, ci, cj = cell_core(u, v, seed, jit)
    mode = P.get("mode", 0)
    s = 92682
    if mode == 0:
        val = np.minimum(65535, F1 * 65535 // s)
    elif mode == 1:                                  # F2-F1 edges
        e = np.minimum(65535, (F2 - F1) * 65535 // s)
        val = e
    elif mode == 2:
        val = h16(ci, cj, seed, 5)
    else:
        val = np.minimum(65535, F2 * 65535 // s)
    if P.get("mul"):
        val = np.minimum(65535, (val * P["mul"]) >> 4)
    if P.get("power", 1) > 1 or P.get("gain", 16) != 16:
        val = curve(val, P.get("power", 1), P.get("gain", 16), P.get("bias", 0))
    if P.get("edge"):                                # joints: dark where F2-F1 small
        e = np.minimum(65535, (F2 - F1) * 65535 // s)
        thr = P["edge"]
        joint = e < thr
        if P.get("jointcov"):
            val = np.where(joint, 65535 - (e * 65535) // max(1, thr), 0)
        else:
            val = np.where(joint, 0, np.maximum(val, 1))
    return val, h8(ci, cj, seed, 6), h8(ci, cj, seed, 6)


def fixed_cell(u, v, pts_fn):
    """nearest/second nearest of a fixed lattice (hex, scale centres): pts_fn(i,j)->(px,py) Q16"""
    i = u >> 16; j = v >> 16
    f1 = np.full(u.shape, 1 << 40, dtype=np.int64); f2 = f1.copy()
    ci = np.zeros_like(u); cj = np.zeros_like(u)
    for dj in range(-2, 3):
        for di in range(-2, 3):
            a = i + di; b = j + dj
            px, py = pts_fn(a, b)
            d2 = (u - px) ** 2 + (v - py) ** 2
            better = d2 < f1
            f2 = np.where(better, f1, np.minimum(f2, d2))
            ci = np.where(better, a, ci); cj = np.where(better, b, cj)
            f1 = np.where(better, d2, f1)
    return isqrt(f1), isqrt(f2), ci, cj


HEXH = 56756                                         # sqrt(3)/2 in Q16


def f_L(u, v, seed, P):
    kind = P["kind"]
    m = P.get("m", 6554)                              # mortar / bar width, Q16 (default 0.1)
    z = np.zeros_like(u)
    if kind in ("rect", "stagger", "hole", "dome", "dot", "diamond"):
        j = v >> 16
        if kind in ("stagger", "hole", "dome") and P.get("stag", True):
            uu = u + np.where(j & 1, 32768, 0)
        else:
            uu = u
        i = uu >> 16
        fx = uu & 0xFFFF; fy = v & 0xFFFF
        tint = h8(i, j, seed, 5)
        dx = fx - 32768; dy = fy - 32768
        if kind == "rect":
            cov = (np.maximum(np.abs(dx), np.abs(dy)) < 32768 - m // 2)
            return np.where(cov, 65535, 0), z, tint
        r = P.get("r", 22000)
        d = isqrt(dx * dx + dy * dy)
        if kind == "diamond":
            d = np.abs(dx) + np.abs(dy)
            cov = d < r
            shade = clamp(65535 - ((d * 65535) // r) // 2 - ((dx + dy) * P.get("light", 20000) >> 16))
            return np.where(cov, shade, 0), z, tint
        cov = d < r
        if kind == "hole":
            return np.where(cov, 0, 65535), z, tint
        if kind == "dot":
            return np.where(cov, 65535, 0), z, tint
        # dome: highlight toward the upper-left
        hl = 65535 - clamp((d * 65535) // r)
        shade = clamp(hl - ((dx + dy) * P.get("light", 20000) >> 16))
        return np.where(cov, shade, 0), z, tint
    if kind == "diamond_dome":
        return f_L(u, v, seed, dict(P, kind="dome", stag=False))
    if kind == "chevron":                              # |y - 1/2 - k*|x-1/2|| < w
        i = u >> 16; j = v >> 16
        fx = u & 0xFFFF; fy = v & 0xFFFF
        tint = h8(i, j, seed, 5)
        k = P.get("k", 32768)
        t = np.abs(fy - 32768 + ((np.abs(fx - 32768) * k) >> 16) - (k >> 2))
        cov = t < P.get("w", 9000)
        shade = clamp(65535 - t * 3)
        return np.where(cov, shade, 0), z, tint
    if kind == "wire":                                  # diamond wire mesh, rotated lattice; lines on cell borders
        fx = u & 0xFFFF; fy = v & 0xFFFF
        w = P.get("w", 9000)
        dx = np.minimum(fx, 65535 - fx); dy = np.minimum(fy, 65535 - fy)
        dd = np.minimum(dx, dy)
        cov = dd < w
        shade = clamp(65535 - ((dd * 65535) // max(1, w)) // 2)
        return np.where(cov, shade, 0), z, h8(u >> 16, v >> 16, seed, 5)
    if kind == "bars":                                  # grating: long bars + cross bars every 4
        i = u >> 16; j = v >> 16
        fx = u & 0xFFFF; fy = v & 0xFFFF
        w = P.get("w", 14000)
        bar = np.abs(fy - 32768) < w
        cross = (np.abs(fx - 32768) < w // 3) & ((j & 3) == 0)
        cov = bar | cross
        shade = clamp(65535 - np.abs(fy - 32768) * 2)
        return np.where(cov, shade, 0), z, h8(i, j, seed, 5)
    if kind == "slit":                                   # expanded metal: diamond slits on a stagger
        j = v >> 16
        uu = u + np.where(j & 1, 32768, 0)
        i = uu >> 16
        fx = uu & 0xFFFF; fy = v & 0xFFFF
        dx = np.abs(fx - 32768); dy = np.abs(fy - 32768)
        hole = (dx * 5 // 3 + dy * 2) < P.get("r", 30000)
        rim = clamp(65535 - ((dx * 5 // 3 + dy * 2) * 65535) // 70000)
        return np.where(hole, 0, np.maximum(rim, 16000)), z, h8(i, j, seed, 5)
    if kind in ("hex", "hexline"):
        def pts(a, b):
            return (a << 16) + np.where(b & 1, 32768, 0) + 32768, ((b * HEXH)) + 32768
        # hex pitch 1 horizontally, rows HEXH apart
        d1, d2, ci, cj = fixed_cell(u, v, pts)
        e = d2 - d1
        tint = h8(ci, cj, seed, 5)
        mm = P.get("m", 5000)
        if kind == "hex":
            return np.where(e > mm, 65535 - np.minimum(d1, 30000) // 2, 0), z, tint
        return np.where(e < mm, 65535, np.where(e < mm * 3, 40000, 12000)), z, tint
    if kind == "scale":                                   # overlapping scales, later (lower) rows on top
        best = np.full(u.shape, -1 << 30, dtype=np.int64)
        out = np.zeros_like(u); tn = np.zeros_like(u); mk = np.zeros_like(u)
        rr = P.get("r", 42000)
        i0 = u >> 16; j0 = (v * 2) >> 16
        for dj in range(-3, 2):
            for di in (-1, 0, 1):
                a = i0 + di; b = j0 + dj
                cx = (a << 16) + np.where(b & 1, 32768, 0) + 32768
                cy = (b << 15) + 0
                d = isqrt((u - cx) ** 2 + (v - cy) ** 2)
                inside = d < rr
                prio = b * 8 + di
                take = inside & (prio >= best)
                best = np.where(take, prio, best)
                shade = clamp(65535 - (d * 65535) // rr)
                sv = np.where(d > rr - 7000, 15000, shade)
                out = np.where(take, sv, out); mk = np.where(take, 1, mk)
                tn = np.where(take, h8(a, b, seed, 5), tn)
        return np.where(mk > 0, np.maximum(out, 9000), 0), z, tn
    if kind == "blocks":                                  # urban: small blocks with streets, random fill
        i = u >> 16; j = v >> 16
        fx = u & 0xFFFF; fy = v & 0xFFFF
        keep = h8(i, j, seed, 3) < P.get("p", 200)
        cov = (fx > m) & (fx < 65535 - m) & (fy > m) & (fy < 65535 - m) & keep
        return np.where(cov, 65535, 0), z, h8(i, j, seed, 5)
    if kind == "htdot":                                    # halftone: dot radius follows a base tone sampled at the cell centre
        i = u >> 16; j = v >> 16
        fx = u & 0xFFFF; fy = v & 0xFFFF
        cu = (i << 16) + 32768; cv = (j << 16) + 32768
        tone = fbm(cu >> 2, cv >> 2, seed, 71, 3)
        tone = curve(tone, 1, 40, 0)
        r = (tone * P.get("r", 38000)) >> 16
        d = isqrt((fx - 32768) ** 2 + (fy - 32768) ** 2)
        return np.where(d < r, 65535, 0), z, h8(i, j, seed, 5)
    if kind == "stitch":
        return f_L(u, v, seed, dict(P, kind="chevron"))
    if kind == "planks":                                   # rows of planks with stagger
        j = v >> 16
        off = h16(j, 0, seed, 11) * 4
        uu = u + off
        pl = P.get("len", 4)
        i = uu // (pl << 16)
        fx = uu - i * (pl << 16); fy = v & 0xFFFF
        gap = (fy < m) | (fx < m)
        tint = h8(i, j, seed, 5)
        if P.get("inv"):
            return np.where(gap, 65535, 0), z, tint
        return np.where(gap, 0, 65535), z, tint
    if kind.startswith("brick"):
        return brick(u, v, seed, P)
    raise ValueError(kind)


def brick(u, v, seed, P):
    """bond: running, stack, herringbone, flemish. Bricks 2x1 units (Q16), mortar m."""
    m = P.get("m", 6000)
    bond = P["kind"][6:]
    z = np.zeros_like(u)
    j = v >> 16; fy = v & 0xFFFF
    if bond in ("running", "stack"):
        uu = u + (np.where(j & 1, 65536, 0) if bond == "running" else 0)
        i = uu // 131072
        fx = uu - i * 131072
        e = np.minimum(np.minimum(fx, 131072 - fx), np.minimum(fy, 65535 - fy))
        return np.where(e < m, 0, 65535), z, h8(i, j, seed, 5)
    if bond == "flemish":
        uu = u + np.where(j & 1, 98304, 0)
        i = uu // 196608
        t = uu - i * 196608
        hdr = t >= 131072
        fx = np.where(hdr, t - 131072, t)
        w = np.where(hdr, 65536, 131072)
        e = np.minimum(np.minimum(fx, w - fx), np.minimum(fy, 65535 - fy))
        bid = i * 2 + hdr.astype(np.int64)
        return np.where(e < m, 0, 65535), np.where(hdr, 255, 0), h8(bid, j, seed, 5)
    if bond == "herringbone":
        a = u >> 16; b = v >> 16
        mm = (a + b) & 3
        # anchors
        ax = np.where(mm == 1, a - 1, a); ay = np.where(mm == 3, b - 1, b)
        horiz = mm < 2
        x0 = ax << 16; y0 = ay << 16
        wx = np.where(horiz, 131072, 65536); wy = np.where(horiz, 65536, 131072)
        lx = u - x0; ly = v - y0
        e = np.minimum(np.minimum(lx, wx - lx), np.minimum(ly, wy - ly))
        return np.where(e < m, 0, 65535), z, h8(ax, ay, seed, 5)
    raise ValueError(bond)


def f_S(u, v, seed, P):
    kind = P.get("kind", "linear")
    z = np.zeros_like(u)
    if P.get("rot"):
        c0 = SIN[(P["rot"] + 256) & 1023]; s0 = SIN[P["rot"] & 1023]
        u, v = (u * c0 + v * s0) >> 15, (-u * s0 + v * c0) >> 15
    if kind == "zigzag":
        u = u + ((tri(v) * P.get("k", 30000)) >> 16)
    warp = P.get("warp", 0)
    uw = u
    if warp:
        n = fbm((u * P.get("wfu", 16)) >> 4, (v * P.get("wfv", 16)) >> 4, seed, 31, P.get("woct", 2))
        uw = u + ((warp * (n - 32768)) >> 15)
    if kind == "radial":
        p = isqrt(uw * uw + v * v) & 0xFFFF
    elif kind == "cathedral":
        vv = (v & 0xFFFF) - 32768
        p = (uw + ((P.get("k", 40000) * ((vv * vv) >> 16)) >> 16)) & 0xFFFF
    else:
        p = uw & 0xFFFF
    prof = P.get("prof", "tri")
    lw = P.get("lw", 8000)
    if prof == "tri":
        val = tri(p)
    elif prof == "saw":
        val = p
    elif prof == "sine":
        val = sine_prof(p)
    elif prof == "square":
        val = np.where(p < P.get("duty", 32768), 65535, 0)
    elif prof == "hatch":
        val = np.where(p < lw, 65535, 0)
        if P.get("pair"):
            val = np.maximum(val, np.where(((p - P["pair"]) & 0xFFFF) < lw, 65535, 0))
        if P.get("altdash"):
            on = ((v & 0xFFFF) < 40000) | (((uw >> 16) & 1) == 0)
            val = np.where(on, val, 0)
    else:
        raise ValueError(prof)
    if P.get("cross") is not None:                       # second stripe set at angle2 (1/1024 turn)
        a2 = P["cross"]
        c = SIN[(a2 + 256) & 1023]; s = SIN[a2 & 1023]
        u2 = (u * c + v * s) >> 15
        p2 = u2 & 0xFFFF
        v2 = np.where(p2 < lw, 65535, 0)
        val = np.maximum(val, v2)
    if P.get("g"):                                       # fine anisotropic grain mixed in
        gs = P.get("gs", 8)
        gn = vnoise(u * gs, (v * P.get("gv", 4)) >> 4, seed, 41)
        gn2 = vnoise(u * gs * 2, (v * P.get("gv", 4)) >> 3, seed, 42)
        gr = (gn + gn2) >> 1
        val = (val * (255 - P["g"]) + gr * P["g"]) // 255
    if P.get("power", 1) > 1 or P.get("gain", 16) != 16:
        val = curve(val, P.get("power", 1), P.get("gain", 16), P.get("bias", 0))
    ch = (uw >> 16) & 255 if P.get("tintband") else z
    tn = h8(uw >> 16, 0, seed, 8) if P.get("tintband") else z
    return val, ch, tn


def f_W(u, v, seed, P):
    pat = P.get("pat", "plain")
    i = u >> 16; j = v >> 16
    fu = u & 0xFFFF; fv = v & 0xFFFF
    if pat == "plain":
        over = ((i + j) & 1) == 0
    elif pat == "twill":
        a, b = P.get("ab", (2, 1))
        over = ((i - j) % (a + b)) < a
    elif pat == "basket":
        over = (((i >> 1) + (j >> 1)) & 1) == 0
    else:
        raise ValueError(pat)
    gap = P.get("gap", 4000)
    rough = P.get("rough", 0)
    jit = (h8(np.where(over, i, j), np.where(over, 0, 1), seed, 9) - 128) * rough >> 7 if rough else 0
    # visible thread: warp (runs along v) when over, weft (runs along u) otherwise
    across = np.where(over, fu, fv); along = np.where(over, fv, fu)
    half = np.abs(across - 32768) + (jit if rough else 0)
    open_ = half > 32768 - gap
    bulge = clamp(65535 - np.abs(across - 32768) * 2)
    sh = (bulge * (45000 + (tri(along) * 20535 >> 16))) >> 16
    sh = clamp(sh)
    if P.get("sheen"):
        sh = clamp(sh + ((vnoise(u * 2, v * 2, seed, 51) - 32768) >> 3))
    val = np.where(open_, 0, np.maximum(sh, 8000))
    ch = np.where(over, 0, 255)
    tn = h8(np.where(over, i, j + 777), 0, seed, 5)
    if P.get("fade"):
        fn = fbm(u >> 1, v >> 1, seed, 61, 3)
        val = np.where(open_, 0, clamp((val * (65535 - (fn >> 2))) >> 16))
    return val, ch, tn


def f_X(u, v, seed, P):
    shape = P.get("shape", "disc")
    seed = seed + P.get("sd", 0)
    jx = P.get("jx", 256)
    prob = P.get("p", 255)
    K = 1 + ((P.get("amount", 85) * 3) >> 8)
    K = min(4, P.get("K", K))
    rmin = P.get("rmin", 9000); rmax = P.get("rmax", 22000)
    q = P.get("q", 16)                                    # axis ratio 1/16
    i0 = u >> 16; j0 = v >> 16
    val = np.zeros_like(u); tn = np.zeros_like(u); ch = np.zeros_like(u)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a = i0 + di; b = j0 + dj
            for mm in range(K):
                present = h8(a, b, seed, 15 + 4 * mm) < prob
                cx = (a << 16) + 32768 + (((h16(a, b, seed, 10 + 4 * mm) - 32768) * jx) >> 8)
                cy = (b << 16) + 32768 + (((h16(a, b, seed, 11 + 4 * mm) - 32768) * jx) >> 8)
                r = rmin + (((rmax - rmin) * h16(a, b, seed, 12 + 4 * mm)) >> 16)
                th = h16(a, b, seed, 13 + 4 * mm) >> 6                       # 0..1023
                tt = h8(a, b, seed, 14 + 4 * mm)
                if shape == "blade":
                    th = ((th & 63) - 32) & 1023                              # near vertical, +-32/1024
                if P.get("theta") is not None:
                    th = (P["theta"] + (th & 31) - 16) & 1023
                dx = u - cx; dy = v - cy
                c = SIN[(th + 256) & 1023]; s = SIN[th & 1023]
                xr = (dx * c + dy * s) >> 15
                yr = (-dx * s + dy * c) >> 15
                cov, sh = stamp(shape, xr, yr, r, q, P)
                cov = cov & present
                val = np.where(cov, sh, val)
                tn = np.where(cov, tt, tn)
                ch = np.where(cov, tt, ch)
    return val, ch, tn


def stamp(shape, xr, yr, r, q, P):
    r = np.maximum(r, 1)
    if shape in ("disc", "ellipse", "chip", "blade", "needle"):
        if shape == "needle":
            rx = np.maximum(r // 14, 1200); ry = r
        elif shape == "blade":
            rx = np.maximum(r // 8, 1500); ry = r
        elif shape == "ellipse":
            rx = r; ry = np.maximum(r * q >> 4, 1)
        elif shape == "chip":
            rx = r; ry = np.maximum((r * 10) >> 4, 1)
        else:
            rx = r; ry = r
        qx = (xr << 16) // rx; qy = (yr << 16) // ry
        d2 = qx * qx + qy * qy
        cov = d2 <= (1 << 32)
        dome = P.get("dome", 0)
        sh = clamp(65535 - ((isqrt(d2) * dome) >> 8)) if dome else np.full(xr.shape, 65535, dtype=np.int64)
        if dome:
            sh = clamp(sh - (((xr + yr) * P.get("light", 0)) // np.maximum(r, 1) >> 4))
        return cov, np.maximum(sh, 1)
    if shape == "ring":
        d = isqrt(xr * xr + yr * yr)
        w = np.maximum(r // 6, 800)
        cov = np.abs(d - r) < w
        return cov, np.full(xr.shape, 65535, dtype=np.int64)
    if shape == "tree":
        d = isqrt(xr * xr + yr * yr)
        w = np.maximum(r // 7, 900)
        cov = (np.abs(d - r) < w) | (d < w)
        return cov, np.full(xr.shape, 65535, dtype=np.int64)
    if shape == "conifer":
        # triangle apex up (yr negative = up). rotation ignored for map symbols (theta pinned) by caller
        h = r * 2
        yy = yr + r
        cov = (yy >= 0) & (yy < h) & (np.abs(xr) * 2 < (yy * 3 >> 2)) & ((np.abs(xr) * 2 > (yy * 3 >> 2) - r // 4) | (yy < r // 5) | (yy > h - r // 5))
        return cov, np.full(xr.shape, 65535, dtype=np.int64)
    if shape == "tuft":
        w = np.maximum(r // 9, 700)
        cov = np.zeros(xr.shape, dtype=bool)
        for off, hh in ((-r // 2, r), (0, r * 5 // 4), (r // 2, r)):
            cov |= (np.abs(xr - off) < w) & (yr <= r // 2) & (yr > r // 2 - hh)
        # three dashes under the tuft (marsh symbol)
        for k in range(3):
            yd = r // 2 + r // 4 + k * (r // 3)
            cov |= (np.abs(yr - yd) < w // 2 + 200) & (np.abs(xr) < r * (4 - k) // 4)
        return cov, np.full(xr.shape, 65535, dtype=np.int64)
    if shape == "tri":
        yy = yr + r
        cov = (yy >= 0) & (yy < r * 2) & (np.abs(xr) * 2 < (yy * 3 >> 2))
        return cov, np.full(xr.shape, 65535, dtype=np.int64)
    raise ValueError(shape)


def f_FLAT(u, v, seed, P):
    z = np.zeros_like(u)
    return z, z, z


Q = 1 << 16


def _line_distance(t, pitch=Q):
    phase = t % pitch
    return np.minimum(phase, pitch - phase)


def _hex_distance(u, v):
    # Flat-topped axial coordinates. Round each signed third half away from zero.
    def third(n):
        return np.sign(n) * ((2 * np.abs(n) + 3) // 6)

    x = third(2 * u)
    z = third(-u) + ((v * 37837) >> 16)
    y = -x - z
    rx, ry, rz = ((a + Q // 2) // Q for a in (x, y, z))
    dx, dy, dz = (np.abs(r * Q - a) for r, a in ((rx, x), (ry, y), (rz, z)))
    # Correct the cube coordinate with the largest rounding error (ties z, y, x).
    fix_x = (dx > dy) & (dx > dz)
    fix_z = ~fix_x & (dy <= dz)
    fx = x - np.where(fix_x, -ry - rz, rx) * Q
    fz = z - np.where(fix_z, -rx - ry, rz) * Q
    fy = -fx - fz
    edge = np.maximum(np.maximum(np.abs(fx - fy), np.abs(fy - fz)), np.abs(fz - fx))
    return np.maximum(0, ((Q - edge) * HEXH) >> 16)


def tiling_mask(u, v, kind, lw):
    """Family T coverage at a sample, with signed Q16 lattice coordinates and width."""
    if kind == "checker":
        return ((u // Q + v // Q) & 1) != 0
    if kind == "brick":
        head = _line_distance(u + ((v // Q) & 1) * Q, 2 * Q)
        return 2 * np.minimum(head, _line_distance(v)) <= lw
    if kind in ("square-grid", "diamond", "triangle"):
        def line(angle):
            t = (-u * SIN[angle] + v * SIN[(angle + 256) & 1023]) >> 15
            return 2 * _line_distance(t) <= lw

        if kind == "square-grid":
            return line(0) | line(256)
        if kind == "diamond":
            return line(128) | line(896)
        covered = line(0)
        base = -((u * 113512) >> 16)  # -u * sqrt(3)
        for c in ((base + v) >> 1, (base - v) >> 1):
            phase = (c * 75674) >> 16  # c / (sqrt(3)/2)
            covered |= 2 * ((_line_distance(phase) * HEXH) >> 16) <= lw
        return covered
    if kind == "honeycomb":
        return 2 * _hex_distance(u, v) <= lw
    if kind in ("wave", "zigzag"):
        phase = u % Q
        if kind == "wave":
            i = phase >> 6
            amplitude = 2 * (SIN[i] + (((SIN[(i + 1) & 1023] - SIN[i]) * (phase & 63)) >> 6))
        else:
            amplitude = np.where(phase < Q // 2, 4 * phase - Q, 3 * Q - 4 * phase)
        return 2 * _line_distance(v - Q // 2 - (amplitude >> 2)) <= lw
    if kind == "scales":
        covered = np.zeros(np.broadcast(u, v).shape, dtype=bool)
        for dj in (-1, 0, 1):
            row = v // (Q // 2) + dj
            dx = (u - (row & 1) * (Q // 2) + Q // 2) % Q - Q // 2
            dy = v - row * (Q // 2)
            radius = isqrt(dx * dx + dy * dy)
            covered |= (dy >= 0) & (2 * np.abs(radius - Q // 2) <= lw)
        return covered
    if kind == "basketweave":
        pitch = 2 * Q
        horizontal = ((u // pitch + v // pitch) & 1) == 0
        divider = np.abs(np.where(horizontal, v, u) % pitch - Q)
        border = np.minimum(_line_distance(u, pitch), _line_distance(v, pitch))
        return 2 * np.minimum(divider, border) <= lw
    raise ValueError(kind)


def f_T(u, v, seed, P):
    covered = tiling_mask(u, v, P["kind"], P["lw"])
    z = np.zeros_like(u)
    return np.where(covered, 65535, 0), z, z


FAM = dict(FLAT=f_FLAT, N=f_N, C=f_C, L=f_L, S=f_S, W=f_W, X=f_X, T=f_T)

# ---------------------------------------------------------------- colour map
def lerp(a, b, t):
    return a + (((b - a) * t + 32767) // 65535)


def cmap(v, ch, tn, ramp, cols, idx, tint=0, thr=32768, k=3, alpha_cover=False):
    """cols: list of (r,g,b,a); idx: colour indices used by the layer; returns RGBA uint8 (H,W,4)"""
    C = [np.array(cols[i], dtype=np.int64) for i in idx]
    out = np.zeros(v.shape + (4,), dtype=np.int64)
    if ramp == "R0":
        for c in range(4):
            out[..., c] = lerp(C[0][c], C[1][c], v)
    elif ramp == "R1":
        lo = v < 32768
        for c in range(4):
            a = lerp(C[0][c], C[1][c], clamp(v * 2))
            b = lerp(C[1][c], C[2][c], clamp((v - 32768) * 2))
            out[..., c] = np.where(lo, a, b)
    elif ramp == "R2":
        hi = v >= thr
        for c in range(4):
            out[..., c] = np.where(hi, C[1][c], C[0][c])
    elif ramp == "R3":
        b = np.minimum(ch, k - 1)
        for c in range(4):
            out[..., c] = np.choose(np.minimum(b, len(C) - 1), [C[n][c] for n in range(len(C))])
    elif ramp == "R4":                                   # coverage: v>0 draws C[1] shaded by v over C[0]
        cov = v > 0
        for c in range(4):
            if c < 3:
                shaded = lerp(C[2][c] if len(C) > 2 else C[1][c] // 2, C[1][c], v)
            else:
                shaded = C[1][3] + 0 * v
            out[..., c] = np.where(cov, shaded, C[0][c])
    elif ramp == "R5":                                   # channel selects colour, v shades it
        sel = ch > 127
        for c in range(4):
            if c < 3:
                base = np.where(sel, C[1][c], C[0][c])
                dark = base * 5 // 8
                out[..., c] = np.where(v > 0, lerp(dark, base, v), 0)
            else:
                out[..., c] = np.where(v > 0, 255, 0)
    elif ramp == "R7":                                   # tinted tile: v>0 -> lerp(C0,C1,tn), else C2 (mortar / grout)
        cov = v > 0
        t = np.minimum(65535, tn * 257)
        for c in range(4):
            out[..., c] = np.where(cov, lerp(C[0][c], C[1][c], t), C[2][c])
    elif ramp == "R6":                                   # coverage lit by value: transparent below, C[0]..C[1] by v
        cov = v > 0
        for c in range(4):
            if c < 3:
                out[..., c] = np.where(cov, lerp(C[0][c], C[1][c], v), 0)
            else:
                out[..., c] = np.where(cov, 255, 0)
    else:
        raise ValueError(ramp)
    if tint:
        d = ((tn - 128) * tint) >> 7
        for c in range(3):
            out[..., c] = out[..., c] + d
    return np.clip(out, 0, 255).astype(np.uint8)


def over(base, top):
    a = top[..., 3:4].astype(np.int64)
    rgb = (top[..., :3].astype(np.int64) * a + base[..., :3].astype(np.int64) * (255 - a) + 127) // 255
    al = np.minimum(255, base[..., 3:4].astype(np.int64) + a * (255 - base[..., 3:4].astype(np.int64)) // 255)
    return np.concatenate([rgb, al], -1).astype(np.uint8)


# ---------------------------------------------------------------- texture evaluation
def texture_space(X, Y, angle, scale_q, speed_q=0):
    """X,Y Q16 canvas coords -> lattice (u,v) Q16"""
    c = SIN[(angle + 256) & 1023]; s = SIN[angle & 1023]
    xs = (X * c + Y * s) >> 15
    ys = (-X * s + Y * c) >> 15
    # Split the translation before converting to int64 so every signed wire
    # speed is usable even when its product with elapsed time exceeds 64 bits.
    shift, rem = divmod(-int(speed_q) * 65536, scale_q)
    if scale_q > (1 << 62) or rem > (1 << 62):
        u = (xs.astype(object) * 65536 + rem) // scale_q
        v = (ys.astype(object) * 65536) // scale_q
        u, v = u.astype(np.int64), v.astype(np.int64)
    else:
        u = (xs * 65536 + rem) // scale_q
        v = (ys * 65536) // scale_q
    return u + ((shift + (1 << 63)) % (1 << 64) - (1 << 63)), v


def layer_params(layer, amount, variant):
    params = layer["P"]
    if amount is None and variant is None:
        return params
    p = params.copy()
    family = layer["f"]
    if amount is not None:
        if family == "N":
            p["gain"] = amount // 4
        elif family == "C":
            p["jit"] = amount * 257
        elif family == "L":
            key = next((k for k in ("w", "r", "m") if k in p), "m")
            p[key] = max(1, amount * 128)
        elif family == "S":
            if p.get("prof") == "square":
                p["duty"] = amount * 257
            elif p.get("prof") == "hatch":
                p["lw"] = amount * 64
            else:
                p["gain"] = amount // 4
        elif family == "T":
            p["lw"] = amount * (Q // 4) // 255
        elif family == "W":
            p["gap"] = amount * 128
        elif family == "X":
            p["p"] = amount
            p["K"] = 1 + ((amount * 3) >> 8)
    if variant is not None and p.get("kind", "").startswith("brick_"):
        bonds = ("running", "stack", "herringbone", "flemish")
        if variant < len(bonds):
            p["kind"] = "brick_" + bonds[variant]
    return p


def render_texture(row, w, h, ppu, seed=0, angle=None, scale=None, cols=None, N=1,
                   ox=0, oy=0, t_ms=0, speed=0, amount=None, variant=None,
                   pixel_origin=(0, 0), field=False, transform=None):
    """Sample an RGBA swatch, or its Q16 intensity for a tint/mask base."""
    row = variant_row(row, variant)
    angle = row["angle"] if angle is None else angle
    scale = row["scale"] if scale is None else scale
    cols = row["colors"] if cols is None else cols
    scale_q = max(1, (int(scale) * 65536 + N // 2) // N)
    sx, sy = ppu if isinstance(ppu, tuple) else (ppu, ppu)
    ss = sample_grid(row)
    px = (np.arange(w * ss) + pixel_origin[0] * ss + 0.5) / ss
    py = (np.arange(h * ss) + pixel_origin[1] * ss + 0.5) / ss
    X = np.rint((px / sx + ox) * 65536).astype(np.int64)[None, :]
    Y = np.rint((py / sy + oy) * 65536).astype(np.int64)[:, None]
    if transform:
        X, Y = transform(X, Y)
    motion = (speed * t_ms << 16) // 16000 if row["flow"] else 0
    u, v = texture_space(X, Y, angle, scale_q, motion)
    seed &= 0xffffffff
    out = None
    for L in row["layers"]:
        params = layer_params(L, amount, variant)
        val, ch, tn = FAM[L["f"]](u, v, seed, params)
        rgba = cmap(val, ch, tn, L["ramp"], cols, L["idx"], L.get("tint", 0), L.get("thr", 32768), L.get("k", 3))
        if L.get("alpha") is not None:
            rgba[..., 3] = (rgba[..., 3].astype(np.int64) * L["alpha"] // 255).astype(np.uint8)
        if field:
            if out is None:
                out = val
            else:
                alpha = rgba[..., 3].astype(np.int64)
                out = (val * alpha + out * (255 - alpha) + 127) // 255
        else:
            out = rgba if out is None else over(out, rgba)
    if ss > 1:
        blocks = out.reshape(h, ss, w, ss, *out.shape[2:])
        out = ((blocks.sum(axis=(1, 3)) + ss * ss // 2) // (ss * ss)).astype(out.dtype)
    return out


def flat_average(row, seed=0):
    """flat fallback colour = mean RGB (alpha-weighted) of the default texture over a 16x16-cell area"""
    n = 192
    cells = 16
    ppu = n / (cells * row["scale"])
    img = render_texture(row, n, n, ppu, seed).astype(np.float64)
    a = img[..., 3:4] / 255.0
    rgb = (img[..., :3] * a).sum((0, 1)) / max(a.sum(), 1e-9)
    return [int(round(x)) for x in rgb] + [int(round(img[..., 3].mean()))]
