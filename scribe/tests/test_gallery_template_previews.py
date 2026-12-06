"""Reusable gallery downloads stay empty; their web previews show real fills."""
from pathlib import Path

from PIL import Image, ImageChops
import pytest

from scribe.format import Doc, decode, encode
from scribe.render import render_png, surface_to_pil

GALLERY = Path(__file__).resolve().parents[2] / "samples" / "gallery"


@pytest.mark.parametrize("name", ["qsl", "winlink"])
def test_gallery_template_preview_preserves_the_blank_download(name):
    layout_id, fill_id = f"{name}_template", f"{name}_fields"
    layout = decode((GALLERY / layout_id / f"{layout_id}.sbrd").read_bytes(), policy="reject")
    answers = decode((GALLERY / fill_id / f"{fill_id}.sbrd").read_bytes(), policy="reject")
    assert [c.type for c in layout] == ["H", "T"]
    assert [c.type for c in answers] == ["F"]
    assert answers[0].tid == layout[1].tid
    combined = decode(encode(Doc([*layout, *answers]), file=True), policy="reject")
    assert not combined.warnings and not combined.undecodable
    expected = surface_to_pil(render_png(combined)).convert("RGB")
    with Image.open(GALLERY / layout_id / f"{layout_id}.png") as preview:
        actual = preview.convert("RGB")
    assert ImageChops.difference(actual, expected).getbbox() is None
    assert actual.getextrema() != ((255, 255),) * 3
