"""Split a mesh into face-connected components and try lathe / extrude detection per component.
A component that is a solid of revolution becomes one M3_LATHE, a prism one M3_EXTRUDE; anything else
stays an M3_MESH.  Components are assembled with M3_PLACE (identity placement) into one group."""
from __future__ import annotations
import numpy as np
import detect
from scribe_ops import ops_bytes, zsize
import importer


def connected_components(v, f):
    n = len(v)
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for t in f:
        a = find(int(t[0]))
        for k in (1, 2):
            b = find(int(t[k]))
            if a != b:
                parent[b] = a
    groups = {}
    for fi, t in enumerate(f):
        groups.setdefault(find(int(t[0])), []).append(fi)
    out = []
    for fis in groups.values():
        ff = f[fis]
        used = np.unique(ff)
        remap = -np.ones(n, np.int64); remap[used] = np.arange(len(used))
        out.append((v[used], remap[ff]))
    return out


def best_recipe(v, f, paint=16, mid=1):
    """returns dict(kind, ops, bytes) - the cheapest of mesh / lathe / extrude for ONE component"""
    mesh = importer.mesh_ops(v, f, paint, mid)
    best = {"kind": "mesh", "ops": mesh, "bytes": len(ops_bytes(mesh))}
    try:
        L = detect.detect_lathe(v.astype(float), f, paint, mid)
        if L and L["bytes"] < best["bytes"]:
            best = {"kind": "lathe", "ops": L["ops"], "bytes": L["bytes"]}
    except Exception:
        pass
    try:
        E = detect.detect_extrude(v.astype(float), f, paint, mid)
        if E and E["bytes"] < best["bytes"]:
            ops = E["ops"]
            if E["axis"] != 2:
                # rotate prism axis (z) onto the detected axis with M3_PLACE: x -> rotate about y by 90deg? 
                # rotation in 1/1024 turns: about y: z->x needs +256 ; y: z->y needs rotate about x by -256
                rx, ry, rz = (0, 256, 0) if E["axis"] == 0 else (768, 0, 0)
                c = np.rint((v.max(0) + v.min(0)) / 2).astype(int)
                gid = mid + 1000
                ops = ops + [("M3_PLACE", gid, mid, int(c[0]), int(c[1]), int(c[2]), rx, ry, rz, 256, 0, 0)]
            if len(ops_bytes(ops)) < best["bytes"]:
                best = {"kind": "extrude", "ops": ops, "bytes": len(ops_bytes(ops))}
    except Exception:
        pass
    return best


def analyse(v, f):
    comps = connected_components(v, f)
    whole = importer.mesh_ops(v, f)
    res = {"components": len(comps), "mesh_all_bytes": len(ops_bytes(whole)), "parts": []}
    total_ops = []
    place_id = 5000
    for i, (cv, cf) in enumerate(comps):
        r = best_recipe(cv, cf, 16, 10 + i)
        res["parts"].append({"kind": r["kind"], "triangles": int(len(cf)), "bytes": r["bytes"]})
        total_ops += r["ops"]
        if r["kind"] != "extrude" or not any(o[0] == "M3_PLACE" for o in r["ops"]):
            total_ops.append(("M3_PLACE", place_id, 10 + i, 0, 0, 0, 0, 0, 0, 256, 0, 0))
        else:
            # extrude rotated: its M3_PLACE already targets gid mid+1000 ; re-target
            pass
    res["recipe_bytes"] = len(ops_bytes(total_ops))
    res["ops"] = total_ops
    return res
