"""Detect when a mesh is (close to) a surface of revolution or a prism, and emit M3_LATHE / M3_EXTRUDE.

Only the y axis is tried for lathes (SCRIBE lathes revolve about y); extrusions are tried along x, y and z
(the emitted ops are rotated into place with M3_PLACE when the axis is not z)."""
from __future__ import annotations
import math
import numpy as np
import sys
sys.path.insert(0, "/workspace/scribe-ui/scribe")
from scribe import r3d
from scribe_ops import ops_bytes


def _tri_area(p):
    return 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)


def _sample(v, f, n=6000, seed=1):
    p = v[f]
    a = _tri_area(p)
    if a.sum() <= 0:
        return p.reshape(-1, 3)
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(f), size=n, p=a / a.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    q = (1 - s)[:, None] * p[idx, 0] + (s * (1 - r2))[:, None] * p[idx, 1] + (s * r2)[:, None] * p[idx, 2]
    return q


def _dist_points_segments_2d(P, A, B):
    """P (n,2), segments A,B (m,2) -> min distance (n,)"""
    AB = B - A
    L2 = (AB ** 2).sum(1)
    L2[L2 == 0] = 1e-12
    AP = P[:, None, :] - A[None]
    t = np.clip((AP * AB[None]).sum(2) / L2[None], 0, 1)
    proj = A[None] + t[..., None] * AB[None]
    return np.linalg.norm(P[:, None] - proj, axis=2).min(1)


# ------------------------------------------------------------------ lathe

def _slice_segments(v, f, phi):
    """intersect the mesh with the half-plane at angle phi about y; returns segments in (radius, y)"""
    n = np.array([-math.sin(phi), 0.0, math.cos(phi)])       # plane normal
    t = np.array([math.cos(phi), 0.0, math.sin(phi)])        # radial direction in the half-plane
    P = v[f]
    d = P @ n
    segs = []
    for tri, dd in zip(P, d):
        pts = []
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            da, db = dd[k], dd[(k + 1) % 3]
            if (da > 0) != (db > 0):
                s = da / (da - db)
                pts.append(a + s * (b - a))
            elif da == 0:
                pts.append(a)
        if len(pts) >= 2:
            p, q = pts[0], pts[1]
            rp, rq = p @ t, q @ t
            if rp >= -1e-9 and rq >= -1e-9:
                segs.append(((rp, p[1]), (rq, q[1])))
    return segs


def lathe_profile(v, f, n_out=96, n_side=720):
    """profile polyline (r, y) going up the outside of the solid and back down the axis side, from a
    dense set of horizontal slices (outer radius per height) -- robust to tessellation."""
    r = np.hypot(v[:, 0], v[:, 2])
    y = v[:, 1]
    y0, y1 = y.min(), y.max()
    P = v[f]
    hs = np.linspace(y0, y1, n_out)
    outer = []
    for h in hs:
        best = -1.0
        for tri in P:
            ys = tri[:, 1]
            if ys.min() - 1e-9 <= h <= ys.max() + 1e-9:
                pts = []
                for k in range(3):
                    a, b = tri[k], tri[(k + 1) % 3]
                    da, db = a[1] - h, b[1] - h
                    if (da > 0) != (db > 0):
                        s = da / (da - db)
                        pts.append(a + s * (b - a))
                    elif da == 0:
                        pts.append(a)
                for p in pts:
                    best = max(best, math.hypot(p[0], p[2]))
        outer.append((max(best, 0.0), h))
    outer = np.array(outer)
    # inside radius near the axis?  profile is closed along the axis at top and bottom if capped
    prof = [(0.0, y0)] + [tuple(p) for p in outer] + [(0.0, y1)]
    return np.array(prof)


def _rdp(pts, eps):
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    L = np.linalg.norm(ab)
    if L < 1e-12:
        d = np.linalg.norm(pts - a, axis=1)
    else:
        q = pts - a
        d = np.abs(ab[0] * q[:, 1] - ab[1] * q[:, 0]) / L
    i = int(np.argmax(d))
    if d[i] > eps:
        return np.vstack([_rdp(pts[:i + 1], eps)[:-1], _rdp(pts[i:], eps)])
    return np.vstack([a, b])


def check_lathe(v, f, tol_frac=0.02):
    ext = (v.max(0) - v.min(0)).max()
    tol = tol_frac * ext
    # axis must be near the centre of the x/z extent
    cx = (v[:, 0].min() + v[:, 0].max()) / 2
    cz = (v[:, 2].min() + v[:, 2].max()) / 2
    w = v.copy(); w[:, 0] -= cx; w[:, 2] -= cz
    S = _sample(w, f)
    prof = lathe_profile(w, f)
    if len(prof) < 2:
        return None
    sr = np.hypot(S[:, 0], S[:, 2])
    P = np.stack([sr, S[:, 1]], 1)
    d = _dist_points_segments_2d(P, prof[:-1], prof[1:])
    # also radial "inside" points (caps: discs) are fine if within hull -> profile of outer surface only.
    # fraction of samples farther than tol from the outer profile
    frac = float((d > tol).mean())
    return {"frac_off": frac, "profile": prof, "cx": cx, "cz": cz, "tol": tol}


def lathe_ops(prof, segments, paint=16, mid=1, caps=3):
    p = [(int(round(r)), int(round(y))) for r, y in prof]
    out = [p[0]]
    for q in p[1:]:
        if q != out[-1]:
            out.append(q)
    return [("M3_LATHE", mid, segments, caps, paint, out)]


def detect_lathe(v, f, paint=16, mid=1, max_frac=0.06):
    c = check_lathe(v, f)
    if c is None or c["frac_off"] > max_frac:
        return None
    ext = (v.max(0) - v.min(0)).max()
    best = None
    for eps_frac in (0.004, 0.008, 0.015, 0.03):
        prof = _rdp(c["profile"], eps_frac * ext)
        if len(prof) < 2:
            continue
        # count angular segments: distinct angles of vertices at the largest radius
        r = np.hypot(v[:, 0] - c["cx"], v[:, 2] - c["cz"])
        m = r > 0.8 * r.max()
        ang = np.unique(np.round(np.arctan2(v[m, 2] - c["cz"], v[m, 0] - c["cx"]), 3))
        seg = int(min(max(len(ang), 3), 64))
        for s in sorted({seg, 12, 16, 24}):
            ops = lathe_ops(prof, s, paint, mid)
            # rebuild and compare sampled surfaces
            err = rebuild_error_lathe(v, f, prof, s, c["cx"], c["cz"])
            if err <= 0.03:
                b = len(ops_bytes(ops))
                if best is None or b < best["bytes"]:
                    best = {"kind": "lathe", "ops": ops, "bytes": b, "err": err, "segments": s, "profile": prof}
    return best


def rebuild_error_lathe(v, f, prof, seg, cx, cz):
    prims = r3d.lathe([(float(r), float(y)) for r, y in prof], seg, 3, 1)
    tv = []
    tf = []
    for p in prims:
        pts = p[1]
        b = len(tv)
        tv.extend(pts)
        for k in range(1, len(pts) - 1):
            tf.append((b, b + k, b + k + 1))
    tv = np.array(tv, float)
    tf = np.array(tf, int)
    S = _sample(v - [cx, 0, cz], f, 3000)
    T = _sample(tv, tf, 3000)
    ext = (v.max(0) - v.min(0)).max()
    d1 = _nn(S, tv, tf) / ext
    d2 = _nn(T, v - [cx, 0, cz], f) / ext
    return float(max(np.percentile(d1, 95), np.percentile(d2, 95)))


def _pt_tri_dist(P, A, B, C):
    """distance from points P (n,3) to triangles (A,B,C) (m,3) -> (n,m)"""
    # vectorised closest point on triangle (Ericson)
    ab, ac = B - A, C - A
    ap = P[:, None] - A[None]
    d1 = (ab[None] * ap).sum(-1); d2 = (ac[None] * ap).sum(-1)
    bp = P[:, None] - B[None]
    d3 = (ab[None] * bp).sum(-1); d4 = (ac[None] * bp).sum(-1)
    cp = P[:, None] - C[None]
    d5 = (ab[None] * cp).sum(-1); d6 = (ac[None] * cp).sum(-1)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    denom = va + vb + vc
    denom = np.where(np.abs(denom) < 1e-18, 1e-18, denom)
    vv = vb / denom; ww = vc / denom
    q = A[None] + vv[..., None] * ab[None] + ww[..., None] * ac[None]
    # edge regions / vertices: clamp by testing; simpler robust approach: also compare to edge distances
    def seg(P, X, Y):
        XY = Y - X
        L2 = (XY * XY).sum(-1)
        L2 = np.where(L2 < 1e-18, 1e-18, L2)
        t = np.clip(((P[:, None] - X[None]) * XY[None]).sum(-1) / L2[None], 0, 1)
        return np.linalg.norm(P[:, None] - (X[None] + t[..., None] * XY[None]), axis=-1)
    dq = np.linalg.norm(P[:, None] - q, axis=-1)
    de = np.minimum(np.minimum(seg(P, A, B), seg(P, B, C)), seg(P, C, A))
    inside = (va >= 0) & (vb >= 0) & (vc >= 0)
    return np.where(inside, dq, de)


def _nn(A, tri_v, tri_f=None):
    """distance from points A to a triangle soup (tri_v, tri_f).  (kept name for the call sites)"""
    P = A
    tv, tf = tri_v, tri_f
    out = np.empty(len(P))
    T = tv[tf]
    for i in range(0, len(P), 400):
        out[i:i + 400] = _pt_tri_dist(P[i:i + 400], T[:, 0], T[:, 1], T[:, 2]).min(1)
    return out


# ------------------------------------------------------------------ extrusion

def detect_extrude(v, f, paint=16, mid=1):
    ext = (v.max(0) - v.min(0)).max()
    best = None
    for axis in (2, 0, 1):
        others = [k for k in range(3) if k != axis]
        # cross-section: project onto plane perpendicular to axis; the silhouette boundary
        P = v[:, others]
        # vertices should lie on two planes along the axis (the caps) -> check coordinate histogram
        a = v[:, axis]
        lo, hi = a.min(), a.max()
        if hi - lo < 1e-9:
            continue
        near = (np.abs(a - lo) < 0.01 * (hi - lo)) | (np.abs(a - hi) < 0.01 * (hi - lo))
        frac_caps = float(near.mean())
        if frac_caps < 0.9:
            continue
        # outline: convex hull of projection (works for convex prisms); concave: use boundary edges
        hull = _hull(P)
        poly = _simplify_poly(hull, 0.01 * ext)
        if len(poly) < 3:
            continue
        depth = int(round(hi - lo))
        ops = [("M3_EXTRUDE", mid, depth, 0, paint, [(int(round(x)), int(round(y))) for x, y in poly])]
        err = rebuild_error_extrude(v, f, axis, poly, lo, hi)
        if err <= 0.03:
            b = len(ops_bytes(ops))
            if best is None or b < best["bytes"]:
                best = {"kind": "extrude", "ops": ops, "bytes": b, "err": err, "axis": axis, "depth": depth}
    return best


def _hull(P):
    P = np.unique(np.round(P, 6), axis=0)
    P = P[np.lexsort((P[:, 1], P[:, 0]))]
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in P:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in P[::-1]:
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def _simplify_poly(poly, eps):
    pts = np.vstack([poly, poly[:1]])
    s = _rdp(pts, eps)
    return s[:-1]


def rebuild_error_extrude(v, f, axis, poly, lo, hi):
    others = [k for k in range(3) if k != axis]
    # SCRIBE extrude: polygon in (x, y), prism centred on z = 0 -> here compare in axis coordinates
    prims = r3d.extrude([(float(x), float(y)) for x, y in poly], hi - lo, 1)
    tv, tf = [], []
    for p in prims:
        pts = p[1]; b = len(tv); tv.extend(pts)
        for k in range(1, len(pts) - 1):
            tf.append((b, b + k, b + k + 1))
    tv = np.array(tv, float)            # (x, y, z) with z = axis of prism
    # map prism coords (x, y, z) -> model: others <- x,y ; axis <- z + centre
    out = np.zeros_like(tv)
    if axis == 2:          # polygon (x, y), depth along z
        out[:, 0], out[:, 1], out[:, 2] = tv[:, 0], tv[:, 1], tv[:, 2]
    elif axis == 0:        # polygon (z, y), depth along x
        out[:, 2], out[:, 1], out[:, 0] = tv[:, 0], tv[:, 1], tv[:, 2]
    else:                  # axis 1: polygon (x, z), depth along y
        out[:, 0], out[:, 2], out[:, 1] = tv[:, 0], tv[:, 1], tv[:, 2]
    out[:, axis] += (lo + hi) / 2
    tf = np.array(tf, int)
    S = _sample(v, f, 2500)
    T = _sample(out, tf, 2500)
    ext = (v.max(0) - v.min(0)).max()
    return float(max(np.percentile(_nn(S, out, tf), 95), np.percentile(_nn(T, v, f), 95)))
