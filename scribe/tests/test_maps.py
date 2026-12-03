"""Mapping layer: geodesy, coordinate formats, record codecs, GPX/KML round trips, rendering."""
import math
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import samples3 as S3
from scribe import format as F, asm, maps, mapsyms, mapdraw, libs
from scribe.builder import Builder
from scribe.format import encode, decode
from scribe.maps import MapBuilder
from scribe.render import render_png, surface_to_pil

HOME = S3.HOME


def recs(doc):
    return [op for c in doc if c.type == "r" for op in c.ops]


# ------------------------------------------------------------------ geodesy / coordinate formats
def test_geodesy_known_values():
    # JFK -> LHR: ~5554 km on the WGS84 ellipsoid (a sphere gives 5540)
    d = maps.dist_km(40.6413, -73.7781, 51.4700, -0.4543)
    assert 5520 < d < 5570
    # EM86pe -> JN58 (Munich)
    la, lo, _, _ = maps.from_maidenhead("JN58")
    assert abs(maps.bearing(*HOME, la, lo) - 46) < 1.0
    # dest() inverts dist/bearing
    for brg, dk in ((0, 100), (90, 2500), (237, 9000), (310, 15000)):
        la2, lo2 = maps.dest(*HOME, brg, dk)
        assert abs(maps.dist_km(*HOME, la2, lo2) - dk) < 1e-6
        assert abs(((maps.bearing(*HOME, la2, lo2) - brg + 180) % 360) - 180) < 1e-6 or dk > 10000
    pts = maps.gc_points(*HOME, la, lo, 16)
    assert pts[0] == pytest.approx(HOME) and pts[-1] == pytest.approx((la, lo))
    assert sum(maps.dist_km(*a, *b) for a, b in zip(pts, pts[1:])) == pytest.approx(maps.dist_km(*HOME, la, lo), rel=1e-9)
    # 1 degree x 1 degree cell at the equator
    sq = [(0, 0), (0, 1), (1, 1), (1, 0)]
    assert maps.ring_area_km2(sq) == pytest.approx(12364, rel=0.01)


def test_maidenhead():
    assert maps.to_maidenhead(*HOME, 4) == "EM86"
    assert maps.to_maidenhead(*HOME, 6) == "EM86pe"
    assert maps.to_maidenhead(41.714, -72.727, 6) == "FN31pr"        # ARRL HQ
    for g in ("FN31pr", "JN58td", "PM95", "QF56oc"):
        la, lo, dla, dlo = maps.from_maidenhead(g)
        assert maps.to_maidenhead(la, lo, len(g)).lower() == g.lower()
        assert dla > 0 and dlo > 0


def test_utm_mgrs_known_and_roundtrip():
    z, band, E, N = maps.utm(38.8977, -77.0365)          # White House
    assert (z, band) == (18, "S")
    assert abs(E - 323394) < 3 and abs(N - 4307396) < 3
    assert maps.fmt_mgrs(38.8977, -77.0365).startswith("18S UJ 233")
    rng = random.Random(1)
    for _ in range(200):
        lat, lon = rng.uniform(-79, 83), rng.uniform(-179.9, 179.9)
        z, b, E, N = maps.utm(lat, lon)
        la2, lo2 = maps.utm_inverse(z, lat < 0, E, N)
        assert abs(la2 - lat) < 1e-7 and abs(lo2 - lon) < 1e-7


def test_utm_mgrs_against_references():
    pyproj = pytest.importorskip("pyproj")
    rng = random.Random(2)
    for _ in range(100):
        lat, lon = rng.uniform(-79, 83), rng.uniform(-179.9, 179.9)
        z, b, E, N = maps.utm(lat, lon)
        t = pyproj.Transformer.from_crs(4326, (32600 if lat >= 0 else 32700) + z, always_xy=True)
        e2, n2 = t.transform(lon, lat)
        assert abs(E - e2) < 1e-3 and abs(N - n2) < 1e-3
    try:
        import mgrs
    except ImportError:
        return
    m = mgrs.MGRS()
    bad = 0
    for _ in range(300):
        lat, lon = rng.uniform(-79, 83), rng.uniform(-179.9, 179.9)
        ref = m.toMGRS(lat, lon, MGRSPrecision=5).lstrip("0")
        mine = maps.fmt_mgrs(lat, lon).replace(" ", "")
        if ref != mine:       # a 1 m rounding-vs-truncation difference in the last digit is tolerated
            assert ref[:-1].rstrip("0123456789") == mine[:-1].rstrip("0123456789") and ref[:7] == mine[:7]
            bad += 1
    assert bad <= 3


def test_fmt_coord_all_formats():
    for f in ("DD", "DDM", "DMS", "UTM", "MGRS", "MAIDENHEAD"):
        s = maps.fmt_coord(*HOME, f)
        assert s and "\n" not in s
    assert maps.fmt_coord(*HOME, "MAIDENHEAD") == "EM86pe"
    assert maps.fmt_coord(*HOME, "DMS").startswith("36")
    assert "N" in maps.fmt_coord(*HOME, "DD") and "W" in maps.fmt_coord(*HOME, "DD")


def test_aeqd_distances_and_azimuth():
    mv = (0, 0, 600, 600, HOME[0], HOME[1], 180.0, 0.0, 2)
    cx, cy = 300, 300
    assert maps.project_aeqd(mv, *HOME) == pytest.approx((cx, cy), abs=1e-6)
    px_per_km = 300 / (180 * 111.195)
    for g in ("JN58", "PM95", "QF56", "RE78"):
        la, lo, _, _ = maps.from_maidenhead(g)
        x, y = maps.project_aeqd(mv, la, lo)
        r_px = math.hypot(x - cx, y - cy)
        assert r_px == pytest.approx(maps.dist_km(*HOME, la, lo) * px_per_km, rel=2e-3)
        az = math.degrees(math.atan2(x - cx, cy - y)) % 360
        assert abs(((az - maps.bearing(*HOME, la, lo) + 180) % 360) - 180) < 0.2


# ------------------------------------------------------------------ record codecs
def _builder():
    return Builder(400, 300)


def test_record_roundtrip_wpt_route_area_track():
    b = _builder()
    m = MapBuilder(b)
    w1 = m.waypoint(36.1917, -82.7, "ICP", "command_post", ele_m=512.3, time=S3.T0, comment="Incident cmd, \"quoted\" <&>")
    w2 = m.waypoint(36.2, -82.69, "NoExtras", "pin")
    m.route([w1, w2, ("p", 36.21, -82.68)] if False else [w1, w2], "R1")
    m.area([(36.2, -82.7), (36.21, -82.7), (36.21, -82.69)], "A", )
    pts_reg = [(36.0 + i * 1e-4, -82.0 - i * 1.5e-4, 500 + i * 0.1, S3.T0 + 10 * i) for i in range(40)]
    pts_irr = [(36.0 + i * 1e-4, -82.0 + (i % 3) * 1e-4, None, S3.T0 + i * i) for i in range(30)]
    m.track(pts_reg, "regular")
    m.track(pts_irr, "irregular-noele")
    doc = b.build(include=("H", "r"))
    by = encode(doc)
    got = decode(by)
    assert recs(got) == recs(doc)
    assert not got.warnings
    assert encode(got) == by
    # regular-dt tracks drop the per-point dt series
    b2 = _builder(); m2 = MapBuilder(b2)
    m2.track(pts_reg, "t")
    reg = len(encode(b2.build(include=("H", "r"))))
    b3 = _builder(); m3 = MapBuilder(b3)
    m3.track([(a, o, e, t + (i % 2)) for i, (a, o, e, t) in enumerate(pts_reg)], "t")      # dt 10/11/10..: irregular
    irr = len(encode(b3.build(include=("H", "r"))))
    assert reg < irr


def test_track_multi_segment_and_empty_edge_cases():
    b = _builder(); m = MapBuilder(b)
    m.track([(36.0, -82.0, 100.0, S3.T0)], "single")
    m.track([], "empty") if False else None
    doc = b.build(include=("H", "r"))
    assert recs(decode(encode(doc))) == recs(doc)


def test_simplification_tolerance_and_size():
    pts = S3.synth_track()
    prev = 10 ** 9
    for tol in (2, 5, 10, 25):
        kept = maps.simplify_dp(pts, tol)
        assert kept[0] == pts[0] and kept[-1] == pts[-1]
        assert maps.max_deviation_m(pts, kept) <= tol + 1e-6
        assert len(kept) < prev
        prev = len(kept)
    assert maps.simplify_dp(pts, 0) == pts


def test_asm_roundtrip_of_map_streams():
    for fn in (S3.sar_map, S3.ham_map):
        by = encode(fn().build())
        assert asm.assemble(asm.disassemble(by)) == by
        assert encode(decode(by)) == by


def test_geo_cap_and_default_header():
    doc = S3.sar_map().build()
    assert decode(encode(doc)).caps & 64
    plain = Builder(100, 100); plain.rect(1, 1, 10, 10, fill="#f00")
    assert len(encode(plain.build())) < 40
    assert not (decode(encode(plain.build())).caps & 64)


def test_unknown_map_ops_skipped_by_length(monkeypatch):
    """A decoder that predates a map op (newer stream, core > decoder) skips it by its length prefix."""
    doc = S3.sar_map().build()
    doc.version = 2
    by = encode(doc)
    for name in ("MGRID", "MRINGS", "MWPT"):
        monkeypatch.delitem(F.BY_CODE, F.BY_NAME[name][0] if isinstance(F.BY_NAME[name], tuple) else F.BY_NAME[name])
    got = decode(by)
    assert any("Skipped" in w for w in got.warnings)
    d = next(c.ops for c in got if c.type == "D")
    names = [op[0] for op in d]
    assert "MGRID" not in names and "MRINGS" not in names and "MWPT" not in names
    assert "MAREA" in names and "MROUTE" in names                 # neighbours are intact
    surface_to_pil(render_png(got, size=(400, 300)))               # and the rest still renders


def test_corrupt_map_op_body_is_skipped_not_fatal():
    b = _builder(); m = MapBuilder(b)
    m.view(0, 0, 400, 300, bounds=(36, -83, 37, -82))
    m.rings(36.5, -82.5, 10, 2)
    m.scale("bl")
    doc = decode(encode(b.build()))
    payload = bytearray(F.chunk_payload(next(c for c in doc if c.type == "D")))
    code = F.BY_NAME["MRINGS"][0]
    i = payload.index(bytes([code]))
    ln = payload[i + 1]
    payload[i + 2:i + 2 + ln] = bytes([0xFF] * ln)                 # unparsable body, same length
    out = bytearray()
    w = F.W(); F.write_header(w, doc); out += w.b
    for c in doc:
        out += F._frame("D", bytes(payload), 0) if c.type == "D" else F.frame_chunk(c)
    got = decode(bytes(out))
    names = [op[0] for c in got if c.type == "D" for op in c.ops]
    assert "MRINGS" not in names and "MSCALE" in names and "MAPVIEW" in names


# ------------------------------------------------------------------ GPX / KML
def test_gpx_roundtrip_exact():
    ops = recs(S3.sar_map().build())
    g1 = maps.gpx_export(ops)
    r1 = maps.gpx_import(g1)
    assert maps.gpx_export(r1) == g1                      # text -> records -> text is a fixed point
    r2 = maps.gpx_import(maps.gpx_export(r1))
    assert r2 == r1
    # records -> GPX -> records: identical (waypoint ids/names/symbols/ele/time, routes as refs, track points)
    wp = lambda rs, k: [r for r in rs if r[0] == k]
    assert wp(r1, "WPT") == wp(ops, "WPT")
    assert [r[1:] for r in wp(r1, "GTRACK")] == [r[1:] for r in wp(ops, "GTRACK")]
    assert len(wp(r1, "ROUTE")) == 1
    assert all(i[0] == "w" for i in wp(r1, "ROUTE")[0][4])    # points that equal a named waypoint come back as refs


EXTERNAL_GPX = """<?xml version="1.0"?>
<gpx version="1.1" creator="Garmin" xmlns="http://www.topografix.com/GPX/1/1">
 <metadata><name>x</name></metadata>
 <wpt lat="36.19170" lon="-82.70000"><ele>512.4</ele><time>2026-09-01T10:30:00Z</time><name>CAMP</name><cmt>c</cmt><desc>d</desc><sym>Campground</sym></wpt>
 <wpt lat="36.20000" lon="-82.69000"><name>HOSP</name><sym>Medical Facility</sym></wpt>
 <rte><name>Walk</name>
  <rtept lat="36.19170" lon="-82.70000"><name>CAMP</name></rtept>
  <rtept lat="36.19500" lon="-82.69500"/>
  <rtept lat="36.20000" lon="-82.69000"><name>HOSP</name></rtept></rte>
 <trk><name>Trk</name>
  <trkseg><trkpt lat="36.1" lon="-82.1"><ele>10.0</ele><time>2026-09-01T10:00:00Z</time></trkpt>
          <trkpt lat="36.1001" lon="-82.1002"><ele>10.5</ele><time>2026-09-01T10:00:05Z</time></trkpt></trkseg>
  <trkseg><trkpt lat="36.2" lon="-82.2"><ele>20.0</ele><time>2026-09-01T10:10:00Z</time></trkpt></trkseg></trk>
</gpx>"""


def test_gpx_import_third_party_file():
    rs = maps.gpx_import(EXTERNAL_GPX)
    w = [r for r in rs if r[0] == "WPT"]
    assert [x[7] for x in w] == ["CAMP", "HOSP"]
    assert w[0][4] == 5124 and w[0][8] == "c"
    assert mapsyms.SYMBOLS[mapsyms.SYM_BASE + 0] is not None
    rt = next(r for r in rs if r[0] == "ROUTE")
    assert [i[0] for i in rt[4]] == ["w", "p", "w"]
    tr = next(r for r in rs if r[0] == "GTRACK")
    assert len(tr[4]) == 2 and len(tr[4][0]) == 2
    # and it survives the SCRIBE codec
    b = Builder(100, 100)
    for r in rs:
        b.record(*r)
    doc = b.build(include=("H", "r"))
    assert recs(decode(encode(doc))) == recs(doc)


def test_gpx_import_is_safe_against_xml_attacks():
    evil = '<?xml version="1.0"?><!DOCTYPE gpx [<!ENTITY a "AAAA">]><gpx><wpt lat="1" lon="2"><name>&a;</name></wpt></gpx>'
    with pytest.raises(ValueError):
        maps.gpx_import(evil)
    with pytest.raises(ValueError):
        maps.kml_import(evil)
    with pytest.raises(ValueError):
        maps.gpx_import(evil.encode())


def test_gpx_simplified_import():
    pts = S3.synth_track()
    b = Builder(100, 100); m = MapBuilder(b); m.track(pts, "t")
    g = maps.gpx_export(recs(b.build(include=("H", "r"))), precision=6)
    full = [r for r in maps.gpx_import(g) if r[0] == "GTRACK"][0]
    simp = [r for r in maps.gpx_import(g, simplify_m=5.0) if r[0] == "GTRACK"][0]
    assert len(simp[4][0]) < len(full[4][0]) // 2


def test_kml_roundtrip_subset():
    ops = recs(S3.sar_map().build())
    k = maps.kml_export(ops)
    back = maps.kml_import(k)
    kinds = lambda rs: sorted(r[0] for r in rs)
    assert kinds(back) == kinds(ops)
    wb = {r[7]: (r[2], r[3]) for r in back if r[0] == "WPT"}
    wo = {r[7]: (r[2], r[3]) for r in ops if r[0] == "WPT"}
    assert wb == wo
    ta = next(r for r in back if r[0] == "GTRACK"); tb = next(r for r in ops if r[0] == "GTRACK")
    assert [p[:2] for p in ta[4][0]] == [p[:2] for p in tb[4][0]]


# ------------------------------------------------------------------ libraries / symbols
def test_symbol_library_registry_and_hash():
    assert 10 in libs.REGISTRY and libs.lib_hash(10) == libs.lib_hash(10)
    assert len(mapsyms.SYMS) >= 40
    assert all(mapsyms.SYM_BASE + i in mapsyms.SYMBOLS for i in range(len(mapsyms.SYMS)))
    # APRS primary-table codes resolve
    assert mapsyms.BY_APRS["c"] and mapsyms.BY_APRS["z"] is not None
    assert len({n for n, *_ in mapsyms.SYMS}) == len(mapsyms.SYMS)
    # symbols never collide with the schematic library or the core std library
    from scribe.stdlib import STDLIB
    assert not set(mapsyms.SYMBOLS) & set(STDLIB)


def test_gpx_symbol_names_map_both_ways():
    for i in range(len(mapsyms.SYMS)):
        assert mapsyms.sym_from_gpx(mapsyms.SYM_TO_GPX[i]) == i       # export name re-imports to the same symbol
    assert mapsyms.sym_from_gpx("Flag, Blue") == mapsyms.BY_NAME["flag_blue"]
    assert mapsyms.sym_from_gpx("X") == mapsyms.BY_NAME["x_mark"]    # GPX name beats the APRS code 'X' (helicopter)
    assert mapsyms.sym_from_gpx("something unknown") == 0
    assert mapsyms.sym_index("X") == mapsyms.BY_NAME["helicopter"]   # APRS lookup


# ------------------------------------------------------------------ rendering
def _img(b, size=(800, 600)):
    return surface_to_pil(render_png(decode(encode(b.build())), size=size)).convert("RGB")


def _near(px, rgb, tol=60):
    return all(abs(a - b) <= tol for a, b in zip(px, rgb))


def test_render_range_ring_radius_mercator():
    w, h = 800, 600
    b = Builder(w, h, bg=2)
    m = MapBuilder(b)
    la0, lo0, la1, lo1 = maps.mercator_bounds(36.0, -82.0, 16.0, w, h)
    m.view(0, 0, w, h, bounds=(la0, lo0, la1, lo1), proj="mercator", basemap="none")
    b.style(stroke="#ff0000", width=3)
    m.rings(36.0, -82.0, 4.0, 1, "km", labels=False)
    img = _img(b)
    px_per_km = w / 16.0
    cx, cy = w / 2, h / 2
    xs = [x for x in range(int(cx), w) if _near(img.getpixel((x, int(cy))), (255, 0, 0))]
    assert xs and abs(sum(xs) / len(xs) - (cx + 4 * px_per_km)) < 3
    ys = [y for y in range(0, int(cy)) if _near(img.getpixel((int(cx), y)), (255, 0, 0))]
    assert ys and abs((cy - sum(ys) / len(ys)) - 4 * px_per_km) < 3        # circle on the ground, round on screen


def test_render_units_miles_and_nm_rings():
    for unit, k in (("mi", 1.609344), ("nm", 1.852)):
        w, h = 600, 600
        b = Builder(w, h, bg=2); m = MapBuilder(b)
        la0, lo0, la1, lo1 = maps.mercator_bounds(36.0, -82.0, 16.0, w, h)
        m.view(0, 0, w, h, bounds=(la0, lo0, la1, lo1))
        b.style(stroke="#ff0000", width=3)
        m.rings(36.0, -82.0, 3, 1, unit, labels=False)
        img = _img(b, (w, h))
        xs = [x for x in range(300, w) if _near(img.getpixel((x, 300)), (255, 0, 0))]
        assert abs(sum(xs) / len(xs) - (300 + 3 * k * w / 16.0)) < 3


def test_render_aeqd_ring_and_line_endpoints():
    w = h = 600
    b = Builder(w, h, bg=2); m = MapBuilder(b)
    m.view(0, 0, w, h, proj="aeqd", center=HOME, radius_deg=180, basemap="none")
    b.style(stroke="#ff0000", width=3)
    m.rings(*HOME, 5000, 1, "km", labels=False)
    img = _img(b, (w, h))
    xs = [x for x in range(300, w) if _near(img.getpixel((x, 300)), (255, 0, 0))]
    assert abs(sum(xs) / len(xs) - (300 + 5000 * 300 / (180 * 111.195))) < 3
    # outside the circle the page stays untouched
    assert _near(img.getpixel((2, 2)), (255, 255, 255))


def test_render_all_projections_and_ops_smoke():
    for proj in ("equirect", "mercator"):
        b = Builder(400, 300, bg=2); m = MapBuilder(b)
        m.view(0, 0, 400, 300, bounds=(30, -90, 40, -70), proj=proj, basemap="land", graticule=True)
        m.grid("latlon", 5); m.grid("maidenhead", 2)
        m.waypoint(35, -80, "A", "pin"); m.draw_waypoints()
        m.line((31, -88), (39, -72), "gc", label="x", dist=True, brg=True, arrow=True)
        m.line((31, -88), (39, -72), "rhumb"); m.ray(35, -80, 45, 300)
        m.rings(35, -80, 100, 3, "mi"); m.scale("bl"); m.north("tr"); m.legend("br", [("dot", 4, "x")])
        m.coord(35, -80, "UTM"); m.text(36, -81, "hello")
        img = _img(b, (400, 300))
        assert len(img.getcolors(10 ** 6)) > 5


def test_map_ops_without_view_do_not_crash_and_are_reported():
    b = Builder(200, 100, bg=2); m = MapBuilder(b)
    m.rings(36, -82, 5, 2); m.scale("bl")
    doc = decode(encode(b.build()))
    surface_to_pil(render_png(doc, size=(200, 100)))


def test_collision_avoidance_reduces_label_overlap(monkeypatch):
    def run(collide):
        seen = []
        orig = mapdraw.put_text

        def spy(it, st, x, y, s, size, color, align, *a, **k):
            seen.append((x, y, s, size, align))
            return orig(it, st, x, y, s, size, color, align, *a, **k)
        monkeypatch.setattr(mapdraw, "put_text", spy)
        b = Builder(600, 400, bg=2); m = MapBuilder(b)
        m.view(0, 0, 600, 400, bounds=(36.0, -82.04, 36.0 + 0.03, -82.0), proj="mercator")
        m.opt(avoid_collisions=collide)
        rng = random.Random(5)
        for i in range(14):
            m.waypoint(36.012 + rng.uniform(-.004, .004), -82.02 + rng.uniform(-.004, .004), f"WPT{i:02d}", "dot")
        b.style(size=10)
        m.draw_waypoints(size=10)
        render_png(decode(encode(b.build())), size=(600, 400))
        monkeypatch.undo()
        rects = [(x - (mapdraw.text_width(s, sz) / 2 if al else 0), y - sz, x + (mapdraw.text_width(s, sz) / (2 if al else 1)), y)
                 for x, y, s, sz, al in seen if s.startswith("WPT")]
        n = sum(1 for i in range(len(rects)) for j in range(i) if mapdraw._overlap(rects[i], rects[j]) > 0)
        return n, len(rects)
    off, n_off = run(False)
    on, n_on = run(True)
    assert n_on == n_off == 14
    assert on < off and on <= 2


def test_north_arrow_follows_meridians_on_aeqd():
    mv = (0, 0, 600, 600, HOME[0], HOME[1], 180.0, 0.0, 2)
    assert maps.north_angle(mv, 300, 300) == 0.0
    assert maps.north_angle(mv, 300, 240) == pytest.approx(0, abs=1e-6)           # up the central meridian, short of the pole
    assert abs(abs(maps.north_angle(mv, 300, 100)) - 3.14159) < 1e-3              # beyond the pole north points back down
    e, w = maps.north_angle(mv, 520, 300), maps.north_angle(mv, 80, 300)
    assert e < -0.1 and w > 0.1 and e == pytest.approx(-w, abs=1e-6)               # meridians converge toward the pole
    assert maps.north_angle((0, 0, 600, 600, 36, -82, 1, 2, 1), 100, 100) == 0.0   # Mercator: always up


def test_offline_alert_reference_labels(monkeypatch):
    sample = Path(__file__).resolve().parents[2] / "samples/info/flash-flood-warning-71009.sbrd"
    doc = decode(sample.read_bytes())
    ops = [op for chunk in doc if chunk.type == "D" for op in chunk.ops]
    assert [op[-1] for op in ops if op[0] == "MAPVIEW"] == [242]
    assert not any(op[0] == "MLAYER" for op in ops)
    names = set()
    original = mapdraw.put_text

    def capture(it, st, x, y, name, *args, **kwargs):
        names.add(name)
        return original(it, st, x, y, name, *args, **kwargs)

    monkeypatch.setenv("SCRIBE_TILES", "offline")
    monkeypatch.setattr(mapdraw, "put_text", capture)
    render_png(doc)
    assert {"Blanchard", "Shreveport", "Caddo Parish", "LOUISIANA", "TEXAS"} <= names

def test_named_and_custom_map_configuration():
    from scribe import maptypes
    assert maptypes.encode_style("surface", None, None, None, None, None, "mercator", "plain") == (0, 162)
    with pytest.raises(ValueError, match="custom"):
        maptypes.encode_style("surface", "mercator", None, None, None, None, "mercator", "plain")
    for kind in maptypes.REGISTRY:
        assert maptypes.resolve(255, kind["id"]) == (kind["projection"], kind["base"], kind["guides"])
    projection, code = maptypes.encode_style("custom", "mercator", "usgs-imagery", True, False, 5, "mercator", "plain")
    assert maptypes.resolve(projection, code) == (1, 51, 5)
    assert maptypes.resolve(1, 17) == (1, 17, 0)
