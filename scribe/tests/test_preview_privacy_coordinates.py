"""Synthetic grid-edge, authored geometry and receiver-raster metadata tests."""
from fractions import Fraction as Q
from io import BytesIO
from pathlib import Path
import sys

from PIL import Image
from PIL.TiffImagePlugin import IFDRational

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scribe")]

from tools import check_preview_privacy as privacy
from scribe.asm import disassemble
from scribe.builder import Builder
from scribe.format import encode
from scribe.maps import MapBuilder, PREC_SURVEY


def test_cell_edges_and_crossing_legs():
    south, west, north, east = privacy.PRIVATE_SQUARE
    assert privacy.inside((south, west))
    assert not privacy.inside((south, east))
    assert not privacy.inside((north, west))
    assert not privacy.inside((south - Q(1, 10**8), west))
    assert privacy.inside((north - Q(1, 10**8), east - Q(1, 10**8)))

    mid = Q(south + north, 2)
    assert privacy.segment_hits((mid, west - 1), (mid, east + 1))
    assert privacy.segment_hits((south, west - 1), (south, east + 1))
    assert not privacy.segment_hits((north, west - 1), (north, east + 1))
    assert not privacy.segment_hits((south - 1, east), (north + 1, east))
    assert not privacy.segment_hits((mid, -179), (mid, 179))
    assert not privacy.segment_hits((south - 1, west + Q(1, 4)), (south + Q(1, 4), west - 1))


def test_authored_viewport_bounds_and_fine_coordinates():
    south, west, north, east = privacy.PRIVATE_SQUARE
    builder = Builder(256, 128, bg="white")
    m = MapBuilder(builder, precision=PREC_SURVEY)
    m.view(0, 0, 256, 128, bounds=(north + 1, west - 1, south - 1, east + 1))
    # The full viewport intersects; none of its corners need be inside.
    m.waypoint(south + .125, west + .125, name="Training Point")
    m.text(south + .25, west + .125, "Training Point")
    wire = encode(builder.build(), file=True)
    expected = ["MAPVIEW", "MTEXT", "WPT"]
    assert privacy.sample_coordinate_hits("samples/probe.sbrd", wire) == expected
    assert privacy.sample_coordinate_hits("docs/media/probe.scribe-asm", disassemble(wire).encode()) == expected
    hex_dump = ("0000  " + wire.hex(" ") + "\n").encode()
    assert privacy.sample_coordinate_hits("samples/hero/hero.hex", hex_dump) == expected
    assert not privacy.sample_coordinate_hits("app/core/tests/fuzz_regressions/legacy.sbrd", wire)
    assert not privacy.sample_coordinate_hits("scribe/refs/public-basemap.sbrd", wire)


def test_authored_route_using_points_and_waypoint_references():
    south, west, north, east = privacy.PRIVATE_SQUARE
    y = (south + north)/2
    builder = Builder(256, 128, bg="white")
    m = MapBuilder(builder, precision=PREC_SURVEY)
    a = m.waypoint(y, west - 1, name="West Drill Mark")
    b = m.waypoint(y, east + 1, name="East Drill Mark")
    m.route([a, b], name="Training Route")
    wire = encode(builder.build(), file=True)
    assert privacy.sample_coordinate_hits("samples/probe.sbrd", wire) == ["ROUTE"]


def test_raster_gps_not_pixels():
    south, west, north, _ = privacy.PRIVATE_SQUARE

    def graphic(kind, degrees):
        exif = Image.Exif()
        exif[34853] = {
            1: "N", 2: (IFDRational(degrees), IFDRational(0), IFDRational(0)),
            3: "W", 4: (IFDRational(-west), IFDRational(0), IFDRational(0)),
        }
        buffer = BytesIO()
        Image.new("RGB", (2, 2), "white").save(buffer, format=kind, exif=exif)
        return buffer.getvalue()

    for fmt, ext in (("JPEG", ".jpg"), ("PNG", ".png")):
        assert privacy.sample_coordinate_hits("preview" + ext, graphic(fmt, south)) == ("EXIF GPS",)
        assert not privacy.sample_coordinate_hits("preview" + ext, graphic(fmt, north))
        assert not privacy.sample_coordinate_hits("scribe/layers/public" + ext, graphic(fmt, south))



def test_no_legacy_path_holds_for_hero_or_readme():
    assert not any(path.startswith(("samples/hero/", "docs/media/readme-v2/"))
                   for path in privacy.COORDINATE_LEGACY)
    assert "docs/review/github-readme-gallery.jpg" not in privacy.COORDINATE_LEGACY
    assert "docs/review/github-readme-overview.jpg" not in privacy.COORDINATE_LEGACY
