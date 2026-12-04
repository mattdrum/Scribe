"""Generate compact-block known answers and the older keyed reader's visible fields."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import compact_slots as compact, keyed_slots as wire, slots, tplref

OUT = ROOT / "spec/library/compact-vectors.json"


def vectors():
    data = {"call": "N0CALL", "name": "Renée", "qth": "Riverbend radio club", "date": "2026-12-03",
            "utc": "1432", "rst_s": "59", "message": "Thanks for the radio contact"}
    base = compact.read_fields(slots.encode_slots(data))
    future = wire.Field(512, 3, wire.TypedValue(128, 1, b"future"))
    tail = slots.encode_field(slots.KEYED_NAMES["power_w"], 5)
    cases = {
        "compact_presence_and_text": base,
        "compact_unknown_then_known": [*base, future, tail],
        "compact_duplicate_last_wins": [*base, slots.encode_field(slots.KEYED_NAMES["name"], "Alex")],
        "compact_sparse_keep_key": [tail],
        "compact_custom_enum": [*base, slots.encode_field(slots.KEYED_NAMES["mode"], "Experimental")],
    }
    out = []
    for name, fields in cases.items():
        packed = compact.pack(fields)
        assert compact.unpack(packed) == fields
        visible, unknown = slots.decode_slots(compact.R(packed))
        out.append(dict(name=name, ordinary=wire.encode(fields).hex(), compact=packed.hex(),
                        keyed_reader_slots=visible, keyed_reader_unknown=unknown))
    return json.dumps(out, indent=2, ensure_ascii=False) + "\n"


def short_vectors():
    radio = "Riverbend radio club"
    row = dict(call="N0CALL", utc="1432", band="Test band", mode="Essai été", rst_s="59", rst_r="59")
    examples = [
        ("pass_utc_only", {"pass_utc": "0000"}, "short"),
        ("single_message", {"message": radio}, "short"),
        ("plain_wins_tie", {"power_w": 5}, "plain"),
        ("group_wins_tie", {"name": radio, "qth": radio, "grid": "FM18"}, "group"),
        ("custom_mode", {"mode": "Field test"}, "short"),
        ("qso_custom_labels", {"qsos": [row]}, "short"),
        ("extended_slot", {"net_type": "Riverbend drill"}, "plain"),
    ]
    out = []
    for name, values, expected in examples:
        fields = compact.read_fields(slots.encode_slots(values))
        forms = compact.candidates(fields)
        selected = min(forms, key=lambda form: len(forms[form]))
        assert selected == expected, name
        payload = tplref.encode(tplref.TplRef(5, slots=values))
        assert payload == bytes([8, 5]) + forms[selected]
        out.append(dict(name=name, template=5, slots=values, selected=selected,
                        candidates={key: block.hex() for key, block in forms.items()},
                        payload_hex=payload.hex()))
    return json.dumps(out, indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for path, contents in [(OUT, vectors()), (OUT.with_name("short-tag-vectors.json"), short_vectors())]:
        if check:
            if path.read_text() != contents:
                sys.exit(f"Regenerate {path.name} with tools/build_compact_vectors.py")
        else:
            path.write_text(contents)
