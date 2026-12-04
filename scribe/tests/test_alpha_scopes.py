"""Shared ALPHA wire vectors and Builder state tracking."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.asm import assemble
from scribe.builder import Builder
from scribe.format import as_stream, decode
from scribe.render import render_png, surface_to_pil

CASES = json.loads((ROOT / "spec/vectors/alpha-scopes.json").read_text())


@pytest.mark.parametrize("case", CASES, ids=lambda c: c["name"])
def test_scope_pixels(case):
    wire = bytes.fromhex(case["hex"])
    assert as_stream(assemble(case["asm"])) == as_stream(wire)
    image = surface_to_pil(render_png(decode(wire))).convert("RGB")
    for i, alpha in enumerate(case["expected_alpha"]):
        assert image.getpixel((8 * i + 4, 4)) == (255 - alpha,) * 3


def test_builder_elides_only_the_current_scoped_value():
    b = Builder(16, 8)
    b.cur.add("ALPHA", 128)
    b.style(alpha=128)
    with b.group(alpha=128):
        b.style(alpha=64)
        b.style(alpha=64)
    b.style(alpha=128)
    b.style(alpha=255)
    assert b.cur.ops == [("ALPHA", 128), ("PUSH",), ("ALPHA", 64), ("POP",), ("ALPHA", 255)]


def test_symbol_can_override_inherited_opacity():
    b = Builder(8, 8, bg="white")
    b.symbol(1).rect(0, 0, 8, 8, alpha=255, fill="black", stroke=None)
    with b.group(alpha=64):
        b.use(1, 0, 0)
    assert surface_to_pil(render_png(b.build())).getpixel((4, 4))[:3] == (0, 0, 0)


def test_set_preserves_object_and_paint_opacity():
    b = Builder(8, 8, bg="white")
    b.timeline(1)
    b.track(1, "opacity", [(0, 128 / 255)])
    with b.obj(1, (0, 0)):
        b.cur.add("ALPHA", 128)
        b.rect(0, 0, 8, 8, fill=(0, 0, 0, 128), stroke=None)
    assert surface_to_pil(render_png(b.build())).getpixel((4, 4))[:3] == (223, 223, 223)
