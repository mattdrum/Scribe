import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from scribe import asm, format as F, paintfx, render
from test_textures import card, draw
from test_airtrim import checked_trim, rust_core

ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT / "spec/vectors/paints.json").read_bytes())


def pixels(doc):
    surface = render.render_png(doc)
    # The swatches are opaque. Read all four actual Cairo channels in RGBA order.
    words = np.frombuffer(surface.get_data(), dtype=np.uint32)
    return np.stack([words >> shift for shift in (16, 8, 0, 24)], axis=-1).astype(np.uint8).tobytes()


@pytest.mark.parametrize("case", VECTORS["swatches_16x16_rgba8"], ids=lambda case: case["name"])
def test_paint_card(case):
    wire = bytes.fromhex(case["card_hex"])
    doc = F.decode(wire, policy="reject")
    assert asm.assemble(asm.disassemble(wire)) == F.encode(doc) == wire
    assert hashlib.sha256(pixels(doc)).hexdigest() == case["rgba_sha256"]


@pytest.mark.parametrize("geometry,samples", [
    (("LINGRAD", 18, 32, 32, 96, 32), [(32, 32), (64, 32), (96, 32)]),
    (("RADGRAD", 18, 32, 32, 64), [(32, 32), (64, 32), (96, 32)]),
    (("CONIC", 18, 64, 32, 0), [(116, 35), (12, 32), (116, 28)]),
], ids=["linear", "radial", "conic"])
def test_gradient_colora_transparent_blue_end(geometry, samples):
    # Pad both ends so pixel centres can hit the exact stop colours, including at the conic seam.
    gradient = (*geometry, [(8, 17), (247, 18)])
    doc = card([("COLOR", 16, 0, 0, 255), ("COLORA", 17, 0, 0, 255, 0), gradient],
               [("STROKE", 0), ("FILL", 19), ("RECT", (0, 0), 128, 64)], 128, 64)
    # Half-transparent pure blue composites to navy on black and light blue on white.
    for bg, middle, end in [(1, (0, 0, 128), (0, 0, 0)), (2, (128, 128, 255), (255, 255, 255))]:
        doc.canvas["bg"] = bg
        image = draw(doc)
        first, half, last = [image[y, x] for x, y in samples]
        np.testing.assert_array_equal(first, (0, 0, 255))
        np.testing.assert_allclose(half, middle, atol=3)
        np.testing.assert_array_equal(last, end)


def test_normative_atan():
    table = (ROOT / "spec/library/atan256.json").read_bytes()
    assert hashlib.sha256(table).hexdigest() == VECTORS["atan256_json_sha256"]
    assert len(json.loads(table)) == 256
    for x, y, theta in VECTORS["atan2_xy_turn1024"]:
        assert paintfx.atan2_1024(np.int64(y), np.int64(x)) == theta
    result = paintfx.conic(1, -2, 173, [(0, [1, 2, 3, 4]), (255, [250]*4)],
                           np.array([65536]), np.array([-2*65536]))
    assert result.tolist() == [[1, 2, 3, 4]]


def test_old_reader_skips_pfx_and_keeps_canvas_anchor(monkeypatch):
    # Using an old hatch style isolates the forward-compatible skippable opcode.
    palette = [("HATCH", 16, 0, 6, 4, 3, 4)]
    ops = [("STROKE", 0), ("FILL", 17), ("TRANSLATE", 16, 0), ("ROTATE", 256),
           ("RECT", (0, 0), 16, 16)]
    wire = F.encode(card(palette, [("PFX", 16, 16), *ops]))
    canvas = pixels(card(palette, ops))
    assert pixels(F.decode(wire)) != canvas
    monkeypatch.delitem(F.V02_NATIVE, 0xDA)
    old = F.decode(wire)
    assert old[0].ops == ops
    assert old.warnings  # the legacy decoder reports the skipped opcode
    assert pixels(card(old.canvas["ops"], old[0].ops)) == canvas


def test_paint_budgets_and_chunk_reset(monkeypatch):
    # Compare the paint beneath the independent incomplete-document badge.
    monkeypatch.setattr(render.Interpreter, "badge", lambda self, msg: None)
    rect = [("FILL", 17), ("STROKE", 0), ("RECT", (0, 0), 16, 16)]
    first = [("PFX", 16, 2, i) for i in range(64)]
    palette = [("HATCH", 16, 7, 5, 4, 3, 4, 0)]
    doc = card(palette, [*first, ("PFX", 16, 2, 384), *rect])
    it = render.Interpreter(render.CairoBackend())
    it.run(F.decode(F.encode(doc)))
    assert it.incomplete == [paintfx.PFX_NOTE]
    assert pixels(doc) == pixels(card(palette, [first[-1], *rect]))
    doc.append(F.Chunk("D", ops=[("PFX", 16, 2, 384), *rect]))
    assert pixels(doc) == pixels(card(palette, [("PFX", 16, 2, 384), *rect]))
    stops = [(i*15, 3 + i%2) for i in range(17)]
    doc = card([("CONIC", 16, 8, 8, -64, stops)], rect)
    it = render.Interpreter(render.CairoBackend())
    it.run(F.decode(F.encode(doc)))
    assert it.incomplete == [paintfx.CONIC_NOTE]
    assert pixels(doc) == pixels(card([("CONIC", 16, 8, 8, -64, stops[:16])], rect))


def test_airtrim_palette_remaps_pfx_and_preserves_paint_dependencies(rust_core):
    palette = [("COLOR", 16, 0, 0, 0), ("COLOR", 22, 22, 33, 44), ("COLOR", 24, 99, 88, 77),
               ("HATCH", 20, 8, 7, 4, 23, 25, 43), ("PFX", 20, 2, -85),
               ("CONIC", 21, 3, 4, 200, [(0, 25), (255, 23)])]
    doc = card(palette, [("STROKE", 0), ("FILL", 21), ("RECT", (0, 0), 8, 16),
                         ("FILL", 22), ("RECT", (8, 0), 8, 16)])
    trimmed = checked_trim(doc, rust_core)
    assert pixels(trimmed) == pixels(doc)
    assert [(op[0], op[1]) for op in trimmed.canvas["ops"]] == [
        ("COLOR", 22), ("COLOR", 24), ("HATCH", 16), ("PFX", 16), ("CONIC", 20)]


@pytest.mark.parametrize("body", ["1001", "100480", "1020"])
def test_invalid_pfx_body_skips_to_next_op(body):
    body = bytes.fromhex(body)
    wire = bytes([0xda, len(body)]) + body + b"\x01"
    skipped = []
    assert F.decode_ops(F.R(wire), len(wire), version=2, skipped=skipped) == [("END",)]
    assert skipped == [0xda]


@pytest.mark.parametrize("paint", [
    ("HATCH", 16, 7, 7, 3, 3, 4, -85),
    ("TEXTURE", 16, 117, {}),
])
def test_object_anchor_inside_use_and_repeat(paint):
    body = [("RECT", (0, 0), 8, 8)]
    section = [("STROKE", 0), ("FILL", 17), ("PFX", 16, 16)]
    repeated = [*section, ("SYMDEF", 5, body), ("REPEAT", 2, 16, 0, 256, [("USE", 5, (0, 0), 16)])]
    image = np.frombuffer(pixels(card([paint], repeated)), dtype=np.uint8).reshape(16, 16, 4)
    np.testing.assert_array_equal(image[:8, 8:], np.rot90(image[:8, :8], -1))


def test_independent_offset_and_scale_round_half_away():
    transform = paintfx.coordinates((1, 0, 0, 512, 512, False), render.IDENT)
    q = np.array([65535, 65536, 65537])
    x, y = transform(q, np.array([-1, 0, 1]))
    assert x.tolist() == y.tolist() == [-1, 0, 1]


def test_identity_pfx_retains_ordinary_hatch_coverage():
    palette = [("HATCH", 16, 0, 5, 3, 3, 4)]
    ops = [("STROKE", 0), ("FILL", 17), ("RECT", (0, 0), 16, 16)]
    assert pixels(card(palette, ops)) == pixels(card(palette, [("PFX", 16, 31, 0, 0, 0, 256, 256), *ops]))


def test_airtrim_keeps_unused_over_budget_conic(rust_core):
    palette = [("CONIC", 16, 8, 8, 0, [(i * 15, 1) for i in range(17)])]
    doc = card(palette, [("STROKE", 0), ("FILL", 3), ("RECT", (0, 0), 16, 16)])
    assert checked_trim(doc, rust_core).canvas["ops"] == palette
