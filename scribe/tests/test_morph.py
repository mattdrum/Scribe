"""Chunk A MORPH / PMORPH, transform tracks, mismatch fallback and animlint."""
import numpy as np
import pytest

from scribe.animlint import lint_morphs
from scribe.builder import Builder
from scribe import format as F
from scribe.morph import (
    KIND_PATH, KIND_POLYGON, KIND_RECT, extract_base, interpolate_shape, topology_ok,
)
from scribe.render import render_png, surface_to_pil


def _img(doc, t=0.0):
    return np.asarray(surface_to_pil(render_png(doc, t=t)))


def _ink(arr):
    return int(np.any(arr < 250, axis=2).sum())


def _roundtrip(doc):
    raw = F.encode(doc)
    back = F.decode(raw)
    assert F.encode(back) == raw
    return back


def test_morph_rect_roundtrip_and_frames():
    b = Builder(64, 48, bg="white")
    with b.obj(1, (20, 20)):
        b.rect(10, 10, 20, 12, fill="red", stroke=None)
    b.morph(1, [(10, 10, 28, 12), (10, 10, 20, 20)])
    b.timeline(2.0, fps=10, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1), (2, 2)])
    doc = _roundtrip(b.build())
    assert _ink(_img(doc, 0)) == 240
    assert _ink(_img(doc, 1)) == 336
    assert _ink(_img(doc, 2)) == 400


def test_morph_rrect_circle_ellipse_polygon_polyline_path():
    cases = []

    b = Builder(80, 60, bg="white")
    with b.obj(1, (30, 24)):
        b.rect(10, 10, 24, 16, r=4, fill="navy", stroke=None)
    b.morph(1, [(10, 10, 24, 16, 8)])
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    cases.append(b.build())

    b = Builder(80, 60, bg="white")
    with b.obj(1, (30, 24)):
        b.circle(30, 24, 8, fill="red", stroke=None)
    b.morph(1, [(30, 24, 14)])
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    cases.append(b.build())

    b = Builder(80, 60, bg="white")
    with b.obj(1, (30, 24)):
        b.ellipse(30, 24, 10, 6, fill="green", stroke=None)
    b.morph(1, [(30, 24, 16, 10)])
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    cases.append(b.build())

    b = Builder(80, 60, bg="white")
    with b.obj(1, (30, 24)):
        b.polygon([(10, 10), (40, 10), (25, 30)], fill="blue", stroke=None)
    b.morph(1, [[(10, 14), (44, 12), (22, 36)]])
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    cases.append(b.build())

    spectrum = [(8, 40), (16, 28), (24, 34), (32, 18), (40, 30), (48, 22), (56, 36)]
    flexed = [(8, 40), (16, 22), (24, 38), (32, 14), (40, 34), (48, 16), (56, 36)]
    b = Builder(80, 60, bg="white")
    with b.obj(1, (32, 30)):
        b.polyline(spectrum, stroke="black", width=1, fill=None)
    b.morph(1, [flexed])
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    cases.append(b.build())

    b = Builder(80, 60, bg="white")
    with b.obj(1, (32, 30)):
        p = b.path(8, 40, stroke="black", fill=None, width=1)
        p.cubic((16, 20), (28, 20), (36, 40))
        p.end(stroke=True)
    target = [("P_MOVE", (8, 40)), ("P_CUBIC", ((16, 28), (28, 12), (36, 40)))]
    b.morph(1, [target], kind=KIND_PATH)
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    cases.append(b.build())

    for doc in cases:
        back = _roundtrip(doc)
        a0, a1 = _img(back, 0), _img(back, 1)
        assert a0.shape == a1.shape
        assert np.any(a0 != a1)


def test_scale_xy_skew_stroke_and_unknown_property():
    b = Builder(64, 48, bg="white")
    with b.obj(1, (24, 20)):
        b.rect(14, 12, 20, 16, fill="red", stroke="black", width=1)
    b.timeline(1.0, loop=False)
    b.track(1, "scale_x", [(0, 1), (1, 2)])
    b.track(1, "scale_y", [(0, 1), (1, 0.5)])
    b.track(1, "skew_x", [(0, 0), (1, 12)])
    b.track(1, "stroke_width", [(0, 1), (1, 3)])
    b.anim.append(("TRACK", 1, 200, 0, [(0, 0), (100, 9)]))
    doc = _roundtrip(b.build())
    a0, a1 = _img(doc, 0), _img(doc, 1)
    assert np.any(a0 != a1)
    assert _ink(a1) > 0


def test_color_and_gradient_morph():
    b = Builder(64, 48, bg="white")
    red = b.color("red")
    blue = b.color("blue")
    with b.obj(1, (24, 20)):
        b.rect(8, 8, 32, 24, fill=red, stroke=None)
    b.pmorph(1, [blue], channel="fill")
    b.timeline(1.0, loop=False)
    b.track(1, "fill_morph", [(0, 0), (1, 1)])
    doc = _roundtrip(b.build())
    c0 = _img(doc, 0)[20, 24]
    c1 = _img(doc, 1)[20, 24]
    assert c0[0] > 200 and c0[2] < 40
    assert c1[2] > 200 and c1[0] < 40

    b = Builder(64, 48, bg="white")
    g0 = b.lingrad(8, 8, 40, 8, [(0, "red"), (1, "blue")])
    g1 = b.lingrad(8, 8, 40, 28, [(0, "yellow"), (1, "navy")])
    with b.obj(1, (24, 20)):
        b.rect(8, 8, 32, 24, fill=g0, stroke=None)
    b.pmorph(1, [g1], channel="fill")
    b.timeline(1.0, loop=False)
    b.track(1, "fill_morph", [(0, 0), (1, 1)])
    doc = _roundtrip(b.build())
    assert np.any(_img(doc, 0) != _img(doc, 1))

    b = Builder(64, 48, bg="white")
    r0 = b.radgrad(24, 20, 8, [(0, "white"), (1, "red")])
    r1 = b.radgrad(28, 22, 14, [(0, "white"), (1, "navy")])
    with b.obj(1, (24, 20)):
        b.circle(24, 20, 16, fill=r0, stroke=None)
    b.pmorph(1, [r1], channel="fill")
    b.timeline(1.0, loop=False)
    b.track(1, "fill_morph", [(0, 0), (1, 1)])
    doc = _roundtrip(b.build())
    assert np.any(_img(doc, 0) != _img(doc, 1))


def test_mismatch_falls_back_to_base():
    b = Builder(64, 48, bg="white")
    with b.obj(1, (20, 20)):
        b.rect(10, 10, 20, 12, fill="red", stroke=None)
    b.timeline(1.0, loop=False)
    b.track(1, "morph", [(0, 0), (1, 1)])
    doc = b.build()
    doc[-1].ops.append(("MORPH", 1, KIND_POLYGON, [[(0, 0), (1, 1), (2, 2)]]))
    info = {}
    render_png(doc, t=1, info=info)
    frame = _img(doc, 1)
    assert tuple(frame[16, 20]) == (255, 0, 0)
    notes = " ".join(info.get("incomplete") or [])
    assert "morph" in notes


def test_animlint_reports_mismatch_and_missing_track():
    b = Builder(64, 48, bg="white")
    with b.obj(1, (20, 20)):
        b.rect(10, 10, 20, 12, fill="red", stroke=None)
    b.morph(1, [[(0, 0), (4, 0), (2, 3)]], kind=KIND_POLYGON)
    notes = lint_morphs(b.build())
    assert any("does not match" in n or "kind" in n for n in notes)
    assert any("no morph track" in n for n in notes)


def test_topology_and_path_extract():
    ops = [("P_MOVE", (0, 0)), ("P_LINE", (4, 0)), ("P_CLOSE",), ("P_END", 3)]
    kind, geom, _ = extract_base(ops)
    assert kind == KIND_PATH
    assert topology_ok(kind, geom, [("P_MOVE", (1, 1)), ("P_LINE", (5, 1)), ("P_CLOSE",)])
    assert not topology_ok(KIND_RECT, (0, 0, 4, 4), (0, 0, 4))
    mid = interpolate_shape(KIND_RECT, (0, 0, 10, 10), [(0, 0, 20, 10)], 128)
    assert mid[2] == 15


def test_cycle_and_ping_pong_morph():
    b = Builder(64, 48, bg="white")
    with b.obj(1, (20, 20)):
        b.rect(10, 10, 20, 12, fill="red", stroke=None)
    b.morph(1, [(10, 10, 28, 12)])
    b.timeline(2.0, loop=True)
    b.track(1, "morph", [(0, 0), (1, 1), (2, 0)])
    doc = _roundtrip(b.build())
    assert _ink(_img(doc, 0)) == 240
    assert _ink(_img(doc, 1)) == 336
    assert _ink(_img(doc, 2)) == 240
