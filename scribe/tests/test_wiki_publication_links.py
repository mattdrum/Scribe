"""Repository wiki is portable without copying the wiki or fetching network links."""
from pathlib import Path
from urllib.parse import urlsplit
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

import check_readme_links as links


def _check(url, *, image=False, label="", base="main"):
    home = links.WIKI / "Home.md"
    return links.wiki_target(urlsplit(url), links.Link(1, url, image), base,
                             {"Home": home}, home, label)[1]


def test_wiki_requires_portable_links_and_anchors():
    assert not _check("Home")
    assert "missing wiki anchor" in _check("Home#nonexistent-heading")
    assert "wiki slug" in _check("../README.md")
    assert "wiki slug" in _check("Home.md")
    assert "wiki slug" in _check("Home", image=True)
    assert "wiki slugs" in _check(links.REPO_URL + "wiki/Home")


def test_raw_pin_and_size_claims(monkeypatch):
    monkeypatch.setattr(links, "on_main", lambda revision, _base: revision == "deadbee")
    monkeypatch.setattr(links, "tree_entry", lambda *_args: "blob")
    monkeypatch.setattr(links, "tree_blob", lambda *_args: b"\x00" * 20)
    raw = links.RAW_MAIN.replace("/main/", "/faded00/") + "sample.png"
    assert "not reachable" in _check(raw, image=True)
    assert not _check(raw.replace("faded00", "deadbee"), image=True)
    assert "explicit main URL" in _check(links.BLOB_MAIN.replace("/main/", "/draft/") + "sample.sbrd")
    native = links.BLOB_MAIN + "sample.sbrd?raw=1"
    assert not _check(native, label=f"[Editable .sbrd, 20 B]({native})")
    assert "main has 20 B" in _check(native, label=f"[Editable .sbrd, 21 B]({native})")


def test_gallery_comes_from_readme_but_resolves_outside_wiki():
    readme = "\n".join([
        "<!-- readme-cost-summary:start -->",
        "[Method](docs/review/README_COSTS.md)",
        "<!-- readme-cost-summary:end -->",
        "<!-- readme-v2:gallery:start -->",
        '<img src="docs/media/readme-v2/example.gif">',
        "[Download](docs/media/readme-v2/example.sbrd?raw=1)",
        "<!-- readme-v2:gallery:end -->",
    ])
    result = links.wiki_gallery(readme)
    assert links.BLOB_MAIN + "docs/review/README_COSTS.md" in result
    assert links.RAW_MAIN + "docs/media/readme-v2/example.gif" in result
    assert links.BLOB_MAIN + "docs/media/readme-v2/example.sbrd?raw=1" in result
