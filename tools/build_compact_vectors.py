"""Generate compact-block known answers and the older keyed reader's visible fields."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import compact_slots as compact, keyed_slots as wire, slots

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if OUT.read_text() != vectors():
            sys.exit("Regenerate compact vectors with tools/build_compact_vectors.py")
    else:
        OUT.write_text(vectors())
