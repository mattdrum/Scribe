"""The README's illustrated gallery agrees with its manifest and native files."""
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/media/readme-v2/examples.json"
REQUIRED_EXAMPLES = {
    "qsl", "ics213", "route", "schematic", "chat", "signed", "animation",
    "simplex", "net", "form-reply", "position-report",
    "dimensions", "model-3d", "audio", "chart",
}
FILE_MAGIC = b"\x89SCRB\r\n\x1a"
NUMBER = r"[0-9][0-9,]*"


class _GalleryHTML(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.anchors = []
        self.images = []
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and (anchor := attrs.get("id") or attrs.get("name")):
            self.anchors.append(anchor)
        if tag == "img":
            self.images.append(attrs)


def _block(text, key):
    start = f"<!-- {key}:start -->"
    end = f"<!-- {key}:end -->"
    assert text.count(start) == text.count(end) == 1, key
    before, body = text.split(start)
    assert end not in before, key
    return body.split(end)[0]


def _path(url):
    parts = urlsplit(url)
    path = unquote(parts.path)
    assert not (parts.scheme or parts.netloc or path.startswith("/")), url
    assert path and ".." not in Path(path).parts, url
    return path


def _linked_src(section):
    urls = re.findall(r"\]\(([^\s)]+\.sbrd(?:\?[^\s)]*)?)\)", section)
    return [_path(url) for url in urls]


def _size(path):
    source = ROOT / path
    with source.open("rb") as stream:
        assert stream.read(len(FILE_MAGIC)) == FILE_MAGIC, path
    return source.stat().st_size


def _int(size):
    return int(size.replace(",", ""))


def _gallery():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    gallery = _block(readme, "readme-v2:gallery")
    summary = _block(readme, "readme-cost-summary")
    rows = json.loads(MANIFEST.read_text(encoding="utf-8"))["examples"]
    return readme, gallery, summary, rows


def _sections(gallery):
    # Anchors are operational navigation: the high-level table must link to
    # the right rendered example rather than relying on heading slug rules.
    anchor = r'<a\s+(?:id|name)="([\w-]+)"\s*></a>'
    parts = re.split(anchor, gallery)
    assert not parts[0].strip()
    assert len(parts[1::2]) == len(set(parts[1::2])), "duplicate gallery anchor"
    return dict(zip(parts[1::2], parts[2::2]))


def test_gallery_covers_each_canonical_example_without_legacy_sizes_grid():
    readme, gallery, summary, rows = _gallery()
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids)), "duplicate manifest ID"
    assert REQUIRED_EXAMPLES <= set(ids)
    assert list(_sections(gallery)) == ids, "README examples must match manifest order"
    summary_ids = re.findall(r"^\| \[[^\]\n]+\]\(#([\w-]+)\) \|", summary, flags=re.M)
    assert summary_ids == ids, "summary must include every illustrated example"
    assert not re.search(r"sizes-pics:|samples/thumbs/", readme)


def test_gallery_displays_render_and_links_the_native_art_and_payloads():
    _, gallery, _, rows = _gallery()
    sections = _sections(gallery)
    for row in rows:
        section = sections[row["id"]]
        assert re.search(r"^### .+\S", section, re.M), row["id"]
        images = _GalleryHTML(section).images
        expected_image = row.get("gif", row["png"])
        assert [_path(image["src"]) for image in images] == [expected_image], row["id"]
        assert images[0].get("alt", "").strip(), row["id"]
        links = _linked_src(section)
        assert links == list(dict.fromkeys([row["art"], *row["source"]])), row["id"]
        for path in links:
            assert _size(path) > len(FILE_MAGIC), path
        with Image.open(ROOT / expected_image) as image:
            assert image.format == ("GIF" if "gif" in row else "PNG"), expected_image
            image.verify()
        if "gif" in row:
            assert re.search(rf"\]\({re.escape(row['png'])}\)", section), row["id"]
            assert (ROOT / expected_image).stat().st_size < 1_000_000, expected_image
            with Image.open(ROOT / expected_image) as animation, Image.open(ROOT / row["png"]) as still:
                assert animation.n_frames > 1 and animation.size == still.size, expected_image
                still.verify()


def test_generated_costs_match_each_linked_payload_and_have_baseline_rows():
    _, gallery, summary, rows = _gallery()
    sections = _sections(gallery)
    for row in rows:
        parts = [_size(path) for path in row["source"]]
        identifier = row["id"]
        block = _block(sections[identifier], f"readme-cost-detail-{identifier}")
        costs = re.search(
            rf"\*\*({NUMBER}) B SCRIBE on disk \(({NUMBER}) B stream\) · ≈[0-9.]+ (?:s|min) QUILL HF DATA\.\*\*",
            block,
        )
        assert costs is not None, identifier
        actual = sum(parts)
        assert (_int(costs[1]), _int(costs[2])) == (
            actual, actual - len(FILE_MAGIC) * len(parts)
        ), identifier
        table = re.search(rf"^\| \[[^\]\n]+\]\(#{re.escape(identifier)}\) \| ({NUMBER}) B \|", summary, re.M)
        assert table and _int(table[1]) == actual, identifier
        assert "Modeled airtime | Size vs. SCRIBE | Match and settings" in block, identifier
        assert re.search(rf"^\| [^|]+ \| {NUMBER} B \| [^|]+ \| [^|]+ \| [^|]+ \|$", block, re.M), identifier


def test_readme_showcase_hero_and_branding_keep_native_downloads():
    readme, _, _, _ = _gallery()
    intro = readme.split("<!-- readme-v2:gallery:start -->", 1)[0]
    urls = re.findall(r"!\[[^\]\n]*\]\(([^\s)]+)\)", intro)
    urls.extend(image["src"] for image in _GalleryHTML(intro).images)
    embeds = {_path(url) for url in urls}
    assert {
        "docs/media/readme-v2/front-art/showcase.png", "samples/hero/hero.png",
        "docs/media/readme-v2/branding/scribe.png",
        "docs/media/readme-v2/branding/quill.png",
    } <= embeds
    links = set(_linked_src(intro))
    for path in embeds:
        native = Path(path).with_suffix(".sbrd").as_posix()
        assert native in links, f"missing native source for {path}"
        assert _size(native) > len(FILE_MAGIC), native
    showcase_size = re.search(
        rf"\(\.sbrd, ({NUMBER}) B\)\]\(docs/media/readme-v2/front-art/showcase\.sbrd",
        intro,
    )
    assert showcase_size and _int(showcase_size[1]) == _size("docs/media/readme-v2/front-art/showcase.sbrd")
    hero_size = re.search(rf"\*\*({NUMBER}) bytes\*\* for the \[editable hero card", intro)
    assert hero_size and _int(hero_size[1]) == _size("samples/hero/hero.sbrd")


def test_showcase_labels_regenerate_from_the_deck():
    import os
    import subprocess
    import sys

    root = Path(__file__).resolve().parents[2]
    result = subprocess.run(
        [sys.executable, "tools/refresh_showcase_source.py", "--check"],
        cwd=root, capture_output=True, text=True,
        env=dict(os.environ, PYTHONPATH=str(root / "scribe")),
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count(" B (docs/media/readme-v2/") == 8
    assert [line for line in result.stdout.splitlines() if line.startswith("board ")] == [
        "board ten_turns: 536 B", "board snapshot: 337 B", "board late_join: 364 B",
        "board hide_ref: 14 B", "board hide_object: 39 B", "board join_assignment: 28 B",
    ]
    edit = (root / "docs/wiki/Brand-and-Media.md").read_text()
    assert "/main/docs/media/readme-v2/front-art/showcase.png)" in edit
