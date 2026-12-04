"""Check valid nested-body length transitions against the Python decoder."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scribe"))
from scribe import format as fmt

rows = json.loads(Path(__file__).with_name("nested-width.json").read_text())
for row in rows:
    doc = fmt.decode(bytes.fromhex(row["wire_hex"]))
    repeat, suffix = doc[1].ops
    assert repeat == ("REPEAT", 1, 0, 0, 0, [("NOP",)] * row["inner_ops"]), row["name"]
    assert suffix == ("RECT", (1, 1), 2, 2), row["name"]
print(f"Python nested length vectors: {len(rows)} passed.")
