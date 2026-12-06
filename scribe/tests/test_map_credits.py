"""Public-domain reference maps render without a provider credit on the art."""
from scribe.builder import Builder
from scribe.svgio import to_svg


def test_natural_earth_map_keeps_feature_labels_but_not_provider_credit():
    card = Builder(500, 300, bg="white")
    card.mapview(5, 5, 490, 290, 60, -130, 20, -60, basemap="land")
    card.geomark(38, -98, "DRILL PIN")
    svg = to_svg(card.build())
    assert "DRILL PIN" in svg
    assert svg.count("<path ") > 8  # Natural Earth paths, not only the marker and frame.
    assert "Natural Earth" not in svg
    assert "public domain" not in svg


def test_raster_attribution_is_outside_the_card_and_in_export_metadata(monkeypatch, tmp_path):
    import io
    from PIL import Image
    import pytest
    from scribe import tiles
    from scribe.format import encode
    from scribe.render import render_png

    bio = io.BytesIO()
    Image.new("RGB", (100, 60), "#507f73").save(bio, format="PNG")
    monkeypatch.setattr(tiles, "basemap_png", lambda *a, **k: (bio.getvalue(), "opentopomap", 6, 1))

    card = Builder(300, 180, bg="white")
    card.mapview(5, 5, 290, 170, 60, -130, 20, -60, basemap="osm")
    card.geomark(38, -98, "DRILL PIN")
    doc = card.build()
    before = encode(doc, file=True)
    # The reference SVG renderer does not embed receiver tile imagery.
    assert "OpenTopoMap" not in to_svg(doc)

    png = tmp_path / "credited.png"
    render_png(doc, png)
    with Image.open(png) as rendered:
        assert rendered.height == 208
        assert rendered.getpixel((25, 25))[0:3] == (80, 127, 115)
        assert "opentopomap.org" in rendered.info["Attribution"]
        assert rendered.crop((0, 180, rendered.width, rendered.height)).getextrema() != [(255, 255)] * 3
    assert "OpenTopoMap" not in to_svg(doc, credit_free=True)
    free = tmp_path / "credit-free.png"
    render_png(doc, free, credit_free=True)
    with Image.open(free) as rendered:
        assert rendered.size == (300, 180)
        assert "Attribution" not in rendered.info
    assert encode(doc, file=True) == before


def test_receiver_export_svg_is_not_recompiled_into_a_payload():
    import pytest
    from scribe.svgio import compile_svg

    with pytest.raises(ValueError, match="not an editable SCRIBE source"):
        compile_svg('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" '
                    'data-scribe-receiver-export="map"><text>local credit</text></svg>')
