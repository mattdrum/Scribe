"""Prototype scene graph: library recipes, native primitives and compounds -> flat list of drawable prims
with provenance (part index, group name), resolved paints (plain / textured / override) and render with a
numpy/PIL rasteriser that honours alpha (glass) and glow (unshaded) paints.

Label: "prototype rasteriser (numpy/PIL), not the SCRIBE renderer" -- it is used where the existing renderer
cannot do per-face paint, alpha or glow.  Plain single-paint models are also rendered by the existing
SCRIBE renderer for comparison (mesh_to_card.py)."""
from __future__ import annotations
import sys, math
import numpy as np
sys.path.insert(0, "/workspace/scribe-ui/scribe")
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
from scribe import r3d
import prims as P
from paint3d import Paint, colour_of_name

# --------------------------------------------------------------------- colours of library texture slugs
GLASS = Paint((170, 215, 235), alpha=90)


def group_paint(default_name, glow=False):
    if default_name in ("section-glass",):
        return GLASS
    return Paint(colour_of_name(default_name), glow=glow)


# --------------------------------------------------------------------- recipes -> prims
def recipe_prims(ops, root):
    sc = r3d.Scene()
    for o in ops:
        sc.op(o[0], o[1:])
    out = []

    def walk(gid, xf, depth=0, stack=None):
        stack = list(stack or []) + [gid]
        if depth > 16:
            return
        if gid in sc.meshes:
            for fi, p in enumerate(sc.meshes[gid]):
                out.append({"kind": p[0], "pts": [xf.apply(q) for q in p[1]], "mesh": gid, "face": fi,
                            "stack": stack, "extra": p[3] if len(p) > 3 else None})
        for child, rot, pos, s, paint, aobj in sc.groups.get(gid, []):
            local = r3d.Xf(r3d.rotm(*rot), s, pos)
            walk(child, local.then(xf), depth + 1, stack)
    walk(root, r3d.Xf())
    return out


def transform(pts, pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    Rm = r3d.rotm(*rot)
    out = []
    for p in pts:
        q = r3d.mv(Rm, p)
        out.append((q[0] * scale + pos[0], q[1] * scale + pos[1], q[2] * scale + pos[2]))
    return out


def entry_parts(entry, pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0, part_index=0):
    """library entry -> list of prims; group = the mesh (each lathe/extrude/wire op is one group by default)"""
    prims = recipe_prims(entry.ops, entry.root)
    # map mesh id -> group name: the order of geometry ops in the entry = the order of its group names
    # mesh id -> group name. Default: n-th geometry op -> n-th group name (fallback last name).
    # An entry may set e.mesh_groups = {mesh id: group name} when that order does not hold.
    geom_ids = [o[1] for o in entry.ops if o[0] in ("M3_LATHE", "M3_EXTRUDE", "M3_MESH", "M3_WIRE")]
    names = list(entry.groups.keys())
    id2group = {}
    for i, gid in enumerate(geom_ids):
        id2group[gid] = names[i] if i < len(names) else (names[-1] if names else "body")
    id2group.update(getattr(entry, "mesh_groups", {}) or {})
    filt = getattr(entry, "face_filter", {}) or {}
    if filt:   # prototype only: drop faces of a lathe by ring-step index (e.g. an open window in a plate)
        cnt = {}
        keep = []
        for p in prims:
            k = cnt.get((p["mesh"], id(p["stack"])), 0); cnt[(p["mesh"], id(p["stack"]))] = k + 1
            if p["mesh"] in filt:
                # lathe face order: segment s, ring step k -> index s*seg + k
                seg = [o[2] for o in entry.ops if o[0] == "M3_LATHE" and o[1] == p["mesh"]][0]
                if filt[p["mesh"]](k % seg):
                    continue
            keep.append(p)
        prims = keep
    for p in prims:
        p["pts"] = transform(p["pts"], pos, rot, scale)
        p["group"] = id2group.get(p["mesh"], "body")
        p["uid"] = "/".join(map(str, p["stack"]))          # instance path (repeat copies differ)
        p["part"] = part_index
        p["entry"] = entry.slug
        p["defaults"] = entry.groups
    return prims


def prim_parts(kind, sizes, pos=(0, 0, 0), rot=(0, 0, 0), scale=1.0, part_index=0, groups=None):
    if kind == "sphere":
        faces = P.sphere(*sizes)
    elif kind == "torus":
        faces = P.torus(*sizes)
    elif kind == "box":
        faces = P.box(*sizes)
    elif kind == "cylinder":
        faces = P.cylinder(*sizes)
    elif kind == "cone":
        faces = P.cone(*sizes)
    elif kind == "capsule":
        faces = P.capsule(*sizes)
    elif kind == "wedge":
        faces = P.wedge(*sizes)
    elif kind == "pyramid":
        faces = P.pyramid(*sizes)
    elif kind == "wheel":
        faces = P.wheel(*sizes)
    else:
        raise ValueError(kind)
    out = []
    for pts, g in faces:
        out.append({"kind": "f", "pts": transform(pts, pos, rot, scale), "group": g, "part": part_index,
                    "entry": "prim:" + kind, "defaults": groups or {}, "mesh": -1, "face": 0, "extra": None})
    return out


def _wire_prism(p, a, b, hw):
    a = np.array(a, float); b = np.array(b, float)
    d = b - a; L = np.linalg.norm(d)
    if L < 1e-9:
        d = np.array([0, 1.0, 0]); L = 1
    d = d / L
    up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(d, up); u /= np.linalg.norm(u)
    v = np.cross(d, u)
    corners = [u * hw + v * hw, -u * hw + v * hw, -u * hw - v * hw, u * hw - v * hw]
    A = [tuple(a + c) for c in corners]; B = [tuple(b + c) for c in corners]
    faces = [[A[0], A[1], B[1], B[0]], [A[1], A[2], B[2], B[1]], [A[2], A[3], B[3], B[2]], [A[3], A[0], B[0], B[3]]]
    q = dict(p); q["kind"] = "w"; q["faces"] = faces
    q["pts"] = [tuple(a), tuple(b)]
    return q


# --------------------------------------------------------------------- resolve paints
def resolve_paints(prims, mode="textured", plain=None, overrides=None, facet_paints=None, part_modes=None):
    """mode: 'textured' | 'plain' | 'override'.  overrides: {group: Paint}; facet_paints: {(part, face_seq): Paint}"""
    overrides = overrides or {}
    seq = {}
    for p in prims:
        if p["kind"] != "f" and p["kind"] != "l":
            continue
        key = p["part"]
        i = seq.get(key, 0); seq[key] = i + 1
        p["seq"] = i
        g = p["group"]
        default = p["defaults"].get(g)
        if default is None and p["defaults"]:
            default = list(p["defaults"].values())[0]
        if mode == "plain":
            paint = plain or Paint((185, 185, 190))
        elif mode == "override" and g in overrides:
            paint = overrides[g]
        else:
            paint = group_paint(default) if default else Paint((170, 170, 170))
        if facet_paints and (key, i) in facet_paints:
            paint = facet_paints[(key, i)]
        p["paint_obj"] = paint
    return prims


# --------------------------------------------------------------------- camera / raster
def camera(yaw_deg=35, pitch_deg=22):
    ay, ap = math.radians(yaw_deg), math.radians(pitch_deg)
    Ry = np.array([[math.cos(ay), 0, math.sin(ay)], [0, 1, 0], [-math.sin(ay), 0, math.cos(ay)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(ap), -math.sin(ap)], [0, math.sin(ap), math.cos(ap)]])
    return Rx @ Ry


def render(prims, w=300, h=300, yaw=35, pitch=22, bg=(255, 255, 255), light=(-0.4, 0.7, -0.6), ambient=0.38,
           margin=0.88, edges=False, ortho=True):
    from PIL import Image, ImageDraw
    V = camera(yaw, pitch)
    L = np.array(light, float); L /= np.linalg.norm(L)
    items = []
    allpts = []
    draw_wires = []
    for p in list(prims):
        if p["kind"] == "l" and len(p["pts"]) >= 2:          # wire -> thin rectangular prism
            hw = max(1.0, (p.get("extra") or 2) / 2.0)
            for a, b in zip(p["pts"], p["pts"][1:]):
                draw_wires.append(_wire_prism(p, a, b, hw))
    prims = [p for p in prims if p["kind"] != "l"] + draw_wires
    for p in prims:
        pts = np.array(p["pts"], float)
        if len(pts) == 0:
            continue
        vp = pts @ V.T
        allpts.append(vp)
        items.append((p, vp))
    if not items:
        return Image.new("RGB", (w, h), bg)
    A = np.vstack(allpts)
    lo, hi = A.min(0), A.max(0)
    ext = max(hi[0] - lo[0], hi[1] - lo[1], 1e-6)
    s = margin * min(w, h) / ext
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    img = Image.new("RGBA", (w, h), (*bg, 255))

    def scr(vp):
        return [((q[0] - cx) * s + w / 2, h / 2 - (q[1] - cy) * s) for q in vp]

    draw_list = []
    for p, vp in items:
        z = vp[:, 2].mean()
        draw_list.append((z, p, vp))
    # deterministic painter's-sort tie-break of the texture record (§8.8): (quantised mean depth, emission index)
    draw_list = [(math.floor(-z * 4096 + 0.5), i, p, vp) for i, (z, p, vp) in enumerate(draw_list)]
    draw_list.sort(key=lambda t: (t[0], t[1]))
    draw_list = [(0, p, vp) for _, _, p, vp in draw_list]
    for z, p, vp in draw_list:
        paint = p.get("paint_obj", Paint((170, 170, 170)))
        sp = scr(vp)
        if p["kind"] == "w":
            for f in p["faces"]:
                fv = np.array(f, float) @ V.T
                fs = scr(fv)
                n = np.cross(fv[1] - fv[0], fv[2] - fv[0]); ln = np.linalg.norm(n)
                shade = 1.0
                if ln > 1e-12:
                    n = n / ln
                    if n[2] > 0: n = -n
                    shade = 1.0 if paint.glow else ambient + (1 - ambient) * max(0.0, float(n @ L))
                col = tuple(int(min(255, ch * shade)) for ch in paint.rgb)
                ImageDraw.Draw(img).polygon(fs, fill=(*col, 255))
            continue
        if len(sp) < 3:
            continue
        # normal (view space)
        a, b, c = vp[0], vp[1], vp[2]
        n = np.cross(b - a, c - a)
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            continue
        n = n / ln
        if n[2] > 0:
            n = -n
        lam = max(0.0, float(n @ L))
        shade = 1.0 if paint.glow else ambient + (1 - ambient) * lam
        col = tuple(int(min(255, ch * shade)) for ch in paint.rgb)
        if paint.alpha >= 255:
            ImageDraw.Draw(img).polygon(sp, fill=(*col, 255), outline=(*[int(x * 0.6) for x in col], 255) if edges else None)
        else:
            layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
            ImageDraw.Draw(layer).polygon(sp, fill=(*col, paint.alpha))
            img = Image.alpha_composite(img, layer)
    return img.convert("RGB")


# --------------------------------------------------------------------- compounds
# how far above its own origin a library part's lowest point is (model units); a part placed on a board is lifted
LIFTS = {"led-5mm": 80, "capacitor-electrolytic-radial": 60, "resistor-axial": 47, "capacitor-ceramic-disc": 40,
         "diode-axial": 0, "transistor-to92": 60}


def expand_compound(parts, part_modes=None, depth=0, registry_lookup=None, compounds_lookup=None):
    """expand a compound (list of compounds.Part) into drawable prims with provenance.
    A part may itself be a compound (nested); depth is limited (proposed max 4)."""
    import registry as RG
    if depth > 4:
        raise ValueError("compound nesting deeper than 4")
    comps = compounds_lookup or RG.compounds()
    out = []
    lifts = LIFTS
    for i, part in enumerate(parts):
        pos = tuple(part.pos)
        lift = lifts.get(part.ref, 0)
        pos = (pos[0], pos[1] + lift, pos[2])
        if part.kind == 1:
            pr = prim_parts(part.ref, part.params, pos, part.rot, part.scale / 256, part_index=i)
        elif part.ref in comps:
            pr = expand_compound(comps[part.ref], depth=depth + 1)
            for p in pr:
                p["pts"] = transform(p["pts"], pos, part.rot, part.scale / 256)
                p["part"] = i
        else:
            e = RG.get_entry(part.ref)
            pr = entry_parts(e, pos, part.rot, part.scale / 256, part_index=i)
        for p in pr:
            p["part"] = i
            p["part_label"] = part.label
            if part.overrides:
                p["overrides"] = dict(p.get("overrides", {})); p["overrides"].update(part.overrides)
        out += pr
    return out
