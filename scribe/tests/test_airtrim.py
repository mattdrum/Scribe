from pathlib import Path

import pytest

from scribe import format as F, records, render, tplref
from scribe.airtrim import encode_for_air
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
    vc = ("VCARD", [(records.VCARD[0]["GRID"], records.grid_int("FN"))])
    keep = ("GRID", *records.grid_pack("FN31pr00"))
    ops = [vc, keep, *(("GRID", *records.grid_pack(g)) for g in ("FN", "FN31", "FN31pr"))]
    doc = card(F.Chunk("r", ops=ops), F.Chunk("D", ops=[("TEXT", (4, 30), "Grid FN31pr")]), w=256, h=60)
    doc.msg = {"loc": {"grid": "FN31"}}
    assert trim(doc)[0].ops == [vc, keep]


def checked_trim(doc, rust_core):
    decode, encode = rust_core
    before = F.encode(doc)
    # Compare both writers on the same received header, including its caps.
    received = F.decode(before, policy="reject")
    out = F.encode(received, trim=True)
    assert F.encode(received) == before
    assert len(out) <= len(before)
    assert encode(decode(before), trim=True) == out
    trimmed = F.decode(out, policy="reject")
    assert not trimmed.undecodable
    assert F.encode(trimmed, trim=True) == encode(decode(out), trim=True) == out
    assert pixels(trimmed) == pixels(received)
    compressed = F.encode(received, trim=True, compress="robust")
    assert len(compressed) <= len(F.encode(received, compress="robust"))
    assert F.encode(F.decode(compressed), trim=True, compress="robust") == compressed
    return trimmed


def use(sid):
    return ("USE", sid, (0, 0), 16)


def test_pattern_symbol_dependencies(rust_core):
    # A tile calls a chain of symbols, ending in a gradient whose stop stays pinned.
    syms = [("SYMDEF", i, [use(i + 1)]) for i in range(10)]
    syms += [("SYMDEF", 10, [("FILL", 21), ("RECT", (0, 0), 4, 4)]),
             ("SYMDEF", 11, [("XOP", 99, b"opaque")])]
    doc = card(F.Chunk("S", ops=syms), F.Chunk("D", ops=[("FILL", 20), ("RECT", (1, 1), 28, 28)]))
    doc.canvas["ops"] = [
        ("COLOR", 16, 1, 2, 3), ("COLOR", 17, 4, 5, 6), ("COLOR", 18, 100, 80, 60),
        ("PATTERN", 19, 4, 4, [("WIDTH", 2), ("REPEAT", 1, 0, 0, 0, [use(0)])]),
        ("LINGRAD", 20, 0, 0, 4, 4, [(0, 19), (255, 19)]),
        ("PATTERN", 21, 4, 4, [("XOP", 99, b"opaque")])]
    got = checked_trim(doc, rust_core)
    assert [(op[0], op[1]) for op in got.canvas["ops"]] == [("COLOR", 18), ("PATTERN", 16), ("LINGRAD", 17)]
    assert got.canvas["ops"][1][-1] == [("REPEAT", 1, 0, 0, 0, [use(0)])]
    assert got[0].ops[10][2][0] == ("FILL", 18)
    assert got[1].ops[0] == ("FILL", 17)


@pytest.mark.parametrize("opaque", ["symbol", "pattern", "drawing", "external"])
def test_reachable_opaque_consumer_keeps_palette(rust_core, opaque):
    barrier = ("XOP", 99, bytes([18]))
    body = [barrier] if opaque == "symbol" else [("RECT", (0, 0), 8, 8)]
    tile = [barrier] if opaque == "pattern" else [use(2)]
    draw = [("FILL", 19), ("RECT", (0, 0), 16, 16)]
    if opaque == "drawing":
        draw.append(barrier)
    if opaque == "external":
        draw.append(use(128))
    doc = card(F.Chunk("S", ops=[("SYMDEF", 2, body)]), F.Chunk("D", ops=draw))
    doc.canvas["ops"] = [("COLOR", 16, 20, 40, 60), ("COLOR", 17, 60, 40, 20), ("PATTERN", 18, 8, 8, tile)]
    got = checked_trim(doc, rust_core)
    assert got.canvas["ops"] == doc.canvas["ops"]


def test_cyclic_dependencies_terminate(rust_core):
    doc = card(F.Chunk("S", ops=[("SYMDEF", 1, [("STROKE", 18), use(2)]),
                                 ("SYMDEF", 2, [use(1)])]), F.Chunk("D", ops=[use(1)]))
    doc.canvas["ops"] = [("COLOR", 16, 1, 2, 3), ("HATCH", 17, 0, 4, 2, 19, 0),
                         ("HATCH", 18, 0, 4, 2, 18, 0)]
    assert checked_trim(doc, rust_core).canvas["ops"] == doc.canvas["ops"][1:]


def test_repeat_admission_keeps_original_body(rust_core):
    body = [("WIDTH", 2)] * 50 + [("RECT", (1, 1), 10, 10)]
    doc = card(F.Chunk("D", ops=[("REPEAT", 100000, 0, 0, 0, body)]))
    assert checked_trim(doc, rust_core)[0].ops == doc[0].ops


def test_inline_assignments_and_uninstantiated_siblings(rust_core):
    dormant = ("SYMDEF", 2, [("FILL", 17), ("FILL", 19)])
    live = ("SYMDEF", 1, [("FILL", 19), ("RECT", (0, 0), 8, 8)])
    ops = [use(1), ("COLOR", 17, 3, 2, 1), ("FILL", 18), ("RECT", (10, 0), 8, 8)]
    doc = card(F.Chunk("S", ops=[dormant, live]), F.Chunk("D", ops=ops))
    doc.canvas["ops"] = [("COLOR", 16, 1, 1, 1), ("COLOR", 17, 2, 2, 2), ("COLOR", 18, 3, 3, 3)]
    got = checked_trim(doc, rust_core)
    assert got.canvas["ops"] == [("COLOR", 17, 2, 2, 2), ("COLOR", 16, 3, 3, 3)]
    assert got[1].ops == ops
    assert got[0].ops[0] == ("SYMDEF", 2, [("FILL", 17)])


def test_nested_scopes_and_wire_pen(rust_core):
    # Symbol entry has no known width; each repeat iteration inherits its caller's width.
    symbol = [("WIDTH", 2), ("WIDTH", 2), ("LINE", (4, 6))]
    repeat = [("WIDTH", 6), ("PUSH",), ("WIDTH", 8), ("POP",), ("WIDTH", 6), use(1),
              ("WIDTH", 6), ("WIDTH", 8), ("LINE", (4, 6))]
    ops = [("WIDTH", 6), ("PUSH",), ("WIDTH", 4), ("POP",),
           ("REPEAT", 2, 6, 0, 0, repeat), ("WIDTH", 6),
           ("XOP", 99, b""), ("WIDTH", 6), ("WIDTH", 6),
           ("SHIFT", 1), ("PUSH",), ("SHIFT", 0), ("POP",), ("SHIFT", 1), ("POLYLINE", [(6, 8)]),
           ("REPEAT", 1, 0, 0, 0, [("SHIFT", 1), ("POLYLINE", [(6, 8)])])]
    got = checked_trim(card(F.Chunk("S", ops=[("SYMDEF", 1, symbol)]), F.Chunk("D", ops=ops)), rust_core)
    assert got[0].ops[0][2] == [symbol[0], symbol[2]]
    assert got[1].ops[4][-1] == [repeat[i] for i in (1, 2, 3, 5, 7, 8)]
    assert got[1].ops[5:] == [ops[6], ops[7], *ops[9:]]


@pytest.mark.parametrize("case,visible", [
    ("visible", True), ("hidden-layer", False), ("unused", False), ("later-definition", False),
    ("zero-repeat", False), ("zero-scale", False), ("alpha", False), ("transparent", False),
    ("outside", False), ("covered", False), ("clipped", False), ("opaque", False),
    ("repeat", True), ("frame", True), ("same-ink", False), ("white-ink", False),
])
def test_grids_in_instantiated_art(rust_core, case, visible):
    short = ("GRID", *records.grid_pack("FN31"))
    full = ("GRID", *records.grid_pack("FN31pr"))
    syms = F.Chunk("S", ops=[("SYMDEF", 1, [("TEXT", (3, 24), "FN31pr")]),
                             ("SYMDEF", 2, [use(1)])])
    count = {"zero-repeat": 0, "repeat": 2}.get(case, 1)
    draw = [("REPEAT", count, 0, 0, 0,
             [("USE", 2, (0, 100 if case == "outside" else 0), 0 if case == "zero-scale" else 16)])]
    if case == "unused":
        draw.clear()
    if case == "covered":
        draw.extend([("FILL", 1), ("RECT", (0, 0), 170, 48)])
    if case == "frame":
        draw = [("RECT", (0, 0), 179, 49), *draw, ("RECT", (150, 3), 20, 20)]
    if case == "white-ink":
        draw.insert(0, ("TCOLOR", 2))
    if case in ("alpha", "transparent", "clipped", "opaque"):
        draw.insert(0, {"alpha": ("ALPHA", 0), "transparent": ("TCOLOR", 17),
                        "clipped": ("CLIPRECT", (0, 0), 1, 1), "opaque": ("XOP", 99, b"")}[case])
    art = F.Chunk("D", pass_=int(case == "hidden-layer"), ops=draw)
    chunks = [art, syms] if case == "later-definition" else [syms, art]
    doc = card(F.Chunk("r", ops=[short, full]), *chunks, w=180, h=50)
    if case == "same-ink":
        doc.canvas["bg"] = 1
    doc.canvas["ops"] = [("LAYER", 1, 1, ""), ("COLORA", 16, 0, 0, 0, 0)]
    assert checked_trim(doc, rust_core)[0].ops == ([short] if visible else [short, full])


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


@pytest.mark.parametrize("sender", [None, "K2XYZ", "W1AW"])
@pytest.mark.parametrize("location", [None, "FN31pr", "FN31"])
def test_air_contact_matches_only_present_header_values(sender, location):
    fields = records.kv(records.VCARD, CALL="k2xyz", GRID=records.grid_int("FN31pr"),
                        NOTE="local", FN="Operator")
    doc = card(F.Chunk("r", ops=[("META", [(7, "private")]), ("VCARD", fields)]),
               F.Chunk("D", ops=[("REPEAT", 2, 0, 0, 0,
                                 [("TEXT", (1, 10), "Subject"), ("META", [(7, "nested")])])]))
    doc.msg = {"subject": "  sUbJeCt ", "message": "Keep"}
    if sender:
        doc.msg["from"] = sender
    if location:
        doc.msg["loc"] = {"grid": location}
    wire = F.encode(doc)
    got = F.decode(encode_for_air(wire))
    expected = records.kv(records.VCARD, CALL=None if sender == "K2XYZ" else "k2xyz",
                          GRID=None if location == "FN31pr" else records.grid_int("FN31pr"), FN="Operator")
    assert got[0].ops == [("VCARD", expected)]
    assert got[1].ops[0][-1] == [("TEXT", (1, 10), "Subject")]
    assert got.msg == {key: value for key, value in doc.msg.items() if key != "subject"}


@pytest.mark.parametrize("record", [("HASH", 1, 0, bytes(32)), ("SIG", 1, "K2XYZ", bytes(32), bytes(64))])
def test_signed_air_keeps_supplied_framing(record):
    doc = card(F.Chunk("r", ops=[("META", [(7, "private" * 64)]), record]))
    doc.msg = {"subject": "Carried"}
    wire = F.encode(doc, file=True, compress="robust")
    assert encode_for_air(wire) == wire


def test_required_cleanup_can_produce_a_larger_air_snapshot():
    doc = card(F.Chunk("r", ops=[("VCARD", records.kv(records.VCARD, NOTE="private"))]),
               F.Chunk("D", ops=[("MOVE", (1, 10))] * 128))
    doc.msg = {"subject": "Not drawn"}
    receipt = F.encode(doc, compress="robust")
    air = encode_for_air(receipt)
    assert len(air) > len(receipt)
    got = F.decode(air)
    assert not hasattr(got, "msg")
    assert [ch.type for ch in got] == ["D"]
    assert got[0].ops == doc[1].ops


def test_air_cleanup_preserves_bound_template_fields_and_drawn_subject():
    template = F.Chunk("T", tid=1, w=32, h=32, ops=[
        ("META", [(7, "local")]), ("TEXT", (1, 10), "Field report")])
    fill = F.Chunk("F", tid=1, tcrc=F.template_crc(template))
    doc = card(template, fill)
    doc.msg = {"subject": " FIELD   report "}
    got = F.decode(encode_for_air(F.encode(doc)))
    assert not hasattr(got, "msg")
    assert got[0].ops == [("TEXT", (1, 10), "Field report")]
    assert got[1].tcrc == got[0].received_tcrc
