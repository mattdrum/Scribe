"""Check ADR 0015 known answers without enabling a proposed core opcode."""
import json
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import format as F

V = json.loads((ROOT / "spec/vectors/cdiv/proposed.json").read_text())


def test_cdiv_header_vectors():
    for row in V["headers"]:
        raw = bytes.fromhex(row["payload_hex"])
        r = F.R(raw)
        assert [r.u(), r.u()] == row["canvas"] and r.u() == row["bg"]
        if row["divisor"] > 1:
            assert r.u8() == 5 and r.u() == row["divisor"]
        assert not r.more()
        if "point" in row:
            assert [v / row["divisor"] for v in row["point"]] == row["grid_point"]
    stream = bytes.fromhex(V["historical_stream_hex"])
    doc = F.decode(stream)
    assert F.chunk_payload(doc[0]).hex() == V["headers"][0]["payload_hex"]
    assert F.encode(doc, file=False) == stream


def test_cdiv_measures_and_limits():
    for row in V["measures"]:
        def ops(key):
            data = bytes.fromhex(row[key])
            return F.decode_ops(F.R(data), len(data))
        assert [(op, n / row["divisor"]) for op, n in ops("draw_ops_hex")] == ops("equivalent_n1_ops_hex")
    for row in V["invalid"]:
        r = F.R(bytes.fromhex(row["payload_hex"]))
        for _ in range(3 if row["chunk"] == "H" else 1):
            r.u()
        assert r.u8() == 5
        assert not 1 <= r.u() <= 256 or row["chunk"] == "D"
    for row in V["limits"]:
        assert row["canvas"][0] * row["divisor"] == row["extent_x"]
