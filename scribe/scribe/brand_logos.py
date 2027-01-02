"""App-bundled SCRIBE and QUILL logos. These are library art, not V1 symbols or dictionary 7 blocks.

The Night Field marks already exist as official drawings under
``docs/media/readme-v2/branding/``. This module remaps their custom colours onto
overlay palette slots (48+, SPEC 31.5) and keeps the COLOR ops in the drawing
chunk so an editor insert carries the brand colours onto a template card
without clobbering theme roles 16–27.
"""
from __future__ import annotations

from pathlib import Path

from . import format as F
from .builder import Builder
from .resources import RESOURCE_ROOT
from .themes import OVERLAY_SLOT0

BRAND = {
    "scribe_logo": "scribe",
    "quill_logo": "quill",
}
LABELS = {
    "scribe_logo": "SCRIBE logo",
    "quill_logo": "QUILL logo",
}
SIZE = (128, 128)
# Official branding drawings use slots 16+ in the header. Overlay slots start at 48.
_SLOT_SHIFT = OVERLAY_SLOT0 - F.NUM_STD_SLOTS

_BRAND_DIR = RESOURCE_ROOT / "docs" / "media" / "readme-v2" / "branding"
_ART_DIR = RESOURCE_ROOT / "spec" / "library" / "art"

_PAINT = {"FILL", "STROKE", "TCOLOR"}
_DEFINE = {"COLOR", "COLORA"}


def _brand_path(stem: str) -> Path:
    for directory in (_BRAND_DIR, _ART_DIR):
        path = directory / f"{stem}.sbrd"
        if path.is_file():
            return path
    raise FileNotFoundError(f"Night Field {stem} drawing not found")


def _remap_paint(ref: int) -> int:
    # 0 = none, 1–16 = standard palette (slots 0–15). Custom paints move with the slots.
    if ref <= F.NUM_STD_SLOTS:
        return ref
    return ref + _SLOT_SHIFT


def _remap_op(op: tuple) -> tuple:
    name = op[0]
    if name in _DEFINE:
        return (name, op[1] + _SLOT_SHIFT, *op[2:])
    if name in _PAINT:
        return (name, _remap_paint(op[1]), *op[2:])
    return op


def source_ops(name: str) -> tuple[list[tuple], list[tuple], int, int]:
    """Return (color ops, draw ops, width, height) remapped onto overlay slots."""
    stem = BRAND[name]
    doc = F.decode(_brand_path(stem).read_bytes())
    draw = next(c for c in doc if c.type == "D")
    canvas = doc.canvas
    colors = [_remap_op(op) for op in canvas["ops"] if op[0] in _DEFINE]
    ops = [_remap_op(op) for op in draw.ops]
    return colors, ops, canvas["w"], canvas["h"]


def placement_ops(name: str, x: int = 0, y: int = 0, w: int = 128, h: int = 128) -> list[tuple]:
    """COLOR + drawing ops a card spends to place one logo, optionally scaled into a rect."""
    colors, ops, src_w, src_h = source_ops(name)
    need_transform = (x, y, w, h) != (0, 0, src_w, src_h)
    body = list(ops)
    if need_transform:
        sx = max(1, round(w / src_w * 256))
        sy = max(1, round(h / src_h * 256))
        body = [("PUSH",), ("TRANSLATE", int(x), int(y)), ("SCALE", sx, sy), *ops, ("POP",)]
    return colors + body


def card(name: str) -> F.Doc:
    """Standalone 128×128 logo card with brand colours in the drawing chunk."""
    w, h = SIZE
    b = Builder(w, h, bg=0)
    for op in placement_ops(name, 0, 0, w, h):
        b.cur.add(*op)
    return F.to_grammar2(b.build())


def card_bytes(name: str) -> bytes:
    return F.encode(card(name), compress="robust", file=True)


def inventory() -> list[dict]:
    return [{"name": name, "label": LABELS[name], "size": [*SIZE],
             "file": f"starter/art/{name}.sbrd"} for name in BRAND]


def place(builder: Builder, name: str, x, y, w, h):
    """Stamp a logo into an existing builder at (x, y, w, h)."""
    for op in placement_ops(name, int(round(x)), int(round(y)), int(round(w)), int(round(h))):
        builder.cur.add(*op)
