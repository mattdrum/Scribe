"""Check template-grid text and the shared keyed slot vectors against the Python codec."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scribe"))
from scribe import slots, tplref

cases = json.loads(Path(__file__).with_name("template-grid.json").read_text())
for row in cases["wire"]:
    raw = bytes.fromhex("0801" + row["slots_hex"])
    if row["grid"] is None:
        try:
            tplref.decode(raw)
        except ValueError:
            continue
        raise AssertionError(f"out-of-domain template grid accepted: {row['code']}")
    grid = row.get("input", row["grid"])
    assert slots.grid_to_int(grid) == row["code"], row
    assert tplref.decode(raw).slots == {"grid": row["grid"]}, row
    assert tplref.encode(tplref.TplRef(1, slots={"grid": grid})) == raw, row

for text in cases["invalid_text"]:
    try:
        tplref.encode(tplref.TplRef(1, slots={"grid": text}))
    except ValueError:
        continue
    raise AssertionError(f"invalid grid text accepted: {text!r}")
print(f"Python template grids: {len(cases['wire'])} wire vectors and {len(cases['invalid_text'])} malformed inputs passed.")
