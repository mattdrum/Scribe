"""Receiver compatibility and wire conformance for ADR 0013."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import keyed_slots as wire, slots, tplref
from scribe.format import R, Chunk, Doc, decode, encode


def test_keyed_wire_vectors():
    cases = json.loads((ROOT / "spec/library/keyed-wire-vectors.json").read_text())
    for case in cases:
        fields = []
        for f in case["fields"]:
            value = f["value"]
            if f["wire_class"] == 2:
                value = bytes.fromhex(value)
            elif f["wire_class"] == 3:
                value = wire.TypedValue(value["type_id"], value["version"], bytes.fromhex(value["hex"]))
            fields.append(wire.Field(f["slot_id"], f["wire_class"], value))
        expected = bytes.fromhex(case["slots_hex"])
        assert wire.encode(fields) == expected, case["name"]
        r = R(expected)
        assert wire.decode(r) == fields, case["name"]
        assert not r.more()


@pytest.mark.parametrize("case", json.loads((ROOT / "spec/library/family-fallback-vectors.json").read_text()),
                         ids=lambda case: case["name"])
def test_frozen_family_fallback(case):
    pack = tplref.get_pack()
    raw = bytes.fromhex(case["hex"])
    ref = tplref.decode(raw)
    assert ref.slots == {"power_w": 5}
    assert tplref.encode(ref) == raw
    alias, theme, title, notice = pack.resolve(ref)
    if case["template"] is None:
        assert (alias, theme, title) == (None, 2, "Extra fields")
    else:
        direct = tplref.TplRef(case["template"], style=case.get("style"), slots=ref.slots)
        assert (alias, theme, title) == pack.resolve(direct)[:3]
    assert "default layout" in notice


@pytest.mark.parametrize("case", json.loads((ROOT / "spec/library/receiver-fallback-vectors.json").read_text()),
                         ids=lambda case: case["name"])
def test_render_fallbacks_preserve_fields_and_original_wire(case):
    from scribe.render import render_png
    raw = bytes.fromhex(case["hex"])
    chunk = Chunk("x", ext_id=67, data=raw)
    source = encode(Doc([Chunk("H", w=640, h=408), chunk]))
    document = decode(source)
    ref = tplref.find(document)[0]
    assert tplref.encode(ref) == raw
    alias, theme, _, notice = tplref.get_pack().resolve(ref)
    assert (alias, theme) == (case["alias"], case["theme"])
    assert (case["note"] in notice) if case["note"] else notice is None
    info = {}
    render_png(document, info=info)
    assert [[r["id"], r["label"], r["value"]] for r in info["extra_fields"]] == case["extras"]
    assert encode(document) == source


@pytest.mark.parametrize("case", json.loads((ROOT / "spec/library/tplref-header-vectors.json").read_text()),
                         ids=lambda case: case["name"])
def test_keyed_headers(case):
    spec = dict(case["spec"])
    spec["switches"] = [tuple(pair) for pair in spec.get("switches", [])]
    spec["header_ext"] = [(key, bytes.fromhex(body)) for key, body in spec.get("header_ext", [])]
    expected = tplref.TplRef(**spec)
    raw = bytes.fromhex(case["hex"])
    assert tplref.decode(raw) == expected
    assert tplref.encode(expected) == raw


def test_version_zero_and_cached_image_boundaries():
    with pytest.raises(ValueError, match="version zero"):
        tplref.decode(bytes.fromhex("48001b00"))
    with pytest.raises(ValueError, match="version zero"):
        tplref.encode(tplref.TplRef(27, lib_version=0))
    for body in ("04", "040100010203040506", "0401000102030405060708"):
        raw = bytes.fromhex(body)
        with pytest.raises(ValueError):
            tplref.decode(bytes.fromhex("080101ae05") + bytes([len(raw)]) + raw)
    # An unknown algorithm is opaque within its field, even before a known slot.
    raw = bytes.fromhex("080102ae050304feaa4c05")
    ref = tplref.decode(raw)
    assert ref.unknown_slots == [171]
    assert ref.slots == {"power_w": 5}
    message = encode(Doc([Chunk("x", ext_id=67, data=raw)]))
    assert encode(decode(message)) == message


def test_alpha_alias_roundtrip():
    for alias in range(1, 27):
        # Historical literal alpha tstr for N0CALL. Independent of today's writer.
        payload = bytes([0, alias, 1, 1, 12]) + b"N0CALL"
        ref = tplref.decode(payload)
        assert ref.template == alias
        assert ref.slots == {"call": "N0CALL"}
        chunk = Chunk("x")
        chunk.ext_id = tplref.EXT_ID
        chunk.data = payload
        doc = Doc([chunk])
        message = encode(doc)
        assert tplref.find(decode(message))[0].slots == ref.slots
        assert encode(decode(message)) == message


def test_reply_keeps_opaque_slots_when_a_known_slot_changes():
    fields = [wire.Field(1, 2, b"W1AW"), wire.Field(201, 2, b"\xff"), wire.Field(1, 2, b"K2XYZ")]
    ref = tplref.decode(bytes((8, 1)) + wire.encode(fields))
    ref.slots["call"] = "W1QTH"
    edited = tplref.decode(tplref.encode(ref))
    assert edited.received_fields == (*fields[:2], wire.Field(1, 2, b"W1QTH"))


def test_slot_registry():
    registry = json.loads((ROOT / "spec/library/slot-registry-v1.json").read_text())
    types = {t["name"]: t for t in registry["types"]}
    assert sorted(t["id"] for t in types.values()) == list(range(1, 60))
    fields = registry["slots"]
    assert [f["id"] for f in fields] == list(range(1, 199))
    assert len({f["name"] for f in fields}) == len(fields)
    assert all(f["type"] in types for f in fields)
    for f in fields[:48]:
        assert (f["name"], f["type"]) == slots.SLOTS[f["id"]][:2]


@pytest.mark.parametrize("tool", ["inventory_tplref.py", "build_keyed_vectors.py"])
def test_migration_inputs_are_current(tool):
    args = ["--check"] if tool.startswith("build") else []
    subprocess.run([sys.executable, str(ROOT / "tools" / tool), *args], check=True)


def test_keyed_semantic_vectors():
    cases = json.loads((ROOT / "spec/library/keyed-wire-vectors.json").read_text())
    for case in cases:
        if "slots" in case:
            raw = bytes.fromhex(case["slots_hex"])
            assert slots.encode_slots(case["slots"]) == raw
            assert slots.decode_slots(R(raw)) == (case["slots"], [])
    for value, wc in [("training", 0), ("Riverbend drill", 3)]:
        field, = wire.decode(R(slots.encode_slots({"net_type": value})))
        assert field.wire_class == wc
    call = "N0CALL/P"
    field, = wire.decode(R(slots.encode_slots({"net_control": call})))
    assert field.value == call.encode("ascii")


def test_historical_stx1_string_is_read_only():
    # Alpha slot 23, tagged STX1 string for "Riverbend radio club".
    alpha = bytes.fromhex("00050117195b0c7a32136447841e257ec0")
    ref = tplref.decode(alpha)
    assert ref.slots == {"message": "Riverbend radio club"}
    keyed = tplref.encode(ref)
    assert keyed[0] & 8
    assert tplref.decode(keyed).slots == ref.slots


def test_compact_groups_preserve_unknowns_and_old_reader_boundaries():
    from scribe import compact_slots
    for case in json.loads((ROOT / "spec/library/compact-vectors.json").read_text()):
        fields = compact_slots.read_fields(bytes.fromhex(case["ordinary"]))
        packed = bytes.fromhex(case["compact"])
        assert compact_slots.pack(fields) == packed
        assert compact_slots.unpack(packed) == fields
        assert slots.decode_slots(R(packed)) == (case["keyed_reader_slots"], case["keyed_reader_unknown"])
    subprocess.run([sys.executable, str(ROOT / "tools/build_compact_vectors.py"), "--check"], check=True)


def test_short_tag_candidate_vectors():
    from scribe import compact_slots as compact
    for case in json.loads((ROOT / "spec/library/short-tag-vectors.json").read_text()):
        fields = compact.read_fields(slots.encode_slots(case["slots"]))
        expected = {name: bytes.fromhex(raw) for name, raw in case["candidates"].items()}
        assert compact.candidates(fields) == expected
        for candidate in expected.values():
            assert compact.decode_list(candidate) == fields
        payload = bytes.fromhex(case["payload_hex"])
        assert payload[2:] == expected[case["selected"]]
        assert tplref.encode(tplref.decode(payload)) == payload


@pytest.mark.parametrize(("n", "prefix"), [(0, "00"), (64, "40"), (65, "c100"),
                                            (112, "f000"), (113, "71"), (128, "8001")])
def test_keyed_count_borders_short_selectors(n, prefix):
    from scribe import compact_slots as compact
    fields = [wire.Field(201, 0, i) for i in range(n)]
    encoded = compact.smallest(fields)
    assert encoded.startswith(bytes.fromhex(prefix))
    assert compact.decode_list(encoded) == fields


@pytest.mark.parametrize("data", ["4100", "4131", "4130", "41300000", "41170661"])
def test_invalid_short_list(data):
    from scribe import compact_slots as compact
    with pytest.raises(ValueError):
        compact.decode_list(bytes.fromhex(data))


def test_card_budget_independent_of_document_text_setting(monkeypatch):
    from scribe import format
    ref = tplref.TplRef(5, slots={"message": "Riverbend radio club"})
    monkeypatch.setattr(format, "TEXT_CODING", False)
    assert tplref.encode(ref).hex() == "08054117195b0c7a32136447841e257ec0"
