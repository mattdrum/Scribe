"""Receiver-side Hershey stroke fonts (public-domain glyph set, assumed preinstalled)."""
from functools import lru_cache
from HersheyFonts import HersheyFonts
from .format import FONTS

CAP = 21.0        # Hershey cap line -12 .. baseline 9


@lru_cache(None)
def font(fid):
    h = HersheyFonts()
    h.load_default_font(FONTS[fid] if fid < len(FONTS) else FONTS[0])
    return h


@lru_cache(4096)
def text_layout(fid, s):
    """-> (width_units, strokes in font units with baseline at y=0)"""
    h = font(fid)
    width = sum(g.char_width for g in h.glyphs_for_text(s))
    strokes = [[(x, y - 9) for x, y in st] for st in h.strokes_for_text(s)]
    return width, strokes


def place(fid, s, x, y, size, talign):
    """-> list of polylines in canvas units"""
    w, strokes = text_layout(fid, s)
    k = size / CAP
    ha, va = talign & 3, (talign >> 2) & 3
    ox = x - (w * k / 2 if ha == 1 else w * k if ha == 2 else 0)
    oy = y + (size / 2 if va == 1 else size if va == 2 else 0)
    return [[(ox + px * k, oy + py * k) for px, py in st] for st in strokes], w * k
