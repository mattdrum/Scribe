"""End-to-end ADR 0055 receiver checks and TEXT oracle for the Rust tests."""
import hashlib
import json
import re
from pathlib import Path

import pytest
from PIL import ImageChops

from scribe import art_styles, format as F, keyed_slots, slots, tplref
from scribe.art_template import render_template
from scribe.render import Interpreter, render_png, surface_to_pil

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


@pytest.mark.parametrize("extra,expected_range", [
    ({}, (26, 28)),
    (dict(their_call="W1AW", name="DEMO STATION", band="20 m"), (39, 41)),
])
def test_filled_alternate_tplref_size(extra, expected_range):
    values = dict(call="K2XYZ", grid="FN31PR", freq="14.250", mode="SSB", **extra)
    sizes = []
    for style in CATALOG["styles"]:
        for view in style["views"]:
            if view["art_variant"] != 1:
                continue
            switches = [(13, 1)] if view["animated"] else []
            ref = tplref.TplRef(view["template_id"], style=view["style_id"], lib_version=2,
                                switches=switches, slots=values)
            default = tplref.encode_new(ref)
            ref.switches = [*switches, (14, 1)]
            wire = tplref.encode_new(ref)
            assert len(wire) - len(default) == (2 if switches else 3)
            assert tplref.encode(tplref.decode(wire)) == wire
            sizes.append(len(wire))
    assert (min(sizes), max(sizes)) == expected_range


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
    assert count == 2 * 680


@pytest.mark.parametrize("view", next(s["views"] for s in CATALOG["styles"]
                                     if s["slug"] == "sstv-station-info"),
                         ids=lambda view: view["name"])
def test_sstv_station_info_panel(view):
    path = Path(view["path"])
    field_map = json.loads((LIBRARY / path.parent / "field-map.json").read_bytes())
    ant_field = next(f for f in field_map["views"][path.stem] if "ant" in f["slots"])
    bundled = F.decode((LIBRARY / path).read_bytes())
    ant_position = bundled[ant_field["chunk_index"]].ops[ant_field["op_index"]][1]
    switches = [(13, 1)] if view["animated"] else []
    time = 3.85 if view["animated"] else 0  # After the SSTV scan reveals the panel.
    values = dict(call="K2XYZ", their_call="W1AW", freq="14.250", band="20 m",
                  grid="FN31pr", name="DEMO STATION")

    for antenna in ("", "Dipole"):
        ref = tplref.TplRef(view["template_id"], style=view["style_id"], lib_version=2,
                            switches=switches, slots=dict(values, ant_text=antenna))
        ref = tplref.decode(tplref.encode_new(ref))
        doc, _ = art_styles.expand(ref, F.ReceiveFuel())
        texts = text_ops(doc)
        assert [op[-1] for op in texts if op[1] == ant_position] == (
            [antenna] if antenna else [])
        assert any(op[-1] == "20 m" for op in texts)
        qth = next(op for op in texts if op[-1] == "FN31pr · DEMO STATION")
        picture = surface_to_pil(render_png(doc, t=time)).convert("RGB")
        # Isolate the rendered QTH ink to measure its clearance from the panel edge.
        next(chunk.ops for chunk in doc if qth in chunk.ops).remove(qth)
        without_qth = surface_to_pil(render_png(doc, t=time)).convert("RGB")
        bounds = ImageChops.difference(picture, without_qth).getbbox()
        panel_right = 622 if view["orientation"] == "landscape" else 392
        assert bounds is not None and panel_right - bounds[2] >= 15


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
    (96, [(14, 1)], "july-fourth/cq-L-alt.sbrd"),
    (96, [(13, 1), (14, 1), (400, 1)], "july-fourth/cq-L-twilight-animated.sbrd"),
    (72, [(13, 1), (14, 1)], "field-day-ops/cq-L-alt-animated.sbrd"),
])
def test_variant_resolution(style, switches, path):
    ref = tplref.TplRef(40, style=style, lib_version=2, switches=switches)
    doc, _ = art_styles.expand(ref, F.ReceiveFuel())
    assert F.encode(doc) == F.encode(expected_art(ref, Path(path)))


def test_missing_variant_files_try_remaining_catalog_entries(tmp_path, monkeypatch):
    slug = Path("july-fourth")
    files = [slug / (name + ".sbrd") for name in ("cq-L-twilight-animated", "cq-L-animated", "cq-L-alt", "cq-L")]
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
@pytest.mark.parametrize("companions", [{}, {"name": "DEMO STATION"}, {"qth": "Salem"}, {"name": "DEMO STATION", "qth": "Salem"}])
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
    if style == 72 and "name" not in companions and "qth" in companions:
        expected.append("Salem")
    assert [row["value"] for row in info["extra_fields"]] == expected
    for value in ["14.250", "20m", "FN31pr", "K2XYZ", "SSB", *companions.values()]:
        assert any(value in line for line in drawn) == (value not in expected)


def test_field_day_portrait_lite_forward(tmp_path, monkeypatch):
    monkeypatch.setattr(art_styles, "LIBRARY", tmp_path)
    # The complete 48-byte Field Day CQ reference, including its original CRCs.
    wire = bytes.fromhex("89534352420d0a1a01000148059803800500875a781843580228490406054b32"
                         "58595a10c999ed0220012ca4d9089962")
    received = F.decode(wire)
    info = {}
    # Compare text and positions with the same template hand-filled, allowing
    # the receiver to paint its separate default-style notice.
    drawn = []
    original = Interpreter.text

    def capture(self, st, x, y, s, *args, **kwargs):
        if s in {"K2XYZ", "20m", "SSB", "FN31pr"}:
            drawn.append((x, y, s))
        return original(self, st, x, y, s, *args, **kwargs)

    monkeypatch.setattr(Interpreter, "text", capture)
    render_png(received, info=info)
    actual = drawn.copy()
    drawn.clear()
    pack = tplref.get_pack()
    t, f = pack.expand(tplref.TplRef(6))
    f.values = ["K2XYZ", "", "", "", "", "", "73 and best wishes", "", "", "20m", "SSB", "FN31pr"]
    render_png(F.Doc([received[0], t, f]))
    assert len(actual) == 4
    assert actual == drawn
    assert info["extra_fields"] == [dict(id=11, label="Frequency MHz", value="14.250")]
    assert F.encode(received, file=True) == wire


@pytest.mark.parametrize("radio,band", [
    ({"freq": "14.250"}, "20m"), ({"freq": "14.250", "band": "40m"}, "40 m"),
    ({"freq": "14.350"}, "20m"), ({"freq": "14.3501"}, ""), ({}, ""),
])
def test_lite_qso_fields(radio, band):
    ref = tplref.TplRef(40, lib_version=2, style=73, slots=dict(date="2026-12-29", utc="0000", **radio))
    raw = tplref.encode(ref)
    received = tplref.decode(raw)
    placed = set()
    _, fields = tplref.get_pack().expand(received, placed=placed)
    assert fields.values[7:10] == ["2026-12-29", "0000", band]
    assert [r["value"] for r in tplref.extra_fields(received, placed)] == (
        [radio["freq"]] if "freq" in radio else [])
    assert tplref.encode(received) == raw


@pytest.mark.parametrize("template,version,style", [(27, 1, 4), (6, None, None)])
def test_ordinary_minimal_portrait_display(template, version, style):
    ref = tplref.TplRef(template, lib_version=version, style=style,
                        slots=dict(call="K2XYZ", grid="FN31PR", freq="14.250", mode="SSB"))
    info = {}
    pack = tplref.get_pack()
    t, f = pack.expand(tplref.TplRef(6))
    f.values = ["K2XYZ", "", "", "", "", "", "73 and best wishes", "", "", "", "SSB", ""]
    actual = render_png(F.Doc([tplref.chunk(ref)]), info=info)
    expected = render_png(F.Doc([t, f]))
    assert bytes(actual.get_data()) == bytes(expected.get_data())
    assert [row["id"] for row in info["extra_fields"]] == [11]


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


@pytest.mark.parametrize("template,style,slot,payload,label", [
    (46, 64, 62, b"\x00\x04US\x00", "PARK US-0000"),
    (46, 64, 62, b"\x01\x01", "PARK #1-00000"),
    (51, 66, 70, b"\x00\xed\x04\x00", "SUMMIT 0/XX-000"),
    (46, 64, 62, b"\x00\x04US", None),
    (51, 66, 70, b"\x00\xed\x04\x00\x00", None),
])
def test_typed_art_references(template, style, slot, payload, label):
    raw = bytes([0x58, 2, template, style]) + keyed_slots.encode([keyed_slots.Field(slot, 2, payload)])
    ref = tplref.decode(raw)
    drawing, placed = art_styles.expand(ref, F.ReceiveFuel())
    extras = tplref.extra_fields(ref, placed)
    if label:
        assert label in [op[-1] for op in text_ops(drawing)]
        assert extras == []
    else:
        assert [(r["id"], r["value"]) for r in extras] == [(slot, payload.hex())]
    assert tplref.encode(ref) == raw


@pytest.mark.parametrize("value,label", [(1, "QRP · CW"), (0, "CW")])
def test_sota_station_qrp(value, label):
    fields = [keyed_slots.Field(8, 0, 2), keyed_slots.Field(101, 0, value)]
    raw = bytes([0x58, 2, 0xd7, 1, 66]) + keyed_slots.encode(fields)
    ref = tplref.decode(raw)
    drawing, placed = art_styles.expand(ref, F.ReceiveFuel())
    lines = [op[-1] for op in text_ops(drawing)]
    assert label in lines
    assert all("1 · CW" not in line and "0 · CW" not in line for line in lines)
    assert tplref.extra_fields(ref, placed) == []
    assert tplref.encode(ref) == raw


def test_fallback_to_readable_alias():
    fields = [keyed_slots.Field(97, 2, b"\0"), keyed_slots.Field(19, 0, 5)]
    ref = tplref.decode(bytes([0x58, 2, 0xd7, 1, 32]) + keyed_slots.encode(fields))
    drawing, placed = art_styles.expand(ref, F.ReceiveFuel())
    assert "5 W" in [op[-1] for op in text_ops(drawing)]
    assert [r["id"] for r in tplref.extra_fields(ref, placed)] == [97]


@pytest.mark.parametrize("card_page", [0, 1])
@pytest.mark.parametrize("hidden", [False, True])
def test_reference_paints_only_its_page_and_layer(card_page, hidden):
    ref = tplref.TplRef(40, style=72, lib_version=2, slots={"call": "K2XYZ"})
    header, *art = expected_art(ref, Path("field-day-ops/cq-L.sbrd"))
    canvas = F.Chunk("H", w=header.w, h=header.h, bg=2,
                     ops=[("COLOR", 240, 255, 0, 0), ("LAYER", 0, int(hidden), "Art")])
    marker = F.Chunk("D", pass_=1, ops=[("FILL", 241), ("STROKE", 0), ("RECT", (20, 20), 50, 50)])
    prefix = [canvas, marker, F.Chunk("G", page=card_page, title="Art")]
    # Express the embedded paper explicitly as a pass-0 rectangle. Header
    # resources and symbols remain usable after switching away from the card.
    resources = F.Chunk("H", w=header.w, h=header.h, ops=header.ops)
    paper = F.Chunk("D", ops=[("FILL", header.bg), ("STROKE", 0), ("RECT", (0, 0), header.w, header.h)])
    suffix = [F.Chunk("G", page=1 - card_page),
              F.Chunk("D", pass_=1, ops=[("FILL", 17), ("STROKE", 0), ("RECT", (80, 20), 50, 50),
                                         ("USE", 1, (170, 50), 16)])]

    def picture(chunks, page):
        wire = F.encode(F.Doc(chunks), file=True)
        received = F.decode(wire)
        image = surface_to_pil(render_png(received, page=page))
        assert F.encode(received, file=True) == wire
        return image

    for page in (0, 1):
        actual = picture(prefix + [tplref.chunk(ref)] + suffix, page)
        explicit = picture(prefix + [resources, paper, *art] + suffix, page)
        assert actual.tobytes() == explicit.tobytes()
        if page != card_page:
            assert actual.getpixel((100, 40)) == (29, 127, 210)
        if page == 0 and (card_page == 1 or hidden):
            assert actual.getpixel((40, 40)) == (255, 0, 0)
        if page == card_page and not hidden:
            assert actual.tobytes() != picture(prefix, page).tobytes()


@pytest.mark.parametrize("card_page,hidden", [(1, False), (0, True), (0, False)])
def test_fallback_paints_only_its_page_and_layer(tmp_path, monkeypatch, card_page, hidden):
    monkeypatch.setattr(art_styles, "LIBRARY", tmp_path)
    ref = tplref.TplRef(40, style=72, lib_version=2)
    doc = F.Doc([F.Chunk("H", w=640, h=400, bg=2,
                         ops=[("COLOR", 240, 255, 0, 0), ("LAYER", 0, int(hidden), "Art")]),
                 F.Chunk("D", pass_=1, ops=[("FILL", 241), ("STROKE", 0), ("RECT", (20, 20), 50, 50)]),
                 F.Chunk("G", page=card_page, title="Art"), tplref.chunk(ref)])
    info = {}
    image = surface_to_pil(render_png(F.decode(F.encode(doc, file=True)), page=0, info=info))
    assert "Shown with the default style." in info["warnings"]
    if card_page == 1 or hidden:
        assert image.size == (640, 400)
        assert image.getpixel((40, 40)) == (255, 0, 0)
    else:
        assert image.getpixel((40, 40)) != (255, 0, 0)


@pytest.mark.parametrize("t", [0.0, 0.75, 1.5])
def test_bundled_animation_tracks_follow_document_order(t):
    ref = tplref.TplRef(40, style=72, lib_version=2, switches=[(13, 1)])
    art = expected_art(ref, Path("field-day-ops/cq-L-animated.sbrd"))
    canvas = F.Chunk("H", w=art[0].w, h=art[0].h)
    outer = F.Chunk("A", ops=[("TRACK", 311, 0, 0, [(0, 90), (400, 90)])])

    def frame(chunks):
        wire = F.encode(F.Doc([canvas, *chunks]), file=True)
        received = F.decode(wire)
        info = {}
        pixels = bytes(render_png(received, scale=0.5, t=t, info=info).get_data())
        assert not info["notices"]
        assert F.encode(received, file=True) == wire
        return pixels

    outer_first = frame([outer, *art])
    outer_last = frame([*art, outer])
    assert outer_first != outer_last
    assert frame([outer, tplref.chunk(ref)]) == outer_first
    assert frame([tplref.chunk(ref), outer]) == outer_last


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


def test_art_switch_defaults_are_omitted_only_on_fresh_cards():
    ref = tplref.TplRef(40, style=72, lib_version=2)
    omitted = tplref.encode(ref)
    assert omitted.hex() == "5802284800"
    for switches in ([(13, 0)], [(14, 0)], [(13, 0), (14, 0)]):
        ref.switches = switches
        assert tplref.encode(ref) == omitted
    ref.lib_version = 1
    assert tplref.encode(ref).hex() == "78012848020d000e0000"
    ref.lib_version = 2
    ref.switches = [(13, 1), (6, 0), (14, 1)]
    assert tplref.encode(ref).hex() == "78022848030d0106000e0100"
    ref.switches = [(13, 0), (14, 1)]
    assert tplref.encode(ref).hex() == "78022848010e0100"

    raw = bytes.fromhex("78022848020d000e0000")
    received = tplref.decode(raw)
    assert tplref.encode_new(received) == omitted
    assert tplref.encode(received) == raw


@pytest.mark.parametrize("key", [13, 14])
@pytest.mark.parametrize("first,last", [(0, 1), (1, 0), (1, 1)])
def test_repeated_art_switches(key, first, last):
    # Exercise repeated palette switches alongside the animation switch.
    prefix = [(13, 1)] if key == 14 else []
    ref = tplref.TplRef(40, style=96, lib_version=2, switches=prefix + [(key, first), (key, last)])
    encoded = tplref.decode(tplref.encode_new(ref))
    assert encoded.switches == prefix + ([(key, last)] if last else [])
    assert art_styles.expand(encoded, F.ReceiveFuel()) == art_styles.expand(ref, F.ReceiveFuel())

    raw = bytes([0x78, 2, 40, 96, len(ref.switches)]) + b"".join(bytes(pair) for pair in ref.switches) + b"\0"
    assert tplref.encode(tplref.decode(raw)) == raw
