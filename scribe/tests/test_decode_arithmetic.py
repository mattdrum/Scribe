"""Benign scalar helper cases and valid table round-trip; no malformed documents."""
from pathlib import Path

import pytest

from scribe import format as F
from scribe.builder import Builder


def test_shared_signed_arithmetic_boundaries():
    vectors = Path(__file__).resolve().parents[2] / "conformance/security/decode-arithmetic.tsv"
    for row in vectors.read_text().splitlines():
        if row.startswith("#"):
            continue
        op, a, b, want = row.split("\t")
        a, b = int(a), int(b)
        value = a + b if op == "add" else a * b
        if want == "out-of-range":
            with pytest.raises(F.DecodeArithmeticLimit):
                F._checked_i64(value)
        else:
            assert F._checked_i64(value) == int(want)


def test_schematic_grid_and_timeline_millisecond_bounds():
    from scribe.render import _timeline_ms
    from scribe.schematic.schem import _grid_add

    assert _grid_add((1 << 63) - 2, 1) == (1 << 63) - 1
    with pytest.raises(ValueError, match="coordinate out of range"):
        _grid_add((1 << 63) - 1, 1)
    last = ((1 << 53) - 1) // 10
    assert _timeline_ms(125) == 1250
    assert _timeline_ms(last) == last * 10
    assert _timeline_ms(last + 1) is None


def test_table_budget_counts_rows_columns_cells_and_does_not_reset():
    left = [13]
    F._charge_table_work(left, 2, 3)
    assert left == [2]
    with pytest.raises(F.DecodeTableLimit, match="rows require"):
        F._charge_table_work(left, 0, 2)
    assert left == [2]
    F._charge_table_work(left, 2, 0)
    assert left == [0]
    with pytest.raises(F.DecodeTableLimit, match="exceeds"):
        F._charge_table_work(left, (1 << 64) - 1, 2)
    with pytest.raises(F.DecodeTableLimit):
        F._charge_table_work(left, 1, 1)
    assert left == [0]


def test_valid_table_preserves_text_and_field_references():
    card = Builder(100, 100)
    card.table(1, 2, (12, 20), 8, (("label", ("F", 3)), ("plain", "")))
    doc = F.decode(F.encode(card.build()))
    table = next(op for chunk in doc for op in chunk.ops if op[0] == "TABLE")
    assert table[2] == (1, [12, 20], 8, [["label", ("F", 3)], ["plain", ""]])


def test_bounded_table_admission_wire_fixtures_keep_independent_sibling():
    import json

    vectors = Path(__file__).resolve().parents[2] / "conformance/security/table-admission.json"
    for row in json.loads(vectors.read_text()):
        doc = F.decode(bytes.fromhex(row["wire_hex"]), policy="reject")
        assert [c.type for c in doc] == ["H", "D"], row["name"]
        assert doc[1].pass_ == 1
        assert doc[1].ops == [("NOP",)]
        assert len(doc.undecodable) == 1
        kind, reason = doc.undecodable[0]
        assert kind == "D" and reason.endswith(row["notice"]), row["name"]


def test_valid_schematic_and_timeline_decode_without_rewriting_the_body():
    from scribe.schematic import schem_op
    from scribe.schematic.schem import Schematic

    scene = Schematic(step=6)
    scene.add("resistor", 1, 2)
    schematic = schem_op(scene)
    ceiling = ((1 << 53) - 1) // 10
    ops = [schematic, ("TIMELINE", ceiling, 12, 0)]
    card = Builder(100, 100)
    card.cur.ops.extend(ops)
    raw = F.encode(card.build(), compress=None)
    doc = F.decode(raw)
    assert doc[1].ops == ops
    assert not doc.undecodable
    assert F.encode(doc, compress=None) == raw


@pytest.mark.parametrize(("affected", "notice"), [
    (F.Chunk("D", pass_=0, ops=[("SCHEM", b"")]), "invalid schematic body: read past end"),
    (F.Chunk("A", ops=[("TIMELINE", ((1 << 53) - 1) // 10 + 1, 12, 0)]),
     "decoded arithmetic is outside supported bounds"),
])
def test_schematic_and_timeline_admission_keep_independent_sibling(affected, notice):
    # Tiny, CRC-framed inputs: an absent schematic body or a typed timing bound.
    chunks = F.Doc()
    chunks.extend([
        F.Chunk("H", w=8, h=8, bg=2),
        affected,
        F.Chunk("D", pass_=1, ops=[("NOP",)]),
    ])
    decoded = F.decode(F.encode(chunks, compress=None), policy="reject")
    assert [c.type for c in decoded] == ["H", "D"]
    assert decoded[1].pass_ == 1 and decoded[1].ops == [("NOP",)]
    assert len(decoded.undecodable) == 1
    assert decoded.undecodable[0][0] == affected.type
    assert decoded.undecodable[0][1].endswith(notice)
