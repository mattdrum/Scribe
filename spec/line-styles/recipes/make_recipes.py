#!/usr/bin/env python3
"""Writes the three proof recipes (kinds 128, 130, 131) as JSON. The JSON files are the source of truth; this script only
keeps them readable to author. Run from anywhere: python3 spec/line-styles/recipes/make_recipes.py"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
fill = "#ffffff"
def pt(x, y): return [x, y]
bulb = [["M", "-n", 0], ["L", "n", 0], ["C", "n", "h*.16", "kk", "h*.26", "kk", "h*.55"], ["C", "kk", "h*.86", "bw*.27", "h", 0, "h"],
        ["C", "-bw*.27", "h", "-kk", "h*.86", "-kk", "h*.55"], ["C", "-kk", "h*.26", "-n", "h*.16", "-n", 0], ["Z"]]
lights = {
 "v": 1, "kind": 128, "name": "Christmas lights", "tier": "recipe",
 "controls": {"PS": 6.0, "PP": 16.0},
 "ramps": {"wire": "wire_green"}, "cycles": {"cyc": "bulb"},
 "let": {"h": "P*1.55", "y0": "P*.62", "bw": "P*.9", "n": "bw*.28", "kk": "bw/2"},
 "carrier": [{"type": "sag", "ramp": "wire", "depth": "S*.22", "w": ".85*W"}],
 "units": [{"every": "S", "rot": "tangent", "layers": [
   {"shape": "circle", "x": 0, "y": "y0+h*.5", "r": "P*1.25", "fill": {"radial": {"c": [0, "y0+h*.5"], "r": "P*1.25", "stops": [[0, "alpha(cyc[3], .53)"], [1, "alpha(cyc[3], 0)"]]}}},
   {"group": {"translate": [0, "y0"]}, "layers": [
     {"shape": "path", "path": bulb, "w": "max(.22, h*.55*.07)", "stroke": "cyc[0]",
      "fill": {"radial": {"c": [0, "h*.55"], "r": "h*.55", "f": ["-h*.55*.3", "h*.55-h*.55*.25"], "stops": [[0, "cyc[3]"], [.5, "cyc[2]"], [1, "cyc[1]"]]}}},
     {"shape": "ellipse", "x": "-P*.17", "y": "h*.45", "rx": "P*.09", "ry": "P*.26", "fill": "#ffffff", "alpha": .8},
     {"shape": "ellipse", "x": "P*.2", "y": "h*.78", "rx": "P*.12", "ry": "P*.06", "fill": "#ffffff", "alpha": .35},
     {"shape": "polyline", "pts": [["-P*.13", "h*.28"], [0, "h*.55"], ["P*.13", "h*.28"]], "stroke": "cyc[0]", "w": .16, "alpha": .5}]},
   {"shape": "rect", "x": "-P*.27", "y": 0, "w2": "P*.54", "h": "y0+.25", "r": .5, "stroke": "wire[0]", "w": .25,
    "fill": {"linear": {"p0": ["-P*.3", 0], "p1": ["P*.3", 0], "stops": [[0, "wire[3]"], [.5, "wire[2]"], [1, "wire[0]"]]}}},
   {"shape": "line", "x1": "-P*.27", "y1": "P*.2", "x2": "P*.27", "y2": "P*.2", "stroke": "wire[0]", "w": .18},
   {"shape": "line", "x1": "-P*.27", "y1": "P*.38", "x2": "P*.27", "y2": "P*.38", "stroke": "wire[0]", "w": .18},
   {"shape": "circle", "x": 0, "y": 0, "r": .45, "fill": "wire[3]", "stroke": "wire[0]", "w": .15}]}]}
bricks = {
 "v": 1, "kind": 130, "name": "bricks (brick-course band)", "tier": "recipe",
 "controls": {"PS": 10.0, "PP": 14.0, "SD": 3},
 "ramps": {"brick": {"lib": "brick", "accent": True}, "mortar": "mortar"},
 "carrier": [{"type": "band", "d0": "-P/2", "d1": "P/2", "fill": "mortar[2]"}],
 "units": [{"space": "warp", "rows": 2, "d0": "-P/2", "d1": "P/2", "stagger": .5, "every": "S", "gap": ".8*W", "layers": [
   {"shape": "cell", "stroke": "brick[0]", "w": .28,
    "fill": {"across": {"stops": [[0, "mix(mix(brick[2], sel(j, brick[1], brick[3]), abs(j)*.55), brick[4], .22)"],
                                  [.5, "mix(brick[2], sel(j, brick[1], brick[3]), abs(j)*.55)"],
                                  [1, "mix(mix(brick[2], sel(j, brick[1], brick[3]), abs(j)*.55), brick[0], .35)"]]}}},
   {"shape": "cell_edge", "d": .35, "in": .3, "stroke": "brick[4]", "w": .22, "alpha": .5},
   {"shape": "speckle", "n": 3, "r": .16, "fill": "brick[0]", "alpha": .35}]}],
 "carrier_top": [{"type": "edges", "d": ["-P/2", "P/2"], "stroke": "mortar[0]", "w": .35}]}
rope = {
 "v": 1, "kind": 131, "name": "rope with knots", "tier": "recipe",
 "controls": {"PS": 10.0, "PP": 34.0, "SD": 4},
 "ramps": {"rope": "rope"},
 "carrier": [{"type": "rope3", "ramp": "rope", "w": "4.4*W", "pitch": 8.0}],
 "detours": [{"curve": "overhand", "size": "P", "every": "S", "alternate": True}]}
for r in (lights, bricks, rope):
    fn = HERE / ("%d-%s.json" % (r["kind"], r["name"].split(" (")[0].replace(" ", "-")))
    fn.write_text(json.dumps(r, indent=1) + "\n"); print("wrote", fn.name)
