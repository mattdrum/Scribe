"""Receiver-side Hershey stroke fonts (public-domain glyph set, assumed preinstalled)."""
from functools import lru_cache
from HersheyFonts import HersheyFonts
from .format import FONTS

CAP = 21.0        # Hershey cap line -12 .. baseline 9


def _font_id(fid):
    return fid if isinstance(fid, int) and 0 <= fid < len(FONTS) else 0


def font(fid):
    return _font(_font_id(fid))


@lru_cache(maxsize=len(FONTS))
def _font(fid):
    h = HersheyFonts()
    h.load_default_font(FONTS[fid])
    return h


def _layout(fid, s):
    h = _font(fid)
    width = sum(g.char_width for g in h.glyphs_for_text(s))
    strokes = [[(x, y - 9) for x, y in st] for st in h.strokes_for_text(s)]
    return width, strokes


_cached_layout = lru_cache(maxsize=128)(_layout)


def text_layout(fid, s):
    """Return stroke layout, caching only short strings under normalized font IDs."""
    fid = _font_id(fid)
    return _cached_layout(fid, s) if len(s) <= 128 else _layout(fid, s)


def place(fid, s, x, y, size, talign):
    """-> list of polylines in canvas units"""
    w, strokes = text_layout(fid, s)
    k = size / CAP
    ha, va = talign & 3, (talign >> 2) & 3
    ox = x - (w * k / 2 if ha == 1 else w * k if ha == 2 else 0)
    oy = y + (size / 2 if va == 1 else size if va == 2 else 0)
    return [[(ox + px * k, oy + py * k) for px, py in st] for st in strokes], w * k


def advance_width(fid, s, size):
    """Measure borrowed glyphs only; do not construct or cache paths."""
    return sum(g.char_width for g in font(fid).glyphs_for_text(s)) * (size / CAP)


def stroke_work(fid, s):
    """Estimate staging units from the actual glyph point counts."""
    return sum(
        1 + sum(1 + max(2, len(stroke)) for stroke in glyph.strokes)
        for glyph in font(fid).glyphs_for_text(s)
    )
