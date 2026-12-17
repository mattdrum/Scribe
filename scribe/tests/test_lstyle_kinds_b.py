"""Exact geometry and decoded RGBA vectors for the second built-in slice."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
from lxml import etree

from scribe import format as F, linegeom as g, lstyle_kinds_b as kinds, svgio
from test_lstyle_kinds_a import points_hash, rgba


VECTORS = json.loads((Path(__file__).resolve().parents[2] / "spec/vectors/lstyle_kinds_b.json").read_bytes())
DEFAULTS = {v["kind"]: v for group in VECTORS["groups"].values() for v in group}


def spine(case):
    move, cubic, _ = VECTORS["shapes"][case["shape"]]
    return g.Spine([[move[1], *cubic[1]]])


def test_group_coverage():
    roads = {*range(114, 126), 159}
    wires = set(range(160, 168))
    groups = {
        "Maps": {12, 15, 16, *range(20, 32), *range(90, 101)},
        "Roads": roads,
        "Weather": set(range(32, 39)),
        "Decorative": {14, 102, 103, 106, 107},
        "Hand-drawn": {108, 110, 111, 112, 113},
        "Fun builtins": {151},
        "Wires": wires,
    }
    for group, ids in groups.items():
        assert {v["kind"] for v in VECTORS["groups"][group]} == ids
    assert set(DEFAULTS) == set(kinds.CATALOGUE)
    assert len(DEFAULTS) == sum(len(rows) for rows in VECTORS["groups"].values()) == 65
    for invariant in ("width_independent", "thickness_changed"):
        assert {v["kind"] for v in VECTORS["cases"] if v.get("invariant") == invariant} == roads | wires
    assert any("inner_depth" in v for v in VECTORS["cases"])
    assert len({v["rgba_sha256"] for v in DEFAULTS.values()}) == len(DEFAULTS)


@pytest.mark.parametrize("case", [*DEFAULTS.values(), *VECTORS["cases"]], ids=lambda v: v["name"])
def test_kind_vector(case):
    k = case["kind"]
    doc = F.decode(bytes.fromhex(case["card_hex"]), policy="reject")
    assert not doc.warnings
    fields, width = case.get("fields", {}), case.get("width", 3)
    assert ("WIDTH", width) in doc[0].ops
    assert ("LSTYLE", 16320 if fields else k) in doc[0].ops
    if fields:
        assert doc.canvas["ops"] == [("SSTYLE", 1, {"kind": k, **fields})]

    sp = spine(case)
    pieces = kinds.geometry(k, sp, fields, width/2)
    assert points_hash(pieces) == case["points_sha256"]
    assert hashlib.sha256(rgba(doc)).hexdigest() == case["rgba_sha256"]
    default = DEFAULTS[k]
    if case.get("invariant") == "width_independent":
        assert width != default.get("width", 3)
        assert case["points_sha256"] == default["points_sha256"]
        assert case["rgba_sha256"] == default["rgba_sha256"]
    elif case.get("invariant") in ("thickness_changed", "pattern_changed"):
        assert case["rgba_sha256"] != default["rgba_sha256"]
    if "inner_depth" in case:
        check_torn_depth(sp, pieces, case["inner_depth"])


def check_torn_depth(sp, pieces, depth):
    band, edge, fibres = pieces
    assert band.closed and band.filled and not edge.filled and not fibres.filled
    assert band.points[:len(edge.points)] == edge.points
    backing = np.array(band.points[len(edge.points):][::-1])
    a = backing[:-1]
    delta = np.diff(backing, axis=0)
    denom = np.maximum((delta*delta).sum(axis=1), 1e-24)
    # Measure against the analytic normal on both bends and at the inflection.
    for s in np.linspace(0, sp.length, 513):
        expected = sp.point(s, -depth)
        u = np.clip(((expected-a)*delta).sum(axis=1)/denom, 0, 1)
        assert np.linalg.norm(expected-(a+u[:, None]*delta), axis=1).min() <= g.tolerance(1)


@pytest.mark.parametrize("kind", [160, 162, 165, 166])
def test_cylinder_cross_section(kind):
    sp = g.Spine.polyline([(0, 0), (64, 0)])
    pieces = kinds.geometry(kind, sp, {"params": {"PS": 20}}, width=17)
    stack = pieces[:8]
    assert stack[0].width == 10
    assert len({p.colour for p in stack}) == len(stack)
    for outer, inner in zip(stack, stack[1:]):
        assert outer.width > inner.width
        assert inner.points[0][1] <= outer.points[0][1]
    assert stack[-1].points[0][1] < 0


@pytest.mark.parametrize("kind", sorted(kinds.CATALOGUE))
def test_svg_paints_selected_kind(kind):
    case = DEFAULTS[kind]
    svg = etree.fromstring(svgio.to_svg(F.decode(bytes.fromhex(case["card_hex"]))).encode())
    paths = svg.xpath("//*[local-name()='path']")
    pieces = kinds.geometry(kind, spine(case), width=1.5)
    assert len(paths) == len(pieces)
    for path, piece in zip(paths, pieces):
        assert (path.get("fill") != "none") == piece.filled
        if not piece.filled:
            assert float(path.get("stroke-width")) == pytest.approx(piece.width)


@pytest.mark.parametrize("kind", [90, 92, 96, 98, 99])
def test_decorated_dash_gap_anchors(kind):
    sp = g.Spine.polyline([(0, 0), (90, 0)])
    fields = {"params": {"PS": 20, "PP": 12, "DS": 8, "PH": 64}}
    pieces = kinds.geometry(kind, sp, fields, dashoff=2)
    dashes = [p for p in pieces if p.start < p.end]
    anchors = {p.start for p in pieces if p.start == p.end}
    assert anchors == {7, 23, 39, 55, 71, 87}
    for a, b in zip(dashes, dashes[1:]):
        assert (a.end + b.start)/2 in anchors
    bigger = kinds.geometry(kind, sp, {"params": {**fields["params"], "DS": 12}}, dashoff=2)
    assert [p for p in bigger if p.start < p.end] == dashes
    assert [p.points for p in pieces if p.start == p.end] != [
        p.points for p in bigger if p.start == p.end]


def test_front_symbols_track_alternating_carrier():
    sp = g.Spine.polyline([(0, 0), (64, 0)])
    rail_and_symbols = kinds.geometry(35, sp)
    rails = [p for p in rail_and_symbols if not p.filled]
    symbols = [p for p in rail_and_symbols if p.filled]
    assert [p.colour for p in rails] == [kinds.BLUE, kinds.RED]*2
    for i, (rail, symbol) in enumerate(zip(rails, symbols)):
        assert symbol.colour == rail.colour
        assert symbol.start == (rail.start + rail.end)/2
        _, normal = zip(*symbol.points)
        assert min(normal) < 0 if i % 2 == 0 else max(normal) > 0


def test_lightning_preserves_corners():
    sp = g.Spine.polyline([(0, 0), (18, 0)])
    glow, _, bolt, core, fork = kinds.geometry(151, sp)
    np.testing.assert_allclose(bolt.points, [(0, 0), (7.56, 5), (5.4, -3.75),
                                             (14.76, 6.25), (18, 0)], atol=1e-10)
    assert glow.points == bolt.points == core.points
    assert fork.points[0] == bolt.points[2]


def test_chalk_stream_stable_when_zoomed():
    sp = spine(DEFAULTS[112])
    coarse = kinds.geometry(112, sp)
    fine = kinds.geometry(112, sp, zoom=8)
    assert len(fine[0].points) > len(coarse[0].points)
    assert [(p.start, p.index, p.colour) for p in fine[3:]] == [
        (p.start, p.index, p.colour) for p in coarse[3:]]


@pytest.mark.parametrize("kind", [29, 34, 108])
def test_alternating_units_close_in_pairs(kind):
    sp = g.circle(0, 0, 12)
    pieces = kinds.geometry(kind, sp, {"params": {"PP": 20}})
    units = [p for p in pieces if p.start == p.end]
    assert len(units) == 8
    assert all((a.index-b.index) % 2 for a, b in zip(units, units[1:] + units[:1]))


def test_section_endpoints_that_differ_by_roundoff_are_merged():
    from scribe import lstyle_kinds_a as ka
    chain = [ka.Piece([(0.0, 0.0), (50.0, 0.0)], 0, 50, 8, continues=False),
             ka.Piece([(50.0 - 1e-13, 0.0), (100.0, 0.0)], 50, 100, 8, continues=True)]
    polygons = ka.stroke_sections(chain, [(8, 8), (8, 8)], 0, 0, 1)
    ys = [abs(p[1]) for poly in polygons for p in poly]
    assert ys and min(ys) > 3.99


def test_pathgrad_on_filled_road_bands_runs_along_the_path():
    fields = {"pathgrad": [[0, 3], [128, 4], [255, 5]]}
    bands = [p for p in kinds.geometry(116, g.Spine.polyline([(0, 0), (100, 0)]), fields)
             if p.filled]
    assert len(bands) > 2 and all(b.end - b.start < 2 for b in bands)
    doc = F.Doc([F.Chunk("D", ops=[("STROKE", 1), ("WIDTH", 3), ("SSTYLE", 1, {"kind": 116, **fields}),
                                   ("LSTYLE", 16320), ("MOVE", (8, 32)), ("P_LINE", (120, 32)),
                                   ("P_END", 2)])])
    doc.grammar = 2
    doc.canvas = dict(w=128, h=64, bg=2, ops=[])
    root = etree.fromstring(svgio.to_svg(doc).encode())
    axes = root.xpath("//*[local-name()='linearGradient']")
    assert axes and all(a.get("y1") == a.get("y2") and a.get("x1") != a.get("x2") for a in axes)


def test_pathgrad_middle_stop_reaches_variable_rails():
    fields = {"pathgrad": [[0, 5], [128, 6], [255, 5]]}
    pieces = kinds.geometry(103, g.Spine.polyline([(0, 0), (100, 0)]), fields)
    assert len(pieces) > 2 and all(p.end - p.start < 2 for p in pieces)
    assert all(q.continues for q in pieces[1:] if q.start > 0)


@pytest.mark.parametrize("closed,start,vertical", [([1], (16, 16), True),
                                                   ([4, 20], (36, 16), False),
                                                   ([5, 20], (16, 36), True)])
def test_closed_road_gradient_follows_travel(closed, start, vertical):
    style = {"kind": 116, "closed": closed, "pathgrad": [[0, 3], [255, 5]]}
    doc = F.Doc([F.Chunk("D", ops=[("STROKE", 1), ("WIDTH", 3), ("SSTYLE", 1, style),
                                   ("LSTYLE", 16320), ("RECT", (16, 16), 96, 64)])])
    doc.grammar = 2
    doc.canvas = dict(w=128, h=96, bg=2, ops=[])
    root = etree.fromstring(svgio.to_svg(doc).encode())
    axis = root.xpath("//*[local-name()='linearGradient']")[0]
    x, y, u, v = (float(axis.get(k)) for k in ("x1", "y1", "x2", "y2"))
    assert (x, y) == pytest.approx(start)
    assert (u == x and v > y) if vertical else (u > x and v == y)
