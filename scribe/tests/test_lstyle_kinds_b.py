"""Exact shared geometry and decoded RGBA vectors for roads, wires and torn paper."""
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
    for group, ids in (("Roads", roads), ("Wires", wires), ("Hand-drawn", {113})):
        assert {v["kind"] for v in VECTORS["groups"][group]} == ids
    assert set(DEFAULTS) == set(kinds.CATALOGUE)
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
