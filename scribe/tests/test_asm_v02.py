import pytest

from scribe import format as F
from scribe.asm import assemble, disassemble


@pytest.mark.parametrize("case", [
    "canvas-and-drawing", "message", "empty-message", "nocrc", "lite",
    "palette-only", "plain", "alpha",
])
def test_assembly_header_round_trip(case):
    doc = F.Doc()
    if case != "alpha":
        doc.grammar = 2
    if case in ("canvas-and-drawing", "palette-only", "alpha"):
        doc.append(F.Chunk("H", w=40, h=30, bg=2, ops=[("COLOR", 0, 18, 52, 86)]))
    if case in ("canvas-and-drawing", "nocrc", "lite", "plain", "alpha"):
        doc.append(F.Chunk("D", ops=[("FILL", 1), ("RECT", (4, 5), 20, 10)]))
    if case == "canvas-and-drawing":
        doc.append(F.Chunk("D", pass_=2, ops=[("MOVE", (21, 31))]))
        doc.form = "file"
    if case == "message":
        doc.msg = {
            "to": [{"call": "W1AW"}, {"cq": None}],
            "from": "K2XYZ",
            "callsign": "K2XYZ",
            "subject": "Check-in; evening",
            "message": "Literal hex'aa' and trailing backslash\\",
            "loc": {"lat_e5": 4200000, "lon_e5": -7100000},
            "time": 123456,
            "priority": 2,
            "unknown": [{"tag": 10, "hex": "ab"}],
        }
        doc.libset = 0
        doc.libs = ((1, 1, b"\x12\x34"),)
    if case == "empty-message":
        doc.msg = {}
    if case == "nocrc":
        doc.nocrc = True
    if case == "lite":
        doc.lite = True

    original = F.encode(doc)
    assert assemble(disassemble(original)) == original
