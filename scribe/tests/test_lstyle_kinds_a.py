"""Shared kind vectors plus geometric and renderer-state invariants."""
import hashlib
import json
from math import copysign, floor, sin, tau
from pathlib import Path
import struct

import numpy as np
import pytest
from lxml import etree

from scribe import format as F, linegeom as g, lstyle_kinds_a as kinds, render, svgio

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "spec/vectors/lstyle_kinds_a.json").read_bytes())
DEFAULTS = [v for rows in VECTORS["groups"].values() for v in rows]
SCOPE = {*range(12), 17, 18, 19, *range(39, 90)}


def spine(name):
    ops = VECTORS["shapes"][name]
    if name == "s_curve":
        return g.Spine([[ops[0][1], *ops[1][1]]])
    if name == "polygon":
        return g.Spine.polyline([ops[0][1], *ops[1][1]], closed=True)
    make = {"circle": g.circle, "rect": g.rect}[name]
    return make(*ops[0][1], *ops[0][2:])


def points_hash(pieces):
    data = bytearray()
    for piece in pieces:
        data.extend(struct.pack("<I", len(piece.points)))
        for pt in piece.points:
            data.extend(struct.pack("<qq", *(int(copysign(floor(abs(n)*1024+.5), n)) for n in pt)))
    return hashlib.sha256(data).hexdigest()


def rgba(doc, seconds=0):
    info = {}
    surface = render.render_png(doc, t=seconds, info=info)
    assert not (info["incomplete"] or info["warnings"] or info["notices"]), info
    words = np.frombuffer(surface.get_data(), dtype=np.uint32)
    return np.stack([words >> n for n in (16, 8, 0, 24)], axis=-1).astype(np.uint8).tobytes()


def test_catalogue_and_vector_coverage():
    assert set(kinds.CATALOGUE) == SCOPE
    assert len(DEFAULTS) == len(SCOPE) == 66
    for group in kinds.GROUPS:
        assert {r["kind"] for r in VECTORS["groups"][group]} == {
            i for i, row in kinds.CATALOGUE.items() if row["group"] == group}
    assert len({v["rgba_sha256"] for v in DEFAULTS}) == 66
    assert {k for v in VECTORS["cases"] for k in v.get("fields", {}).get("params", {})} == {
        "PS", "PP", "GAP", "PH", "DU", "DA", "DP", "MC", "SD", "CY", "ST", "BT", "WD", "RT", "DS"}


@pytest.mark.parametrize("case", [*DEFAULTS, *VECTORS["cases"]], ids=lambda v: v["name"])
def test_kind_vector(case):
    wire = bytes.fromhex(case["card_hex"])
    doc = F.decode(wire, policy="reject")
    assert not doc.warnings
    seconds = case.get("seconds", 0)
    fields = case.get("fields", {})
    if "fields" in case:
        assert doc.canvas["ops"] == [("SSTYLE", 1, {"kind": case["kind"], **fields})]
    pieces = kinds.geometry(case["kind"], spine(case["shape"]), fields, width=1.5, seconds=seconds)
    assert points_hash(pieces) == case["points_sha256"]
    assert hashlib.sha256(rgba(doc, seconds)).hexdigest() == case["rgba_sha256"]
    if case["name"].startswith("changed "):
        default = next(c for c in DEFAULTS if c["kind"] == case["kind"])
        assert case["rgba_sha256"] != default["rgba_sha256"]


@pytest.mark.parametrize("case", DEFAULTS, ids=lambda v: v["name"])
def test_svg_selected_kind(case):
    doc = F.decode(bytes.fromhex(case["card_hex"]))
    root = etree.fromstring(svgio.to_svg(doc).encode())
    paths = root.xpath("//*[local-name()='path']")
    assert not root.xpath("//*[local-name()='desc']")
    if case["kind"] == 0:
        assert len(paths) == 1 and "C" in paths[0].get("d")
        return
    pieces = kinds.geometry(case["kind"], spine("s_curve"), width=1.5)
    assert len(paths) == len(pieces)
    for path, piece in zip(paths, pieces):
        ops = svgio.parse_path(path.get("d"))
        points = [p for _, *pts in ops for p in pts]
        np.testing.assert_allclose(points, piece.points, rtol=0, atol=5.1e-9)
        assert (ops[-1][0] == "Z") == piece.closed
        assert (path.get("fill") != "none") == piece.filled


def test_sine_on_curve_at_two_zooms():
    sp = spine("s_curve")
    for zoom in (1, 16):
        pts = np.array(kinds.geometry(9, sp, zoom=zoom)[0].points)
        a = pts[:-1]
        delta = pts[1:]-a
        lengths = (delta*delta).sum(axis=1)
        for s in np.linspace(0., sp.length, 1025):
            q = sp.point(s, -4*sin(tau*s/14))
            t = np.clip(((q-a)*delta).sum(axis=1)/lengths, 0, 1)
            assert np.min(np.linalg.norm(q-(a+t[:, None]*delta), axis=1)) <= g.tolerance(zoom)


def test_wave_jumps_are_normals_on_a_curve():
    sp = spine("s_curve")
    pts = kinds.geometry(50, sp)[0].points
    duty_end = 16*128/255
    a, b = sp.point(duty_end, -4), sp.point(duty_end, 4)
    assert any(g.length(g.sub(p, a)) < 1e-9 and g.length(g.sub(q, b)) < 1e-9
               for p, q in zip(pts, pts[1:]))


def test_ps_pp_width_and_ds_are_independent():
    sp = g.Spine.polyline([(0, 0), (100, 0)])
    dots = kinds.geometry(3, sp, {"params": {"PS": 10, "PP": 16}}, width=7)
    assert [p.start for p in dots] == list(range(0, 101, 8))
    for p in dots:
        assert p.filled and p.closed
        assert max(x for x, y in p.points) - min(x for x, y in p.points) == pytest.approx(5)
    link = kinds.geometry(77, sp)
    large = kinds.geometry(77, sp, {"params": {"DS": 32}})
    assert [p.points for p in link if not p.filled] == [p.points for p in large if not p.filled]
    assert [p.start for p in link if p.filled] == [p.start for p in large if p.filled]
    assert max(y for p in large if p.filled for x, y in p.points) == pytest.approx(
        2*max(y for p in link if p.filled for x, y in p.points))


def test_custom_dash_ratio_and_override():
    sp = g.Spine.polyline([(0, 0), (100, 0)])
    p = kinds.geometry(49, sp, {"params": {"PS": 88}})
    assert [round(r.end-r.start) for r in p[:2]] == [44, 10]
    p = kinds.geometry(49, sp, {"params": {"PS": 88}, "dash": [8, 3]})
    assert [(r.start, r.end) for r in p[:2]] == [(0, 8), (11, 19)]


def test_motion_wrap_static_and_absolute_bits():
    sp = g.Spine.polyline([(0, 0), (80, 0)])
    fields = {"params": {"BT": [3, "a0"]}, "motion": 8}
    def coords(t):
        return kinds.geometry(88, sp, fields, seconds=t)[0].points
    # MSB-first 101, with pattern identities advancing by one at each 12 units.
    for t, first in [(0, -4), (5, 4), (6, -4)]:
        pts = coords(t)
        assert pts[0] == (0, first)
        assert pts[-1][0] == 80
    assert coords(0) == coords(6)


def test_outside_ticks_reverse_with_ring_winding():
    sp = g.rect(0, 0, 60, 24)
    for closed in ([0], [1]):
        pieces = kinds.geometry(17, sp, {"closed": closed})
        for p in pieces[1:]:
            x, y = p.points[-1]
            assert x < 0 or x > 60 or y < 0 or y > 24


def card(ops, rows=()):
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    doc.canvas = dict(w=100, h=60, bg=2, ops=list(rows))
    return doc


@pytest.mark.parametrize("kind", [13, 101, 109, 128, 150, 168, 197, 200, 16324])
def test_other_families_keep_the_base_stroke(kind, missing_recipe_art):
    draw = [("MOVE", (12, 20)), ("LINE", (88, 40))]
    _, dash = kinds.resolve(kind, {})
    base = rgba(card([("DASH", dash), *draw]))
    if kind in render.recipes.RECIPE_KINDS:
        missing_recipe_art(kind)
    assert rgba(card([("LSTYLE", kind), *draw])) == base


def test_scoped_selection_and_fill():
    ops = [("FILL", 5), ("PUSH",), ("LSTYLE", 45), ("RECT", (10, 8), 60, 22),
           ("POP",), ("MOVE", (4, 50)), ("LINE", (95, 50))]
    root = etree.fromstring(svgio.to_svg(card(ops)).encode())
    assert root[-1].tag.endswith("line")
    assert root[-2].tag.endswith("path")
    assert any(p.get("fill") not in ("none", None) for p in root if p.tag.endswith("path"))


def test_limits_draw_whole_base_line_and_notice():
    ops = [("LSTYLE", 16320), ("MOVE", (4, 15)), ("LINE", (95, 15))]
    doc = card(ops, [("SSTYLE", 1, {"kind": 51, "params": {"CY": 2001}})])
    backend = svgio.SvgBackend()
    it = render.Interpreter(backend)
    it.run(doc)
    assert it.warnings == ["Line style cycles per path exceeds 2000."]
    assert '<line x1="4" y1="15" x2="95" y2="15"' in backend.svg()


def test_gradient_and_glow_cover_paint_joins_once():
    rows = [("COLOR", 16, 240, 0, 0), ("COLOR", 17, 0, 0, 240),
            ("SSTYLE", 1, {"kind": 0, "pathgrad": [[0, 17], [255, 18]], "glow": [6, 2],
                           "profile": [[0, 8], [255, 14]]})]
    doc = card([("LSTYLE", 16320), ("MOVE", (5, 25)), ("LINE", (95, 25))], rows)
    rgb = np.frombuffer(rgba(doc), dtype=np.uint8).reshape(60, 100, 4)
    # Any hole between two independently antialiased paint sections exposes green
    # from the white understroke. The entire core lies inside the taper.
    core = rgb[24:26, 7:93]
    assert core[:, :, 1].max() == 0
    assert np.max(np.abs(core[:, :, 0].astype(int) + core[:, :, 2] - 240)) <= 1
    svg = etree.fromstring(svgio.to_svg(doc).encode())
    assert len(svg.xpath("./*[local-name()='path']")) == 3  # two understrokes and one silhouette
    assert svg.xpath("//*[local-name()='pattern']/*[local-name()='path']")


@pytest.mark.parametrize("kind", [7, 8, 9, *range(50, 59), *range(79, 90)])
def test_waveforms_follow_their_source_on_an_s_curve(kind):
    from math import cos, exp, log

    sp = spine("s_curve")
    p = kinds.parameters(kind, {})
    pp = p["PP"]
    pts = np.array(kinds.geometry(kind, sp)[0].points)
    a = pts[:-1]
    delta = pts[1:]-a
    denom = np.maximum((delta*delta).sum(axis=1), 1e-24)
    for s in np.linspace(0.001, sp.length-0.001, 257):
        k = floor(s/pp)
        u = s/pp-k
        sine = sin(tau*u)
        if kind in (7, 9):
            v = sine
        elif kind in (8, 51):
            v = 1-4*abs((u+.25)%1-.5)
        elif kind in (50, 53):
            v = 1 if u < p["DU"]/255 else -1 if kind == 50 else 0
        elif kind in (52, 79):
            v = (2*u-1) * (1 if kind == 52 else -1)
        elif kind == 54:
            v = sine*exp(-p["DA"]*s/(16*pp))
        elif kind == 55:
            v = sine*(1-p["DP"]/510*(1+cos(tau*p["MC"]/8*s/sp.length)))
        elif kind == 56:
            v = sin(tau*u+p["DP"]/16*sin(tau*p["MC"]/8*s/sp.length))
        elif kind == 57:
            slope = (p["RT"]/16-1)/sp.length
            v = sin(tau*log(1+slope*s)/(slope*pp))
        elif kind == 58:
            j = floor(2*s/pp)
            levels = [next(g.unit_stream(p["SD"], kind, h))/2**31-1 for h in (j, j+1)]
            v = levels[0] + (levels[1]-levels[0])*(2*s/pp-j)
        elif kind in (80, 81):
            v = max(0, sine) if kind == 80 else abs(sin(tau*u/2))
        elif kind == 82:
            v = 2*floor(u*p["ST"])/(p["ST"]-1)-1
        elif kind in (83, 84):
            v = exp(-p["DA"]/16*u)
            if kind == 84:
                v = 1-v
        elif kind == 85:
            duty = p["DU"]/255
            seed = next(g.unit_stream(p["SD"], kind, k))/2**32
            v = int(u < duty+(seed-.5)*min(duty, 1-duty))
        elif kind == 86:
            v = exp(-.5*((u-.5)/(p["DU"]/255))**2)
        elif kind == 87:
            v = np.interp(u, *zip(*kinds.ECG))
        else:
            v = 1 if next(g.unit_stream(p["SD"], kind, k)) >> 31 else -1
            if kind == 89 and u >= .5:
                v = -v
        q = sp.point(s, -p["PS"]*v)
        along = np.clip(((q-a)*delta).sum(axis=1)/denom, 0, 1)
        assert np.linalg.norm(q-(a+along[:, None]*delta), axis=1).min() <= .05


def test_dash_wrapping_at_rect_seam_has_one_join():
    ring = g.rect(0, 0, 40, 20)
    # Six fitted periods, with the authored corner inside an on interval.
    runs = kinds.geometry(1, ring, {"params": {"PH": 64}})
    assert len(runs) == 6
    wrapped = next(p for p in runs if p.start > p.end)
    assert wrapped.points[0] == pytest.approx((0, 5))
    assert wrapped.points[-1] == pytest.approx((9, 0))
    assert (0, 0) in wrapped.points[1:-1]


def test_explicit_dash_updates_selected_dash_kind():
    ops = [("LSTYLE", 1), ("DASH", [5, 3]), ("MOVE", (2, 14)), ("LINE", (96, 14))]
    assert rgba(card(ops)) == rgba(card(ops[1:]))


def test_zero_length_dashes_draw_dots_when_caps_show_them():
    sp = g.Spine.polyline([(0, 0), (100, 0)])
    dots = kinds.geometry(1, sp, {"dash": [0, 6]})
    assert len(dots) == 17 and all(p.start == p.end and p.points == [p.points[0]]*2 for p in dots)
    line = [("MOVE", (2, 14)), ("LINE", (96, 14))]
    for capjoin in (0, 1, 2):
        styled = [("STROKE", 1), ("WIDTH", 3), ("CAPJOIN", capjoin), ("LSTYLE", 1),
                  ("DASH", [0, 6]), *line]
        native = [("STROKE", 1), ("WIDTH", 3), ("CAPJOIN", capjoin), ("DASH", [0, 6]), *line]
        assert rgba(card(styled)) == rgba(card(native))
    assert rgba(card([("STROKE", 1), ("WIDTH", 3), ("CAPJOIN", 1), ("LSTYLE", 1),
                      ("DASH", [0, 6]), *line])) != rgba(card([("STROKE", 1), *line]))


def test_pathgrad_keeps_the_twin_lead_central_band_opacity():
    ops = [("STROKE", 1), ("WIDTH", 3), ("SSTYLE", 1, {"kind": 72, "pathgrad": [[0, 3], [255, 5]]}),
           ("LSTYLE", 16320), ("MOVE", (2, 14)), ("LINE", (96, 14)), ("P_END", 2)]
    root = etree.fromstring(svgio.to_svg(card(ops)).encode())
    gradients = root.xpath("//*[local-name()='linearGradient']")
    faded = [g for g in gradients if g.xpath("./*[local-name()='stop']/@stop-opacity") == ["0.25", "0.25"]]
    assert gradients and len(faded) * 3 == len(gradients)


@pytest.mark.parametrize("fields", [
    {"pathgrad": [[0, 3], [128, 4], [255, 5]]},
    {"profile": [[0, 8], [128, 9], [255, 8]]},
])
def test_paint_split_preserves_inner_and_outer_miters(fields):
    sp = g.Spine.polyline([(0, 0), (128, 0), (128, 127)])
    plain = kinds.geometry(6, sp)
    pieces = kinds.geometry(6, sp, fields)
    for rail in plain:
        before = next(p for p in pieces if p.index == rail.index and p.end == 128)
        after = next(p for p in pieces if p.index == rail.index and p.start == 128)
        assert before.points[-1] == after.points[0] == rail.points[1]


def test_gradient_on_square_keeps_all_corners_and_closes_both_rails():
    square = g.rect(0, 0, 32, 32)
    pieces = kinds.geometry(6, square, {"pathgrad": [[0, 3], [255, 5]]})
    for plain in kinds.geometry(6, square):
        rail = [p for p in pieces if p.index == plain.index]
        assert [p.points[0] for p in rail if p.start % 32 == 0] == plain.points[:-1]
        assert all(p.points[-1] == q.points[0] for p, q in zip(rail, rail[1:] + rail[:1]))
