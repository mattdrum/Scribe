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


ANIMATED = sorted(p.parent for p in GALLERY.glob("*/*.sbrd") if (p.parent / f"{p.parent.name}.mp4").exists())


def test_animation_samples_have_looping_gifs():
    from PIL import Image
    assert len(ANIMATED) >= 8
    for d in ANIMATED:
        gif = d / f"{d.name}.gif"
        assert gif.is_file(), gif
        assert gif.stat().st_size < 2_000_000
        im = Image.open(gif)
        assert im.n_frames > 1
        assert im.info.get("loop") == 0


def test_audio_samples_have_mp3_roll_and_mid():
    for d in sorted(p.parent for p in GALLERY.glob("*/*.sbrd") if (p.parent / f"{p.parent.name}.wav").exists()):
        assert (d / f"{d.name}.mp3").stat().st_size > 1000
        assert (d / f"{d.name}_roll.png").is_file()
    for name in ("audio_jingle", "song_sync"):
        assert (GALLERY / name / f"{name}.mid").read_bytes()[:4] == b"MThd"


def test_midi_expanded_matches_audio_events():
    from scribe.audio import clip_events
    from scribe.midi import export_mid_expanded, import_mid
    doc = decode((GALLERY / "audio_jingle" / "audio_jingle.sbrd").read_bytes())
    ops = next(c.ops for c in doc if c.type == "u")
    mid = export_mid_expanded(ops)
    back = import_mid(mid, tpq_out=4)
    n_back = sum(len(op[2]) for op in back if op[0] == "NOTES")
    n_ev = sum(1 for k, _t, _p in clip_events(ops)[1] if k == "note")
    assert n_back == n_ev
