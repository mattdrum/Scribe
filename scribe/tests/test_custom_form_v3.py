import json
from pathlib import Path

import pytest

from scribe import format as F, forms
from scribe.render import Interpreter
from scribe.svgio import SvgBackend, to_svg

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "spec/vectors/custom-form-v3.json").read_text())


@pytest.mark.parametrize("case", VECTORS["valid"], ids=lambda c: c["name"])
def test_wire(case):
    wire = bytes.fromhex(case["hex"])
    expected = case["form"]
    record = forms.CustomForm(expected["title"], expected["fields"])
    hashed = expected["schema_hash"] is not None
    assert forms.encode_custom(record, with_schema_hash=hashed) == wire
    record.schema_hash = expected["schema_hash"]
    assert forms.decode(wire) == record
    assert forms.chunk(record) == F.Chunk("x", ext_id=68, data=wire)
    if "schema_hex" in case:
        assert F.crc16(bytes.fromhex(case["schema_hex"])) == record.schema_hash


@pytest.mark.parametrize("case", VECTORS["invalid"], ids=lambda c: c["name"])
def test_malformed_record(case):
    wire = bytes.fromhex(case["hex"])
    with pytest.raises(ValueError):
        forms.decode(wire)
    assert forms.from_chunk(F.Chunk("x", ext_id=68, data=wire)) is None


def test_drawing_survives_skipped_form(monkeypatch):
    case = VECTORS["valid"][0]
    card = bytes.fromhex(case["stream_hex"])
    doc = F.decode(card, policy="reject")
    assert F.encode(doc) == card
    view = Interpreter(SvgBackend())
    view.run(doc)
    assert view.form_records == [forms.decode(bytes.fromhex(case["hex"]))]
    expected = to_svg(F.decode(bytes.fromhex(case["drawing_hex"])))
    assert 'width="23" height="15" fill="#0f7948"' in expected
    assert view.be.svg() == expected

    # A reader that does not recognize the revision skips the ancillary payload.
    monkeypatch.setattr(forms, "CUSTOM_VERSION", 4)
    older = Interpreter(SvgBackend())
    older.run(doc)
    assert not older.form_records
    assert 'x="8" y="120" width="23" height="15" fill="#0f7948"' in older.be.svg()


def test_hash_excludes_all_answers():
    case = VECTORS["valid"][1]
    rec = forms.decode(bytes.fromhex(case["hex"]))
    original = rec.schema_hash
    for f in rec.fields:
        f["value"] = {3: True, 5: []}.get(f["type"], "changed")
    assert forms.decode(forms.encode(rec)).schema_hash == original
    rec.fields[0]["role"] = 255
    assert forms.decode(forms.encode(rec)).schema_hash != original


def test_field_count_and_default_role():
    field = {"id": "", "label": "", "type": 3, "value": False}
    rec = forms.CustomForm("", [field] * 256)
    fields = forms.decode(forms.encode(rec)).fields
    assert fields == [dict(field, role=0)] * 256
    rec.fields.append(field)
    with pytest.raises(ValueError):
        forms.encode(rec)


def test_byte_limits():
    # Non-ASCII keeps these strings in raw UTF-8. The last label fills the record.
    choices = ["é" * 4096] * 7 + ["é" * 4080]
    field = dict(id="", label="", role=0, type=5, value=choices)
    rec = forms.CustomForm("", [field])
    wire = forms.encode(rec)
    assert len(wire) == 65_536
    assert forms.decode(wire) == rec
    choices[-1] += "x"
    with pytest.raises(ValueError):
        forms.encode(rec)
    with pytest.raises(ValueError):
        forms.decode(wire + b"\x00")

    for text in ("é" * 4096 + "x", " " * 8193):
        w = F.W()
        w.str(text)
        with pytest.raises(ValueError):
            forms.decode(b"\x03\x00" + w.b + b"\x00")
        with pytest.raises(ValueError):
            forms.encode(forms.CustomForm(text, []))


@pytest.mark.parametrize(("typ", "value", "role"), [
    (0, "", 0), (1, 0, 0), (3, 1, 0), (5, "One", 0),
    (5, ["One", False], 0), (6, "", 256), (2, "", -1),
])
def test_invalid_authored_field(typ, value, role):
    with pytest.raises(ValueError):
        forms.encode(forms.CustomForm("", [dict(id="", label="", type=typ, role=role, value=value)]))
