"""Render every test model at the 512 / 1 KB / 2 KB budgets with the existing SCRIBE renderer."""
from __future__ import annotations
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import meshio, mesh_tools as MT, importer, gen_models as G, gen_models2 as G2, run_import as RI, mesh_to_card as MC

TILE = 230


def load_models():
    out = []
    for name, path, up, lic, src in RI.SOURCES:
        out.append((name, importer.Model(name, meshio.read_any(path), up)))
    for name, fn in (("antenna", G.antenna), ("radio", G.radio), ("tower", G.tower),
                     ("cylinder", G2.cylinder), ("box", G2.box), ("vase", G2.vase)):
        v, f, c, g = fn()
        out.append((name, importer.Model(name, meshio.Mesh(v, f, c))))
    return out


def fit_scale(v, tile=TILE, yaw=40, pitch=-20):
    """scale/16 so the projected bbox fits the tile with margin"""
    import math
    ay, ap = math.radians(yaw), math.radians(pitch)
    best = 0
    for p in v:
        x = p[0] * math.cos(ay) + p[2] * math.sin(ay)
        best = max(best, abs(x), abs(p[1]), abs(p[2]))
    return max(4, int(16 * (tile * 0.40) / max(best, 1)))


def render_mesh(v, f, path, tile=TILE):
    ops = importer.mesh_ops(v, f)
    sc = fit_scale(v, tile)
    doc = MC.make_doc(ops, w=tile, h=tile, scale16=sc)
    MC.render_to(doc, path)


def main():
    res = json.load(open(os.path.join(HERE, "out", "import_results.json")))
    models = load_models()
    rows = []
    os.makedirs(os.path.join(HERE, "out", "tiles"), exist_ok=True)
    for name, M in models:
        row = []
        # original (fitted, full)
        v, f, _ = MT.quantise(M.fitted(255), M.f0)
        p = os.path.join(HERE, "out", "tiles", f"{name}_orig.png")
        render_mesh(v, f, p)
        row.append(("source", len(f), len(MC.ops_len(importer.mesh_ops(v, f))) if hasattr(MC, "ops_len") else None, p))
        for bud in RI.BUDGETS:
            nf, v, f, tb = RI.budget_search(M, bud)
            p = os.path.join(HERE, "out", "tiles", f"{name}_{bud}.png")
            render_mesh(v, f, p)
            b = res["models"][name]["budgets"][str(bud)]
            row.append((f"{bud} B", len(f), b, p))
        rows.append((name, row))
    # compose sheet
    cols = 4
    lab_h = 44
    W = 230 + cols * TILE
    H = 40 + len(rows) * (TILE + lab_h)
    from PIL import ImageFont
    try:
        FB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        FS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    except Exception:
        FB = FS = ImageFont.load_default()
    sheet = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(sheet)
    d.text((10, 12), "SCRIBE 3D import: source vs simplified to a byte budget (existing SCRIBE renderer, M3_MESH)", fill="black")
    for i, (name, row) in enumerate(rows):
        y = 40 + i * (TILE + lab_h)
        d.text((8, y + TILE // 2), name, fill="black", font=FB)
        for j, (lab, nf, b, p) in enumerate(row):
            im = Image.open(p).convert("RGB")
            sheet.paste(im, (230 + j * TILE, y))
            if isinstance(b, dict):
                txt = f"{lab}: {nf} tri | today {b['today_raw']} B | compact {b['compact_raw']} B"
            else:
                txt = f"{lab}: {nf} tri" + (f" | {b} B" if b else "")
            d.text((230 + j * TILE + 4, y + TILE + 4), txt, fill="black", font=FS)
    sheet.save(os.path.join(HERE, "out", "import_contact_sheet.png"))
    print("ok")


if __name__ == "__main__":
    main()
