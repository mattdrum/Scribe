"""Every gallery file decodes, and its assembly listing round-trips."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe.asm import assemble, disassemble  # noqa: E402
from scribe.format import as_stream, decode  # noqa: E402

GALLERY = ROOT / "samples" / "gallery"
FILES = sorted(GALLERY.glob("*/*.sbrd"))


def test_gallery_is_populated():
    assert len(FILES) >= 40


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.parent.name)
def test_gallery_decodes_and_roundtrips(path):
    blob = path.read_bytes()
    doc = decode(blob, policy="best-effort")
    assert doc is not None
    assert (path.parent / f"{path.parent.name}.png").is_file()
    assert (path.parent / f"{path.parent.name}.asm").is_file()
    listing = disassemble(blob)
    assert as_stream(assemble(listing)) == as_stream(blob)
