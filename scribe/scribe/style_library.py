"""Compile the starter artwork to theme-independent block placements (ADR 0013 §8)."""
from __future__ import annotations

from collections.abc import Mapping
import json

import brotli

from . import blocks, templates, themes
from .format import Chunk, Doc, decode, encode
from .resources import RESOURCE_ROOT

LIBRARY_DIR = RESOURCE_ROOT / "spec/library"
ARTWORK = LIBRARY_DIR / "library-preview.sbtl"
MAGIC = b"SBTL\x01"


class _Placements:
    def __init__(self):
        self.items = []

    def place(self, name, rect, /, **params):
        # Retain subpixel coordinates. Rounding here changes text on portrait cards.
        self.items.append([name, rect, params])


def compile_styles():
    """One style program per artwork, one descriptor per theme. Names identify draft artwork."""
    styles = {}
    for name, template in templates.TEMPLATES.items():
        w, h = template["size"]
        placements = _Placements()
        templates.lay(placements, template["layout"], (24, 22, w - 48, h - 54))
        styles[name] = dict(size=[w, h], blocks=placements.items, default_theme=template["default_theme"])
    return {
        "templates": json.loads((LIBRARY_DIR / "schema-defaults.json").read_bytes()),
        "styles": styles,
        "themes": {str(t["id"]): t for t in themes.list_themes()},
    }


def compile_bytes():
    definitions = json.dumps(compile_styles(), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return MAGIC + brotli.compress(definitions.encode("utf-8"), quality=11)


def load_library(data):
    if not data.startswith(MAGIC):
        raise ValueError("invalid template library header")
    return json.loads(brotli.decompress(data[len(MAGIC):]))


def compose(library, artwork, theme_id, tid):
    style = library["styles"][artwork]
    theme = library["themes"][str(theme_id or style["default_theme"])]
    w, h = style["size"]
    cx = blocks.Ctx(w, h, theme, "compile", {})
    cx.place("page", (0, 0, w, h))
    for name, rect, params in style["blocks"]:
        cx.place(name, rect, **params)
    ops = [*cx.b.pal.ops, *cx.b.passes[0].ops]
    return Chunk("T", ops=ops, tid=tid, w=w, h=h, bg=cx.b.bg), cx.fields, cx.regions


class ComposedStyles(Mapping):
    """Expose the historical (alias, theme) lookup while composing only requested pairs."""

    def __init__(self, data, aliases):
        self.library = load_library(data)
        self.names = {t["id"]: t["key"] for t in aliases}
        self.themes = tuple(map(int, self.library["themes"]))

    def __iter__(self):
        return ((alias, theme) for alias in self.names for theme in self.themes)

    def __contains__(self, pair):
        alias, theme = pair
        return alias in self.names and theme in self.themes

    def __len__(self):
        return len(self.names) * len(self.themes)

    def __getitem__(self, pair):
        alias, theme = pair
        if theme not in self.themes:
            raise KeyError(pair)
        chunk, _, _ = compose(self.library, self.names[alias], theme, alias)
        # The public pack API returns quantized T operations as read from a file.
        return decode(encode(Doc([chunk]), header=False), header=False)[0]
