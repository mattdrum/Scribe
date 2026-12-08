"""Authoring-time animation loop-seam lint (no decoder or renderer change)."""
import warnings

import pytest

from scribe.animlint import (
    ScribeLintWarning,
    divides_within_tick,
    format_seconds,
    lint_loop_seams,
    print_authoring_warnings,
    suggest_periods,
    warn_loop_seams,
)
from scribe.builder import Builder
from scribe.format import Doc, Chunk, encode, decode


def _anim(*ops):
    doc = Doc()
    doc.append(Chunk("H", w=64, h=64, bg=0))
    doc.append(Chunk("A", ops=list(ops)))
    return doc


def _track(oid, keys, *, ease=0, cycle=False):
    return ("TRACK", oid, 0, ease | (0x80 if cycle else 0), list(keys))


def test_format_seconds():
    assert format_seconds(1400) == "14 s"
    assert format_seconds(900) == "9 s"
    assert format_seconds(700) == "7 s"
    assert format_seconds(750) == "7.5 s"
    assert format_seconds(701) == "7.01 s"


def test_divides_within_one_tick():
    assert divides_within_tick(1400, 700)
    assert divides_within_tick(1400, 1400)
    assert divides_within_tick(1400, 1401)
    assert divides_within_tick(1400, 699) is False
    assert divides_within_tick(1400, 900) is False
    assert divides_within_tick(1400, 0) is True


def test_suggests_7s_or_14s_for_9s_in_14s_loop():
    assert suggest_periods(1400, 900) == [700, 1400]


def test_christmas_cq_9s_cycle_in_14s_loop():
    # Far snow layer wraps every 14 s; near layer was 9 s and jumped at the wrap.
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(1, [(0, 0), (1400, 100)], cycle=True),
        _track(2, [(0, 0), (900, 100)], cycle=True),
    )
    assert lint_loop_seams(doc) == [
        "track 2 period 9 s does not divide 14 s loop; use 7 s or 14 s",
    ]


def test_dividing_periods_are_silent():
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(1, [(0, 0), (1400, 100)], cycle=True),
        _track(2, [(0, 0), (700, 100)], cycle=True),
    )
    assert lint_loop_seams(doc) == []


def test_off_by_one_tick_is_silent():
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(1, [(0, 0), (1401, 100)], cycle=True),
    )
    assert lint_loop_seams(doc) == []


def test_non_looping_timeline_is_silent():
    doc = _anim(
        ("TIMELINE", 1400, 10, 0),
        _track(2, [(0, 0), (900, 100)], cycle=True),
        _track(3, [(0, 0), (1400, 50)], cycle=False),
    )
    assert lint_loop_seams(doc) == []


def test_non_cycling_value_mismatch_is_a_note():
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(1, [(0, 0), (1400, 100)], cycle=False),
    )
    assert lint_loop_seams(doc) == [
        "note: track 1 start and end values differ; the 14 s loop will jump",
    ]


def test_non_cycling_closed_values_are_silent():
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(1, [(0, 0), (700, 50), (1400, 0)], cycle=False),
    )
    assert lint_loop_seams(doc) == []


def test_builder_records_and_emits_warning():
    b = Builder(64, 64)
    b.timeline(14, fps=10, loop=True)
    b.track(1, "ty", [(0, 0), (14, 40)], cycle=True)
    b.track(2, "ty", [(0, 0), (9, 40)], cycle=True)
    with pytest.warns(ScribeLintWarning, match="track 2 period 9 s does not divide 14 s loop"):
        doc = b.build()
    assert doc.authoring_warnings == (
        "track 2 period 9 s does not divide 14 s loop; use 7 s or 14 s",
    )


def test_lint_survives_encode_decode_and_does_not_change_bytes():
    b = Builder(64, 64)
    b.timeline(14, loop=True)
    b.track(2, "ty", [(0, 0), (9, 40)], cycle=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", ScribeLintWarning)
        doc = b.build()
    payload = encode(doc)
    again = encode(doc)
    assert payload == again
    assert lint_loop_seams(decode(payload)) == [
        "track 1 period 9 s does not divide 14 s loop; use 7 s or 14 s",
    ]


def test_print_authoring_warnings(capsys):
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(2, [(0, 0), (900, 100)], cycle=True),
    )
    print_authoring_warnings(doc)
    err = capsys.readouterr().err
    assert err == "authoring: track 1 period 9 s does not divide 14 s loop; use 7 s or 14 s\n"


def test_warn_loop_seams_emits():
    doc = _anim(
        ("TIMELINE", 1400, 10, 1),
        _track(2, [(0, 0), (900, 100)], cycle=True),
    )
    with pytest.warns(ScribeLintWarning) as caught:
        assert warn_loop_seams(doc)
    assert "does not divide 14 s loop" in str(caught[0].message)


def test_no_timeline_or_empty_doc():
    assert lint_loop_seams(Doc()) == []
    assert lint_loop_seams(None) == []
    assert lint_loop_seams(_anim(("TIMELINE", 0, 10, 1), _track(1, [(0, 0), (100, 1)], cycle=True))) == []
