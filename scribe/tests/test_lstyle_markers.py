"""End-marker conformance cards and independent §7 geometry/state checks."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from lxml import etree

from scribe import format as F, linegeom as g, lstyle_markers as markers, render, svgio
from test_lstyle_kinds_a import points_hash, rgba


VECTOR_FILE = Path(__file__).resolve().parents[2] / "spec/vectors/lstyle_markers.json"
VECTORS = json.loads(VECTOR_FILE.read_bytes())


def record(start, end, flags=0, **parts):
    return dict(start_type=start, end_type=end, mflags=flags, **parts)


def card(kind, marks, ops, *, width=3, params=None):
    fields = {"kind": kind, "markers": marks}
    if params:
        fields["params"] = params
    doc = F.Doc([F.Chunk("D", ops=[("STROKE", 1), ("WIDTH", width), ("LSTYLE", 16320), *ops])])
    doc.grammar = 2
    doc.canvas = dict(w=128, h=64, bg=2, ops=[("SSTYLE", 1, fields)])
    return doc


class RecordingSVG(svgio.SvgBackend):
    def __init__(self):
        super().__init__()
        self.paths = []

    def draw(self, segs, fp, sp, width, st, evenodd, kind=None):
        self.paths.append(SimpleNamespace(points=[p for _, *pts in segs for p in pts],
                                          filled=bool(fp), ops=segs))
        super().draw(segs, fp, sp, width, st, evenodd, kind)


def drawing(doc):
    be = RecordingSVG()
    render.Interpreter(be).run(doc)
    root = etree.fromstring(be.svg().encode())
    assert not root.xpath("//*[local-name()='desc']")
    return be.paths[1:]  # the white canvas is common to every vector


def test_catalogue_coverage():
    for shape in ("straight", "curve"):
        assert {c["id"] for c in VECTORS["catalogue"] if c["shape"] == shape} == set(range(34))


@pytest.mark.parametrize("case", VECTORS["catalogue"] + VECTORS["cases"], ids=lambda c: c["name"])
def test_marker_vector(case, missing_recipe_art):
    if case["fields"].get("kind") == 128:
        missing_recipe_art(128)
    doc = F.decode(bytes.fromhex(case["card_hex"]), policy="reject")
    assert not doc.warnings
    assert doc.canvas["ops"] == [("SSTYLE", 1, case["fields"])]
    assert points_hash(drawing(doc)) == case["points_sha256"]
    assert hashlib.sha256(rgba(doc)).hexdigest() == case["rgba_sha256"]


LINE = [("MOVE", (16, 32)), ("LINE", (112, 32))]
CURVE = [("MOVE", (16, 32)), ("P_CUBIC", [(16, 2), (112, 62), (112, 32)]), ("P_END", 2)]


@pytest.mark.parametrize("k", [77, 90, 92, 96, 98, 99])
def test_decorated_dash_uses_ds(k):
    assert markers.default_size(k, {"params": {"PS": 50, "DS": 15}}, 3) == 7.5


@pytest.mark.parametrize("k,params,width,size", [
    (0, {"PS": 30}, 3, 12), (30, {}, 1, 4), (0, {}, 20, 63.5),
    (9, {}, 1, 4), (9, {"PS": 0}, 3, 6), (128, {"PS": 24}, 1, 12),
    (6, {}, 1, 4.5), (6, {"GAP": 19}, 1, 9.5), (114, {}, 1, 18),
])
def test_resolved_size(k, params, width, size):
    assert markers.default_size(k, {"params": params}, width) == size
    fixed, default = markers.ends(k, {"markers": record(1, 1, 1, start_size=11),
                                     "params": params}, width)
    assert (fixed.size, default.size) == (5.5, size)


@pytest.mark.parametrize("a,b", [(1, 2), (3, 17), (5, 13), (6, 7), (8, 9), (20, 21)])
def test_flags_flip_either_member_at_either_end(a, b):
    assert rgba(card(0, record(a, b, 96), LINE)) == rgba(card(0, record(b, a), LINE))
    assert rgba(card(0, record(a, a, 32), LINE)) == rgba(card(0, record(b, a), LINE))
    assert rgba(card(0, record(a, a, 64), LINE)) == rgba(card(0, record(a, b), LINE))


def test_offset_inset_and_opposite_tangents():
    marks = record(1, 13, 31, start_size=12, end_size=22, start_offset=8, end_offset=-6, inset=10)
    line, head, diamond = drawing(card(0, marks, LINE))
    assert line.points[0] == pytest.approx((21, 32))
    assert line.points[-1] == pytest.approx((107, 32))
    assert head.points[0] == (12, 32) and head.filled
    assert diamond.points[0] == (109, 32) and not diamond.filled
    assert head.points[1][0] == 18 and diamond.points[2][0] == 98


def test_open_circle_leaves_visible_background():
    doc = card(0, record(0, 17, 2, end_size=24), LINE)
    line, ring = drawing(doc)
    assert line.points[-1] == pytest.approx((100, 32))
    pixels = rgba(doc)
    assert pixels[4*(32*128+106):4*(32*128+106)+4] == bytes([255]*4)
    assert not ring.filled


def test_curve_one_sided_derivatives_and_consumed_carrier():
    marks = record(1, 1, 28, start_offset=4, end_offset=6, inset=512)
    heads = drawing(card(0, marks, CURVE))
    assert [h.points[0] for h in heads] == [(16, 34), (112, 29)]
    assert len(drawing(card(0, marks, [("MOVE", (16, 32)), ("LINE", (16, 32))]))) == 0


def test_wave_uses_displaced_tip_derivative_and_preserves_phase():
    marks = record(1, 1, 19, start_size=10, end_size=14, inset=8)
    original, = drawing(card(9, record(0, 0), LINE, params={"PS": 12, "PP": 32}))
    line, start, end = drawing(card(9, marks, LINE, params={"PS": 12, "PP": 32}))
    slope = -6*(g.sin_turn(1/1024)-g.sin_turn(0))*1024/16
    axis = g.unit((1, slope))
    for head, tip, sign, size in ((start, original.points[0], 1, 5),
                                  (end, original.points[-1], -1, 7)):
        assert head.points[0] == tip
        centre = g.lerp(head.points[1], head.points[2], .5)
        assert g.sub(centre, tip) == pytest.approx(g.mul(axis, sign*size), abs=1e-9)
    assert line.points[1:-1] and all(pt in original.points for pt in line.points[1:-1])
    displaced = drawing(card(9, marks, LINE, params={"PH": 64}))
    assert displaced[-2].points[0] == pytest.approx((16, 32-4*g.sin_turn(.25)))


@pytest.mark.parametrize("kind", [0, 9, 36, 114, 160, 128, 210])
def test_unknown_id_preserves_other_end_and_line(kind):
    assert rgba(card(kind, record(512, 8), LINE)) == rgba(card(kind, record(0, 8), LINE))


def test_closed_subpath_skipped_beside_open_subpath():
    path = [("MOVE", (8, 8)), ("P_LINE", (32, 12)), ("P_LINE", (12, 26)), ("P_CLOSE",),
            ("P_MOVE", (70, 36)), ("P_LINE", (100, 36)), ("P_END", 2)]
    ring, line, start, end = drawing(card(0, record(4, 4), path))
    assert ring.ops[-1] == ("Z",)
    assert line.points == [(70, 36), (100, 36)]
    assert [p.points[0][0] for p in (start, end)] == [70, 100]


def test_selection_restores_standalone_markers():
    # A row can explicitly suppress sticky MARKERS. Clearing the style restores them.
    doc = card(0, record(0, 0), LINE)
    doc[0].ops.insert(2, ("MARKERS", 1, 2, 8))
    doc[0].ops.extend([("LSTYLE", 0), *LINE])
    assert len(drawing(doc)) == 4
    doc = card(0, record(33, 33), [("MARKERS", 0, 0, 0), *LINE])
    assert len(drawing(doc)) == 1


@pytest.mark.parametrize("kind", sorted(render._KIND_GEOMETRY))
def test_all_builtins_accept_independent_marker(kind):
    # No inset on a tick. The underlying style (including drafting heads) is identical.
    body = drawing(card(kind, record(0, 0), LINE))
    paths = drawing(card(kind, record(0, 4), LINE))
    assert paths[:-1] == body
    assert len(paths[-1].points) == 2 and not paths[-1].filled


@pytest.mark.parametrize("kind", [61, 62, 64])
def test_drafting_heads_keep_drawn_positions_with_insets(kind):
    before = drawing(card(kind, record(0, 0), CURVE))
    after = drawing(card(kind, record(1, 8), CURVE))
    assert [p for p in before if p.filled] == [p for p in after[:-2] if p.filled]


@pytest.mark.parametrize("kind", [93, 103])
def test_sinusoidal_rails_use_derivative_at_tip(kind):
    fields = {"PS": 12, "PP": 32}
    body = drawing(card(kind, record(0, 0), LINE, params=fields))
    paths = drawing(card(kind, record(1, 0, 1, start_size=10), LINE, params=fields))
    head = paths[-1].points
    assert head[0] == body[0].points[0]
    slope = 6*(g.sin_turn(1/1024)-g.sin_turn(0))*1024/16
    assert g.sub(g.lerp(head[1], head[2], .5), head[0]) == pytest.approx(g.mul(g.unit((1, slope)), 5))


def test_row_marker_replaces_map_arrow_shortcut():
    view = ("MAPVIEW", (0, 0), 128, 64, 0, 0, 100000, 100000, 0, 32)
    def line(flags):
        return card(0, record(0, 33), [view, ("MLINE", 50000, 20000, 50000, 80000, flags, "")])
    shortcut, plain = line(16), line(0)
    assert rgba(shortcut) == rgba(plain)
    for doc in (shortcut, plain):
        doc[0].ops.remove(("LSTYLE", 16320))
    assert rgba(shortcut) != rgba(plain)


def test_mixed_recipe_fallback_preserves_closed_dash_direction(missing_recipe_art):
    missing_recipe_art(128)
    ring = [("MOVE", (8, 8)), ("P_LINE", (10, 45)), ("P_LINE", (43, 24)), ("P_CLOSE",)]
    tail = [("P_MOVE", (70, 32)), ("P_LINE", (110, 32)), ("P_END", 2)]
    doc = card(128, record(1, 8), ring + tail)
    doc.canvas["ops"][0][2]["dash"] = [8, 5]
    marked = rgba(doc)
    doc.canvas["ops"][0][2]["markers"] = record(0, 0)
    unmarked = rgba(doc)
    for y in range(64):
        begin = y*128*4
        assert marked[begin:begin+50*4] == unmarked[begin:begin+50*4]


def test_svg_preserves_transformed_open_and_filled_paths():
    marks = record(13, 1, 3, start_size=11, end_size=18)
    doc = card(128, marks, [("SCALE", 128, 192), *CURVE])
    root = etree.fromstring(svgio.to_svg(doc).encode())
    *body, diamond, arrow = root.xpath("//*[local-name()='path']")
    assert any("C" in path.get("d") for path in body)
    assert diamond.get("fill") == "none" and arrow.get("fill") != "none"
    assert diamond.get("stroke-dasharray") is None
    diamond_path, arrow_path = map(svgio.parse_path, (diamond.get("d"), arrow.get("d")))
    assert diamond_path[0] == ("M", (8, 24))
    assert diamond_path[2] == ("L", (8, 19.875))
    assert arrow_path[0] == ("M", (56, 24))
    assert diamond_path[-1] == arrow_path[-1] == ("Z",)


def test_inset_keeps_the_dash_phase_of_the_full_path():
    def dashes(marks):
        return [tuple(p.points) for p in drawing(card(1, marks, LINE))]
    base = set(dashes(record(0, 0)))
    inset = dashes(record(1, 0, 16, inset=20))
    assert len(inset) > 3
    assert all(d in base for d in inset[1:-1])


def test_marker_insets_clip_continuous_road_bands():
    marks = {"start_type": 1, "end_type": 17, "mflags": 16, "inset": 20}
    paths = drawing(card(116, marks, LINE))
    bands = [p for p in paths if p.filled and len(p.points) >= 4]
    edges = [p for p in paths if not p.filled and len(p.points) == 2]
    assert bands and edges
    band_x = [x for p in bands for x, _ in p.points]
    stroke_x = [x for p in edges for x, _ in p.points]
    assert min(band_x) == pytest.approx(min(stroke_x), abs=1e-6)
    assert max(band_x) == pytest.approx(max(stroke_x), abs=1e-6)
