"""End-to-end ADR 0055 receiver checks and TEXT oracle for the Rust tests."""
import hashlib
import json
import re
from pathlib import Path

import pytest

from scribe import art_styles, format as F, keyed_slots, slots, tplref
from scribe.art_template import render_template
from scribe.render import Interpreter, render_png

LIBRARY = art_styles.LIBRARY
CATALOG = json.loads((LIBRARY / "catalog-v1.json").read_bytes())
VECTORS = json.loads((LIBRARY.parent / "art-style-vectors.json").read_bytes())
ALTERNATE = dict(call="N0CALL/P", their_call="K1ABC", grid="EM76ab", name="RIVERBEND LAB",
                 park_ref="US-9999", summit_ref="W4X/XX-999", rig_text="Field rig",
                 ant_text="Loop", power_w=50, freq="7.074", band="40 m", mode="CW",
                 date="2026-11-28", utc="1432", rst_s="599", rst_r="579",
                 greeting="73", message=" A / B & {call} ")
DEMO = re.compile(r"K2XYZ|W1AW|FN31PR|DEMO STATION|US-0000|W0X/XX-000", re.I)


def input_cases():
    for vector in VECTORS:
        path = Path(vector["style_slug"]) / Path(vector["full_art_path"]).name
        yield vector["tplref_hex"], path
    for style in CATALOG["styles"]:
        for view in style["views"]:
            switches = [(13, 1)] if view["animated"] else []
            if view["art_variant"]:
                switches.append((14, 1))
            for values in (ALTERNATE, {}):
                ref = tplref.TplRef(view["template_id"], style=view["style_id"], lib_version=2,
                                    switches=switches, slots=values)
                yield tplref.encode_new(ref).hex(), Path(view["path"])


def text_ops(doc):
    return [op for chunk in doc for op in chunk.ops if op[0] == "TEXT"]


def expected_art(ref, path, edits=None):
    doc = F.decode((LIBRARY / path).read_bytes())
    field_map = json.loads((LIBRARY / path.parent / "field-map.json").read_bytes())
    values = {k: slots.display(k, v) for k, v in ref.slots.items()}
    for field, starter in (("park", "park_ref"), ("summit", "summit_ref"), ("power", "power_w"),
                           ("rig", "rig_text"), ("ant", "ant_text")):
        if starter in values:
            values.setdefault(field, values[starter])
    for f in sorted(field_map["views"][path.stem], key=lambda f: (f["chunk_index"], f["op_index"]), reverse=True):
        ci, i = f["chunk_index"], f["op_index"]
        ops = doc[ci].ops
        assert ops[i][0] == "TEXT" and ops[i][-1] == f["demo_text"]
        text = render_template(f["template"], values)
        op = (*ops[i][:-1], text) if text else None
        if edits is not None:
            edits.append((ci, i, op))
        if op is None:
            del ops[i]
        else:
            ops[i] = op
    return doc


def test_every_view():
    count = 0
    for raw, path in list(input_cases())[len(VECTORS):]:
        ref = tplref.decode(bytes.fromhex(raw))
        doc, _ = art_styles.expand(ref, F.ReceiveFuel())
        assert F.encode(doc) == F.encode(expected_art(ref, path)), path
        text = " ".join(op[-1] for op in text_ops(doc))
        assert not DEMO.search(text), path
        if ref.slots:
            assert "N0CALL/P" in text, path
        count += 1
    assert count == 2 * 439


@pytest.mark.parametrize("case", VECTORS, ids=lambda c: c["name"])
def test_render_and_forward(case):
    raw = bytes.fromhex(case["tplref_hex"])
    ref = tplref.decode(raw)
    path = Path(case["style_slug"]) / Path(case["full_art_path"]).name
    expected = expected_art(ref, path)
    received = F.decode(F.encode(F.Doc([F.Chunk("H", w=expected[0].w, h=expected[0].h),
                                        tplref.chunk(ref)]), file=True))
    info = {}
    picture = render_png(received, scale=0.5, t=0.75, info=info)
    assert not info["notices"]
    assert bytes(picture.get_data()) == bytes(render_png(expected, scale=0.5, t=0.75).get_data())
    forwarded = F.decode(F.encode(received, file=True))
    assert forwarded[1].data == raw == tplref.encode(ref)


@pytest.mark.parametrize("style,switches,path", [
    (32, [(13, 1), (14, 1)], "01/cq-L.sbrd"),
    (96, [(14, 1)], "july-fourth/cq-L.sbrd"),
    (96, [(13, 1), (14, 1), (400, 1)], "july-fourth/cq-L-twilight-animated.sbrd"),
    (72, [(13, 1), (14, 1)], "field-day-ops/cq-L-animated.sbrd"),
])
def test_variant_resolution(style, switches, path):
    ref = tplref.TplRef(40, style=style, lib_version=2, switches=switches)
    doc, _ = art_styles.expand(ref, F.ReceiveFuel())
    assert F.encode(doc) == F.encode(expected_art(ref, Path(path)))


def test_missing_variant_files_try_remaining_catalog_entries(tmp_path, monkeypatch):
    slug = Path("july-fourth")
    files = [slug / (name + ".sbrd") for name in ("cq-L-twilight-animated", "cq-L-animated", "cq-L")]
    (tmp_path / slug).mkdir()
    for path in [Path("catalog-v1.json"), slug / "field-map.json", *files]:
        (tmp_path / path).write_bytes((LIBRARY / path).read_bytes())
    monkeypatch.setattr(art_styles, "LIBRARY", tmp_path)
    ref = tplref.TplRef(40, style=96, lib_version=2, switches=[(13, 1), (14, 1)])
    for path in files:
        doc, _ = art_styles.expand(ref, F.ReceiveFuel())
        assert F.encode(doc) == F.encode(expected_art(ref, path))
        # A corrupt first choice must reject art even with healthy alternatives.
        (tmp_path / path).write_bytes(bytes((LIBRARY / path).stat().st_size))
        assert art_styles.expand(ref, F.ReceiveFuel()) is None
        (tmp_path / path).unlink()
    assert art_styles.expand(ref, F.ReceiveFuel()) is None


@pytest.mark.parametrize("style,template,alias", [(32, 27, 1), (111, 27, 2), (32, 46, 5), (111, 215, 6)])
def test_lite_draws_starter(tmp_path, monkeypatch, style, template, alias):
    monkeypatch.setattr(art_styles, "LIBRARY", tmp_path)
    ref = tplref.TplRef(template, style=style, lib_version=2, slots={"call": "N0CALL"})
    pack = tplref.get_pack()
    assert pack.resolve(ref)[0] == alias
    actual = []
    original = pack.expand

    def capture(ref, resolved, **kwargs):
        t, f = original(ref, resolved, **kwargs)
        actual.append((t.tid, f.values))
        return t, f

    monkeypatch.setattr(pack, "expand", capture)
    render_png(F.Doc([tplref.chunk(ref)]), scale=0.5)
    t, f = original(tplref.TplRef(alias, slots=ref.slots))
    assert actual == [(t.tid, f.values)]


@pytest.mark.parametrize("style", [72, 73])
@pytest.mark.parametrize("companions", [{}, {"name": "Sam"}, {"qth": "Salem"}, {"name": "Sam", "qth": "Salem"}])
def test_lite_preserves_unplaced_slots_in_received_order(tmp_path, monkeypatch, style, companions):
    monkeypatch.setattr(art_styles, "LIBRARY", tmp_path)
    drawn = []
    original = Interpreter.text

    def capture(self, st, x, y, s, *args, **kwargs):
        drawn.append(s)
        return original(self, st, x, y, s, *args, **kwargs)

    monkeypatch.setattr(Interpreter, "text", capture)
    values = dict(freq="14.250", grid="FN31PR", call="K2XYZ", mode="SSB", **companions)
    fields = [slots.encode_field(slots.KEYED_NAMES[k], v) for k, v in values.items()]
    raw = bytes([0x58, 2, 40, style]) + keyed_slots.encode(fields)
    info = {}
    render_png(F.Doc([tplref.chunk(tplref.decode(raw))]), scale=0.5, info=info)
    expected = ["14.250"]
    if "name" not in companions and not (style == 73 and "qth" in companions):
        expected.append("FN31pr")
        if "qth" in companions:
            expected.append("Salem")
    assert [row["value"] for row in info["extra_fields"]] == expected
    for value in ["14.250", "FN31pr", "K2XYZ", "SSB", *companions.values()]:
        assert any(value in line for line in drawn) == (value not in expected)


@pytest.mark.parametrize("damage", ["asset", "digest", "map", "demo_text"])
def test_corrupt_view_requires_fallback(tmp_path, monkeypatch, damage):
    style = json.loads((LIBRARY / "catalog-v1.json").read_bytes())["styles"][0]
    view = next(v for v in style["views"] if v["name"] == "cq-L")
    (tmp_path / style["slug"]).mkdir()
    asset = (LIBRARY / view["path"]).read_bytes()
    (tmp_path / view["path"]).write_bytes(asset[:-1] if damage == "asset" else asset)
    if damage == "digest":
        view["sha256"] = "00" * 32
    record = style["field_map"]
    field_map = (LIBRARY / record["path"]).read_bytes()
    if damage == "demo_text":
        data = json.loads(field_map)
        data["views"]["cq-L"][-1]["demo_text"] = "mismatch"
        field_map = json.dumps(data).encode()
        record.update(bytes=len(field_map), sha256=hashlib.sha256(field_map).hexdigest())
    (tmp_path / record["path"]).write_bytes(b"{}" if damage == "map" else field_map)
    (tmp_path / "catalog-v1.json").write_text(json.dumps(dict(lib_version=2, styles=[style])))
    monkeypatch.setattr(art_styles, "LIBRARY", tmp_path)
    ref = tplref.TplRef(40, style=32, lib_version=2)
    assert art_styles.expand(ref, F.ReceiveFuel()) is None


@pytest.mark.parametrize("value,label", [(50, "5 W"), (55, "5.5 W")])
def test_keyed_display_values_and_forwarding(value, label):
    # The preferred power value is placed. Preserve the unused alias, previous
    # value, other station's power, and unfamiliar field in receive order.
    fields = [keyed_slots.Field(19, 0, 9), keyed_slots.Field(97, 0, 1),
              keyed_slots.Field(97, 0, value), keyed_slots.Field(122, 0, 55),
              keyed_slots.Field(2000, 2, b"opaque")]
    raw = bytes([0x58, 2, 0xd7, 1, 32]) + keyed_slots.encode(fields)
    ref = tplref.decode(raw)
    drawing, placed = art_styles.expand(ref, F.ReceiveFuel())
    assert label in [op[-1] for op in text_ops(drawing)]
    assert [(r["id"], r["value"]) for r in tplref.extra_fields(ref, placed)] == [
        (19, "9"), (97, "0.1"), (122, "5.5"), (2000, "opaque")]
    assert tplref.encode(ref) == raw


@pytest.mark.parametrize("payload,label", [(b"\0\0", "0.00000, 0.00000"), (b"\x01\x04", "-0.00001, 0.00002"),
                                          (b"\0", None), (b"\0\0\0", None), (b"\xff" * 10, None)])
def test_maritime_position(payload, label):
    raw = bytes([0x58, 2, 51, 76]) + keyed_slots.encode([keyed_slots.Field(50, 2, payload)])
    ref = tplref.decode(raw)
    drawing, placed = art_styles.expand(ref, F.ReceiveFuel())
    lines = [op[-1] for op in text_ops(drawing)]
    rows = tplref.extra_fields(ref, placed)
    assert all("\0" not in line and line for line in lines)
    if label:
        assert f"{label} · /MM" in lines
        assert rows == []
    else:
        assert not any("/MM" in line for line in lines)
        assert [(r["id"], r["value"]) for r in rows] == [(50, payload.hex())]
    assert tplref.encode(ref) == raw


def test_fallback_to_readable_alias():
    fields = [keyed_slots.Field(97, 2, b"\0"), keyed_slots.Field(19, 0, 5)]
    ref = tplref.decode(bytes([0x58, 2, 0xd7, 1, 32]) + keyed_slots.encode(fields))
    drawing, placed = art_styles.expand(ref, F.ReceiveFuel())
    assert "5 W" in [op[-1] for op in text_ops(drawing)]
    assert [r["id"] for r in tplref.extra_fields(ref, placed)] == [97]


@pytest.mark.parametrize("hidden", [False, True])
def test_reference_on_second_page(hidden):
    ref = tplref.TplRef(40, style=72, lib_version=2, slots={"call": "K2XYZ"})
    art = expected_art(ref, Path("field-day-ops/cq-L.sbrd"))
    layer_ops = [("LAYER", c.pass_, 1, "hidden") for c in art if c.type == "D"] if hidden else []
    prefix = [F.Chunk("H", w=art[0].w, h=art[0].h, ops=layer_ops), F.Chunk("G", page=1, title="Art")]
    pages = []
    for page in (0, 1):
        def pixels(chunks):
            return bytes(render_png(F.Doc(prefix + chunks), page=page, scale=0.5).get_data())
        pages.append(pixels([tplref.chunk(ref)]))
        assert pages[-1] == pixels(list(art))
    assert (pages[0] == pages[1]) == hidden


def test_receive_limit():
    ref = tplref.TplRef(40, style=32, lib_version=2)
    with pytest.raises(F.ReceiveWorkLimit):
        art_styles.expand(ref, F.ReceiveFuel(32))


if __name__ == "__main__":
    # cargo test compares every positioned TEXT with this reference receiver.
    for raw, path in input_cases():
        edits = []
        expected_art(tplref.decode(bytes.fromhex(raw)), path, edits)
        print(json.dumps([raw, str(path), edits]))
