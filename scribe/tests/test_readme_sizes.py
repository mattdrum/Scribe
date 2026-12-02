"""README Sizes-section thumbnails match the measured .sbrd files."""
import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _thumbs_mod():
    path = ROOT / "samples" / "thumbs" / "build.py"
    spec = importlib.util.spec_from_file_location("scribe_thumbs_build", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_sizes_section_shows_each_table_example():
    mod = _thumbs_mod()
    readme = (ROOT / "README.md").read_text()
    assert mod.START in readme and mod.END in readme
    block = readme.split(mod.START, 1)[1].split(mod.END, 1)[0]
    assert len(mod.ITEMS) == 8
    for item in mod.ITEMS:
        sbrd = ROOT / item["sbrd"]
        thumb_stem = ROOT / "samples" / "thumbs" / item["stem"]
        thumbs = list(thumb_stem.parent.glob(item["stem"] + ".*"))
        thumbs = [p for p in thumbs if p.suffix.lower() in {".png", ".webp", ".gif"}]
        assert sbrd.is_file(), item["sbrd"]
        assert (ROOT / item["full"]).is_file(), item["full"]
        assert thumbs, f"missing thumb for {item['stem']}"
        for p in thumbs:
            assert p.stat().st_size <= 60_000, p
        nbytes = mod.sbrd_size(sbrd)
        caption = f"{nbytes:,} B"
        assert item["sbrd"] in block, item["stem"]
        assert caption in block, f"{item['stem']} should show {caption}"
        # the thumb path used in the README is a real file
        m = re.search(rf'src="(samples/thumbs/{re.escape(item["stem"])}\.[^"]+)"', block)
        assert m, item["stem"]
        assert (ROOT / m.group(1)).is_file()
        assert item["full"] in block
