"""Bundled Natural Earth basemap and the optional Tennessee emergency-ops pack."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe.builder import Builder
from scribe.format import decode, encode
from scribe.maps import MapBuilder
from scribe import nebasemap, regions
from scribe.render import render_png, surface_to_pil


def _img(bounds, fips=None, size=(480, 320)):
    b = Builder(size[0], size[1], bg="#ffffff")
    m = MapBuilder(b)
    m.view(8, 8, size[0] - 16, size[1] - 16, bounds=bounds, proj="mercator", basemap="land")
    if fips is not None:
        m.layer("emops", fips=fips)
    doc = decode(encode(b.build(), file=True))
    info = {}
    im = surface_to_pil(render_png(doc, size=size, info=info)).convert("RGB")
    return im, doc, info


def test_scale_follows_the_span():
    assert nebasemap.scale_for(80)[0] == 0
    assert nebasemap.scale_for(20)[0] == 1
    assert nebasemap.scale_for(6)[0] == 2


def test_land_basemap_is_not_only_a_flat_fill():
    im, _doc, _info = _img((36.7, -90.4, 34.9, -81.5))
    colors = {px for _, px in im.getcolors(10 ** 6)}
    assert (221, 234, 200) in colors          # land
    assert any(px[2] > px[0] + 20 and px[2] > 100 for px in colors)  # a blue river or coast


def test_missing_region_uses_natural_earth_and_a_notice(monkeypatch):
    monkeypatch.setattr(regions, "_candidates", lambda fips: [])
    im, doc, info = _img((36.7, -90.4, 34.9, -81.5), fips=47)
    assert any("Tennessee" in w and "Natural Earth" in w for w in info["warnings"])
    assert (221, 234, 200) in {px for _, px in im.getcolors(10 ** 6)}


def test_tennessee_pack_draws_roads_and_stays_off_the_air():
    im, doc, info = _img((36.2, -87.2, 35.6, -86.2), fips=47)
    colors = {px for _, px in im.getcolors(10 ** 6)}
    assert any(abs(px[0] - 180) < 40 and px[0] > px[2] + 30 for px in colors)
    raw = encode(doc, file=True)
    assert len(raw) < 800
    assert not any(c.type == "x" and c.ext_id == 67 for c in doc)


def test_region_sources_are_public_domain_and_not_osm():
    text = " ".join(s["license"] + s["name"] for s in regions.sources()).lower()
    assert "public domain" in text
    assert "openstreetmap" not in text and "odbl" not in text
