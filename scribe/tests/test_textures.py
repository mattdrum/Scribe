import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from scribe import asm, format as F, render, texgen, textures

ROOT = Path(__file__).resolve().parents[2]
VECTORS = json.loads((ROOT / "spec/vectors/textures.json").read_bytes())


def test_hash_and_sine_table():
    for case in VECTORS["hash_kat"]:
        assert int(texgen.lb(case["args"][0])) == case["lowbias32"]
        assert int(texgen.H(*case["args"])) == case["H"]
    assert len(texgen.SIN) == 1024
    assert hashlib.sha256(texgen.SIN.astype("<i4").tobytes()).hexdigest() == VECTORS["sin1024_i32le_sha256"]


def test_rotation_vectors():
    rotation = VECTORS["rotation_q16"]
    x, y = np.array(rotation["points"], dtype=np.int64).T
    for case in rotation["angles"]:
        u, v = texgen.texture_space(x, y, case["angle"], 65536)
        np.testing.assert_array_equal(np.column_stack((u, v)), case["xy"])


def test_registered_swatches():
    rows = textures.registry()
    assert {v["id"] for v in VECTORS["presets"]} == set(range(1, 128)) == rows.keys()
    for case in VECTORS["presets"]:
        pixels = texgen.render_texture(rows[case["id"]], 16, 16, 1)
        assert hashlib.sha256(pixels.tobytes()).hexdigest() == case["sha256"], case["id"]


def test_published_texture_slugs():
    slug_ids = textures.slug_ids()
    for line in (ROOT / "docs/adr/v02-reorganization/data/texture-names-0.2.txt").read_text().splitlines():
        columns = line.split()
        if columns and columns[0].isdigit():
            assert slug_ids[columns[1]] == int(columns[0])
        elif columns and columns[0] == "-":
            assert columns[1] not in slug_ids
    assert textures.registry()[88]["tier"] == "core"


def test_tiling_coverage_vectors():
    kat = VECTORS["tiling_kat"]
    u, v = np.array(kat["points_q16"], dtype=np.int64).T
    rows = textures.registry()
    assert {case["id"] for case in kat["cases"]} == {i for i in rows if rows[i]["family"] == "T"}
    for case in kat["cases"]:
        kind = rows[case["id"]]["layers"][0]["P"]["kind"]
        mask = texgen.tiling_mask(u, v, kind, kat["lw_q16"])
        np.testing.assert_array_equal(mask, [bit == "1" for bit in case["covered"]], err_msg=kind)


def test_transformed_tiling_vector():
    case = VECTORS["tiling_kat"]["swatch"]
    pixels = texgen.render_texture(textures.registry()[case["id"]], 16, 16, 1,
                                   scale=case["scale"], angle=case["angle"], amount=case["amount"],
                                   pixel_origin=case["pixel_origin"])
    assert hashlib.sha256(pixels.tobytes()).hexdigest() == case["sha256"]


def card(palette, ops, w=16, h=16):
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    doc.canvas = dict(w=w, h=h, bg=0, ops=palette)
    return doc


@pytest.mark.parametrize("case", VECTORS["wire"])
def test_wire_round_trip(case):
    name, slot, preset, opts = case["op"]
    opts = dict(opts)
    if "base" in opts:
        opts["base"] = tuple(opts["base"])
    op = (name, slot, preset, opts)
    wire = bytes.fromhex(case["hex"])
    w = F.W(version=2)
    F.encode_ops([op], w)
    assert bytes(w.b) == wire
    assert F.decode_ops(F.R(wire), len(wire), version=2) == [op]
    doc = card([op], [("FILL", slot + 1), ("RECT", (0, 0), 16, 16)])
    data = F.encode(doc)
    assert F.decode(data).canvas["ops"] == [op]
    assert asm.assemble(asm.disassemble(data)) == data


@pytest.mark.parametrize("body", ["10 01 10 00", "10 01 10 04", "10 01 20 03 01",
                                   "10 01 04 80"])
def test_bad_options_stay_inside_frame(body):
    body = bytes.fromhex(body)
    data = bytes([0x26, len(body)]) + body + bytes([1])
    skipped = []
    assert F.decode_ops(F.R(data), len(data), version=2, skipped=skipped) == [("END",)]
    assert skipped == [0x26]


def test_reserved_mask_extension_and_alpha_grammar():
    data = bytes.fromhex("26061001810207ab01")
    assert F.decode_ops(F.R(data), len(data), version=2) == [("TEXTURE", 16, 1, {"seed": 7}), ("END",)]
    with pytest.raises(ValueError, match="unknown opcode"):
        F.decode_ops(F.R(data), len(data), version=1)
    with pytest.raises(ValueError, match="grammar 2"):
        F.encode_ops([("TEXTURE", 16, 1, {})], F.W(version=1))


def draw(doc, size=None):
    info = {}
    surface = render.render_png(F.decode(F.encode(doc)), size=size, info=info)
    assert not info["incomplete"]
    return np.asarray(render.surface_to_pil(surface))


def test_fill_and_stroke_share_canvas_coordinates():
    row = textures.registry()[1]
    expected = texgen.render_texture(row, 32, 16, (2, 1))[..., :3]
    doc = card([("COLOR", 16, 255, 0, 0), ("TEXTURE", 16, 1, {})], [
        ("STROKE", 0), ("FILL", 17), ("RECT", (0, 0), 8, 16),
        ("STROKE", 17), ("WIDTH", 16), ("MOVE", (12, 0)), ("LINE", (12, 16))])
    np.testing.assert_array_equal(draw(doc, (32, 16)), expected)


def flat_doc(preset, opts, palette=()):
    return card([*palette, ("TEXTURE", 16, preset, opts)],
                [("STROKE", 0), ("FILL", 17), ("RECT", (0, 0), 16, 16)])


def test_lod_and_unknown_fallback():
    avg = textures.registry()[1]["avg_rgba"]
    assert (draw(flat_doc(1, {"scale": 2})) == avg[:3]).all()
    assert not (draw(flat_doc(1, {"scale": 3})) == avg[:3]).all()
    assert (draw(flat_doc(200, {"colors": [18, 19]}, [
        ("COLOR", 17, 64, 16, 0), ("COLOR", 18, 0, 16, 128)])) == (32, 16, 64)).all()
    shade = ("COLOR", textures.shade_ref() - 1, 55, 66, 77)
    assert (draw(flat_doc(200, {}, [shade])) == shade[2:]).all()


@pytest.mark.parametrize("preset, cost", [(2, 16 * 8 * 2), (103, 16 * 8 * 16)])
def test_budget_is_shared_and_falls_back(monkeypatch, preset, cost):
    row = textures.registry()[preset]
    monkeypatch.setattr(textures, "EVAL_LIMIT", cost)
    be = render.CairoBackend()
    it = render.Interpreter(be)
    it.begin(F.Chunk("H", w=16, h=16, bg=0, ops=[("TEXTURE", 16, preset, {})]))
    it.exec_ops([("STROKE", 0), ("FILL", 17), ("RECT", (0, 0), 16, 8),
                 ("RECT", (0, 8), 16, 8)], it.fresh_state())
    pixels = np.asarray(render.surface_to_pil(be.surface))
    assert it.budget.texture_evals_left == 0
    assert it.incomplete == [textures.LIMIT_NOTE]
    np.testing.assert_array_equal(pixels[:8], texgen.render_texture(row, 16, 8, 1)[..., :3])
    assert (pixels[8:] == row["avg_rgba"][:3]).all()


def test_color_override_and_gradient_base_modes():
    palette = [("COLOR", 17, 16, 80, 20), ("COLOR", 18, 240, 10, 100),
               ("LINGRAD", 19, 0, 0, 16, 0, [(0, 18), (255, 19)])]
    row = textures.registry()[14]
    opts = {"colors": [18, 19, 18], "angle": 100, "seed": 15}
    pixels = draw(flat_doc(14, opts, palette))
    colors = [(16, 80, 20, 255), (240, 10, 100, 255), (16, 80, 20, 255)]
    expected = texgen.render_texture(row, 16, 16, 1, cols=colors, seed=15, angle=100)
    np.testing.assert_array_equal(pixels, expected[..., :3])
    # Each pixel resolves sixteen binary samples. Check partial coverage
    # against the premultiplied gradient in both base modes.
    gradient = draw(card(palette, [("STROKE", 0), ("FILL", 20), ("RECT", (0, 0), 16, 16)]))
    field = texgen.render_texture(row, 16, 16, 1, field=True)
    assert ((field > 0) & (field < 65535)).any()
    tinted = gradient * field[..., None] // 65535
    for mode, expected in [(1, tinted), (2, tinted + 255 - (255 * field[..., None] // 65535))]:
        got = draw(flat_doc(14, {"base": (mode, 20)}, palette))
        np.testing.assert_array_equal(got, expected)


def test_angle_motion_and_still_presets():
    row = textures.registry()[86]
    moving = texgen.render_texture(row, 16, 16, 1, angle=256, speed=16, t_ms=2000)
    shifted = texgen.render_texture(row, 16, 16, 1, angle=256, oy=-2)
    np.testing.assert_array_equal(moving, shifted)
    oak = textures.registry()[1]
    np.testing.assert_array_equal(texgen.render_texture(oak, 16, 16, 1, speed=16, t_ms=2000),
                                  texgen.render_texture(oak, 16, 16, 1))


def test_airtrim_keeps_texture_dependencies():
    doc = flat_doc(14, {"colors": [19], "base": (1, 21)}, [
        ("COLOR", 17, 0, 0, 0), ("COLOR", 18, 32, 64, 16),
        ("COLOR", 19, 0, 16, 0), ("LINGRAD", 20, 0, 0, 10, 10, [(0, 19), (255, 20)])])
    trimmed = F.decode(F.encode(doc, trim=True))
    assert [op[0] for op in trimmed.canvas["ops"]] == ["COLOR", "COLOR", "LINGRAD", "TEXTURE"]
    np.testing.assert_array_equal(draw(trimmed), draw(doc))


def test_definition_limits_preserve_paint_and_trim():
    row = textures.registry()[1]
    # The first 32 slots are admitted. Later definitions still paint.
    doc = card([("TEXTURE", 16 + k, 1, {}) for k in range(33)],
               [("STROKE", 0), ("FILL", 49), ("RECT", (0, 0), 16, 16)])
    assert F.decode(F.encode(doc, trim=True)).canvas["ops"] == doc.canvas["ops"]
    be = render.CairoBackend()
    it = render.Interpreter(be)
    it.begin(F.Chunk("H", **doc.canvas))
    it.exec_ops(doc[0].ops, it.fresh_state())
    assert (np.asarray(render.surface_to_pil(be.surface)) == row["avg_rgba"][:3]).all()
    assert it.incomplete == [textures.LIMIT_NOTE]

    ops = [("TEXTURE", 16, 1, {"seed": k}) for k in range(65)]
    doc = card(ops, [("TEXTURE", 16, 1, {}), ("STROKE", 0), ("FILL", 17), ("RECT", (0, 0), 16, 16)])
    it = render.Interpreter(render.CairoBackend())
    it.run(doc)
    assert it.slots[16][-1]  # the following chunk has its own allowance
    assert it.incomplete == [textures.LIMIT_NOTE]


def test_amount_variant_and_base_alpha():
    row = textures.registry()[14]
    expected = texgen.render_texture(textures.registry()[15], 16, 16, 1)
    np.testing.assert_array_equal(draw(flat_doc(14, {"variant": 1})), expected[..., :3])
    assert not np.array_equal(draw(flat_doc(14, {"amount": 255})), draw(flat_doc(14, {"amount": 0})))
    field = texgen.render_texture(row, 16, 16, 1, field=True)
    palette = [("COLORA", 17, 0, 0, 0, 128)]
    doc = flat_doc(14, {"base": (2, 18)}, palette)
    doc[0].ops.insert(0, ("ALPHA", 128))
    np.testing.assert_array_equal(draw(doc)[..., 0], 255 - 64 * field // 65535)


def test_seeded_stipple_wire_render():
    case = VECTORS["seeded_stipple"]
    row = textures.registry()[case["id"]]
    pixels = texgen.render_texture(row, 16, 16, 1, seed=case["seed"])
    assert hashlib.sha256(pixels.tobytes()).hexdigest() == case["sha256"]
    np.testing.assert_array_equal(draw(flat_doc(58, {"seed": case["seed"]})), pixels[..., :3])
    assert not np.array_equal(pixels[..., :3], draw(flat_doc(58, {})))


def test_sar_searched_cross_and_stored_averages():
    row = textures.registry()[117]
    assert row["layers"][0]["P"]["cross"] == 256
    assert texgen.flat_average(row) == row["avg_rgba"] == [205, 218, 197, 255]
    field = texgen.render_texture(row, 192, 192, 12 / row["scale"], field=True)
    assert round(float(field.mean())) == row["avg_v"] == 13282
