#!/usr/bin/env python3
"""Compare hand-drawn reference and production card pixels on the two proof spines."""
import argparse
from pathlib import Path
import sys

import cairo
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "spec/line-styles"
sys.path[:0] = [str(ROOT / "scribe"), str(ART), str(ART / "line-index")]

from scribe import format as F, recipes, render
import art_all
from art_core import Spine
import catalogue_v02
from fcanvas import FCanvas

known_diff = {
    169: "The three painted rails are wider and have darker edges for the minimum-ink rule.",
    176: "The lattice uses broader, darker slat outlines and a more visible frame.",
    197: "Darker wave fills, outlined crests and a stronger lower edge preserve ink on white.",
}
SIZE = (300, 110)


def pixels(surface):
    surface.flush()
    return np.frombuffer(surface.get_data(), dtype=np.uint8).reshape(SIZE[1], SIZE[0], 4)[:, :, :3].astype(int)


def compare(kind, curved):
    a, b = (6, 50), (290, 50)
    controls = ((90, 28), (200, 72))
    spine = Spine([(a, *controls, b)]) if curved else Spine.line(a, b)
    canvas = FCanvas(*SIZE, bg="#ffffff")
    canvas.style(dash=(), capjoin=1, fill=None, stroke="#1b1f2a", width=1.)
    art_all.recipe(catalogue_v02, kind)(canvas, spine, 0)
    ref = cairo.ImageSurface(cairo.FORMAT_ARGB32, *SIZE)
    canvas.render(cairo.Context(ref))

    path = [("P_CUBIC", (*controls, b)), ("P_END", 2)] if curved else [("LINE", b)]
    doc = F.Doc([F.Chunk("D", ops=[("WIDTH", 2), ("LSTYLE", kind), ("MOVE", a), *path])])
    doc.grammar = 2
    doc.canvas = dict(w=SIZE[0], h=SIZE[1], bg=2, ops=[])
    info = {}
    surface = render.render_png(F.decode(F.encode(doc)), info=info)
    if info["notices"] or info["incomplete"]:
        raise ValueError(info)
    difference = np.abs(pixels(ref) - pixels(surface)).sum(axis=2)
    return np.mean(difference > 24)*100, np.mean(difference)/3


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", type=int, nargs="+")
    args = parser.parse_args()
    ok = True
    for kind in args.kind:
        if kind not in recipes.library() or kind not in catalogue_v02.C or not art_all.recipe(catalogue_v02, kind):
            print(f"kind {kind}: missing entry or reference")
            ok = False
            continue
        for curved in (False, True):
            name = "curved" if curved else "straight"
            fraction, mean = compare(kind, curved)
            print(f"kind {kind} {name:8s} pixels differing >24/765: {fraction:.2f}%   mean {mean:.2f}/255", flush=True)
            if fraction >= 2.:
                print(known_diff.get(kind, "unexplained difference"))
                ok &= kind in known_diff
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
