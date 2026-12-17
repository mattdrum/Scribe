import json
from pathlib import Path

import pytest

from scribe import airtrim, asm, format as F, lstyle, render, threadview

VECTORS = json.loads((Path(__file__).resolve().parents[2] /
                      "spec/vectors/lstyle_wire.json").read_text())


def encode_ops(ops):
    return bytes(F.encode_ops(ops, F.W(version=2)).b)


def decode_ops(raw, skipped=None):
    return F.decode_ops(F.R(raw), len(raw), version=2, skipped=skipped)


def card(rows, ops):
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    doc.canvas = dict(w=64, h=16, bg=2, ops=rows)
    return doc


def pixels(doc):
    surface = render.render_png(doc)
    return bytes(surface.get_data())


@pytest.mark.parametrize("case", VECTORS["wire"], ids=lambda c: c["name"])
def test_wire(case):
    ops = [tuple(op) for op in case["ops"]]
    raw = bytes.fromhex(case["hex"])
    assert encode_ops(ops) == raw
    assert decode_ops(raw) == ops
    data = F.encode(card([], ops))
    received = F.decode(data, policy="reject")
    assert received[0].ops == ops
    assert not received.warnings
    assert asm.assemble(asm.disassemble(data)) == F.encode(received) == data


@pytest.mark.parametrize("case", VECTORS["receive"], ids=lambda c: c["name"])
def test_receive(case):
    raw = bytes.fromhex(case["hex"])
    skipped = []
    ops = decode_ops(raw, skipped)
    assert ops == [tuple(op) for op in case["ops"]]
    assert skipped == case.get("skipped", [])
    assert encode_ops(ops) == bytes.fromhex(case["canonical_hex"])
    if ops and ops[0][0] == "SSTYLE":
        assert lstyle.resolve(16320, {1: ops[0][2]})[0]
    # Bare D chunk in a grammar-2 NOCRC stream, with no capability requirements.
    wire = b"\x12\x00" + F._frame("D", raw, with_crc=False)
    doc = F.decode(wire, policy="reject")
    assert not doc.undecodable
    assert doc[0].ops == ops
    if "notice" in case:
        assert doc.warnings == (case["notice"],)
    assert asm.assemble(asm.disassemble(wire)) == F.encode(doc)


def test_old_reader_skips_styles_and_draws_the_same_line(monkeypatch):
    case = VECTORS["old_reader"]
    wire = bytes.fromhex(case["hex"])
    plain = F.decode(bytes.fromhex(case["plain_hex"]))
    assert pixels(F.decode(wire)) != pixels(plain)  # current receiver draws the sine
    blank = F.decode(bytes.fromhex(case["plain_hex"]))
    blank[0].ops = []
    assert pixels(plain) != pixels(blank)
    monkeypatch.delitem(F.V02_NATIVE, 0xde)
    monkeypatch.delitem(F.V02_NATIVE, 0xdf)
    old = F.decode(wire, policy="reject")
    assert old.canvas["ops"] == []
    assert old[0].ops == plain[0].ops
    assert "0xde, 0xdf" in old.warnings[0]
    old.warnings = ()  # Compare the artwork beneath the old receiver's notice.
    assert pixels(old) == pixels(plain)


def test_airtrim_wire_and_nested_uses():
    case = VECTORS["airtrim"]
    doc = F.decode(bytes.fromhex(case["hex"]))
    assert F.encode(doc, trim=True) == bytes.fromhex(case["trimmed_hex"])
    assert len(doc.canvas["ops"]) == 2

    used = ("SSTYLE", 1, {"tones": [23]})
    unused = ("SSTYLE", 2, {"kind": 9})
    paint = ("COLOR", 22, 2, 3, 4)
    body = [unused, ("LSTYLE", 16320), ("LINE", (5, 5))]
    doc = card([used, paint], [("REPEAT", 2, 3, 4, 0, body)])
    trimmed = airtrim.trim_for_air(doc)
    assert trimmed[0].ops[0][-1] == body[1:]
    assert trimmed.canvas["ops"] == [used, paint]
    assert doc[0].ops[0][-1] == body


def test_header_count_and_zero_selection():
    base = F.encode(card([], [("END",)]))
    doc = card([("LSTYLE", 0)], [("LSTYLE", 0), ("END",)])
    assert F.encode(doc) == F.encode(doc, trim=True) == base
    assert encode_ops([("LSTYLE", 0)]) == b""
    assert encode_ops([("FILL", 2), ("LSTYLE", 0), ("STROKE", 3)]) == encode_ops([
        ("FILL", 2), ("STROKE", 3)])


def test_reserved_fields_and_grammar_gate():
    for op in [("SSTYLE", 1, {"bit16": 1}), ("SSTYLE", 1, {"params": {"bit16": 1}}),
               ("SSTYLE", 1, {"markers": {"start_type": 1, "end_type": 1, "mflags": 128}})]:
        with pytest.raises(ValueError):
            encode_ops([op])
    with pytest.raises(ValueError, match="ambiguous"):
        encode_ops([("SSTYLE", 1, {"geometry": [8], "closed": [4, 0]})])
    for op in [("SSTYLE", 1, {}), ("LSTYLE", 0), ("LSTYLE", 9)]:
        with pytest.raises(ValueError, match="requires grammar 2"):
            F.encode_ops([op], F.W())


def test_row_budget_spans_header_chunks_and_nested_ops():
    first = [("SSTYLE", n, {"kind": 9}) for n in range(1, 63)]
    last = ("SSTYLE", 63, {"kind": 150})
    doc = card(first, [("SYMDEF", 1, [last])])
    doc.append(F.Chunk("D", ops=[("SSTYLE", 1, {}), ("LSTYLE", 16382), ("END",)]))
    received = F.decode(F.encode(doc), policy="reject")
    assert received.warnings == (lstyle.ROW_LIMIT_NOTE,)
    assert received.canvas["ops"][:-1] == first
    assert received.canvas["ops"][-1][:3] == ("REQLIB", 17, 1)
    assert received[0].ops == doc[0].ops
    assert received[1].ops == doc[1].ops[1:]
    assert F.decode(F.encode(doc, trim=True)).warnings == received.warnings


def test_limit_boundaries():
    fields = dict(dash=[1]*16, tones=[2]*8, pathgrad=[[0, 1]]*16, valmap=[1, [[0, 2]]*16],
                  profile=[[0, 1]]*16, markers=dict(start_type=1, end_type=33, mflags=3,
                                                      start_size=64, end_size=64))
    op = ("SSTYLE", 63, fields)
    doc = F.decode(F.encode(card([op], [("LSTYLE", 16382)])))
    assert doc.canvas["ops"] == [op]
    assert not doc.warnings


def test_fallback_resolution_and_rendering():
    path = [("MOVE", (2, 8)), ("LINE", (62, 8))]
    ink = [("STROKE", 5), ("WIDTH", 6)]
    for kind in (200, 16320):  # recipe-library fallbacks are covered in test_recipes
        assert pixels(card([], [*ink, ("LSTYLE", kind), *path])) == pixels(card([], ink + path))
    assert lstyle.resolve(200, {}) == (True, ())
    assert lstyle.resolve(16320, {}) == (True, ())
    assert lstyle.resolve(150, {}) == (False, ())
    assert lstyle.resolve(16320, {1: {"kind": 200, "dash": [3, 2]}}) == (True, [3, 2])
    assert lstyle.resolve(16320, {1: {"kind": 1, "unknown_mask": 65536}}) == (True, (14, 6))
    for rows, selection, dash in [([], 1, [14, 6]), ([("SSTYLE", 1, {"kind": 200, "dash": [3, 2]})],
                                                      16320, [3, 2])]:
        line = card(rows, [*ink, ("LSTYLE", selection), *path])
        assert pixels(F.decode(F.encode(line))) == pixels(card([], [*ink, ("DASH", dash), *path]))
    assert threadview._palette(card([("SSTYLE", 1, {"kind": 150})], [])) == [
        ("SSTYLE", 1, {"kind": 150})]


def test_trim_preserves_limit_notice_on_unused_row():
    unused = ("SSTYLE", 2, {"dash": [1] * 17})
    doc = card([unused], [("END",)])
    received = F.decode(F.encode(doc, trim=True))
    assert received.warnings == ("Line style dash exceeds 16 entries. Row ignored.",)
    assert received.canvas["ops"] == []
    interpreter = render.Interpreter(render.CairoBackend())
    interpreter.run(doc)
    assert tuple(interpreter.warnings) == received.warnings


def test_grammar2_template_binding():
    template = F.Chunk("T", tid=3, w=64, h=16, bg=2,
                       ops=[("SSTYLE", 1, {"kind": 9}), ("LSTYLE", 16320),
                            ("MOVE", (2, 8)), ("LINE", (62, 8))])
    binding = F.template_crc(template, version=2)
    doc = F.Doc([template, F.Chunk("F", tid=3, tcrc=binding)])
    doc.grammar = 2
    data = F.encode(doc)
    assert F.encode(F.decode(data), trim=True) == data
    assert asm.assemble(asm.disassemble(data)) == data
    assert pixels(doc) == pixels(F.decode(data))


def test_native_template_rebinds_when_fusion_is_off():
    template = F.Chunk("T", tid=3, w=64, h=16, bg=2,
                       ops=[("SSTYLE", 1, {"kind": 9}), ("MOVE", (2, 8)), ("LINE", (62, 8))])
    binding = F.template_crc(template, version=2)
    doc = F.Doc([template, F.Chunk("F", tid=3, tcrc=binding)])
    doc.grammar = 2
    received = F.decode(F.encode(doc, fusion=False), policy="reject")
    t, f = [c for c in received if c.type == "T"][0], [c for c in received if c.type == "F"][0]
    assert f.tcrc != binding
    assert f.tcrc == (t.received_tcrc if t.received_tcrc is not None else t.tcrc)
