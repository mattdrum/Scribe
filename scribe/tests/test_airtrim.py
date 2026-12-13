from pathlib import Path

import pytest

from scribe import format as F, records, render, tplref
from test_v02_encoder import rust_core


def card(*chunks, w=32, h=32):
    doc = F.Doc(chunks)
    doc.grammar = 2
    doc.canvas = dict(w=w, h=h, bg=0, ops=[])
    return doc


def trim(doc):
    wire = F.encode(doc)
    out = F.encode(doc, trim=True)
    assert F.encode(doc) == wire
    assert len(out) < len(wire)
    strict = F.decode(out, policy="reject")
    assert not strict.undecodable
    assert pixels(strict) == pixels(F.decode(wire))
    return strict


def pixels(doc):
    surface = render.render_png(doc)
    if surface is not None:
        return surface.get_width(), surface.get_height(), bytes(surface.get_data())


def test_slot_omission_uses_field_expansion_and_smallest_list():
    ref = tplref.TplRef(5, slots=dict(call="K2XYZ", grid="FN42ab", greeting="73 and best wishes"))
    out = trim(card(tplref.chunk(ref)))
    assert out[0].data == tplref.encode_new(tplref.TplRef(5, slots=dict(call="K2XYZ")))
    assert out.canvas["w"] == 32  # differing canvas size


def test_only_matching_empty_template_canvas_is_omitted():
    doc = card(tplref.chunk(tplref.TplRef(5)), w=640, h=408)
    assert not hasattr(trim(doc), "canvas")
    doc.canvas["ops"] = [("COLOR", 16, 1, 2, 3)]
    assert F.decode(F.encode(doc, trim=True)).canvas["ops"] == doc.canvas["ops"]


def test_palette_references_and_noop_state():
    doc = card(F.Chunk("D", ops=[("STROKE", 1), ("FILL", 18), ("FILL", 18), ("RECT", (1, 1), 20, 20)]))
    doc.canvas["ops"] = [("COLOR", 16, 1, 2, 3), ("COLOR", 17, 12, 34, 56)]
    out = trim(doc)
    assert out.canvas["ops"] == [("COLOR", 16, 12, 34, 56)]
    assert out[0].ops == [("FILL", 17), ("RECT", (1, 1), 20, 20)]


def test_grid_sources_match_whole_locators():
    vc = ("VCARD", [(records.VCARD[0]["GRID"], records.grid_int("FN31"))])
    keep = ("GRID", *records.grid_pack("FN42"))
    ops = [vc, keep, *(("GRID", *records.grid_pack(g)) for g in ("FN31", "FN42ab", "EM12"))]
    doc = card(F.Chunk("r", ops=ops), F.Chunk("D", ops=[("TEXT", (1, 10), "Grid EM12")]))
    doc.msg = {"loc": {"grid": "FN42ab"}}
    assert trim(doc)[0].ops == [vc, keep]


SAMPLES = sorted((Path(__file__).resolve().parents[2] / "samples").rglob("*.sbrd"))


@pytest.mark.parametrize("path", SAMPLES, ids=lambda p: p.name)
def test_sample_trim(path, rust_core):
    original = path.read_bytes()
    doc = F.decode(original, policy="reject")
    # The shipped frames use the shorter of raw and zstd.
    assert F.encode(doc, compress="robust") == original
    out = F.encode(doc, compress="robust", trim=True)
    assert len(out) <= len(original)
    statuses = []
    trimmed = F.decode(out, policy="reject", report=statuses)
    assert not trimmed.undecodable
    assert all(status == "ok" for _, status in statuses)

    # The Rust authoring writer emits raw frames. Compare its entire wire
    # output for every sample against the same framing option in Python.
    decode, encode = rust_core
    rust = decode(original)
    assert not rust.get("reject")
    rust_bytes = encode(rust, trim=True)
    assert rust_bytes == F.encode(doc, trim=True)
    if not any(ch.cmode for ch in doc):
        assert rust_bytes == out

    before = pixels(doc)
    if before is None:
        pytest.skip("original sample has no renderable canvas")
    assert pixels(trimmed) == before
