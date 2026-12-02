"""README hero and the receiver-side raster basemap."""
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from PIL import Image  # noqa: E402

from scribe import tiles  # noqa: E402
from scribe.format import decode  # noqa: E402

HERO = ROOT / "samples" / "hero"


def test_hero_is_small_and_matches_the_readme_caption():
    raw = (HERO / "hero.sbrd").read_bytes()
    assert len(raw) <= 2048
    assert decode(raw) is not None
    readme = (ROOT / "README.md").read_text()
    assert f"**{len(raw):,} bytes**" in readme
    assert Image.open(HERO / "hero.png").size[0] >= 1600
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
