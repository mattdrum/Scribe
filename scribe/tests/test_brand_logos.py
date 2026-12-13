"""App-bundled SCRIBE and QUILL logos: official art, overlay slots, insert cost."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import brand_logos as art
from scribe.builder import Builder
from scribe.format import decode, encode, to_grammar2
from scribe.render import render_png, surface_to_pil
from scribe.themes import OVERLAY_SLOT0

ART = ROOT / "spec" / "library" / "art"
BRAND = ROOT / "docs" / "media" / "readme-v2" / "branding"
WEB = ROOT / "app" / "web" / "starter" / "art"


@pytest.mark.parametrize("name,stem,standalone,placement", [
    ("scribe_logo", "scribe", 521, 503),
    ("quill_logo", "quill", 679, 661),
])
def test_logo_matches_official_drawing_and_has_a_stable_cost(name, stem, standalone, placement):
    raw = (ART / f"{name}.sbrd").read_bytes()
    assert raw == art.card_bytes(name)
    assert len(raw) == standalone
    empty = encode(to_grammar2(Builder(128, 128, bg=0).build()), compress="robust", file=True)
    assert len(raw) - len(empty) == placement
    assert (WEB / f"{name}.sbrd").read_bytes() == raw
    official = decode((BRAND / f"{stem}.sbrd").read_bytes())
    library = decode(raw)
    assert official.canvas["w"] == library.canvas["w"] == 128
    orig = surface_to_pil(render_png(official, size=(128, 128)))
    now = surface_to_pil(render_png(library, size=(128, 128)))
    assert list(orig.getdata()) == list(now.getdata())
    colors = [op for op in library[0].ops if op[0] == "COLOR"]
    assert colors and min(op[1] for op in colors) == OVERLAY_SLOT0
    assert official.canvas["ops"]  # official colours live in the header
    assert not library.canvas["ops"]  # library colours travel with the drawing


def test_art_manifest_lists_both_logos():
    manifest = json.loads((ART / "manifest-v1.json").read_bytes())
    web = json.loads((WEB / "manifest.json").read_bytes())
    assert manifest["items"] == art.inventory() == web["items"]
    assert [item["name"] for item in manifest["items"]] == ["scribe_logo", "quill_logo"]
    assert manifest["format"] == "scribe-art-library"
