"""Compile the starter artwork to theme-independent block placements (ADR 0013 §8)."""
from __future__ import annotations

from collections.abc import Mapping
from functools import lru_cache
import hashlib
import json

import brotli

from . import blocks, templates, themes, style_program
from .format import Chunk, W, _frame, decode
from .resources import RESOURCE_ROOT
from .receive_io import read_file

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


MAX_BUNDLE_BYTES = 128 * 1024
MAX_STYLE_STEPS = 256
MAX_STYLE_BYTES = 65_536
BUNDLED_SHA256 = "5626e11343dd7200afb6591e7d53c5b67b1cb010fe0f75497379ceaaaace595c"


def load_library(data):
    if len(data) > MAX_BUNDLE_BYTES or not data.startswith(MAGIC):
        raise ValueError("invalid template library header or size")
    try:
        decoder = brotli.Decompressor()
        body = decoder.process(memoryview(data)[len(MAGIC):], MAX_BUNDLE_BYTES + 1)
        if not decoder.is_finished():
            raise ValueError("incomplete template library")
    except TypeError as exc:
        # Old bindings may inflate only the exact, measured bundled asset.
        if hashlib.sha256(data).hexdigest() != BUNDLED_SHA256:
            raise ValueError("bounded template library decompression unavailable") from exc
        body = brotli.decompress(data[len(MAGIC):])
    except brotli.error as exc:
        raise ValueError("invalid compressed template library") from exc
    if len(body) > MAX_BUNDLE_BYTES:
        raise ValueError("expanded template library exceeds its limit")
    return json.loads(body)


@lru_cache(maxsize=1)
def bundled_library():
    data = read_file(ARTWORK, MAX_BUNDLE_BYTES)
    if hashlib.sha256(data).hexdigest() != BUNDLED_SHA256:
        raise ValueError("local template artwork does not match its pinned digest")
    return load_library(data)


def compose_program(library, artwork, theme, tid, *, fuel=None):
    """Flat program: literals and theme picks only; no jumps or recursion."""
    from itertools import chain
    charge = fuel.charge if fuel is not None else lambda n: None
    p = library["program"]
    st = library["styles"][artwork]
    th = p["theme_ids"].index(theme)
    w, h = st["size"]
    palette, decoration = p["pages"][f"{w}x{h}"][th]
    pal, draw = st["palette_program"], st["draw_program"]
    steps = len(pal) + len(draw) + 2
    charge(steps)
    if steps > MAX_STYLE_STEPS:
        raise ValueError("template artwork program exceeds its step limit")
    b = W()
    charge(40)
    for n in (tid, w, h, themes.ROLE_SLOT0 + 1):
        b.u(n)
    for index in chain((palette,), pal, (decoration,), draw):
        if type(index) is not int:
            raise ValueError("invalid artwork instruction")
        if index < 0:
            index = p["choices"][-1 - index][th]
        if type(index) is not int or not 0 <= index < len(p["fragments"]):
            raise ValueError("unknown artwork fragment")
        hx = p["fragments"][index]
        count = len(hx) // 2
        charge(len(hx) + count)
        if len(b.b) + count > MAX_STYLE_BYTES:
            raise ValueError("template artwork exceeds its output limit")
        b.raw(bytes.fromhex(hx))
    charge(4 * len(b.b) + 16)
    doc = decode(_frame("T", bytes(b.b)), header=False, _fuel=fuel)
    if len(doc) != 1 or doc[0].type != "T" or doc.warnings or doc.undecodable:
        raise ValueError("invalid artwork program result")
    return doc[0]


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

    def __init__(self, library, aliases):
        self.library = library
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
        return self.admitted(pair)

    def admitted(self, pair, *, fuel=None):
        alias, theme = pair
        if theme not in self.themes:
            raise KeyError(pair)
        return compose_program(self.library, self.names[alias], theme, alias, fuel=fuel)
