"""Shared template grid boundaries; invalid scalars never alias a valid grid."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scribe"))
from scribe.format import R, W
from scribe.slots import _dec_value, grid_to_int

rows = json.loads(Path(__file__).with_name("template-grid.json").read_text())
for row in rows:
    wire = W()
    wire.u(row["code"])
    if row["grid"] is None:
        try:
            _dec_value(R(wire.b), "grid")
        except ValueError:
            continue
        raise AssertionError(f"out-of-domain template grid accepted: {row['code']}")
    assert _dec_value(R(wire.b), "grid") == row["grid"], row
    assert grid_to_int(row["grid"]) == row["code"], row
print(f"Python template grid boundary vectors: {len(rows)} passed.")
