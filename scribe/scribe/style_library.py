"""Compile the starter artwork to theme-independent block placements (ADR 0013 §8)."""
from __future__ import annotations

from collections.abc import Mapping
import json

import brotli

from . import blocks, templates, themes, style_program
from .format import Chunk, Doc, decode, encode
from .resources import RESOURCE_ROOT

LIBRARY_DIR = RESOURCE_ROOT / "spec/library"
ARTWORK = LIBRARY_DIR / "library-v1.sbtl"
MAGIC = b"SBTL\x01"


class _Placements:
    def __init__(self):
        self.items = []

    def place(self, name, rect, /, **params):
        # Retain subpixel coordinates. Rounding here changes text on portrait cards.
        self.items.append([name, rect, params])


def additional_styles():
    from .templates import B, Cl, Rw
    return {"postcard-l": dict(id=65536, size=(640, 408), default_theme=2,
                layout=Cl((58, B("header", variant="band")),
                          (24, B("banner", text="QSL POSTCARD")),
                          ("1fr", Rw(("1fr", Cl(("1fr", B("greeting")), (40, B("text_line", fmt="{message}")))),
                                     ("1fr", Cl(("1fr", B("to_radio")), (50, B("station_info")))))),
                          (52, B("qso_table"))))}


def compile_styles():
    """One style program per artwork, one descriptor per theme. Names identify draft artwork."""
    styles = {}
    extra = []
    additions = additional_styles()
    for name, template in (templates.TEMPLATES | additions).items():
        w, h = template["size"]
        placements = _Placements()
        templates.lay(placements, template["layout"], (24, 22, w - 48, h - 54))
        if name in additions:
            fields, regions = templates._regions_and_fields(template)
            extra.append(dict(key=name, id=template["id"], fields=fields, regions=regions,
                              slots=templates._slots_of(template, fields, regions), default_theme=template["default_theme"]))
        styles[name] = dict(size=[w, h], blocks=placements.items, default_theme=template["default_theme"])
    library = {
        "templates": json.loads((LIBRARY_DIR / "schema-defaults.json").read_bytes()),
        "style_sets": json.loads((LIBRARY_DIR / "style-sets.json").read_bytes()),
        "styles": styles,
        "additional_artwork": extra,
        "themes": {str(t["id"]): t for t in themes.list_themes()},
    }
    library["program"] = style_program.lower(library)
    return library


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
        self.names = {t["id"]: t["key"] for t in [*aliases, *self.library["additional_artwork"]]}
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
