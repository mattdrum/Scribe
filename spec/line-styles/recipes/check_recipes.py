#!/usr/bin/env python3
"""Proof that the generic recipe engine reproduces the hand-coded reference recipes: draws kinds 128, 130, 131 both ways on a
straight and a curved spine and prints the share of pixels that differ. Writes recipes-check.png (engine on top of the reference)
next to this file's output dir (argv[1], default /tmp)."""
import sys, io, warnings
warnings.simplefilter('ignore')
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "line-index")]
import cairo
from PIL import Image
from fcanvas import FCanvas
from art_core import Spine
import art_all, recipes
import catalogue_v02 as cat

def render(fn, sp):
    cv = FCanvas(300, 110, bg="#ffffff")
    with cv.group(translate=(0, 50), scale=1.0):
        cv.style(dash=(), capjoin=1, alpha=1.0, fill=None, stroke="#1b1f2a", width=1.0); fn(cv, sp)
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, cv.w, cv.h); cv.render(cairo.Context(sf)); sf.flush()
    return Image.frombuffer("RGBA", (cv.w, cv.h), bytes(sf.get_data()), "raw", "BGRA", 0, 1).convert("RGB")

spines = {"straight": lambda: Spine.line((6, 0), (290, 0)), "curve": lambda: Spine([((6, 0), (90, -22), (200, 22), (290, 0))])}
rows = []; ok = True
for kind in (128, 130, 131):
    rec = recipes.load({128: "128-Christmas-lights", 130: "130-bricks", 131: "131-rope-with-knots"}[kind])
    for nm, mk in spines.items():
        ref = render(lambda c, sp: art_all.recipe(cat, kind)(c, sp, 0), mk())
        eng = render(lambda c, sp: recipes.draw_recipe(c, sp, rec), mk())
        da = [sum(abs(a - b) for a, b in zip(p, q)) for p, q in zip(ref.getdata(), eng.getdata())]
        frac = sum(1 for d in da if d > 24) / len(da); mean = sum(da) / len(da) / 3
        print(f"kind {kind} {nm:8s} pixels differing > 24/765: {frac * 100:5.2f}%   mean abs diff {mean:5.2f}/255")
        rows.append((ref, eng)); ok &= frac < .02
out = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp") / "recipes-check.png"
im = Image.new("RGB", (600, 110 * len(rows)), "white")
for i, (a, b) in enumerate(rows): im.paste(a, (0, i * 110)); im.paste(b, (300, i * 110))
im.save(out); print("wrote", out, "(left: hand-coded reference, right: generic engine)"); print("PASS" if ok else "DIFFERENCES")
