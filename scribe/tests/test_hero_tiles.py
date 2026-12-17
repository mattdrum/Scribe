"""README hero and the receiver-side raster basemap."""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image  # noqa: E402

from scribe import tiles  # noqa: E402
from scribe.transport import chunkmap
from scribe.format import FILE_MAGIC, as_stream, decode  # noqa: E402

HERO = ROOT / "samples" / "hero"


def test_hero_is_small_and_matches_the_readme_caption():
    raw = (HERO / "hero.sbrd").read_bytes()
    assert len(raw) <= 2048
    doc = decode(raw, policy="reject")
    ops = [op for chunk in doc for op in chunk.ops]
    view, = (op for op in ops if op[0] == "MAPVIEW")
    lat_n, lon_w, lat_s, lon_e = view[4:8]
    # FN42, in the same exercise area as the README route. All positions are
    # inside the declared viewport and the route references exactly those pins.
    assert 4_100_000 <= lat_s < lat_n < 4_200_000
    assert -7_200_000 <= lon_w < lon_e <= -6_900_000
    pins = {op[1]: op[2:4] for op in ops if op[0] == "WPT"}
    gallery = decode((ROOT / "docs/media/readme-v2/route.sbrd").read_bytes(), policy="reject")
    assert set(pins.values()) == {op[2:4] for c in gallery for op in c.ops if op[0] == "WPT"}
    assert view[-1] & 15 == 2
    assert not any(op[0] in ("IMAGE", "GEOPATH") for op in ops)
    assert all(lat_s < lat < lat_n and lon_w < lon < lon_e for lat, lon in pins.values())
    route, = (op for op in ops if op[0] == "ROUTE")
    assert route[4] == [("w", key) for key in pins]
    readme = (ROOT / "README.md").read_text()
    assert f"**{len(raw):,} bytes**" in readme
    map_chunks = [c for c in doc if any(op[0] == "MAPVIEW" for op in c.ops)]
    geographic_records = [c for c in doc if any(op[0] == "WPT" for op in c.ops)]
    assert len(map_chunks) == len(geographic_records) == 1
    assert {op[0] for op in geographic_records[0].ops} == {"WPT", "ROUTE"}
    assert not any(op[0] in ("RECT", "P_MOVE", "TEXT") for op in map_chunks[0].ops)
    _, spans = chunkmap.spans(as_stream(raw))
    count = sum(end - start for chunk, (start, end, _) in zip(doc, spans, strict=True)
                if chunk in map_chunks + geographic_records)
    assert f"**{count:,} B for the map overlay**" in readme
    with Image.open(HERO / "hero.png") as hero_image:
        assert hero_image.size == (888, 533)
    assert (HERO / "hero.png").stat().st_size < 200_000
    docs = ROOT / "docs/media/readme-v2"
    for relative in ("front-art/showcase.sbrd", "branding/scribe.sbrd", "branding/quill.sbrd"):
        asset = (docs / relative).read_bytes()
        assert asset.startswith(FILE_MAGIC), relative
        assert decode(asset, policy="reject").form == "file", relative
    assert f"{(docs / 'front-art/showcase.sbrd').stat().st_size:,} B" in readme
    assert (HERO / "hero.hex").read_text().splitlines()[0].startswith("0000  89 53 43 52 42")


def test_tiles_are_offline_by_default_and_fall_back(tmp_path):
    old = dict(tiles._cfg)
    try:
        tiles.configure(source="osm", online=False, cache=tmp_path)
        mv = (0, 0, 200, 100, 36.0, -83.0, 36.1, -82.9, 1)
        assert tiles.basemap_png(mv, 200, 100) is None
    finally:
        tiles._cfg.update(old)


def test_tile_mosaic_is_resampled_into_the_view(monkeypatch):
    monkeypatch.setattr(tiles, "get_tile", lambda name, z, x, y: Image.new("RGB", (256, 256), (10, 200, 30)))
    mv = (0, 0, 160, 120, 36.2, -82.8, 36.1, -82.7, 1)
    png, name, z, count = tiles.basemap_png(mv, 320, 240)
    im = Image.open(io.BytesIO(png))
    assert im.size == (320, 240) and im.getpixel((160, 120)) == (10, 200, 30)
    assert 0 < count <= tiles.MAX_TILES and z > 5


def test_every_source_has_an_attribution():
    for name, src in tiles.SOURCES.items():
        assert src["credit"] and src["long_credit"] and src["license"], name
