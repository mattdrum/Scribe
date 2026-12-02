"""Spline encoding benchmark: the same freehand curves encoded in every SCRIBE
spline form (and as SVG path text), with byte counts and geometric error."""
import math
import random
import numpy as np
from scribe import format as F
from scribe.geom import PathState, catmull_to_cubics, bspline_to_cubics


def op_bytes(ops):
    w = F.W()
    F.encode_ops(ops, w)
    return len(w.b)


def sample_segs(segs, n=24):
    pts = []
    cur = None
    for s in segs:
        if s[0] == "M":
            cur = s[1]; pts.append(cur)
        elif s[0] == "L":
            ln = math.hypot(s[1][0] - cur[0], s[1][1] - cur[1])
            for t in np.linspace(0, 1, max(2, int(ln * 3)))[1:]:
                pts.append((cur[0] + (s[1][0] - cur[0]) * t, cur[1] + (s[1][1] - cur[1]) * t))
            cur = s[1]
        elif s[0] == "C":
            p0, c1, c2, p3 = cur, s[1], s[2], s[3]
            ln = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in ((p0, c1), (c1, c2), (c2, p3)))
            for t in np.linspace(0, 1, max(n, int(ln * 3)))[1:]:
                u = 1 - t
                pts.append(tuple(u ** 3 * np.array(p0) + 3 * u * u * t * np.array(c1)
                                 + 3 * u * t * t * np.array(c2) + t ** 3 * np.array(p3)))
            cur = p3
        elif s[0] == "Q":
            p0, c, e = cur, s[1], s[2]
            ln = math.hypot(c[0] - p0[0], c[1] - p0[1]) + math.hypot(e[0] - c[0], e[1] - c[1])
            for t in np.linspace(0, 1, max(n, int(ln * 3)))[1:]:
                u = 1 - t
                pts.append(tuple(u * u * np.array(p0) + 2 * u * t * np.array(c) + t * t * np.array(e)))
            cur = e
    return np.array(pts, float)


def ops_curve(ops):
    """decode ops (after binary round trip) into sampled points"""
    w = F.W(); F.encode_ops(ops, w)
    dec = F.decode_ops(F.R(bytes(w.b)), len(w.b))
    ps = None
    for o in dec:
        if o[0] == "MOVE":
            ps = PathState(o[1])
        elif o[0] == "SHIFT":
            continue
        elif o[0].startswith("P_") and o[0] != "P_END":
            ps.op(o[0], o[1] if len(o) > 1 else None)
    return sample_segs(ps.segs)


def err(ref, got):
    from numpy.linalg import norm
    d1 = np.min(norm(ref[:, None, :] - got[None, :, :], axis=2), axis=1)
    d2 = np.min(norm(got[:, None, :] - ref[None, :, :], axis=2), axis=1)
    return max(d1.max(), d2.max()), d1.mean()


def rdp(pts, eps):
    pts = np.asarray(pts, float)
    if len(pts) < 3:
        return pts
    a, b = pts[0], pts[-1]
    ab = b - a
    L = np.hypot(*ab)
    v = pts - a
    if L < 1e-6:                       # closed loop: use distance to the start point
        d = np.hypot(v[:, 0], v[:, 1])
    else:
        d = np.abs(ab[0] * v[:, 1] - ab[1] * v[:, 0]) / L
    i = int(np.argmax(d))
    if d[i] > eps:
        l = rdp(pts[:i + 1], eps)
        r = rdp(pts[i:], eps)
        return np.vstack([l[:-1], r])
    return np.vstack([a, b])


def fit_catmull_knots(dense, tol):
    """greedy: choose knot subset so the Catmull-Rom through them stays within tol."""
    idx = [0, len(dense) - 1]
    for _ in range(200):
        knots = [tuple(np.round(dense[i])) for i in sorted(idx)]
        segs = [("M", knots[0])] + [("C", c1, c2, p3) for _, c1, c2, p3 in catmull_to_cubics(knots)]
        got = sample_segs(segs)
        from numpy.linalg import norm
        d = np.min(norm(dense[:, None, :] - got[None, :, :], axis=2), axis=1)
        j = int(np.argmax(d))
        if d[j] <= tol or j in idx:
            break
        idx.append(j)
    return [tuple(int(v) for v in np.round(dense[i])) for i in sorted(idx)]


def fit_bspline(dense, m):
    """least-squares clamped uniform cubic B-spline with m control points (ends fixed)."""
    d = np.diff(dense, axis=0)
    s = np.concatenate([[0], np.cumsum(np.hypot(d[:, 0], d[:, 1]))])
    nseg = m + 1
    u = s / s[-1] * nseg
    A = np.zeros((len(dense), m))
    for r, uu in enumerate(u):
        k = min(int(uu), nseg - 1)
        t = uu - k
        bas = [(1 - t) ** 3 / 6, (3 * t ** 3 - 6 * t ** 2 + 4) / 6,
               (-3 * t ** 3 + 3 * t ** 2 + 3 * t + 1) / 6, t ** 3 / 6]
        for j in range(4):
            pi = k + j - 2            # padded index -> control index (clamped)
            pi = min(max(pi, 0), m - 1)
            A[r, pi] += bas[j]
    Q, *_ = np.linalg.lstsq(A, dense, rcond=None)
    Q[0], Q[-1] = dense[0], dense[-1]
    return [tuple(int(v) for v in np.round(q)) for q in Q]


def svg_d(segs, rel=False):
    def f(v):
        r = round(v, 1)
        return str(int(r)) if r == int(r) else f"{r:.1f}"
    out = []
    cur = (0, 0)
    for s in segs:
        k = s[0]
        pts = s[1:]
        if rel and k != "M":
            pts = [(p[0] - cur[0], p[1] - cur[1]) for p in pts]
            k = k.lower()
        out.append(k + " ".join(f"{f(p[0])},{f(p[1])}" for p in pts))
        if s[0] != "Z":
            cur = s[-1]
    return "".join(out)


def shapes():
    rng = random.Random(7)
    # 1) freehand signature-like pen stroke, 600 dense samples (tablet input)
    t = np.linspace(0, 1, 600)
    x = 40 + 520 * t + 18 * np.sin(2 * math.pi * 9 * t)
    y = 120 + 40 * np.sin(2 * math.pi * 2.3 * t) + 25 * np.cos(2 * math.pi * 9 * t + 0.4)
    sig = np.stack([x, y], 1)
    # 2) coastline: smooth organic outline (dense)
    th = np.linspace(0, 2 * math.pi, 700)
    r = 160 + 25 * np.sin(3 * th) + 12 * np.sin(7 * th + 1) + 6 * np.sin(13 * th + 2)
    coast = np.stack([320 + 1.4 * r * np.cos(th), 256 + r * np.sin(th)], 1)
    # 3) ocean wave train (regular)
    xw = np.linspace(0, 640, 640)
    wave = np.stack([xw, 400 + 12 * np.sin(2 * math.pi * xw / 40)], 1)
    return {"freehand signature": sig, "coastline (organic)": coast, "wave train": wave}


def bench():
    rows = []
    for name, dense in shapes().items():
        start = tuple(int(v) for v in np.round(dense[0]))
        mv = [("MOVE", start)]
        res = []
        # dense polyline (raw tablet samples)
        P = [tuple(int(v) for v in np.round(p)) for p in dense[1:]]
        res.append(("polyline, all samples (P_LINES)", mv + [("P_LINES", P), ("P_END", 2)]))
        sim = [tuple(int(v) for v in np.round(p)) for p in rdp(dense, 1.0)]
        res.append(("polyline, RDP 1.0 (P_LINES)", mv + [("P_LINES", sim[1:]), ("P_END", 2)]))
        knots = fit_catmull_knots(dense, 1.5)
        cubs = catmull_to_cubics(knots)
        qc = [tuple(tuple(int(round(v)) for v in p) for p in (c1, c2, p3)) for _, c1, c2, p3 in cubs]
        res.append(("explicit cubics (P_CUBICS)", mv + [("P_CUBICS", qc), ("P_END", 2)]))
        sm = [(c2, p3) for (c1, c2, p3) in qc[1:]]
        res.append(("smooth cubics S (P_CUBIC+P_SCUBICS)", mv + [("P_CUBIC", qc[0]), ("P_SCUBICS", sm), ("P_END", 2)]))
        quads = []
        for p0, c1, c2, p3 in cubs:
            qx = ((3 * (c1[0] + c2[0]) - p0[0] - p3[0]) / 4, (3 * (c1[1] + c2[1]) - p0[1] - p3[1]) / 4)
            quads.append((tuple(int(round(v)) for v in qx), tuple(int(v) for v in p3)))
        res.append(("quadratics (P_QUADS)", mv + [("P_QUADS", quads), ("P_END", 2)]))
        res.append(("Catmull-Rom through knots (P_CATMULL)", mv + [("P_CATMULL", knots[1:]), ("P_END", 2)]))
        cr_err = err(dense, ops_curve(mv + [("P_CATMULL", knots[1:]), ("P_END", 2)]))[0]
        m = max(4, int(len(knots) * 0.7))
        while True:
            bs = fit_bspline(dense, m)
            bops = [("MOVE", bs[0]), ("P_BSPLINE", bs[1:]), ("P_END", 2)]
            if err(dense, ops_curve(bops))[0] <= max(2.0, cr_err * 1.1) or m > 3 * len(knots):
                break
            m += max(1, m // 10)
        res.append((f"B-spline ctrl pts, LSQ fit (P_BSPLINE, n={m})", bops))
        res.append(("Catmull-Rom, SHIFT 1 (2-unit grid)", mv + [("SHIFT", 1), ("P_CATMULL", knots[1:]), ("P_END", 2)]))
        if name == "wave train":
            tq = [(x, 400) for x in range(40, 641, 20)]
            res.append(("smooth quad T-chain (P_QUAD+P_TQUADS)",
                        [("MOVE", (0, 400)), ("P_QUAD", ((10, 424), (20, 400))), ("P_TQUADS", tq), ("P_END", 2)]))
        for label, ops in res:
            got = ops_curve(ops)
            e_max, e_mean = err(dense, got)
            rows.append((name, label, op_bytes(ops), e_max, e_mean))
        # SVG path text for the same cubic curve
        segs = [("M", start)] + [("C", *g) for g in qc]
        for lab, rel in (("SVG path d, absolute C", False), ("SVG path d, relative c", True)):
            d = svg_d(segs, rel)
            got = sample_segs(segs)
            e_max, e_mean = err(dense, got)
            rows.append((name, lab + " (text bytes)", len(d), e_max, e_mean))
        rows.append((name, f"[knots={len(knots)}, dense samples={len(dense)}]", None, None, None))
    return rows


if __name__ == "__main__":
    for r in bench():
        print(r)
