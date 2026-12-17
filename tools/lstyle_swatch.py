#!/usr/bin/env python3
"""Render the 7b-2, 7b-3 or 7b-4 line-style swatch to a PNG."""
import argparse
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scribe"))
from scribe import format as F, lstyle_kinds_a as kinds, lstyle_kinds_b as kinds_b, recipes, render


def sample(kind, shape, *, width=3, params=None, markers=None, ink=None, size=(210, 52)):
    fields = {"kind": kind}
    palette = []
    ops = [("WIDTH", width)]
    if ink:
        palette.append(("COLOR", 16, *ink))
        ops.append(("STROKE", 17))
    if params or markers:
        if params:
            fields["params"] = params
        if markers:
            fields["markers"] = markers
        palette.append(("SSTYLE", 1, fields))
    ops.extend([("LSTYLE", 16320 if params or markers else kind), *shape])
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    doc.canvas = dict(w=size[0], h=size[1], bg=2, ops=palette)
    info = {}
    surface = render.render_png(doc, info=info)
    if info["warnings"] or info["incomplete"] or info["notices"]:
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


MARKERS = (
    "none", "filled arrow", "open arrow", "filled circle", "bar / tick", "filled diamond",
    "barb", "filled barb", "open square", "filled square", "tee", "left harpoon",
    "right harpoon", "open diamond", "double arrow", "stealth arrow", "line-only V",
    "open circle", "dimension tick", "cross / X", "filled star", "open star", "ERD many",
    "ERD one", "ERD zero-or-one", "ERD one-or-many", "ERD zero-or-many", "ground",
    "antenna", "terminal dot", "plug", "socket", "bracket", "flag",
)


def curve(size):
    w, h = size
    return [("MOVE", (20, h//2)),
            ("P_CUBIC", ((w//3, 3), (2*w//3, h-3), (w-22, h//2))), ("P_END", 2)]


def swatch_7b3(path):
    column, row_height = 475, 58
    line_size = (210, row_height)
    short_size = (210, 44)
    image = Image.new("RGB", (3*column, 2600), "white")
    draw = ImageDraw.Draw(image)
    title = ImageFont.load_default(size=24)
    section = ImageFont.load_default(size=17)
    font = ImageFont.load_default(size=13)
    colour = "#172232"

    def heading(y, label):
        draw.rectangle((0, y, image.width, y+28), fill="#eaf0f5")
        draw.text((12, y+4), label, font=section, fill=colour)

    def row(x, y, label, kind, size=line_size, **options):
        draw.text((x+12, y+size[1]//2-7), label, font=font, fill=colour)
        image.paste(sample(kind, curve(size), size=size, **options), (x+260, y))

    draw.text((12, 9), "7b-3 built-in line styles", font=title, fill=colour)
    heading(45, "Built-in defaults · WIDTH 1.5 grid units")
    ids = sorted(kinds_b.CATALOGUE)
    for i, kind in enumerate(ids):
        row(i//22*column, 76+i%22*row_height,
            f'{kind:03}  {kinds_b.CATALOGUE[kind]["name"]}', kind)

    y = 76+22*row_height
    heading(y, "Road and wire comparison · WIDTH 1.5 (left) and 6 (right)")
    compare_size = (116, 38)
    compare_column = image.width//4
    for i, kind in enumerate(sorted(kinds_b.SIZE_WIDTH_KINDS)):
        x, top = i%4*compare_column, y+31+i//4*44
        draw.text((x+12, top+12), f"{kind:03}", font=font, fill=colour)
        for j, width in enumerate((3, 12)):
            image.paste(sample(kind, curve(compare_size), size=compare_size, width=width),
                        (x+48+j*(compare_size[0]+8), top))

    y += 31+6*44
    heading(y, "Colour mode · natural palettes and stroke-colour accents")
    for i, kind in enumerate((32, 35, 75, 114, 151, 159)):
        row(i%3*column, y+31+i//3*row_height,
            f'{kind:03}  {kinds.BUILTINS[kind]["name"]}', kind,
            params={"CM": True} if kind in (32, 35, 75, 114) else None,
            ink=(174, 53, 98) if kind in (114, 151) else (245, 197, 54) if kind == 159 else None)

    y += 31+2*row_height
    heading(y, "End markers · at the end of each curve")
    for i, name in enumerate(MARKERS):
        row(i//12*column, y+31+i%12*short_size[1], f"{i:02}  {name}", 0, size=short_size,
            markers=dict(start_type=0, end_type=i, mflags=2, end_size=29))

    y += 31+12*short_size[1]
    heading(y, "Markers on styled lines")
    for i, (kind, start, end) in enumerate(((9, 3, 1), (32, 4, 13), (93, 20, 17),
                                             (114, 5, 2), (151, 8, 15), (160, 10, 21))):
        row(i%3*column, y+31+i//3*row_height,
            f'{kind:03}  {kinds.BUILTINS[kind]["name"]} · {start}/{end}', kind,
            markers=dict(start_type=start, end_type=end, mflags=3, start_size=24, end_size=28))
    image.crop((0, 0, image.width, y+31+2*row_height)).save(path)


def swatch_7b4(path):
    size = (280, 74)
    column, rows = 505, 22
    image = Image.new("RGB", (3*column, 42+(rows+1)*size[1]), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=14)
    colour = "#172232"
    draw.text((12, 10), "7b-4 recipe defaults · WIDTH 1 grid unit",
              font=ImageFont.load_default(size=22), fill=colour)

    def row(x, y, label, kind, sample_size=size, **options):
        draw.text((x+12, y+size[1]//2-8), label, font=font, fill=colour)
        image.paste(sample(kind, curve(sample_size), width=2, size=sample_size, **options), (x+220, y))

    for i, kind in enumerate(sorted(recipes.RECIPE_KINDS)):
        row(i//rows*column, 42+i%rows*size[1], f'{kind:03}  {kinds.KINDS[kind]["name"]}', kind)

    row(0, 42+rows*size[1], "128  Christmas lights · markers", 128, sample_size=(190, size[1]),
        markers=dict(start_type=3, end_type=1, mflags=3, start_size=24, end_size=28))
    image.save(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--7b-3", dest="slice_7b3", action="store_true", help="render the 7b-3 kinds and markers")
    mode.add_argument("--7b-4", dest="slice_7b4", action="store_true", help="render the 7b-4 recipes")
    args = parser.parse_args()
    swatch = swatch_7b4 if args.slice_7b4 else swatch_7b3 if args.slice_7b3 else main
    swatch(args.output)
