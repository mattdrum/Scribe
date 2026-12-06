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


def test_legacy_aliases_keep_source_fragments_and_disambiguate(tmp_path):
    from wiki_legacy_anchors import add_aliases

    old_pages = {
        "Old-One": "# Old one\n\nMoved.\n",
        "Old-Two": "# Old two\n\nMoved.\n",
        "Target": "# Target\n\n## A topic\n\nFirst text.\n\n## B topic\n\nSecond text.\n",
    }
    rows = {
        ("Old-One", "shared-id"): ("Target", "a-topic"),
        ("Old-Two", "shared-id"): ("Target", "b-topic"),
        ("Target", "former-heading"): ("Target", "a-topic"),
    }
    expected = add_aliases(old_pages, rows, links.github_slug)
    assert "shared-id" not in expected["Target"]
    assert expected["Target"].index('name="former-heading"') < expected["Target"].index("First text")
    files = {page: tmp_path / f"{page}.md" for page in expected}
    for page, path in files.items():
        path.write_text(expected[page])
    assert links.check_legacy_wiki_anchors(files, rows, expected) == (3, [])
    assert "Target#a-topic" in expected["Old-One"] and "Target#b-topic" in expected["Old-Two"]
    broken_path = tmp_path / "MissingAlias.md"
    broken_path.write_text(old_pages["Old-Two"])
    files["Old-Two"] = broken_path
    resolved, failures = links.check_legacy_wiki_anchors(files, rows, expected)
    assert resolved == 2 and any("Old-Two#shared-id" in f for f in failures)


def test_legacy_bookmark_manifest_cannot_drop_an_old_url():
    import pytest
    from wiki_legacy_anchors import BASELINE_COUNT, read_rows

    report = links.WIKI_READINESS.read_text(encoding="utf-8")
    assert len(read_rows(report)) == BASELINE_COUNT == 201
    tampered = report.replace("| `Home#imagery-credits` |", "| `Home#new-credits` |", 1)
    assert tampered != report
    with pytest.raises(ValueError, match="exact 201"):
        read_rows(tampered)
