"""Emit the primitive keyed-slot conformance vectors from the reference encoder."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe.keyed_slots import Field, TypedValue, encode
from scribe import slots

OUTPUT = ROOT / "spec/library/keyed-wire-vectors.json"


def vectors():
    # A known uint field after each unfamiliar field proves the reader stayed in sync.
    tail = Field(19, 0, 5)
    cases = [
        ("unknown_slot_skip_wc0", Field(201, 0, 300)),
        ("unknown_slot_skip_wc1", Field(202, 1, -15)),
        ("unknown_slot_skip_wc2", Field(203, 2, b"Riverbend")),
        ("unknown_slot_skip_wc3", Field(512, 3, TypedValue(128, 0, b"\x00\xff"))),
    ]
    examples = {
        "custom_enum_value": ("net_type", "Riverbend drill"),
        "utf8_multibyte_string": ("name", "Renée"),
    }
    for name, (slot, text) in examples.items():
        cases.append((name, slots.encode_field(slots.KEYED_NAMES[slot], text)))
    out = []
    for name, field in cases:
        values = []
        for f in (field, tail):
            value = f.value
            if isinstance(value, bytes):
                value = value.hex()
            elif isinstance(value, TypedValue):
                value = dict(type_id=value.type_id, version=value.version, hex=value.payload.hex())
            values.append(dict(slot_id=f.slot_id, wire_class=f.wire_class, value=value))
        case = dict(name=name, fields=values, slots_hex=encode([field, tail]).hex())
        if name in examples:
            slot, text = examples[name]
            case["slots"] = {slot: text, "power_w": 5}
            # The semantic vector uses canonical ID order, as do the public card encoders.
            case["fields"].sort(key=lambda item: item["slot_id"])
            case["slots_hex"] = slots.encode_slots(case["slots"]).hex()
        out.append(case)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.dumps(vectors(), indent=2) + "\n"
    if args.check:
        if data != OUTPUT.read_text():
            sys.exit("Keyed wire vectors are stale. Run tools/build_keyed_vectors.py.")
    else:
        OUTPUT.write_text(data)
