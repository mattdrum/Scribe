"""GPX / KML / GeoJSON map importer (scribe.geo_import): parsing, round-trip fidelity, clean failures."""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scribe import format as F          # noqa: E402
from scribe import geo_import as GI     # noqa: E402

DATA = Path(__file__).parent / "data" / "geo"
TOL = GI.DEFAULT_TOL_M                  # 8 m
QUANT = GI.quant_bound_m()              # ~0.79 m worst-case at standard precision
REPO_ROOT = Path(__file__).resolve().parents[2]

ALL_FILES = sorted(p.name for p in DATA.iterdir())


# ---------------------------------------------------------------- helpers

def build(name, tol=TOL):
    """parse -> to_doc -> encode -> decode (the round trip the tests assert on)."""
    imp = GI.parse(DATA / name)
    doc = GI.to_doc(imp, tolerance_m=tol).build()
    return imp, F.decode(F.encode(doc))


def recs(d2):
    return [op for c in d2 if c.type == "r" for op in c.ops]


def by_kind(d2, kind):
    return [op for op in recs(d2) if op[0] == kind]


_REF = (41.73, -72.71)                  # local equirectangular reference (accurate < 0.1% over a few km)


def _xy(la, lo):
    R = 6371008.8
    return (math.radians(lo - _REF[1]) * math.cos(math.radians(_REF[0])) * R,
            math.radians(la - _REF[0]) * R)


def dist_m(a, b):
    x1, y1 = _xy(*a)
    x2, y2 = _xy(*b)
    return math.hypot(x1 - x2, y1 - y2)


def min_dist_to_polyline(pt, pts):
    """Min distance (m) from pt to the polyline through pts (local-XY point-segment distances)."""
    px, py = _xy(*pt[:2])
    xy = [_xy(*p[:2]) for p in pts]
    best = math.inf
    for (ax, ay), (bx, by) in zip(xy, xy[1:]):
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            continue
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - (ax + t * dx), py - (ay + t * dy)))
    return best


def gtrack_points(op):
    """Decoded GTRACK op ["GTRACK", tid, name, flags, segs] -> flat [(lat, lon), ...]."""
    out = []
    for seg in op[4]:
        for p in seg:
            out.append((p[0] / 1e5, p[1] / 1e5))
    return out


def route_points(op):
    """Decoded ROUTE op ["ROUTE", rid, name, flags, items] -> [(lat, lon), ...] (inline items only)."""
    pts = []
    for it in op[4]:
        assert it[0] == "p", f"expected inline route item, got {it!r}"
        pts.append((it[1] / 1e5, it[2] / 1e5))
    return pts


def area_rings(op):
    """Decoded AREA op ["AREA", aid, name, flags, rings] -> [[(lat, lon), ...], ...]."""
    return [[(la / 1e5, lo / 1e5) for la, lo in ring] for ring in op[4]]


def mapview(d2):
    for c in d2:
        if c.type == "D":
            for op in c.ops:
                if op[0] == "MAPVIEW":
                    return op
    raise AssertionError("no MAPVIEW op found")


# ---------------------------------------------------------------- per-format parsing

def test_gpx_waypoints_parse():
    imp, _ = build("newington_waypoints.gpx")
    wpts = [f for f in imp.features if f.kind == "wpt"]
    assert len(wpts) == 5 and not imp.skipped
    names = {w.name for w in wpts}
    assert {"W1AW", "K2XYZ", "WA4XAB", "KA0XTT", "W1QTH"} <= names
    by_name = {w.name: w for w in wpts}
    assert by_name["W1AW"].ele == 93 and by_name["W1AW"].time is not None
    assert by_name["WA4XAB"].sym == "house"


def test_gpx_route_parse():
    imp, _ = build("fn31_route.gpx")
    routes = [f for f in imp.features if f.kind == "route"]
    assert len(routes) == 1 and not imp.skipped
    r = routes[0]
    assert r.name == "K2XYZ to WA4XAB" and len(r.pts) == 4
    assert dist_m(r.pts[0], (41.738, -72.695)) < 1e-3      # K2XYZ start
    assert dist_m(r.pts[-1], (41.713, -72.735)) < 1e-3     # WA4XAB end


def test_gpx_track_parse():
    imp, _ = build("newington_track.gpx")
    tracks = [f for f in imp.features if f.kind == "track"]
    assert len(tracks) == 1 and not imp.skipped
    t = tracks[0]
    assert t.name == "Newington walk"
    assert [len(s) for s in t.segs] == [30, 20]
    assert all(p[2] is not None and p[3] is not None for seg in t.segs for p in seg)


def test_kml_places_parse():
    imp, _ = build("newington_places.kml")
    wpts = [f for f in imp.features if f.kind == "wpt"]
    assert len(wpts) == 4 and not imp.skipped
    names = {w.name for w in wpts}
    assert {"K2XYZ", "W1QTH", "KA0XTT"} <= names
    unnamed = [w for w in wpts if w.name not in ("K2XYZ", "W1QTH", "KA0XTT")]
    assert len(unnamed) == 1 and unnamed[0].name.startswith("Newington CT")   # folder-name fallback
    by_name = {w.name: w for w in wpts}
    assert by_name["W1QTH"].ele == 93


def test_kml_lines_parse():
    imp, _ = build("fn31_lines.kml")
    routes = [f for f in imp.features if f.kind == "route"]
    tracks = [f for f in imp.features if f.kind == "track"]
    areas = [f for f in imp.features if f.kind == "area"]
    assert not imp.skipped and len(routes) == 1 and len(tracks) == 1 and len(areas) == 1
    assert routes[0].name == "WA4XAB to W1AW" and len(routes[0].pts) == 4
    assert tracks[0].name == "Hill climb" and len(tracks[0].segs[0]) == 8
    assert all(p[2] is not None for p in tracks[0].segs[0])                    # KML altitude -> elevation
    assert [len(r) for r in areas[0].rings] == [5, 4]                          # outer ring + hole


def test_geojson_points_parse():
    imp, _ = build("newington_points.geojson")
    wpts = [f for f in imp.features if f.kind == "wpt"]
    assert len(wpts) == 5 and not imp.skipped
    names = {w.name for w in wpts}
    assert {"W1AW", "K2XYZ", "WA4XAB", "KA0XTT"} <= names and "" in names      # unnamed feature keeps marker


def test_geojson_geometry_parse():
    imp, _ = build("fn31_geometry.geojson")
    routes = [f for f in imp.features if f.kind == "route"]
    areas = [f for f in imp.features if f.kind == "area"]
    assert not imp.skipped and len(routes) == 3 and len(areas) == 3
    by_name = {r.name: r for r in routes}
    assert len(by_name["Route A"].pts) == 5
    legs = [r for r in routes if r.name == "Two legs"]
    assert all(len(r.pts) == 3 for r in legs)                                  # MultiLineString -> one route per part
    pond = next(a for a in areas if a.name == "Field with pond")
    assert [len(r) for r in pond.rings] == [6, 4]                              # hole preserved
    twins = [a for a in areas if a.name == "Twin fields"]
    assert len(twins) == 2 and all(len(a.rings[0]) == 4 for a in twins)        # MultiPolygon -> one area per part


# ---------------------------------------------------------------- round-trip fidelity

@pytest.mark.parametrize("name", ALL_FILES)
def test_roundtrip_decodes_cleanly(name):
    imp, d2 = build(name)
    assert recs(d2), "no records survived the round trip"
    mv = mapview(d2)
    la0, lo0, la1, lo1 = (mv[4] / 1e5, mv[5] / 1e5, mv[6] / 1e5, mv[7] / 1e5)
    for f in imp.features:
        pts = GI._all_points([f])
        assert all(la0 <= la <= la1 and lo0 <= lo <= lo1 for la, lo in pts), \
            f"{name}: feature outside the auto-fitted view bounds"


def _source_wpts(name):
    imp, d2 = build(name)
    return [(f.lat, f.lon) for f in imp.features if f.kind == "wpt"], by_kind(d2, "WPT")


@pytest.mark.parametrize("name", ["newington_waypoints.gpx", "newington_places.kml", "newington_points.geojson"])
def test_roundtrip_waypoints_within_tolerance(name):
    src, decoded = _source_wpts(name)
    assert len(src) == len(decoded)
    used = set()
    for la, lo in src:
        best_i, best_d = None, math.inf
        for i, op in enumerate(decoded):
            if i in used:
                continue
            d = dist_m((la, lo), (op[2] / 1e5, op[3] / 1e5))
            if d < best_d:
                best_i, best_d = i, d
        assert best_d <= QUANT + 1e-6, f"{name}: waypoint off by {best_d:.3f} m"
        used.add(best_i)


def test_roundtrip_sub_quantized_waypoints_within_bound():
    """Full-precision (7-decimal) coordinates: quantization error must stay inside the bound."""
    gpx = ('<gpx version="1.1">'
           '<wpt lat="41.7290314" lon="-72.7080562"><name>W1AW</name></wpt>'
           '<wpt lat="41.7380981" lon="-72.6950127"><name>K2XYZ</name></wpt>'
           '</gpx>')
    imp = GI.parse(gpx)
    d2 = F.decode(F.encode(GI.to_doc(imp).build()))
    src = [(f.lat, f.lon) for f in imp.features]
    decoded = by_kind(d2, "WPT")
    assert len(src) == len(decoded)
    used = set()
    for la, lo in src:
        best_i, best_d = None, math.inf
        for i, op in enumerate(decoded):
            if i in used:
                continue
            d = dist_m((la, lo), (op[2] / 1e5, op[3] / 1e5))
            if d < best_d:
                best_i, best_d = i, d
        assert 0.0 < best_d <= QUANT + 1e-6, f"waypoint error {best_d:.4f} m outside quantization bound"
        used.add(best_i)


def test_roundtrip_track_deviation_le_tolerance():
    imp, d2 = build("newington_track.gpx")
    src_pts = [p[:2] for seg in imp.features[0].segs for p in seg]
    decoded = gtrack_points(by_kind(d2, "GTRACK")[0])
    worst = max(min_dist_to_polyline(p, decoded) for p in src_pts)
    assert worst <= TOL + QUANT and worst < 10.0, f"track deviation {worst:.3f} m exceeds tolerance"


def test_roundtrip_kml_track_deviation_le_tolerance():
    imp, d2 = build("fn31_lines.kml")
    track = next(f for f in imp.features if f.kind == "track")
    src_pts = [p[:2] for p in track.segs[0]]
    decoded = gtrack_points(by_kind(d2, "GTRACK")[0])
    worst = max(min_dist_to_polyline(p, decoded) for p in src_pts)
    assert worst <= TOL + QUANT and worst < 10.0


def test_roundtrip_route_deviation_le_tolerance():
    imp, d2 = build("fn31_geometry.geojson")
    routes_src = [f for f in imp.features if f.kind == "route"]
    decoded_routes = by_kind(d2, "ROUTE")
    assert len(routes_src) == len(decoded_routes)
    for src, op in zip(sorted(routes_src, key=lambda f: f.name), sorted(decoded_routes, key=lambda o: o[1])):
        pts = route_points(op)
        worst = max(min_dist_to_polyline(p, pts) for p in src.pts)
        assert worst <= TOL + QUANT
        assert dist_m(src.pts[0], pts[0]) <= QUANT and dist_m(src.pts[-1], pts[-1]) <= QUANT


def test_roundtrip_area_vertices_preserved():
    imp, d2 = build("fn31_geometry.geojson")
    areas_src = [f for f in imp.features if f.kind == "area"]
    decoded_areas = by_kind(d2, "AREA")
    assert len(areas_src) == len(decoded_areas)
    for src, op in zip(sorted(areas_src, key=lambda f: f.name), sorted(decoded_areas, key=lambda o: o[1])):
        rings = area_rings(op)
        assert len(rings) == len(src.rings)
        for s_ring, d_ring in zip(src.rings, rings):
            assert len(d_ring) == len(s_ring)                    # areas are never simplified
            assert max(dist_m(a, b) for a, b in zip(s_ring, d_ring)) <= QUANT + 1e-6


def test_view_aspect_matches_mercator():
    imp, d2 = build("newington_track.gpx")
    mv = mapview(d2)
    w, h = mv[2], mv[3]
    la0, lo0, la1, lo1 = (mv[4] / 1e5, mv[5] / 1e5, mv[6] / 1e5, mv[7] / 1e5)
    ratio = (GI._merc_y(la1) - GI._merc_y(la0)) / math.radians(lo1 - lo0)
    assert abs(h / w - ratio) / ratio < 0.02                     # canvas follows the projected aspect


def test_tolerance_zero_keeps_all_points():
    imp = GI.parse(DATA / "newington_track.gpx")
    n_src = sum(len(s) for s in imp.features[0].segs)
    _, d0 = build("newington_track.gpx", tol=0.0)
    assert len(gtrack_points(by_kind(d0, "GTRACK")[0])) == n_src     # no simplification at all
    _, d8 = build("newington_track.gpx")
    assert len(gtrack_points(by_kind(d8, "GTRACK")[0])) < n_src      # straight legs collapse to corners


# ---------------------------------------------------------------- malformed input fails cleanly

def test_malformed_gpx_xml():
    with pytest.raises(ValueError):
        GI.parse("<gpx><wpt lat='41.7' lon='-72.7'</wpt>")          # unclosed tags


def test_doctype_bomb_refused():
    bad = '<?xml version="1.0"?>\n<!DOCTYPE gpx [<!ENTITY x "y">]>\n<gpx></gpx>'
    with pytest.raises(ValueError, match="DOCTYPE|ENTITY"):
        GI.parse(bad)


def test_malformed_json():
    with pytest.raises(ValueError, match="JSON"):
        GI.parse("{not json", fmt="geojson")


def test_geojson_bad_coordinates():
    fc = lambda coords: json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": coords}}]})
    with pytest.raises(ValueError):
        GI.parse(fc(["abc", "def"]))                                # non-numeric
    with pytest.raises(ValueError):
        GI.parse(fc([float("inf"), 41.7]))                          # not finite
    with pytest.raises(ValueError):
        GI.parse(fc([41.7]))                                        # missing lon


def test_gpx_missing_lon():
    with pytest.raises(ValueError):
        GI.parse('<gpx version="1.1"><wpt lat="41.7"></wpt></gpx>')


def test_no_features_fails_cleanly():
    with pytest.raises(ValueError, match="no mappable features"):
        GI.parse("<gpx version='1.1'></gpx>")
    with pytest.raises(ValueError, match="no mappable features"):
        GI.parse('{"type": "FeatureCollection", "features": []}')


# ---------------------------------------------------------------- behaviour

def test_label_truncation():
    long_name = "W" * 300
    gpx = f'<gpx version="1.1"><wpt lat="41.729" lon="-72.708"><name>{long_name}</name></wpt>\n' \
          '<wpt lat="41.730" lon="-72.709"><name>W1AW</name></wpt></gpx>'
    imp = GI.parse(gpx)
    doc = GI.to_doc(imp).build()
    names = [op[7] for op in by_kind(F.decode(F.encode(doc)), "WPT")]
    trunc = [n for n in names if n.endswith("...")]
    assert len(trunc) == 1 and trunc[0].startswith("W") and len(trunc[0]) < 300   # long name shortened
    assert "W1AW" in names                                          # short labels untouched


def test_skipped_features_counted():
    kml = '''<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
      <Placemark><name>Ghost</name></Placemark>
      <Placemark><name>Thin field</name><Polygon><outerBoundaryIs><LinearRing>
        <coordinates>-72.7,41.7 -72.69,41.7</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
      <Placemark><name>W1AW</name><Point><coordinates>-72.708,41.729</coordinates></Point></Placemark>
    </Document></kml>'''
    imp = GI.parse(kml)
    assert len(imp.features) == 1 and imp.features[0].kind == "wpt"
    assert len(imp.skipped) == 2 and all("Ghost" in s or "Thin field" in s for s in imp.skipped)
    doc = GI.to_doc(imp).build()                                    # the rest still builds
    assert recs(F.decode(F.encode(doc)))


def test_all_skipped_fails_cleanly():
    kml = '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Placemark><name>Ghost</name></Placemark>' \
          '</Document></kml>'
    with pytest.raises(ValueError, match="no mappable features"):
        GI.parse(kml)


def test_cli_reports_size_and_counts(tmp_path):
    out = tmp_path / "w.sbrd"
    png = tmp_path / "w.png"
    r = subprocess.run([sys.executable, str(Path(__file__).parent.parent / "scribe.py"), "geo2sbrd", str(DATA / "newington_waypoints.gpx"),
                        str(out), "--png", str(png)], capture_output=True, text=True, cwd=REPO_ROOT)
    assert r.returncode == 0, r.stderr
    m = re.search(r"(\d+) bytes \(file form\): (\d+) waypoints", r.stdout)
    assert m and int(m.group(1)) == out.stat().st_size and m.group(2) == "5"
    assert png.exists() and png.stat().st_size > 0


def test_detect_format():
    assert GI.detect_format("", hint="a.GPX") == "gpx"
    assert GI.detect_format("<?xml version='1.0'?><kml>", hint="x.xml") == "kml"
    assert GI.detect_format('{"type": "Point"}', hint="x.txt") == "geojson"
    with pytest.raises(ValueError):
        GI.detect_format("hello world", hint="x.txt")
