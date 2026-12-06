"""An encoding change must not change the README showcase's pixels."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

from build_readme_front_art import render_art
from slim_readme_showcase import SOURCE, pack
from scribe.format import decode
from scribe.tiles import configure


def test_showcase_packs_below_20k_and_renders_identically(tmp_path, monkeypatch):
    from scribe import tiles

    monkeypatch.setattr(tiles, "_cfg", dict(tiles._cfg))
    configure(online=False, cache=tmp_path / "no-tiles")
    raw, packed, _, _ = pack(SOURCE.read_text())
    assert len(packed) <= 20_000
    assert packed == SOURCE.with_suffix(".sbrd").read_bytes()
    for w,h in [(1160,760), (4640,3040)]:
        before, after = tmp_path / f"before-{w}.png", tmp_path / f"after-{w}.png"
        render_art(decode(raw, policy="reject"), before, (w,h))
        render_art(decode(packed, policy="reject"), after, (w,h))
        assert before.read_bytes() == after.read_bytes()
