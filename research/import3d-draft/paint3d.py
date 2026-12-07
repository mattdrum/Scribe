"""Paint model for 3D (prototype), aligned with the texture design record's paint-plan draft
(/workspace/scribe-02/textures/paintplan.py: base / group / facet-RLE / facet-sparse forms).

A paint is an ordinary SCRIBE paint slot (flat colour, COLORA with alpha, gradient, texture ...).
On top of the slot, a 3D paint carries FLAGS (proposed, one byte, sent only when non-zero):
    bit0 unshaded / glow : skip Lambert darkening (heater glow, lit LED, indicator lamps)
    bit1 two-sided?      : reserved (renderer is already two-sided)
    bit2 no-edge         : do not draw face edges
Transparency comes from the paint slot itself (COLORA alpha), so glass = a COLORA slot.

Modes of a library reference (proposed M3_USE3D flags):
    0 textured (default) : the entry's default-textures table
    1 plain              : one flat paint for the whole object (or a neutral shade)
    2 override           : list of (group, paint) pairs
The three granularities (base, group, facet) are the paint-plan forms of the texture design record."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/textures")
import paintplan as PP

FLAG_GLOW = 1
FLAG_NO_EDGE = 4

# 16 HTML colours used by the catalog steward
HTML = {"black": (0, 0, 0), "silver": (192, 192, 192), "gray": (128, 128, 128), "white": (255, 255, 255),
        "maroon": (128, 0, 0), "red": (255, 0, 0), "purple": (128, 0, 128), "fuchsia": (255, 0, 255),
        "green": (0, 128, 0), "lime": (0, 255, 0), "olive": (128, 128, 0), "yellow": (255, 255, 0),
        "navy": (0, 0, 128), "blue": (0, 0, 255), "teal": (0, 128, 128), "aqua": (0, 255, 255),
        "orange": (255, 140, 0), "gold": (212, 175, 55)}

# texture slug -> flat fallback colour (mean colour; the texture itself is the texture library's)
TEX_FLAT = {"galvanized": (160, 165, 170), "brushed": (180, 182, 186), "concrete": (170, 168, 160),
            "bark": (105, 70, 40), "leaves": (50, 120, 45), "pine-needles": (35, 95, 50), "rock": (130, 120, 110),
            "snow": (240, 244, 250), "burlap": (190, 170, 120), "stucco": (225, 215, 190), "slate": (80, 85, 95),
            "oak": (170, 125, 75), "section-glass": (170, 215, 235), "rubber-mat": (35, 35, 38),
            "map-water": (70, 120, 200), "mesh": (110, 110, 115), "silver": (192, 192, 192), "green": (30, 120, 60)}


def colour_of_name(name):
    if name in HTML:
        return HTML[name]
    if name in TEX_FLAT:
        return TEX_FLAT[name]
    return (170, 170, 170)


class Paint:
    def __init__(self, rgb, alpha=255, glow=False):
        self.rgb, self.alpha, self.glow = tuple(rgb), alpha, glow

    def __repr__(self):
        return f"Paint{self.rgb}{' glow' if self.glow else ''}{' a=%d' % self.alpha if self.alpha < 255 else ''}"
