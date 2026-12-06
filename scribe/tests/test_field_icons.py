"""Regressions for the field-icon pilot and the unmodified wire namespaces."""

import numpy as np
import pytest
from scribe import fieldicons, format as F, themes
from scribe.builder import Builder
from scribe.render import render_png, surface_to_pil


def test_yagi_alias_and_document_local_slot_reuse():
    b = Builder(80, 80)
    b.symbol(0).circle(0, 0, 4)
    assert fieldicons.place(b, 129, 10, 10) == fieldicons.place(b, 539, 20, 20) == 1
    assert fieldicons.place(b, 129, 30, 30, variety="symbolic") == 2
    assert fieldicons.place(b, 129, 40, 40, size=44) == 3
    doc = F.decode(F.encode(b.build()))
    for chunk in doc:
        if chunk.type == "S":
            assert [op[1] for op in chunk.ops] == [0, 1, 2, 3]


@pytest.mark.parametrize("count", [3, 5, 7])
@pytest.mark.parametrize("variety", ["symbolic", "stylized"])
def test_yagi_elements_at_legend_size_with_heavy_stroke(count, variety):
    b = Builder(32, 32, bg="#ffffff")
    b.style(stroke="#1b2733", width=1, capjoin=5)
    b.cur.add("WIDTH", 2)
    # An exact half-grid registration at device pixel centres.
    b.cur.add("SCALE", 128, 128)
    b.cur.add("TRANSLATE", 1, 1)
    b.cur.add("SCALE", 512, 512)
    fieldicons.place(b, f"Yagi {count}-element", 16, 16, 13, variety)
    pixels = np.asarray(surface_to_pil(render_png(F.decode(F.encode(b.build())))))
    row = pixels[14, :, 0] < 180
    starts = row & ~np.r_[False, row[:-1]]
    assert int(starts.sum()) == count


def test_empty_full_namespace_rejects_new_geometry_without_mutation():
    b = Builder(48, 48)
    for sid in range(128):
        b.symbol(sid).circle(0, 0, sid + 1)
    with pytest.raises(ValueError, match="128"):
        fieldicons.place(b, 131, 24, 24)
    assert len(b.symbols) == 128
    assert not b.cur.ops


def test_every_master_inherits_stroke_and_contrasts_on_each_reference_paper():
    for name in fieldicons.ICONS:
        for theme in ("modern", "dark"):
            th = themes.get(theme)
            ink = fieldicons.paint_for(name, th)
            assert themes.contrast(ink, th["colors"]["paper"]) >= 4.5
        for size in (13, 26, 44):
            for variety in ("symbolic", "stylized"):
                body = fieldicons.geometry(name, variety, size)
                assert all(op[0].startswith("P_") for op in body)
                assert body[-1] == ("P_END", 2)


@pytest.mark.parametrize(
    ("stroke", "expected"),
    [(None, (230, 237, 243)), ("#42ceb5", (66, 206, 181))],
)
def test_schematic_strokes_and_solid_anode_share_ink(stroke, expected):
    from scribe.schematic import schem, schem_op

    b = Builder(88, 64, bg="#111820")
    if stroke is not None:
        b.style(stroke=stroke)
    diagram = schem.Schematic(origin=(44, 32), step=8, hide_ref=True, hide_val=True)
    diagram.add("diode", 0, 0)
    b.cur.ops.append(schem_op(diagram))
    pixels = np.asarray(surface_to_pil(render_png(F.decode(F.encode(b.build())))))
    assert tuple(pixels[32, 41]) == expected
    assert np.any(pixels[31:34, 16:32] != (17, 24, 32))


def test_badge_only_prints_an_optional_reference_when_supplied():
    from scribe import blocks

    def texts(slots):
        b = Builder(120, 120)
        blocks.place(b, "badge", 0, 0, 112, 112, kind="pota", theme="dark", slots=slots)
        return [op[-1] for op in b.cur.ops if op[0] == "TEXT"]

    assert texts({}) == ["POTA"]
    assert texts({"park_ref": "ZZ-0000"}) == ["POTA", "ZZ-0000"]
