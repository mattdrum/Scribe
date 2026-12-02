"""Normative test vectors: the checked-in bytes still decode as recorded."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe.asm import assemble, disassemble  # noqa: E402
from scribe.format import as_stream, decode  # noqa: E402
from scribe import records as RC  # noqa: E402

VECTORS = json.loads((ROOT / "spec" / "vectors" / "vectors.json").read_text())


@pytest.mark.parametrize("case", VECTORS, ids=lambda c: c["name"])
def test_vector(case):
    blob = bytes.fromhex(case["hex"])
    doc = decode(blob, policy="best-effort")
    assert [c.type for c in doc] == case["chunks"]
    assert list(doc.warnings) == case["warnings"]
    assert disassemble(blob) == case["asm"]
    if case["roundtrip"]:
        assert as_stream(assemble(case["asm"])) == as_stream(blob)


def test_signed_vector_verifies():
    case = next(c for c in VECTORS if c["name"] == "signed")
    assert RC.verify_stream(bytes.fromhex(case["hex"]), {}) == [("K4MBD", True)]


def test_grid_vector_is_em86():
    case = next(c for c in VECTORS if c["name"] == "grid_em86")
    doc = decode(bytes.fromhex(case["hex"]))
    op = next(op for c in doc if c.type == "r" for op in c.ops)
    assert op[0] == "GRID"
    assert RC.grid_unpack(op[1], op[2]) == "EM86"
