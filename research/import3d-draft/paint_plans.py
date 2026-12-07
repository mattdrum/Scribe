"""Paint granularity measurements (base / group / facet-RLE / facet-sparse) using the encoding of the texture
design record (/workspace/scribe-02/textures/paintplan.py, read only).

Differences handled here (not in their file):
- tie order follows ADR-textures-draft §8.4: base < group < facet-sparse < facet-RLE
  (paintplan.best_plan breaks ties alphabetically, which prefers facet-rle over group).
- imported meshes have no named groups, so the group form is measured with paint regions (connected components
  of faces sharing a paint) as the groups.
Sizes are plan bytes only (the 2-bit granularity is in the M3PAINT head byte, 4 B framing not included)."""
from __future__ import annotations
import sys, json, random
from collections import defaultdict, Counter
import numpy as np
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
sys.path.insert(0, "/workspace/scribe-02/textures")
sys.path.insert(0, "/workspace/scribe-ui/scribe")
import paintplan as PP

TIE = {"base": 0, "group": 1, "facet-sparse": 2, "facet-rle": 3}


def plan_sizes(face_paints, face_groups):
    cands = {}
    if len(set(face_paints)) == 1:
        cands["base"] = len(PP.enc_base(face_paints[0]))
    gp = defaultdict(set)
    for p, g in zip(face_paints, face_groups):
        gp[g].add(p)
    if all(len(s) == 1 for s in gp.values()):
        cands["group"] = len(PP.enc_group(sorted((g, next(iter(s))) for g, s in gp.items())))
    cands["facet-rle"] = len(PP.enc_rle(face_paints))
    base = Counter(face_paints).most_common(1)[0][0]
    cands["facet-sparse"] = len(PP.enc_sparse(face_paints, base))
    best = min(cands.items(), key=lambda kv: (kv[1], TIE[kv[0]]))
    return cands, best


# ------------------------------------------------------------------ paint regions for imported meshes
def paint_regions(faces, paints):
    """connected components (shared edge) of faces with the same paint -> region id per face"""
    edge_faces = defaultdict(list)
    for fi, f in enumerate(faces):
        n = len(f)
        for k in range(n):
            a, b = f[k], f[(k + 1) % n]
            edge_faces[(min(a, b), max(a, b))].append(fi)
    parent = list(range(len(faces)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for fl in edge_faces.values():
        for a in fl[1:]:
            if paints[a] == paints[fl[0]]:
                ra, rb = find(a), find(fl[0])
                if ra != rb:
                    parent[ra] = rb
    ids = {}
    return [ids.setdefault(find(i), len(ids)) for i in range(len(faces))]


def mesh_rows():
    import meshio, importer as IM
    src = {"bunny": "sources/stanford-bunny.obj", "cow": "sources/cow.obj", "spot": "sources/spot.obj",
           "antenna": "sources/generated/gen_antenna.stl", "radio": "sources/generated/gen_radio.stl",
           "tower": "sources/generated/gen_tower.stl", "vase": "sources/generated/gen_vase.stl"}
    rng = random.Random(7)
    rows = []
    for name, path in src.items():
        M = IM.Model(name, meshio.read_any(path))
        vv, ff, _ = M.at_faces(160)
        faces = [list(map(int, x)) for x in ff]
        c = np.array([np.mean([vv[i] for i in f], axis=0) for f in faces])
        cols = {}
        ys = c[:, 1]; q = np.quantile(ys, [1 / 3, 2 / 3])
        cols["clustered: 3 height bands"] = [int(np.searchsorted(q, y)) + 1 for y in ys]
        mx = np.median(c[:, 0])
        cols["clustered: 2 halves"] = [1 if x < mx else 2 for x in c[:, 0]]
        seeds = c[rng.sample(range(len(c)), 6)]
        cols["clustered: 6 patches"] = [int(np.argmin(((seeds - p) ** 2).sum(1))) + 1 for p in c]
        cols["scattered: random 3"] = [rng.randrange(1, 4) for _ in faces]
        cols["scattered: 5% exceptions"] = [rng.randrange(2, 5) if rng.random() < 0.05 else 1 for _ in faces]
        one = [1] * len(faces); one[len(faces) // 2] = 2
        cols["one facet changed"] = one
        for cname, paints in cols.items():
            regions = paint_regions(faces, paints)
            cands, best = plan_sizes(paints, regions)
            # group map cost: the imported mesh has no named groups, so a group plan needs the map
            # (RLE over face order: u nruns, nruns x (u run_len, u group))
            gmap = len(PP.enc_rle(regions)) - 1 + 1
            rows.append({"model": name, "faces": len(faces), "colouring": cname, "regions": len(set(regions)),
                         **cands, "group_map": gmap, "chosen": best[0], "chosen_bytes": best[1]})
    return rows


def wm(r):
    c = {"facet-rle": r["facet-rle"], "facet-sparse": r["facet-sparse"]}
    if "base" in r:
        c["base"] = r["base"]
    if "group" in r:
        c["group"] = r["group"] + r["group_map"]
    b = min(c.items(), key=lambda kv: (kv[1], TIE[kv[0]]))
    return f"{b[0]} {b[1]}"


def library_rows():
    import scene as S, registry as RG
    rows = []
    for slug in ["tree-evergreen", "house", "radio", "car-sedan", "lattice-tower", "resistor-axial", "led-5mm",
                 "ic-dip", "tube-octal", "pcb"]:
        e = RG.get_entry(slug)
        pr = S.entry_parts(e)
        S.resolve_paints(pr, "textured")
        fp, fg = [], []
        pm, gm = {}, {}
        for p in pr:
            if p["kind"] in ("f", "l"):
                fp.append(pm.setdefault(repr(p["paint_obj"]), len(pm) + 1))
                fg.append(gm.setdefault(p["group"], len(gm)))
        cands, best = plan_sizes(fp, fg)
        # override: change one group (first group) to another paint
        ov_p = list(fp); ov_g = list(fg)
        # cost of an override plan listing only the changed group = group form with one pair
        one_pair = len(PP.enc_group([(0, 9)]))
        rows.append({"entry": slug, "faces": len(fp), "groups": len(gm), **cands, "chosen": best[0],
                     "chosen_bytes": best[1], "override_one_group_plan": one_pair})
    return rows


if __name__ == "__main__":
    mr = mesh_rows()
    lr = library_rows()
    json.dump({"meshes": mr, "library": lr}, open("out/paint_granularity_v2.json", "w"), indent=1)
    print("IMPORTED MESHES (about 160 faces), plan bytes")
    print(f"{'model':8s} {'colouring':26s} {'regions':>7s} {'base':>5s} {'group':>5s} {'gmap':>5s} {'rle':>5s} {'sparse':>6s}  chosen (no map / with map)")
    for r in mr:
        print(f"{r['model']:8s} {r['colouring']:26s} {r['regions']:7d} {str(r.get('base','-')):>5s} "
              f"{str(r.get('group','-')):>5s} {r['group_map']:5d} {r['facet-rle']:5d} {r['facet-sparse']:6d}  {r['chosen']} {r['chosen_bytes']}"
              f"  | with map: {wm(r)}")
    print("\nLIBRARY ENTRIES, default textured paints per group")
    print(f"{'entry':18s} {'faces':>5s} {'groups':>6s} {'base':>5s} {'group':>5s} {'rle':>5s} {'sparse':>6s}  chosen")
    for r in lr:
        print(f"{r['entry']:18s} {r['faces']:5d} {r['groups']:6d} {str(r.get('base','-')):>5s} "
              f"{str(r.get('group','-')):>5s} {r['facet-rle']:5d} {r['facet-sparse']:6d}  {r['chosen']} {r['chosen_bytes']}")
