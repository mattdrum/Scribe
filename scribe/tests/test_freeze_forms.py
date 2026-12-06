import json
from pathlib import Path

import pytest
from scribe import forms, keyed_slots
from scribe.format import R

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "conformance/freeze/forms.json").read_bytes())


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
