#!/usr/bin/env python3
"""Render the 66 built-in line kinds and two closed outlines to a PNG."""
import argparse
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scribe"))
from scribe import format as F, lstyle_kinds_a as kinds, render


def sample(kind, shape):
    width, height = 210, 52
    ops = [("STROKE", 1), ("WIDTH", 3), ("LSTYLE", kind), *shape]
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    doc.canvas = dict(w=width, h=height, bg=2, ops=[])
    info = {}
    surface = render.render_png(doc, info=info)
    if info["warnings"] or info["incomplete"]:
        raise ValueError(f"kind {kind}: {info}")
    return render.surface_to_pil(surface)


def main(path):
    rows = sorted(kinds.CATALOGUE.values(), key=lambda r: (kinds.GROUPS.index(r["group"]), r["id"]))
    image = Image.new("RGB", (860, 34*52+18), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=14)
    curve = [("MOVE", (16, 26)), ("P_CUBIC", ((78, -25), (132, 77), (194, 26))), ("P_END", 2)]
    for i, row in enumerate(rows):
        x, y = i//33*430+8, i%33*52+8
        draw.text((x, y+18), f'{row["id"]:02}  {row["name"]}', fill="#172232", font=font)
        image.paste(sample(row["id"], curve), (x+210, y))
    y = 33*52+8
    for x, label, kind, op in ((8, "45  ladder · rect", 45, ("RECT", (34, 12), 142, 28)),
                               (438, "09  sine · circle", 9, ("CIRCLE", (105, 26), 19))):
        draw.text((x, y+18), label, fill="#172232", font=font)
        image.paste(sample(kind, [op]), (x+210, y))
    image.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
