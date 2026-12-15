"""Maps, step 2: WGS84 ellipsoidal geodesics (Karney), per-record precision, datum, WMM declination, layers."""
import datetime
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import samples3 as S3
from scribe import format as F, geodesy as G, magnetic as MAG, maps, layers as LAY, mapdraw
from scribe.builder import Builder
from scribe.format import encode, decode
from scribe.maps import MapBuilder, Prec
from scribe.render import render_png, surface_to_pil

HOME = S3.HOME


def recs(doc):
    return [op for c in doc if c.type == "r" for op in c.ops]


# ------------------------------------------------------------------ (a) geodesy
def test_karney_reference_values():
    e = G.WGS84
    # geographiclib documentation example: Wellington -> Salamanca, 19959679.267 m
    s, a1, a2 = e.inverse(-41.32, 174.81, 40.96, -5.50)
    assert s * 1000 == pytest.approx(19959679.267, abs=1e-3)
    assert a1 == pytest.approx(161.06767, abs=1e-5)
    # Geoscience Australia GDA94 manual: Flinders Peak -> Buninyong, 54972.271 m, azimuth 306 52 05.37
    dms = lambda d, m, sec: d + m / 60 + sec / 3600
    la1, lo1 = -dms(37, 57, 3.72030), dms(144, 25, 29.52440)
    la2, lo2 = -dms(37, 39, 10.15610), dms(143, 55, 35.38390)
    s, a1, _ = e.inverse(la1, lo1, la2, lo2)
    assert s * 1000 == pytest.approx(54972.271, abs=2e-3)
    assert a1 == pytest.approx(dms(306, 52, 5.37), abs=0.02 / 3600)


def test_matches_independent_karney_implementation_pyproj():
    pyproj = pytest.importorskip("pyproj")          # PROJ's C implementation of the same algorithm
    g = pyproj.Geod(ellps="WGS84")
    rng = random.Random(5)
    worst = 0.0
    for _ in range(300):
        la1, la2 = rng.uniform(-89, 89), rng.uniform(-89, 89)
        lo1, lo2 = rng.uniform(-180, 180), rng.uniform(-180, 180)
        az1, _, d = g.inv(lo1, la1, lo2, la2)
        s, a1, _ = G.WGS84.inverse(la1, lo1, la2, lo2)
        worst = max(worst, abs(s * 1000 - d))
        assert abs(((a1 - az1 + 180) % 360) - 180) < 1e-8
    assert worst < 1e-6                           # sub-micrometre agreement
    # area of a 1x1 degree cell on the equator
    sq = [(0, 0), (0, 1), (1, 1), (1, 0)]
    pa = abs(g.polygon_area_perimeter([p[1] for p in sq], [p[0] for p in sq])[0]) / 1e6
    assert G.WGS84.ring_area_km2(sq) == pytest.approx(pa, rel=1e-12)


def test_ellipsoid_is_the_default_and_differs_from_the_sphere():
    la, lo, _, _ = maps.from_maidenhead("JN58")
    de = maps.dist_km(*HOME, la, lo)
    ds = G.SPHERE.dist_km(*HOME, la, lo)
    assert maps.current_earth() is G.WGS84
    assert 0.0005 < abs(de - ds) / ds < 0.006                # the sphere is off by up to ~0.5 %
    with maps.earth_ctx("sphere"):
        assert maps.dist_km(*HOME, la, lo) == pytest.approx(ds, rel=1e-12)
    assert maps.dist_km(*HOME, la, lo) == pytest.approx(de, rel=1e-12)
    # equatorial and polar radius: a degree of arc is longer at the pole
    assert G.WGS84.dist_km(89, 0, 90, 0) > G.WGS84.dist_km(0, 0, 1, 0) + 0.5


def test_direct_inverse_roundtrip_to_nanometres():
    rng = random.Random(9)
    for _ in range(100):
        la, lo, brg, d = rng.uniform(-80, 80), rng.uniform(-180, 180), rng.uniform(0, 360), rng.uniform(1e-3, 19000)
        la2, lo2 = G.WGS84.dest(la, lo, brg, d)
        assert G.WGS84.dist_km(la, lo, la2, lo2) == pytest.approx(d, abs=1e-8)


def test_geodesic_line_points_are_on_the_geodesic_and_equally_spaced():
    pts = maps.gc_points(*HOME, 48.1, 11.5, 16)
    total = maps.dist_km(*HOME, 48.1, 11.5)
    for p in pts:
        assert maps.dist_km(*HOME, *p) + maps.dist_km(*p, 48.1, 11.5) == pytest.approx(total, abs=1e-6)
    legs = [maps.dist_km(*a, *b) for a, b in zip(pts, pts[1:])]
    assert max(legs) - min(legs) < 1e-6


def test_rhumb_is_constant_bearing_and_longer_than_the_geodesic():
    la2, lo2 = 51.0, 0.0
    s, az = maps.rhumb(36.0, -82.0, la2, lo2)
    assert s > maps.dist_km(36.0, -82.0, la2, lo2)
    pts = maps.rhumb_points(36.0, -82.0, la2, lo2, 12)
    for a, b in zip(pts, pts[1:]):                     # every leg runs on the same azimuth
        _, az_leg = maps.rhumb(*a, *b)
        assert abs(az_leg - az) < 0.01
    # along a parallel / meridian the rhumb is exact
    assert maps.rhumb(0, 0, 0, 1)[0] == pytest.approx(G.WGS84.a * math.radians(1) / 1000, rel=1e-9)
    assert maps.rhumb(10, 20, 20, 20)[0] == pytest.approx(G.WGS84.dist_km(10, 20, 20, 20), rel=1e-9)
    assert maps.rhumb(10, 20, 20, 20)[1] == pytest.approx(0, abs=1e-9)


def test_aeqd_is_exact_on_the_ellipsoid_and_invertible():
    for la, lo in ((48.1, 11.5), (-33.9, 151.2), (80.0, -100.0)):
        x, y = maps.aeqd_xy_km(*HOME, la, lo)
        assert math.hypot(x, y) == pytest.approx(maps.dist_km(*HOME, la, lo), rel=1e-12)
        la2, lo2 = G.WGS84.aeqd_inverse(*HOME, x, y)
        assert (la2, lo2) == pytest.approx((la, lo), abs=1e-9)


def test_datums_and_model_selection_through_mopt():
    assert G.Earth(datum=2).a == 6378206.4 and G.Earth(datum=1).name.startswith("NAD83")
    with pytest.raises(ValueError):
        G.Earth(datum=99)
    lat, lon = 36.1, -82.7
    assert G.to_wgs84(lat, lon, 1) == (lat, lon, True)         # NAD83: no shift (agrees to ~1-2 m)
    b = Builder(300, 200)
    m = MapBuilder(b)
    m.view(0, 0, 300, 200, bounds=(37, -84, 35, -82), proj="mercator")
    m.opt(earth="sphere", datum="NAD83", date="2026-09-01", magnetic_bearings=True)
    op = [o for c in b.build() for o in c.ops if o[0] == "MOPT"][0]
    to = maps.to_days("2026-09-01")
    assert tuple(op[1:]) == (0, 0, 0, 3, to, 1)
    doc = decode(encode(b.build()))
    o2 = [o for c in doc for o in c.ops if o[0] == "MOPT"][0]
    assert tuple(o2[1:]) == (0, 0, 0, 3, to, 1)
    render_png(doc, None)
    assert maps.current_earth().model == "sphere" and maps.current_earth().datum == 1
    # a stream that does not say anything returns every D chunk to WGS84
    b2 = Builder(100, 100); MapBuilder(b2).view(0, 0, 100, 100, bounds=(1, 0, 0, 1))
    render_png(decode(encode(b2.build())), None)


# ------------------------------------------------------------------ (b) precision
def _track(n=80, seed=3):
    rng = random.Random(seed)
    la, lo, t = 36.1917123456, -82.7000123456, 1788256800.0
    pts = []
    for i in range(n):
        la += rng.gauss(0, 3e-5) + 2e-5
        lo += rng.gauss(0, 3e-5) + 1e-5
        pts.append((la, lo, 560.1234 + 0.01 * i + rng.gauss(0, 0.2), t + i * 1.0))
    return pts


@pytest.mark.parametrize("level", ["standard", "fine", "survey"])
def test_precision_roundtrip_error_bounds(level):
    pr = maps.as_prec(level)
    b = Builder(400, 300)
    m = MapBuilder(b, precision=level)
    pts = _track()
    m.waypoint(36.1917123456, -82.7000123456, "WP", ele_m=512.3456, time=1788256800.123)
    m.route([(36.1, -82.7), (36.2, -82.6)], "R")
    m.area([(36.1, -82.7), (36.2, -82.7), (36.2, -82.6)], "A")
    m.track(pts, "T")
    raw = encode(b.build(include=("H", "r")))
    doc = decode(raw)
    assert encode(doc) == raw
    got = {op[0]: op for op in recs(doc)}
    norm = {k: maps.normalize_record(v)[0] for k, v in got.items()}
    cu = maps.COORD_UNIT_DEG[pr.coord]
    w = norm["WPT"]
    assert abs(w[2] / 1e5 - 36.1917123456) <= cu / 2 + 1e-12 and abs(w[3] / 1e5 + 82.7000123456) <= cu / 2 + 1e-12
    assert abs(w[4] / 10 - 512.3456) <= maps.ELE_UNIT_M[pr.ele] / 2 + 1e-9
    assert abs(w[5] - 1788256800.123) <= maps.TIME_UNIT_S[pr.time] / 2 + 1e-6
    for p, q in zip(pts, norm["GTRACK"][4][0]):
        assert abs(q[0] / 1e5 - p[0]) <= cu / 2 + 1e-12 and abs(q[1] / 1e5 - p[1]) <= cu / 2 + 1e-12
        assert abs(q[2] / 10 - p[2]) <= maps.ELE_UNIT_M[pr.ele] / 2 + 1e-9
        assert abs(q[3] - p[3]) <= maps.TIME_UNIT_S[pr.time] / 2 + 1e-6
    ground = lambda dla: dla * 111195
    assert ground(cu / 2) < {"standard": 0.6, "fine": 0.06, "survey": 0.006}[level]      # metres
    # the default costs nothing: no precision byte, no flag
    if pr.is_default:
        assert all(len(op) <= {"WPT": 9, "ROUTE": 5, "GTRACK": 5, "AREA": 5}[op[0]] for op in recs(doc))
    else:
        assert all(op[-1] == pr for op in recs(doc))


def test_precision_byte_cost_is_small_and_default_is_free():
    pts = _track(200)
    sizes = {}
    for level in ("standard", "fine", "survey"):
        b = Builder(400, 300)
        MapBuilder(b, precision=level).track(pts, "T")
        sizes[level] = len(encode(b.build(include=("H", "r"))))
    assert sizes["standard"] < sizes["fine"] < sizes["survey"]
    b = Builder(400, 300)
    MapBuilder(b).track(pts, "T")
    # default stream: identical bytes to an encoder that never heard of precision
    ops = [o for c in b.build(include=("H", "r")) for o in c.ops if o[0] == "GTRACK"]
    assert len(ops[0]) == 5


def test_precision_applies_to_draw_ops_and_gpx_keeps_the_digits():
    b = Builder(400, 300)
    m = MapBuilder(b, precision="survey")
    m.view(0, 0, 400, 300, bounds=(36.2, -82.72, 36.18, -82.68), proj="mercator")
    m.rings(36.1917123, -82.7000123, 0.5, 2, "km")
    m.coord(36.1917123, -82.7000123, fmt="DD")
    m.text(36.1917123, -82.7000123, "cm")
    m.waypoint(36.1917123456, -82.7000123456, "WP", ele_m=512.345, time=1788256800.123)
    doc = decode(encode(b.build()))
    ring = [o for c in doc for o in c.ops if o[0] == "MRINGS"][0]
    assert ring[-1] == maps.PREC_SURVEY and abs(ring[1] * 1e-7 - 36.1917123) < 1e-9
    render_png(doc, None)
    gpx = maps.gpx_export(recs(doc))
    assert 'lat="36.1917123"' in gpx and 'lon="-82.7000123"' in gpx          # 7 decimals = 1.1 cm
    assert "<ele>512.345</ele>" in gpx and ".123Z" in gpx
    # round trip through GPX at survey precision loses nothing at the chosen unit
    back = maps.gpx_to_records(maps.gpx_parse(gpx), prec=maps.PREC_SURVEY)
    assert back[0][2:5] == recs(doc)[0][2:5]


def test_datum_code_travels_in_the_precision_byte():
    pr = Prec(1, 1, 1, datum=1)
    b = Builder(100, 100)
    MapBuilder(b, precision=pr).waypoint(36.19, -82.7, "NAD83 mark")
    doc = decode(encode(b.build(include=("H", "r"))))
    assert recs(doc)[0][-1] == pr and recs(doc)[0][-1].datum == 1


def test_per_record_precision_overrides_and_old_streams_still_decode():
    b = Builder(100, 100)
    b.record("WPT", 1, 3619171, -8270001, None, None, 0, "std", "")
    b.record("WPT", 2, 361917123, -82700012, None, None, 0, "fine", "", Prec(2, 0, 0))
    doc = decode(encode(b.build(include=("H", "r"))))
    a, c = recs(doc)
    assert len(a) == 9 and c[-1] == Prec(2, 0, 0)
    assert maps.normalize_record(c)[0][2] == pytest.approx(361917123 * 1e-7 / 1e-5)


# ------------------------------------------------------------------ (c) magnetic declination
def test_wmm2025_official_test_values():
    rows = 0
    for line in (ROOT / "tests/data/WMM2025_TestValues.txt").read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        f = [float(x) for x in line.split()]
        t, alt, la, lo, d, i = f[:6]
        r = MAG.field(la, lo, t, alt * 1000)
        assert r["decl"] == pytest.approx(d, abs=0.006), line
        assert r["incl"] == pytest.approx(i, abs=0.006), line
        rows += 1
    assert rows == 100


def test_declination_sign_and_conversions():
    d = MAG.declination(*HOME, datetime.date(2026, 9, 1))
    assert -14.5 < d < -12.5                             # west at the fictional FN42ab sample station
    assert MAG.fmt_decl(d).endswith("W") and MAG.fmt_decl(2.1) == "2.1\u00b0 E"
    assert MAG.true_to_magnetic(10, d) == pytest.approx(10 - d)
    assert MAG.magnetic_to_true(MAG.true_to_magnetic(123.4, d), d) == pytest.approx(123.4)
    assert MAG.declination(50, 10, 2026.0) > 0 and MAG.declination(40, -120, 2026.0) > 5     # east in Germany / California
    f = MAG.field(*HOME, 2031.0)
    assert "lifespan" in f["status"]                      # outside WMM2025: say so
    assert MAG.utm_convergence(36.19, -82.70) == pytest.approx(math.degrees(math.atan(math.tan(math.radians(-1.7)) * math.sin(math.radians(36.19)))), abs=1e-9)


def _render(doc, **kw):
    info = {}
    img = np.asarray(surface_to_pil(render_png(doc, None, info=info, **kw)).convert("RGB")).astype(int)
    return img, info


# The bundled elevation tile. The sample station in samples3 is a different point.
_TILE = (36.1917, -82.7000)

def _decl_doc(declination, magnetic=False):
    b = Builder(420, 300, bg="white")
    m = MapBuilder(b)
    m.waypoint(*_TILE, "H", time=1788256800)
    m.view(10, 10, 400, 280, bounds=(36.25, -82.76, 36.13, -82.64), proj="mercator")
    m.opt(coord="MGRS", date="2026-09-01")
    m.ray(*_TILE, 0, 5, "km", label="N", brg=True, arrow=True, magnetic=magnetic)
    if declination:
        m.declination("tr", 60)
    return decode(encode(b.build()))


def test_declination_diagram_draws_and_costs_a_few_bytes():
    with_d, without = _decl_doc(True), _decl_doc(False)
    a, _ = _render(with_d)
    b, _ = _render(without)
    diff = (np.abs(a - b).sum(axis=2) > 60)
    assert diff[:150, 250:].sum() > 400                  # drawn in the top-right box
    n1 = len(encode(with_d)); n0 = len(encode(without))
    assert n1 - n0 <= 6
    op = [o for c in with_d for o in c.ops if o[0] == "MDECL"][0]
    assert tuple(op[1:]) == (3, 60, 5)


def test_declination_diagram_needs_the_diagram_bit():
    # spec: MDECL b0 = diagram. With b0 clear nothing is drawn; with b0 set the diagram appears.
    on = _decl_doc(True)
    off = decode(encode(on))
    for c in off:
        c.ops = [tuple(o[:3]) + (o[3] & ~1,) + tuple(o[4:]) if o[0] == "MDECL" else o for o in c.ops]
    a_on, _ = _render(on)
    a_off, _ = _render(off)
    b, _ = _render(_decl_doc(False))
    assert (np.abs(a_off - b).sum(axis=2) > 60).sum() == 0
    assert (np.abs(a_on - b).sum(axis=2) > 60)[:150, 250:].sum() > 400


def test_magnetic_ray_is_rotated_by_the_declination():
    t, m = _decl_doc(False, False), _decl_doc(False, True)
    at, _ = _render(t)
    am, _ = _render(m)
    red = lambda img: np.argwhere((img[:, :, 0] < 90) & (img[:, :, 1] < 90) & (img[:, :, 2] < 90))
    # both rays start at the waypoint; the true-north ray is vertical, the magnetic-north one leans west by |D|
    def lean(img):
        pts = red(img)
        pts = pts[(pts[:, 0] < 150)]
        top = pts[pts[:, 0] < pts[:, 0].min() + 6]
        return top[:, 1].mean()
    d = abs(MAG.declination(*_TILE, datetime.date(2026, 9, 1)))
    assert lean(am) < lean(at) - 5 * math.tan(math.radians(d)) * 20 / 3          # leans toward the west
    assert F.decode(encode(m)) is not None


# ------------------------------------------------------------------ (d) layers
def test_layer_op_roundtrip_and_cost():
    b = Builder(300, 200)
    m = MapBuilder(b)
    m.view(0, 0, 300, 200, bounds=(36.25, -82.76, 36.13, -82.64), proj="mercator")
    n0 = len(encode(b.build()))
    m.layer("contours", interval_m=20, labels=True)
    m.layer("roads", zoom=14, area=(36.2, -82.7, 36.1, -82.6))
    raw = encode(b.build())
    ops = [o for c in decode(raw) for o in c.ops if o[0] == "MLAYER"]
    assert tuple(ops[0]) == ("MLAYER", 5, 2, 200) and ops[1][1] == 4 and ops[1][2] == 1 and ops[1][3] == 14 and len(ops[1][4]) == 4
    assert len(encode(b.build())) - n0 < 40               # no geometry: a few bytes


def _bilinear(lon, lat, z, x, y):
    fx = (x - lon[0]) / (lon[1] - lon[0])
    fy = (y - lat[0]) / (lat[1] - lat[0])           # lat runs north -> south
    i, j = min(int(fy), z.shape[0] - 2), min(int(fx), z.shape[1] - 2)
    dy, dx = fy - i, fx - j                       # (a vertex on the last row/column has dy or dx = 1)
    return (z[i, j] * (1 - dx) * (1 - dy) + z[i, j + 1] * dx * (1 - dy)
            + z[i + 1, j] * (1 - dx) * dy + z[i + 1, j + 1] * dx * dy)


def test_contours_from_the_dem_follow_the_terrain():
    bounds = (36.15, 36.23, -82.75, -82.65)
    lines = LAY.contour_lines(bounds, 20.0)
    assert len(lines) >= 8
    tile = LAY.find_dem(bounds)
    lon, lat, z = tile.window(*bounds)
    zs = LAY._smooth(z)
    checked = 0
    for level, polys in lines:
        assert level % 20 == 0
        for poly in polys[:3]:
            for la, lo in poly[:: max(1, len(poly) // 10)]:
                assert abs(_bilinear(lon, lat, zs, lo, la) - level) < 0.5     # on the isoline to bilinear accuracy
                checked += 1
    assert checked > 100
    assert tile.source.startswith("SRTM 1-arcsec")


def _layer_doc(layer_args, bounds=(36.25, -82.76, 36.13, -82.64), proj="mercator", **view):
    b = Builder(420, 300, bg="white")
    m = MapBuilder(b)
    if proj == "aeqd":
        m.view(10, 10, 280, 280, proj="aeqd", center=HOME, radius_deg=90)
    else:
        m.view(10, 10, 400, 280, bounds=bounds, proj="mercator")
    m.opt()
    m.layer(**layer_args)
    return decode(encode(b.build()))


def test_contours_draw_and_the_layer_costs_no_geometry():
    img, info = _render(_layer_doc(dict(name="contours", interval_m=20)))
    brown = ((img[:, :, 0] > 120) & (img[:, :, 0] - img[:, :, 2] > 60)).sum()
    assert brown > 800
    assert not info["notices"]


@pytest.mark.parametrize("case", ["roads", "contours-elsewhere", "contours-globe", "unknown-id"])
def test_missing_layer_draws_a_grid_and_a_notice(case):
    if case == "roads":
        doc = _layer_doc(dict(name="roads", zoom=14))
    elif case == "contours-elsewhere":
        doc = _layer_doc(dict(name="contours", interval_m=20), bounds=(48.2, 11.4, 48.0, 11.7))
    elif case == "contours-globe":
        doc = _layer_doc(dict(name="contours", interval_m=20), proj="aeqd")
    else:
        b = Builder(420, 300, bg="white")
        m = MapBuilder(b)
        m.view(10, 10, 400, 280, bounds=(36.25, -82.76, 36.13, -82.64), proj="mercator")
        m.add("MLAYER", 99, 0, 0)
        doc = decode(encode(b.build()))
    img, info = _render(doc)
    assert any("Map layer" in n and "grid instead" in n for n in info["notices"]), info["notices"]
    grey = ((abs(img[:, :, 0] - img[:, :, 1]) < 6) & (img[:, :, 0] < 200) & (img[:, :, 0] > 90)).sum()
    assert grey > 300                                   # the grid is there
    assert "Upgrade" in " ".join(info["notices"])


def test_land_and_coast_layers_come_from_library_8():
    b = Builder(420, 300, bg="white")
    m = MapBuilder(b)
    m.view(10, 10, 400, 280, bounds=(70, -30, 30, 50), proj="equirect")
    m.layer("land")
    img, info = _render(decode(encode(b.build())))
    assert not info["notices"] and ((img[:, :, 1] > img[:, :, 2] + 5) & (img[:, :, 1] > 200)).sum() > 3000
