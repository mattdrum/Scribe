"""Wire recipe for lattice-type meshes: recognise thin straight members (connected components that are
slender boxes) and emit M3_WIRE polylines through their centre lines."""
from __future__ import annotations
import numpy as np
import components as C
from scribe_ops import ops_bytes
import importer


def member_axis(v):
    """PCA of component vertices -> (centre, unit axis, length, thickness)"""
    c = v.mean(0)
    X = v - c
    w, vec = np.linalg.eigh(X.T @ X)
    axis = vec[:, -1]
    t = X @ axis
    length = t.max() - t.min()
    perp = X - np.outer(t, axis)
    thick = 2 * np.sqrt((perp ** 2).sum(1)).max()
    return c, axis, length, thick, t.min(), t.max()


def wire_recipe(v, f, slender=4.0, paint=16, mid=1, width=2):
    comps = C.connected_components(v, f)
    lines, rest = [], []
    for cv, cf in comps:
        c, ax, L, th, t0, t1 = member_axis(cv)
        if L > slender * max(th, 1e-9) and len(cf) <= 12:
            p0 = c + ax * t0
            p1 = c + ax * t1
            lines.append([tuple(int(round(x)) for x in p0), tuple(int(round(x)) for x in p1)])
        else:
            rest.append((cv, cf))
    ops = []
    if lines:
        ops.append(("M3_WIRE", mid, paint, width, lines))
    for i, (cv, cf) in enumerate(rest):
        r = C.best_recipe(cv, cf, paint, mid + 1 + i)
        ops += r["ops"]
    return {"ops": ops, "bytes": len(ops_bytes(ops)), "members": len(lines), "rest": len(rest)}
