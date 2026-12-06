import pytest
from scribe import format as F, mapmarkers as mm, mapsyms, siteicons, themes
from scribe.builder import Builder
from scribe.maps import MapBuilder
from scribe.schematic import schem, siteparts


def test_compound_is_reusable_with_different_face_and_glyph():
    b = Builder(200, 100)
    with b.group():
        a = mm.place(b, 539, 30, 40, theme="dark")
        other = mm.place(
            b,
            539,
            70,
            40,
            theme="dark",
            overrides={"face": "#804890", "glyph": "#d8ead2"},
        )
    assert a == other and a != 0
    symbols = dict((i, sub.cur.ops) for i, sub in b.symbols)
    glyph = symbols[a][-1][1]
    assert symbols[a][-1][0] == "USE" and all(
        i[0].startswith("P_") for i in symbols[glyph]
    )
    assert all(i[0] != "COLOR" for ops in symbols.values() for i in ops)
    assert (
        mm.MARKERS[539].glyph
        == mm.fieldicons.ICONS[mm.fieldicons.ALIASES[129]].stylized
    )
    assert mm.MARKERS[512].anchor == "tip"


@pytest.mark.parametrize("theme", ["modern", "dark"])
def test_marker_roles_match_map_and_glyph_contrast(theme):
    for role in mm.ROLES:
        for paper in (
            themes.get("modern")["colors"]["paper"],
            themes.get("dark")["colors"]["paper"],
        ):
            cs = mm.paints(themes.get(theme), role, underlay=paper)
            assert themes.contrast(cs["glyph"], cs["face"]) >= 4.5
            assert themes.contrast(cs["face"], paper) >= 4.5
            assert themes.contrast(cs["halo"], cs["edge"]) >= 4.5


def test_waypoint_saves_registered_identity_and_local_drawing():
    b = Builder(100, 100)
    b.mapview(0, 0, 100, 100, 1, 0, 0, 1, basemap="none")
    chart = MapBuilder(b)
    chart.waypoint(0.5, 0.5, sym="yagi", marker_theme="dark")
    doc = F.decode(F.encode(b.build()))
    ops = [op for ch in doc for op in getattr(ch, "ops", [])]
    assert next(op for op in ops if op[0] == "WPT")[6] == mapsyms.BY_NAME["yagi"]
    sid = next(op for op in ops if op[0] == "GEOMARK")[3]
    assert 0 < sid < 128 and any(op[:2] == ("SYMDEF", sid) for op in ops)


def test_schematic_pack_connectivity_and_existing_definitions():
    s = schem.Schematic()
    for p in siteparts.PARTS.values():
        name = siteparts.install(s, p.id)
        assert name == siteparts.install(s, p.id)
        s.add(name, 0, 0)
    s.net((0, 0), (1, 0))
    decoded = schem.decode(schem.encode(s))
    assert len(decoded.parts) == len(siteparts.PARTS)
    for part, source in zip(decoded.parts, siteparts.PARTS.values()):
        assert part.sym.idx == source.id
        assert part.pins() == list(source.pins) and all(
            x % 8 == y % 8 == 0 for _, x, y, _ in part.pins()
        )
    assert decoded.nets == s.nets
    other = schem.Schematic()
    other.define("Other", [], idx=1024)
    with pytest.raises(ValueError):
        siteparts.install(other, 1024)


def test_slot_exhaustion_and_site_marker():
    b = Builder(80, 80)
    mm.place(b, siteicons.marker(70), 25, 25)
    assert len(b.symbols) == 2
    full = Builder(80, 80)
    for sid in range(127):
        full.symbol(sid)
    with pytest.raises(ValueError):
        mm.place(full, 539, 25, 25)
    assert len(full.symbols) == 127 and not full.cur.ops


@pytest.mark.parametrize("sid", [539, 541])
@pytest.mark.parametrize("theme,paper", [("modern", "#eeede4"), ("dark", "#253346")])
def test_legend_radio_uses_small_glyph_and_contrast_without_changing_width(sid, theme, paper):
    marker = mm.MARKERS[sid]
    sizes = (13, 26)
    for size in sizes:
        b = Builder(120, 80)
        root = mm.place(b, sid, 45, 40, size, theme, boxed=size == 13, underlay=paper)
        symbols = {i: sub.cur.ops for i, sub in b.symbols}
        glyph_id = symbols[root][-1][1]
        expected = (mm.COMPACT_RADIO[marker.name], .79) if size == 13 else (marker.glyph, .69)
        assert symbols[glyph_id] == mm.path_ops(expected[0], size * expected[1])
        paints = {slot + 1: "#%02x%02x%02x" % rgba[:3]
                  for rgba, slot in b.pal.slots.items()}
        ids = {op[0]: op[1] for op in b.cur.ops if op[0] in ("FILL", "STROKE")}
        assert themes.contrast(paints[ids["FILL"]], paints[ids["STROKE"]]) >= 4.5
        assert not any(op[0] == "WIDTH" for op in b.cur.ops)
        assert not any(op[0] == "WIDTH" for op in symbols[glyph_id])


@pytest.mark.parametrize("size", [13, 26])
def test_geographic_radio_uses_legend_silhouette_only_at_small_size(size):
    b = Builder(100, 100)
    b.mapview(0, 0, 100, 100, 1, 0, 0, 1, basemap="none")
    MapBuilder(b).waypoint(0.5, 0.5, sym="yagi", marker_theme="dark", marker_size=size)
    outer = next(op[3] for op in b.cur.ops if op[0] == "GEOMARK")
    symbols = {i: sub.cur.ops for i, sub in b.symbols}
    glyph = symbols[outer][-1][1]
    expected = (mm.COMPACT_RADIO["yagi"], .79) if size == 13 else (mm.MARKERS[539].glyph, .69)
    assert symbols[glyph] == mm.path_ops(expected[0], size * 4 * expected[1])
    assert [op for op in b.cur.ops if op[0] == "WIDTH"] == [("WIDTH", 4)]
