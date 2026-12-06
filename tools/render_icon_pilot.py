"""Render a baseline or candidate proof cache with that checkout's SCRIBE implementation.

Run this file under the chosen checkout's PYTHONPATH. The pilot skim page describes
how to assemble the two proof directories. Pillow only draws sheet headings.
"""

import argparse
import json
from pathlib import Path
from scribe import blocks, format as F, mapsyms, stdlib, themes
from scribe.builder import Builder
from scribe.render import render_png, surface_to_pil
from scribe.schematic import schem, schem_op
from scribe.schematic.symlib import REG

SIZES = (13, 26, 44)
BADGES = "pota sota iota sat contest dx meet swl xmas".split()
STOCK = (128, 129, 130, 131, 143)
THEMES = ("modern", "dark")


def encoded(ops):
    w = F.W()
    F.encode_ops(ops, w)
    return len(w.b)


def schematic(index, style):
    s = schem.Schematic(step=8, style=style, hide_ref=True, hide_val=True)
    name = REG[index].name
    fields = (
        {"value": "N"}
        if name in ("net_label", "port", "offpage", "rail_up", "rail_down", "block")
        else {}
    )
    s.add(name, 0, 0, **fields)
    return schem_op(s)


def specimens(candidate):
    for sid in (*STOCK, *range(512, 561)):
        yield f"use-{sid}", "use", sid
    for name in BADGES:
        yield "badge-" + name, "badge", name
    for part in REG:
        a, b = part.build(), part.build("iec")
        yield f"schem-{part.idx}-ieee", "schem", (part.idx, "ieee")
        if (a.ops, a.utext) != (b.ops, b.utext):
            yield f"schem-{part.idx}-iec", "schem", (part.idx, "iec")
    if candidate:
        from scribe.fieldicons import ICONS

        for name, icon in ICONS.items():
            if icon.reference == "Incident":
                continue
            for variety in ("symbolic", "stylized"):
                yield (
                    name.lower().replace(" ", "-") + "-" + variety,
                    "ham",
                    (name, variety),
                )


def one(kind, key, theme, size, weight, candidate):
    th = themes.get(theme)
    colors = th["colors"]
    density = 4 if weight == "thin" else 1
    b = Builder(68 * density, 68 * density, bg=colors["paper"])
    c = 34 * density
    # Register integer landmarks on pixel centres for native-size inspection.
    # These three exact transforms add a half-unit translation on both axes.
    b.cur.add("SCALE", 128, 128)
    b.cur.add("TRANSLATE", density, density)
    b.cur.add("SCALE", 512, 512)
    # Bypass state elision: on the wire the D default is WIDTH 1, the receivers start at 2.
    b.cur.add("WIDTH", {"thin": 3, "default": 1, "heavy": 2}[weight])
    b.cur.add("CAPJOIN", 5)
    ink = colors["ink"]
    after = False
    if candidate and kind in ("use", "ham"):
        from scribe.fieldicons import ALIASES, geometry, paint_for, place

        after = kind == "ham" or key in ALIASES
        if after:
            name, variety = key if kind == "ham" else (ALIASES[key], "stylized")
            ink = paint_for(name, th)
    b.style(stroke=ink, tcolor=ink, fill=None)
    if after:
        if weight == "thin":
            # Use a 4x design grid and a native-size output viewport.
            # An inner USE scale would instead hit CairoBackend's 0.5-world-unit floor.
            # WIDTH 3 on this grid gives a 3/8 unit stroke at the output size.
            ops = geometry(name, variety, size)

            def scale_point(v):
                if isinstance(v, list):
                    return [scale_point(p) for p in v]
                if isinstance(v, tuple):
                    return tuple(scale_point(p) for p in v)
                return density * v

            body = [
                (o[0], *(scale_point(v) for v in o[1:])) if o[0] != "P_END" else o
                for o in ops
            ]
            b.symbol(0).cur.ops.extend(body)
            b.use(0, c, c)
        else:
            place(b, name, c, c, size, variety)
        body = b.symbols[0][1].cur.ops
        cost = encoded([("SYMDEF", 0, body), ("USE", 0, (0, 0), 16)])
    elif kind == "use":
        nominal = 64 if key < 512 else 32
        b.cur.add("TRANSLATE", c, c)
        sc = round(size * 256 / nominal)
        b.cur.add("SCALE", sc, sc)
        b.use(key, 0, 0)
        cost = encoded([("USE", key, (0, 0), 16)])
    elif kind == "schem":
        op = schematic(*key)
        b.cur.add("TRANSLATE", c, c)
        sc = round(size * 256 / 64)
        b.cur.add("SCALE", sc, sc)
        b.cur.ops.append(op)
        cost = encoded([op])
    else:
        # The design is a card badge; show it at the same physical sizes as other icons.
        b.cur.add("TRANSLATE", c, c)
        sc = round(size * 256 / 112)
        b.cur.add("SCALE", sc, sc)
        start = len(b.cur.ops)
        blocks.place(b, "badge", -56, -56, 112, 112, theme=theme, kind=key)
        cost = encoded(b.cur.ops[start:])
    doc = b.build()
    # Decode the bytes before rendering, including document-local registration.
    info = {}
    surface = render_png(F.decode(F.encode(doc)), size=(68, 68), info=info)
    if info["warnings"] or info["incomplete"]:
        raise ValueError(info)
    return surface_to_pil(surface), cost


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("before", "after"))
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    candidate = args.mode == "after"
    args.out.mkdir(exist_ok=True, parents=True)
    from PIL import Image

    result = {}
    for label, kind, key in specimens(candidate):
        weights = ("thin", "default", "heavy") if kind == "ham" else ("default",)
        sheet = Image.new("RGB", (68 * 3, 68 * 2 * len(weights)))
        costs = []
        for t, theme in enumerate(THEMES):
            for w, weight in enumerate(weights):
                for i, size in enumerate(SIZES):
                    pic, n = one(kind, key, theme, size, weight, candidate)
                    sheet.paste(pic, (68 * i, 68 * (t * len(weights) + w)))
                    if t == 0 and weight == "default":
                        costs.append(n)
        sheet.save(args.out / (label + ".png"))
        result[label] = costs
    (args.out / "costs.json").write_text(json.dumps(result, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
