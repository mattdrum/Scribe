"""Build a SCRIBE card that draws an imported mesh (or a list of M3_* recipe ops) with the existing renderer."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-ui/scribe")
from scribe import format as F
from scribe import render

STD = [(0, 0, 0), (255, 255, 255), (128, 128, 128), (192, 192, 192), (255, 0, 0), (128, 0, 0), (255, 255, 0),
       (128, 128, 0), (0, 255, 0), (0, 128, 0), (0, 255, 255), (0, 128, 128), (0, 0, 255), (0, 0, 128),
       (255, 0, 255), (128, 0, 128)]


def make_doc(model_ops, extra_colors=None, w=240, h=240, yaw=40, pitch=-20, dist=0, scale16=12,
             bg=(245, 246, 248), root_paint=None, edges=True):
    hops = []
    slot = 16
    for c in [bg] + list(extra_colors or []):
        hops.append(("COLOR", slot, *c)); slot += 1
    d = [("FILL", 16)]
    d += list(model_ops)
    d += [("M3_CAMERA", round(yaw / 360 * 1024), round(pitch / 360 * 1024), dist, 0),
          ("M3_LIGHT", -100, 110, 90),
          ("PUSH",), ("OBJ", 1, (w // 2, h // 2)),
          ("M3_DRAW", _root_of(model_ops), (w // 2, int(h * 0.55)), scale16, 3 if edges else 1),
          ("OBJ_END",), ("POP",)]
    doc = F.Doc()
    doc.append(F.Chunk("H", hops, w=w, h=h, bg=0))
    doc.append(F.Chunk("D", d))
    return doc


def _root_of(ops):
    ids = set(); children = set()
    for o in ops:
        if o[0] in ("M3_LATHE", "M3_EXTRUDE", "M3_MESH", "M3_WIRE"):
            ids.add(o[1])
        if o[0] in ("M3_PLACE", "M3_REPEAT"):
            ids.add(o[1]); children.add(o[2])
    roots = [i for i in ids if i not in children]
    return max(roots) if roots else 1


def render_to(doc, path):
    render.render_png(doc, path)
    return path
