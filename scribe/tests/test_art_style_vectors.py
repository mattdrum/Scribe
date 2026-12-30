"""ADR 0055 references as authored, saved and resolved by the v1 receiver."""
import json
from pathlib import Path

import pytest

from scribe import format as F
from scribe import slots, tplref


VECTORS = Path(__file__).resolve().parents[2] / "spec/library/art-style-vectors.json"


@pytest.mark.parametrize("case", json.loads(VECTORS.read_text()), ids=lambda case: case["name"])
def test_art_style_vector(case):
    spec = case["spec"]
    switches = [tuple(pair) for pair in spec["switches"]]
    ref = tplref.TplRef(**{**spec, "switches": switches})
    payload = tplref.encode_new(ref)
    assert payload.hex() == case["tplref_hex"]
    assert len(payload) == case["tplref_bytes"]
    assert payload[0] == (0x78 if switches else 0x58)

    portrait = ref.style % 2 == 1
    assert case["view"].endswith("-P" if portrait else "-L")
    w, h = (408, 640) if portrait else (640, 408)
    doc = F.Doc([F.Chunk("H", w=w, h=h), tplref.chunk(ref)])
    file_bytes = F.encode(doc, file=True)
    assert len(file_bytes) == case["sbrd_bytes"]
    received = F.decode(file_bytes)
    assert received.form == "file"
    assert F.compute_caps(received, advisory=True) & F.PROFILE_BITS["tplref"]
    assert not (received.caps & F.PROFILE_BITS["anim"])
    assert [chunk.type for chunk in received] == ["H", "x"]
    assert received[1].ext_id == 67
    assert received[1].data == payload

    decoded = tplref.decode(received[1].data)
    expected_slots = {key: slots.norm(key, value) for key, value in spec["slots"].items()}
    assert decoded == tplref.TplRef(ref.template, lib_version=2, style=ref.style,
                                    switches=switches, slots=expected_slots)
    assert tplref.encode_new(decoded) == payload

    expected = case["v1_fallback"]
    pack = tplref.get_pack()
    alias, theme, _, notice = pack.resolve(decoded, library_version=1)
    assert (alias, theme) == (expected["alias"], expected["theme"])
    assert expected["notice_substring"] in notice
    if alias is None:
        rows = tplref.extra_fields(decoded)
        assert len(rows) == len(expected_slots)
        assert {row["id"]: row["value"] for row in rows} == {
            slots.KEYED_NAMES[key]["id"]: slots.display(key, value)
            for key, value in expected_slots.items()
        }
    else:
        template, fields = pack.expand(decoded, (alias, theme, None, notice))
        assert (template.type, fields.type) == ("T", "F")
    assert tplref.encode(decoded) == payload
    assert F.encode(received, file=True) == file_bytes
