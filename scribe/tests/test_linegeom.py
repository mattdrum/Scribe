"""Portable line engine KATs and independent geometry/limit checks."""
from dataclasses import astuple
import hashlib
from itertools import islice
import json
from math import floor, sqrt
from pathlib import Path
import struct

import pytest

from scribe import linegeom as g

KAT = json.loads((Path(__file__).resolve().parents[2] /
                  "spec/vectors/lstyle_engine.json").read_text())


def cases(key):
    return pytest.mark.parametrize("v", KAT[key], ids=lambda v: v.get("name"))


def q(x):
    return floor(abs(x) * 1024 + 0.5) * (-1 if x < 0 else 1)


@cases("trig")
def test_q15_interpolation(v):
    assert g.sin_turn(v["turn"]) == v["sin"]
    assert g.cos_turn(v["turn"]) == v["cos"]


@cases("xorshift32")
def test_prng(v):
    state = v["seed"]
    for expected in v["states"]:
        state = g.xorshift32(state)
        assert state == expected


@cases("streams")
def test_keyed_stream(v):
    stream = g.unit_stream(v["seed"], v["kind"], v["k"])
    assert list(islice(stream, len(v["states"]))) == v["states"]


@cases("value_noise")
def test_value_noise(v):
    assert g.value_noise(v["seed"], v["kind"], v["s"], v["wavelength"]) == v["value"]


def test_linear_noise():
    v = KAT["linear_noise"]
    knots = g.noise_knots(v["seed"], len(v["high_bytes"]))
    assert knots == [(b - 127.5) / 127.5 for b in v["high_bytes"]]
    assert [g.lattice_noise(knots, s, v["wavelength"]) for s in v["s"]] == v["values"]


@cases("spines")
def test_spine(v):
    sp = g.Spine(v["cubics"])
    assert q(sp.length) == q(v["length"])
    for s, *expected in v["frames"]:
        assert list(map(q, sp.at(s))) == expected


def test_analytic_arc_inverse():
    sp = g.Spine(KAT["spines"][0]["cubics"])
    for i in range(100):
        t = i / 100
        x, y, tx, ty = sp.at(3*t + t*t*t)
        assert abs(x - (3*t - t*t*t)) < 1e-9
        assert abs(y - 3*t*t) < 1e-9
        assert abs(tx - (1-t*t) / (1+t*t)) < 1e-9
        assert abs(ty - 2*t / (1+t*t)) < 1e-9


@cases("flatten")
def test_hermite_and_flatten(v):
    def value(t):
        return 20*t, 192*t*t*(1-t)*(1-t)*(2*t-1)

    def slope(t):
        return 20, 192*(2*t*(1-t)*(1-2*t)*(2*t-1) + 2*t*t*(1-t)*(1-t))

    curves = g.fit_curve(value, slope, v["breaks"], v["zoom"])
    pts = g.flatten(curves, v["zoom"])
    assert len(curves) == v["cubics"]
    assert len(pts) == v["points"]
    packed = b"".join(struct.pack("<qq", q(x), q(y)) for x, y in pts)
    assert hashlib.sha256(packed).hexdigest() == v["points_sha256"]
    assert value(v["breaks"][1]) in pts
    # x(t) is linear. Independently bound the vertical (hence Euclidean)
    # error between the analytic source and each emitted chord at 65 points.
    errors = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for i in range(65):
            f = i / 64
            _, y = value((x0 + (x1-x0)*f) / 20)
            errors.append(abs(y - (y0 + (y1-y0)*f)))
    assert max(errors) <= min(v["max_units"], v["max_px"] / v["zoom"])


@cases("placements")
def test_placements(v):
    spine = g.Spine.polyline(v["path"], v.get("closed", False))
    opts = {k: v[k] for k in ("period", "phase", "centered", "size", "snap", "nofit") if k in v}
    assert g.placements(spine, **opts) == [tuple(u) for u in v["want"]]


def test_curved_placement():
    v = KAT["curved_placement"]
    sp = g.Spine(KAT["spines"][v["spine"]]["cubics"])
    units = [[k, s, *map(q, sp.at(s))] for k, s in g.placements(sp, v["period"], v["phase"])]
    assert units == v["units"]


def test_closed_cycle_fit():
    v = KAT["ring_cycles"]
    period = g.fitted_period(v["length"], v["period"], closed=True)
    assert period == v["fitted"]
    assert g.fitted_period(v["length"], v["period"], closed=True, nofit=True) == v["period"]
    spans = list(g.cycle_spans(v["length"], period, v["phase"], v["mv"]))
    assert [list(row) for row in spans] == v["spans"]
    # Same phase at either side of the seam after more than three fitted cycles.
    assert spans[0][2] - spans[0][1] == spans[-1][3] - spans[-1][1]


def test_moving_lattice():
    v = KAT["moving_lattice"]
    L, pp, phase = v["length"], v["period"], v["phase"]
    sp = g.Spine.polyline([(0, 0), (L, 0)])
    seen = {}
    for frame in v["frames"]:
        mv = frame["mv"]
        units = []
        for k, s in g.placements(sp, pp, phase, mv):
            color = g.tone(v["tones"], k, 0)
            seed = next(g.unit_stream(v["seed"], v["kind"], k))
            assert k == round((s - mv) / pp - phase)
            identity = (s - mv, color, seed)
            assert seen.setdefault(k, identity) == identity
            units.append([k, s, color, seed])
        assert units == frame["units"]
        cycles = list(g.cycle_spans(L, pp, phase, mv))
        assert [list(c) for c in cycles] == frame["cycles"]
        assert cycles[0][2] == 0 and cycles[-1][3] == L
        for (k, s, a, b), other in zip(cycles, cycles[1:]):
            assert 0 <= a < b == other[2] <= L
            assert s == (k-phase)*pp + mv


@cases("motion")
def test_motion(v):
    args = {k: val for k, val in v.items() if k not in ("want", "name")}
    assert list(astuple(g.motion(**args))) == v["want"]


def test_frame_rate():
    assert {g.frame_time(i / 1000) for i in range(1000)} == {i / 30 for i in range(30)}


@cases("outlines")
def test_outline(v):
    name, args = v["shape"], v["args"]
    if name == "path":
        sp, = g.path_spines(args)
    elif name == "polygon":
        sp = g.Spine.polyline(args, True)
    else:
        sp = getattr(g, name)(*args)
    sp = sp.travel(v["reverse"], v["start"])
    assert sp.closed and sp.clockwise is v["clockwise"]
    assert q(sp.length) == v["length1024"]
    for fraction, *want in v["frames"]:
        assert list(map(q, sp.at(fraction * sp.length))) == want
    assert sp.at(0) == sp.at(sp.length)


def test_compound_path_seams_and_sides():
    ring = [("M", (0, 0)), ("L", (0, 4)), ("L", (3, 0)), ("Z",)]
    closed, opened = g.path_spines(ring + [("M", (50, 3)), ("L", (40, 3))])
    assert closed.at(0) == (0, 0, 1, 0)
    assert opened.at(0) == (50, 3, -1, 0)
    assert not opened.closed
    assert closed.side_signs(5) == (-1,)
    assert closed.travel(reverse=True).side_signs(5) == (1,)
    assert closed.side_signs(2) == (-1, 1)
    assert closed.side_signs(3, -3) == (1,)
    assert closed.side_signs(6) == (1,)


@cases("rails")
def test_rails(v):
    spine = g.Spine.polyline(v["points"], v["closed"])
    rail = g.offset_curve(spine, v["offset"])
    assert [[q(x), q(y)] for x, y in rail.points] == v["xy1024"]
    for s, allowed in v["rungs"]:
        assert rail.allows_rung(s) is allowed


def test_offsets_and_ribbon():
    sp = g.Spine.polyline([(0, 0), (10, 0), (10, 10)])
    assert tuple(map(q, sp.miter_normal(10))) == (-1024, 1024)
    band, = g.ribbon(sp, -2, 2)
    assert band == [(0, -2), (12, -2), (12, 10), (8, 10), (8, 2), (0, 2), (0, -2)]
    outer, inner = g.ribbon(g.rect(1, 1, 8, 6), -1, 1)
    assert outer == [(0, 0), (10, 0), (10, 8), (0, 8), (0, 0)]
    assert inner == [(2, 2), (2, 6), (8, 6), (8, 2), (2, 2)]
    profile = lambda s: g.width_profile([(0, 2), (102, 8), (255, 2)], s, 10, 1)
    rail = g.offset_curve(g.Spine.polyline([(0, 0), (10, 0)]), profile, breaks=[4])
    assert [[q(x), q(y)] for x, y in rail.points] == [[0, 1024], [4096, 4096], [10240, 1024]]
    circle = g.circle(1, 2, 8)
    assert not g.offset_curve(circle, 12).points
    inset = g.offset_curve(circle, 2, zoom=8).points
    assert max(abs(sqrt((x-1)**2 + (y-2)**2) - 6) for x, y in inset) <= 0.2/8


@cases("tones")
def test_tones(v):
    assert [g.tone(v["tones"], k, v["stroke"], v["gap"]) for k in v["indices"]] == v["want"]


def test_gradient_and_capjoin():
    v = KAT["pathgrad"]
    sp = g.Spine.polyline(v["path"])
    for s, expected in v["samples"]:
        assert list(g.pathgrad(v["stops"], s, sp.length, None)) == expected
    assert g.pathgrad([], 0, 0, (1, 2, 3, 4)) == (1, 2, 3, 4)
    for packed, cap, join in KAT["capjoin"]:
        assert g.capjoin(packed) == (cap, join)


@cases("profile")
def test_width_profile(v):
    assert [g.width_profile(v["stops"], s, v["length"], v["width"]) for s in v["s"]] == v["want"]


@cases("glow")
def test_glow(v):
    layers = g.glow(v["width"], v["radius"], v["stroke"], v["paint"])
    assert [[width, list(rgba)] for width, rgba in layers] == v["want"]
    assert len(layers) <= 2


@pytest.mark.parametrize("limit,call", [
    ("units per path", lambda: g.placements(g.Spine.polyline([(0, 0), (1001, 0)]), 1)),
    ("cycles per path", lambda: list(g.cycle_spans(2000.1, 1))),
    ("cycles per path", lambda: g.waveform_samples(2001, 1)),
    ("waveform samples", lambda: g.waveform_samples(1, 20001)),
    ("noise knots", lambda: g.noise_knots(7, 4097)),
    ("tone paints", lambda: g.tone([0]*9, 0, 0)),
    ("paint/profile stops", lambda: g.width_profile([(0, 0)]*17, 1, 2, 3)),
    ("glow radius", lambda: g.glow(2, 65, (0, 0, 0, 255))),
    ("absolute speed", lambda: g.motion(-2048, 2)),
    ("flattened vertices", lambda: g.flatten([((0, 0), (1, 2), (3, 4), (2, 2))], max_points=2)),
    ("rail samples", lambda: g.offset_curve(g.circle(0, 0, 100), 1, zoom=1000)),
    ("symbol unit body", lambda: g.PictureBudget().add_units(1, 257)),
    ("expanded operations", lambda: g.PictureBudget(operations=5000000).add_units(1, 1)),
    ("shapes per picture", lambda: g.PictureBudget(shapes=100000).add_units(1)),
])
def test_limit_notices(limit, call):
    with pytest.raises(g.StyleLimit, match=limit):
        call()


def test_budget_boundaries_and_recovery():
    b = g.PictureBudget(units=19999)
    sp = g.Spine.polyline([(0, 0), (10, 0)])
    with pytest.raises(g.StyleLimit, match="units per picture"):
        g.placements(sp, 10, budget=b)
    assert (b.units, b.shapes) == (19999, 0)
    assert g.placements(sp, 11, budget=b) == [(0, 0)]
    b.add_animation(64, 49999)
    with pytest.raises(g.StyleLimit, match="animated styles"):
        b.add_animation(1, 1)
    b.add_animation(0, 1)
    with pytest.raises(g.StyleLimit, match="animated vertices"):
        b.add_animation(0, 1)
    assert (b.animated_styles, b.animated_vertices) == (64, 50000)
    assert g.waveform_samples(2000, 0) == 16000
    assert g.waveform_samples(2000, 20000) == 20000
