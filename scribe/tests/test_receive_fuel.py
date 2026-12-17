"""Bounded checks for receive accounting, without attack payloads."""

import pytest

from scribe import format as F
from scribe import refs
from scribe.r3d import Scene


def test_nested_reader_inherits_receive_fuel():
    fuel = F.ReceiveFuel(4)
    outer = F.R(b"abc", fuel=fuel)
    inner = F.R(outer.raw(2), fuel=outer.fuel)
    assert inner.raw(2) == b"ab"
    assert fuel.remaining == 0
    with pytest.raises(F.ReceiveWorkLimit):
        outer.u8()


def test_complete_message_passes_one_remainder_to_render_input():
    raw = F.encode(F.Doc(), file=False)
    plain = F.decode(raw)
    message = refs.parse_message(raw)
    assert 0 < message.doc.receive_work_left < plain.receive_work_left < F.MAX_RECEIVE_WORK


def test_scene_repeat_charges_before_adding_instances():
    scene = Scene()
    fuel = F.ReceiveFuel(3)
    scene.op("M3_REPEAT", [3, 7, 3, 1, 0, 0, 0, 0, 0, 0], charge=fuel.charge)
    assert len(scene.groups[3]) == 3
    with pytest.raises(F.ReceiveWorkLimit):
        scene.op("M3_REPEAT", [3, 7, 1, 1, 0, 0, 0, 0, 0, 0], charge=fuel.charge)
    assert len(scene.groups[3]) == 3


def test_shared_empty_compressed_body_is_local_and_preserves_sibling():
    import json
    from pathlib import Path

    source = Path(__file__).resolve().parents[2] / "conformance/security/receive-admission.json"
    for case in json.loads(source.read_text()):
        doc = F.decode(bytes.fromhex(case["wire_hex"]))
        assert len(doc) == 1
        assert doc[0].ops == [("NOP",)]
        assert len(doc.undecodable) == 1
        assert "could not be decompressed" in doc.undecodable[0][1]


@pytest.mark.parametrize("policy", ["reject", "best-effort"])
def test_generated_ordinary_tables_and_repeat_share_budget(policy):
    from pathlib import Path
    from runpy import run_path

    path = Path(__file__).resolve().parents[2] / "conformance/security/make_receive_smoke.py"
    wire = run_path(str(path))["make_wire"]()
    full = F.ReceiveFuel()
    doc = F.decode(wire, policy=policy, _fuel=full)
    assert not full.exhausted and not doc.undecodable
    draws = [c for c in doc if c.type == "D"]
    assert len(draws) == 2
    assert draws[0].ops[0][0] == draws[1].ops[0][0] == "TABLE"
    assert draws[1].ops[1][5][0][0] == "REPEAT"
    spent = F.MAX_RECEIVE_WORK - full.remaining
    assert 0 < spent <= F.MAX_RECEIVE_WORK

    # Exercise the same decode path at a smaller test-only budget without
    # changing a byte of the healthy input.
    exact = F.ReceiveFuel(spent)
    complete = F.decode(wire, policy=policy, _fuel=exact)
    assert exact.remaining == 0 and not exact.exhausted
    assert not complete.undecodable and not complete.warnings
    assert [c.ops for c in complete if c.type == "D"] == [c.ops for c in draws]
    low = F.ReceiveFuel(spent - 1)
    partial = F.decode(wire, policy=policy, _fuel=low)
    assert low.remaining == 0 and low.exhausted
    assert not partial.undecodable
    assert [c.type for c in partial] == ["H", "D"]
    assert partial[1].ops == draws[0].ops
    assert len(partial.warnings) == 1 and F.RECEIVE_WORK_NOTE in partial.warnings[0]
