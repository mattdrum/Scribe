import hashlib
import json
from pathlib import Path

import pytest
from scribe import forms, keyed_slots
from scribe.format import R, decode

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "conformance/freeze/forms.json").read_bytes())


def test_form_slot_ics213_published_body():
    root = Path(__file__).resolve().parents[2]
    original = decode((root / "samples/gallery/ics213_form/ics213_form.sbrd").read_bytes())
    chunk, = (c for c in original if c.type == "x" and c.ext_id == 68)
    assert len(chunk.data) == 158
    assert hashlib.sha256(chunk.data).hexdigest() == "92bc1b03da81ec44f768d66a1c75bce078ea3917c273b56e402d2503147a1177"
    embedded = keyed_slots.encode([keyed_slots.Field(141, 2, chunk.data)])
    assert len(embedded) == 163
    assert hashlib.sha256(embedded).hexdigest() == "daf975fee6bece38a95a9dc321b10d56acb6658c0406323fd7d88aed07326d79"
    field, = keyed_slots.decode(R(embedded))
    assert field.value == chunk.data


def entries(r):
    values = {}
    last = 0
    for _ in range(r.u()):
        key, typ = r.u(), r.u8()
        if key <= last:
            raise ValueError("out-of-order field")
        last = key
        values[key] = (typ, r.raw(r.u()))
    return values


@pytest.mark.parametrize("v", VECTORS, ids=lambda v: v["name"])
def test_form_vector(v):
    body = bytes.fromhex(v["body_hex"])
    chunk = R(bytes.fromhex(v["ext68_payload_hex"]))
    assert chunk.u() == 68 and chunk.raw(chunk.end - chunk.p) == body
    slots = R(bytes.fromhex(v["slot141_and_sibling_hex"]))
    assert keyed_slots.decode(slots) == [keyed_slots.Field(141, 2, body), keyed_slots.Field(19, 0, 5)]
    assert slots.p == slots.end
    r = R(body)
    revision = r.u8()
    if revision == 1:
        assert forms.decode(body).values == {"message": "W1AW"}
        return
    if revision != 2:
        assert v["name"] == "unknown_revision"
        return
    flags = r.u8()
    if flags & 1:
        assert r.u() in (4, 256) and r.u() == 2
        assert len(r.raw(32)) == 32
    form_id, edition = r.u(), r.u()
    assert form_id > 0 and edition > 0
    if flags & 2:
        assert r.u8() == 2
    if v["name"] in ("crossing_length", "duplicate_field"):
        with pytest.raises((ValueError, IndexError)):
            entries(r)
        return
    fields = entries(r)
    assert r.p == r.end
    if 7 in fields:
        assert fields[7] == (1, b"W1AW")
    if v["name"] == "unknown_column":
        table = R(fields[6][1])
        assert table.u() == 2
        assert entries(table) == {1: (1, b"CT"), 70: (200, bytes.fromhex("ffee"))}
        assert entries(table) == {1: (1, b"CT")}
        assert table.p == table.end


BINDINGS = json.loads((Path(__file__).resolve().parents[2] /
                       "conformance/freeze/form-dictionary-bindings.json").read_bytes())


@pytest.mark.parametrize("case", BINDINGS["cases"], ids=lambda c: c["name"])
def test_core_dictionary_binding(case):
    body = bytes.fromhex(case["body_hex"])
    assert bytes.fromhex(case["ext68_payload_hex"]) == b"\x44" + body
    slot, sibling = keyed_slots.decode(R(bytes.fromhex(case["slot141_and_sibling_hex"])))
    assert slot == keyed_slots.Field(141, 2, body) and sibling == keyed_slots.Field(19, 0, 5)
    if body[0] == 1:
        existing = next(v for v in VECTORS if v["name"] == "v1_ics213")
        assert body.hex() == existing["body_hex"]
        assert forms.decode(body).values == {"message": "W1AW"}
        root = Path(__file__).resolve().parents[2]
        dictionary = json.loads((root / "spec/forms/forms-v1.json").read_bytes())
        form_id, field_id = 1, 7
    else:
        r = R(body)
        assert (r.u8(), r.u8(), r.u(), r.u()) == (2, 1, 4, 2)
        pin = r.raw(32)
        form_id, edition = r.u(), r.u()
        values = entries(r)
        assert r.p == r.end and (form_id, edition, values) == (1, 2, {7: (1, b"W1AW")})
        field_id, = values
        raw = BINDINGS["dictionary_files"][case["installed"]].encode()
        dictionary = json.loads(raw)
        assert (dictionary["id"], dictionary["version"]) == (4, 2)
        if hashlib.sha256(raw).digest() != pin:
            assert (case["expected"], case["label"]) == ("rejected", None)
            return
    form, = (f for f in dictionary["forms"] if f["id"] == form_id)
    field, = (f for f in form["fields"] if f["id"] == field_id)
    assert (case["expected"], case["label"]) == ("accepted", field["label"])
