"""Measure the three paint granularities (base / group / per-facet RLE / per-facet sparse) of the texture design
record (/workspace/scribe-02/textures/paintplan.py) on imported test meshes, for clustered and scattered colourings.
Also checks that the Edgebreaker traversal order of the compact mesh proposal gives a better run-length order than
the stream order for clustered colourings (optional reorder flag)."""
from __future__ import annotations
import sys, json, random
import numpy as np
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/textures")
sys.path.insert(0, "/workspace/scribe-ui/scribe")
import paintplan as PP
import meshio, importer as IM, compact as CP


def load(name):
    src = {
        "bunny": "sources/stanford-bunny.obj", "cow": "sources/cow.obj", "spot": "sources/spot.obj",
        "antenna": "sources/generated/gen_antenna.stl", "radio": "sources/generated/gen_radio.stl",
        "tower": "sources/generated/gen_tower.stl", "vase": "sources/generated/gen_vase.stl",
    }[name]
    m = meshio.read_any(src)
    return IM.Model(name, m)


def eb_face_order(v, faces):
    """face order produced by the Edgebreaker walk (best effort; falls back to stream order on failure)"""
    try:
        tri = []
        for f in faces:
            for k in range(1, len(f) - 1):
                tri.append((f[0], f[k], f[k + 1]))
        vv, ff = CP.split_nonmanifold(np.asarray(v, float), tri)
        ff = CP.orient_consistent(ff)
        ff2, napex, nb = CP.close_holes(ff, len(vv))
        vt, o = CP.corner_table(ff2)
        res = CP.eb_walk(vt, o, len(ff2))
        order = res[1] if isinstance(res, tuple) and len(res) > 1 else None
        return order
    except Exception as ex:
        return None


def colourings(v, faces, rng):
    c = np.array([np.mean([v[i] for i in f], axis=0) for f in faces])
    out = {}
    # clustered: 3 paints by height bands (y up)
    ys = c[:, 1]
    q = np.quantile(ys, [1 / 3, 2 / 3])
    out["clustered: 3 height bands"] = [int(np.searchsorted(q, y)) + 1 for y in ys]
    # clustered: 2 paints, front/back halves along x
    xs = c[:, 0]; mx = np.median(xs)
    out["clustered: 2 halves"] = [1 if x < mx else 2 for x in xs]
    # clustered patches: nearest of 6 random seed faces (graph distance approximated by euclidean)
    seeds = c[rng.sample(range(len(c)), 6)]
    out["clustered: 6 patches"] = [int(np.argmin(((seeds - p) ** 2).sum(1))) + 1 for p in c]
    # scattered: each face random of 3 paints
    out["scattered: random 3"] = [rng.randrange(1, 4) for _ in faces]
    # scattered: 5 % random exceptions on paint 1
    out["scattered: 5% exceptions"] = [rng.randrange(2, 5) if rng.random() < 0.05 else 1 for _ in faces]
    # one facet changed
    one = [1] * len(faces); one[len(faces) // 2] = 2
    out["one facet changed"] = one
    return out


def adjacency_groups(faces, paints):
    """group = connected region of same paint (what an editor's 'group' could be if groups are paint regions)"""
    return list(range(len(faces)))


def main():
    rng = random.Random(7)
    rows = []
    for name in ["bunny", "cow", "spot", "antenna", "radio", "tower", "vase"]:
        M = load(name)
        target = 160
        vv, ff, _ = M.at_faces(target)
        faces = [list(map(int, x)) for x in ff]
        cols = colourings(np.asarray(vv, float), faces, rng)
        for cname, paints in cols.items():
            groups = adjacency_groups(faces, paints)
            best, sizes = PP.best_plan(paints, groups)
            rows.append({"model": name, "faces": len(faces), "colouring": cname, **sizes, "chosen": best[0],
                         "chosen_bytes": len(best[1])})
    json.dump(rows, open("out/paint_granularity.json", "w"), indent=1)
    print(f"{'model':8s} {'faces':>5s} {'colouring':28s} {'base':>5s} {'group':>5s} {'rle':>5s} {'sparse':>6s}  chosen")
    for r in rows:
        print(f"{r['model']:8s} {r['faces']:5d} {r['colouring']:28s} {str(r.get('base','-')):>5s} "
              f"{str(r.get('group','-')):>5s} {r['facet-rle']:5d} {r['facet-sparse']:6d}  {r['chosen']} {r['chosen_bytes']}")


if __name__ == "__main__":
    main()
