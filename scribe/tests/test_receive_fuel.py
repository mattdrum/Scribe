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
