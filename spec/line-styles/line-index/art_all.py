"""Dispatch for the reference (art) recipes: kind id or catalogue src string -> recipe.

  draw_kind(cat, i, c, sp, mv=0, **overrides) -> True when an art recipe drew the kind, False if the
  legacy recipe (kinds*.py, run on the float canvas) must draw it.
Recipes take (canvas, Spine, mv, **params) with the catalogue parameter names (PS, PP, GAP, SD, ...)."""
import art_a, art_b, art_c, art_d, art_w

BY_NAME = {}
for _d in (art_a.ART_A, art_b.ART_B, art_c.ART_C, art_d.ART_D): BY_NAME.update(_d)
BY_ID_NAME = {13: "beads", 20: "railroad", 25: "road_cased", 26: "tunnel", 101: "chain", 102: "stitches", 104: "hearts",
              105: "stars", 109: "rope"}

def recipe(cat, i):
    src = cat.C[i]["src"]
    if i in art_w.ART_W: return art_w.ART_W[i]
    if i in BY_ID_NAME: return BY_NAME[BY_ID_NAME[i]]
    if isinstance(src, str) and src in BY_NAME: return BY_NAME[src]
    return None

def draw_kind(cat, i, c, sp, mv=0, **ov):
    f = recipe(cat, i)
    if f is None: return False
    f(c, sp, mv, **ov); return True
