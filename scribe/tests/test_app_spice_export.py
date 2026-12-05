"""The report's fictional RC-filter topology, not just a byte round trip."""
from decimal import Decimal
import json
from pathlib import Path
import re

from scribe import decode
from scribe.schematic.schem import decode as decode_schematic
from scribe.schematic.spice import export

FIXTURES = Path(__file__).resolve().parents[2] / "conformance/app-completeness/spice.json"


def test_spice_semantics_reference():
    scales = {"": 0, "k": 3, "n": -9}
    for row in json.loads(FIXTURES.read_text()):
        if row["rows"] is None:
            continue  # The browser intentionally doesn't infer nets from wire geometry.
        doc = decode(bytes.fromhex(row["hex"]))
        payload, = [op[1] for c in doc for op in (c.ops or []) if op[0] == "SCHEM"]
        netlist = export(decode_schematic(payload))
        parts = [line.split() for line in netlist.splitlines() if line[0] not in "*."]
        assert len(parts) == len(row["rows"])
        for (ref, a, b, literal), (expected_ref, expected_a, expected_b, value) in zip(parts, row["rows"]):
            assert (ref, a) == (expected_ref, expected_a)
            assert b == expected_b if expected_b is not None else b.startswith("NC_")
            number, scale, _ = re.fullmatch(r"(\d+)([kn]?)(F?)", literal).groups()
            assert Decimal(number).scaleb(scales[scale]) == Decimal(str(value))
