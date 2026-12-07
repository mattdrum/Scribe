"""Compound library objects (PROPOSED): an entry whose body is a list of placements of other entries and
native primitives.  Stored inside the library file (receiver-side), so a card pays only the reference.

Compound body (library file), per part:
    b kind          0 library entry, 1 native primitive
    u ref           entry id (kind 0) or primitive kind (kind 1)
    [u nparams, nparams x u]   parameters of the referenced entry / sizes of the primitive
    3s position     (x, y, z) model units, delta from the previous part
    3s rotation     (rx, ry, rz) 1/1024 turn
    u scale/256
    [paint override list]      optional group/paint pairs (per-part override)
"""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
from scribe_ops import ops_bytes, zsize
import recipes as R, recipes_more as M, recipes_comp as C, libcost as LC


class Part:
    def __init__(self, kind, ref, params=(), pos=(0, 0, 0), rot=(0, 0, 0), scale=256, label=""):
        self.kind, self.ref, self.params = kind, ref, list(params)
        self.pos, self.rot, self.scale, self.label = pos, rot, scale, label
        self.overrides = {}      # group name -> paint name (per-part override)


def zz(v):
    return (v << 1) ^ (v >> 63) if v < 0 else v << 1


def compound_bytes(parts):
    """size of the compound body in the library file"""
    n = LC.u_len(len(parts))
    prev = [0, 0, 0]
    for p in parts:
        n += 1 + LC.u_len(p.ref)
        if p.params:
            n += LC.u_len(len(p.params)) + sum(LC.u_len(x) for x in p.params)
        else:
            n += 1
        for k in range(3):
            d = zz(p.pos[k] - prev[k]); n += LC.leb_bytes(d) if hasattr(LC, "leb_bytes") else LC.u_len(d)
        prev = list(p.pos)
        n += sum(LC.u_len(zz(a)) for a in p.rot)
        n += LC.u_len(p.scale)
    return n


# -------------------------------------------------------------------------------- vehicle (compound car)
def compound_car():
    # body = library entry car-sedan without its wheels is not separable, so use: body part = house-style body recipe
    # For the compound we reference: car body (custom entry), native wheel x4, windows (entry).
    # native wheel primitive axle is x; rotate 90 deg about y so the axle runs along z
    P = [Part(0, "car-body", [], (0, 0, 0), label="body")]
    for x, z, lab in ((-270, -180, "wheel FL"), (-270, 180, "wheel FR"), (270, -180, "wheel RL"), (270, 180, "wheel RR")):
        P.append(Part(1, "wheel", [85, 60, 5], (x, 85, z), (0, 256, 0), label=lab))
    P.append(Part(0, "car-windows", [], (0, 0, 0), label="windows"))
    return P


def compound_tower(sections=4):
    """tower series: one shared tower-section entry repeated by a parameter"""
    # one shared tower-section entry, stacked by translation (250 model units per section)
    return [Part(0, "tower-section", [], (0, 250 * k, 0), label=f"section {k + 1}") for k in range(sections)]


RESISTOR_CODES = {"1k": ["maroon", "black", "red", "gold"], "470k": ["yellow", "purple", "yellow", "gold"],
                 "330": ["orange", "orange", "maroon", "gold"]}


def compound_flasher():
    """LED flasher board: placement data from catalog/COMPOUND-SAMPLES.md (board 1000 x 600, origin centre).
    Resistor colour bands are per-part group overrides; LED colours are per-part overrides (D1 red, D2 green)."""
    import json
    cat = json.load(open("/workspace/scribe-02/import3d/catalog/catalog.json"))
    pl = [m for m in cat["models"] if m["slug"] == "led-flasher-board"][0]["placements"]
    P = [Part(0, "pcb", [], (0, 0, 0), label="board")]
    for slug, prm, lab, (x, z), roty in pl["parts"]:
        p = Part(0, slug, [], (x, 16, z), (0, round(roty / 360 * 1024), 0), label=lab)
        if slug == "resistor-axial":
            cols = RESISTOR_CODES[prm["value"]]
            p.overrides = {f"band{k + 1}": c for k, c in enumerate(cols)}
        if slug == "led-5mm":
            col = "red" if "red" in lab else "green"
            p.overrides = {"lens": col, "rim": col}
        P.append(p)
    return P
