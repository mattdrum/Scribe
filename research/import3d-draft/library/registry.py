"""Registry of library entries (starter recipes + components + shared compound parts) and compounds."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
import recipes as R, recipes_more as M, recipes_comp as C, recipes_shared as RS
import compounds as CP


def registry():
    reg = {}
    for f in list(R.STARTER) + list(M.MORE) + list(C.COMPONENTS) + list(RS.SHARED):
        e = f()
        reg[e.slug] = f
    return reg


REG = None


def get_entry(slug):
    global REG
    if REG is None:
        REG = registry()
    return REG[slug]()


def compounds():
    return {
        "led-flasher-board": CP.compound_flasher(),
        "car-compound": CP.compound_car(),
        "tower-4-sections": CP.compound_tower(4),
        "tower-8-sections": CP.compound_tower(8),
    }
