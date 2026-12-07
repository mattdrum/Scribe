"""Canonical face order and face-group names for the proposed native primitive op M3_PRIM.

Proposal to agree with the texture design record (/workspace/scribe-02/textures/ADR-textures-draft.md §8.4-8.5,
which owns the canonical face order for lathe / extrude / mesh and the face-group registry).

Rule: an M3_PRIM kind reuses the lathe or extrude rule wherever the primitive is a lathe or an extrude, so both
records share one definition.  Angles: ring step k starts at +x (theta = 0) and goes towards +z
(theta = 2*pi*k/seg), as in `prims.ring` and `r3d.lathe`.

kind        construction      canonical face order
sphere UV   lathe, profile from the TOP pole down to the bottom pole
                              for each latitude band i = 0 (top) .. rings-1, ring steps k = 0 .. seg-1.
                              (same as the lathe rule with the profile listed top-down; no caps)
sphere ico  mesh              20 faces of the icosahedron in the fixed order of prims._icosphere; at subdivision
                              level s each face is replaced in place by 4 children in the order
                              (a,ab,ca), (b,bc,ab), (c,ca,bc), (ab,bc,ca)
torus       lathe (closed)    for each major step i = 0 .. seg-1, tube steps j = 0 .. tseg-1
cylinder,   lathe, profile    side quads: profile segment 0 (bottom ring -> top ring), k = 0 .. seg-1;
cone        bottom -> top     then bottom cap if present, then top cap if present
capsule     lathe             profile from the bottom pole to the top pole (bottom hemisphere, cylinder, top
                              hemisphere); per profile segment, k = 0 .. seg-1
box         extrude along y   bottom cap, top cap, then 4 side faces: -z, +x, +z, -x
                              (fillet > 0: chamfered octagon; bottom, top, then 8 side faces starting at the
                              -z face going counter-clockwise seen from above)
wedge       extrude along x   front cap (+x), back cap (-x), then side faces in profile order:
                              bottom, slope, back (+z)
pyramid     mesh              bottom, then side faces k = 0 .. sides-1 in ring order
wheel       composite         tire (torus rule, axle = x), then hub (cylinder rule, axle = x), then spokes
                              s = 0 .. spokes-1, 6 box faces each in the order of prims.wheel
"""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
import prims as P

# group names used by prims.py -> proposed registry id
COMMON = {"default": 0, "body": 1, "walls": 2, "roof": 3, "floor": 4, "trunk": 5, "canopy": 6, "metal": 7,
          "glass": 8, "leads": 9, "base": 10, "door": 11, "windows": 12, "fabric": 13, "ground": 14, "water": 15}
PROPOSED_COMMON = {"top": 16, "bottom": 17, "side": 18, "surface": 19, "tire": 20, "hub": 21, "spokes": 22,
                   "cap_top": 23, "cap_bottom": 24, "slope": 25, "back": 26}

KINDS = {
    "sphere": lambda: P.sphere(60),
    "sphere-ico": lambda: P.sphere(60, sub=1, ico=True),
    "torus": lambda: P.torus(60, 20),
    "box": lambda: P.box(80, 40, 60),
    "box-fillet": lambda: P.box(80, 40, 60, fillet=8),
    "cylinder": lambda: P.cylinder(30, 80),
    "cone": lambda: P.cone(40, 80),
    "capsule": lambda: P.capsule(20, 60),
    "wedge": lambda: P.wedge(60, 40, 80),
    "pyramid": lambda: P.pyramid(60, 70),
    "wheel": lambda: P.wheel(50, 20, 5),
}


def face_table(kind):
    """[(index, group)] in canonical order = the order prims.py emits faces"""
    return [(i, g) for i, (pts, g) in enumerate(KINDS[kind]())]


if __name__ == "__main__":
    for k in KINDS:
        t = face_table(k)
        runs = []
        for i, g in t:
            if runs and runs[-1][0] == g:
                runs[-1][1] += 1
            else:
                runs.append([g, 1])
        print(f"{k:11s} faces {len(t):4d}  groups in order: " + ", ".join(f"{g}x{n}" for g, n in runs))


def face_order(kind):
    """faces of `kind` in canonical order.  Only the wedge is re-ordered relative to prims.py output:
    prims.wedge emits bottom, slope, back, -x side, +x side; the extrude rule (textures §8.4) is
    front cap (+x), back cap (-x), then the side faces in polygon edge order (bottom, slope, back)."""
    faces = KINDS[kind]()
    if kind == "wedge":
        bottom, slope, back, mx, px = faces
        return [px, mx, bottom, slope, back]
    return faces
