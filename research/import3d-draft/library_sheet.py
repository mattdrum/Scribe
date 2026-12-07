"""Contact sheets: starter library (textured / plain), native primitives, compounds, glass & glow."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
from PIL import Image, ImageDraw, ImageFont
import scene as S, registry as RG, prims as P, prim_face_order as PF
from paint3d import Paint

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(sz, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, sz)


def apply_overrides(pr):
    for p in pr:
        ov = p.get("overrides", {})
        if p.get("group") in ov:
            p["paint_obj"] = S.group_paint(ov[p["group"]])
    return pr


def tile(prims, w, h, yaw=-145, pitch=-22):
    return S.render(prims, w, h, yaw=yaw, pitch=pitch)


def library_sheet(path):
    reg = RG.registry()
    items = list(reg.items())
    W, H = 230, 230
    cols = 10
    rows = (len(items) + cols - 1) // cols
    head = 70
    out = Image.new("RGB", (W * cols, head + rows * H * 2), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((16, 10), f"3D object library prototype: {len(items)} entries (62 starter + 13 components + 3 shared compound parts)",
           fill=(0, 0, 0), font=font(26, True))
    d.text((16, 42), "each entry twice: top = textured (default paints per face group, flat colour stand-ins for textures), "
           "bottom = plain (one neutral shade).  Prototype rasteriser (numpy/PIL), not the SCRIBE renderer.",
           fill=(60, 60, 60), font=font(17))
    for i, (slug, f) in enumerate(items):
        e = f()
        x = (i % cols) * W
        y = head + (i // cols) * H * 2
        for k, mode in enumerate(("textured", "plain")):
            pr = S.entry_parts(e)
            S.resolve_paints(pr, mode, plain=Paint((192, 192, 192)))
            im = tile(pr, W - 8, H - 30)
            out.paste(im, (x + 4, y + k * H))
        d.text((x + 6, y + 2 * H - 26), slug, fill=(0, 0, 0), font=font(15, True))
        d.rectangle([x, y, x + W - 1, y + 2 * H - 1], outline=(220, 220, 220))
    out.save(path)
    return path


def primitives_sheet(path):
    kinds = list(PF.KINDS)
    W, H = 300, 320
    cols = 6
    rows = (len(kinds) + cols - 1) // cols
    head = 70
    out = Image.new("RGB", (W * cols, head + rows * H), (255, 255, 255))
    d = ImageDraw.Draw(out)
    d.text((16, 10), "Native parametric 3D primitives (proposed M3_PRIM): faces numbered in the proposed canonical face order",
           fill=(0, 0, 0), font=font(24, True))
    d.text((16, 42), "numbers = canonical face index (facet paint forms index these); colour = face group.  "
           "Prototype rasteriser, not the SCRIBE renderer.", fill=(60, 60, 60), font=font(16))
    palette = {"surface": (150, 180, 220), "top": (220, 190, 140), "bottom": (170, 150, 120), "side": (180, 200, 170),
               "cap_top": (230, 200, 150), "cap_bottom": (200, 170, 130), "slope": (210, 170, 170), "back": (170, 170, 210),
               "tire": (60, 60, 64), "hub": (190, 190, 195), "spokes": (150, 150, 160)}
    for i, k in enumerate(kinds):
        faces = PF.face_order(k)
        pr = []
        for fi, (pts, g) in enumerate(faces):
            pr.append({"kind": "f", "pts": [tuple(p) for p in pts], "group": g, "part": 0, "entry": k, "defaults": {},
                       "mesh": -1, "face": fi, "extra": None, "paint_obj": Paint(palette.get(g, (180, 180, 180))),
                       "label_idx": fi})
        im = S.render(pr, W - 8, H - 50, yaw=-145, pitch=-22)
        # label face indices at projected centroids (skip for dense kinds)
        if len(faces) <= 20:
            im = label_faces(im, pr, W - 8, H - 50)
        x = (i % cols) * W; y = head + (i // cols) * H
        out.paste(im, (x + 4, y))
        groups = []
        for pts, g in faces:
            if g not in groups:
                groups.append(g)
        d.text((x + 8, y + H - 46), f"{k}  ({len(faces)} faces)", fill=(0, 0, 0), font=font(17, True))
        d.text((x + 8, y + H - 24), "groups: " + ", ".join(groups), fill=(60, 60, 60), font=font(14))
    out.save(path)
    return path


def label_faces(im, pr, w, h, yaw=-145, pitch=-22):
    import numpy as np
    V = S.camera(yaw, pitch)
    allp = np.vstack([np.array(p["pts"], float) @ V.T for p in pr])
    lo, hi = allp.min(0), allp.max(0)
    ext = max(hi[0] - lo[0], hi[1] - lo[1], 1e-6)
    s = 0.88 * min(w, h) / ext
    cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    d = ImageDraw.Draw(im)
    # visible: a face whose normal points to viewer and is not behind others -- approximate: draw all centroids
    for p in pr:
        pts = np.array(p["pts"], float) @ V.T
        n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        c = pts.mean(0)
        sx, sy = (c[0] - cx) * s + w / 2, h / 2 - (c[1] - cy) * s
        # back-facing? normal z in view space: camera looks along -z? use sign of n[2]; prims winding is outward?
        d.text((sx - 5, sy - 8), str(p["label_idx"]), fill=(200, 0, 0), font=font(15, True),
               stroke_width=2, stroke_fill=(255, 255, 255))
    return im


if __name__ == "__main__":
    print(library_sheet("out/library_contact_sheet.png"))
    print(primitives_sheet("out/primitives_contact_sheet.png"))
