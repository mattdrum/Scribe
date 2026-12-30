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


def expected_art(ref, path):
    doc = F.decode((LIBRARY / path).read_bytes())
    field_map = json.loads((LIBRARY / path.parent / "field-map.json").read_bytes())
    values = {k: slots.display(k, v) for k, v in ref.slots.items()}
    for field, starter in (("park", "park_ref"), ("summit", "summit_ref"), ("power", "power_w"),
                           ("rig", "rig_text"), ("ant", "ant_text")):
        if starter in values:
            values.setdefault(field, values[starter])
    for f in field_map["views"][path.stem]:
        ops = doc[f["chunk_index"]].ops
        i = f["op_index"]
        ops[i] = (*ops[i][:-1], render_template(f["template"], values))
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


def test_keyed_display_values_and_forwarding():
    from scribe import keyed_slots as wire
    # Deliberately plain keyed with an unfamiliar field. Keep this spelling
    # when forwarding even when a writer could encode the known slots smaller.
    fields = [wire.Field(97, 0, 50), wire.Field(2000, 2, b"opaque")]
    raw = bytes([0x58, 2, 0xd7, 1, 32]) + wire.encode(fields)
    ref = tplref.decode(raw)
    starter = next(row["value"] for row in tplref.extra_fields(ref) if row["id"] == 97)
    drawing, _ = art_styles.expand(ref, F.ReceiveFuel())
    assert any(op[-1] == starter + " W" for op in text_ops(drawing))
    assert tplref.encode(ref) == raw


def test_receive_limit():
    ref = tplref.TplRef(40, style=32, lib_version=2)
    with pytest.raises(F.ReceiveWorkLimit):
        art_styles.expand(ref, F.ReceiveFuel(32))


if __name__ == "__main__":
    # cargo test compares every positioned TEXT with this reference receiver.
    for raw, path in input_cases():
        drawing, _ = art_styles.expand(tplref.decode(bytes.fromhex(raw)), F.ReceiveFuel())
        print(json.dumps([raw, str(path), text_ops(drawing)]))
