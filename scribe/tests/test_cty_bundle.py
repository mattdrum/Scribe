import hashlib
import json
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CTY = "scribe/lib/cty.dat"
LICENSE = "scribe/lib/cty-LICENSE.txt"


def test_cty_bundle_digest():
    manifest = json.loads((ROOT / "spec/library/manifest-v1.json").read_bytes())
    files = {entry["path"]: entry for entry in manifest["files"]}
    for path in (CTY, LICENSE):
        data = (ROOT / path).read_bytes()
        assert files[path]["size"] == len(data)
        assert files[path]["hash"] == {"alg": 1, "digest": hashlib.sha256(data).hexdigest()}
    assert files[CTY]["release"] == "CTY-3639"
    assert files[CTY]["version"] == "VER20261130"
    assert files[CTY]["date"] == "2026-11-30"
    assert files[CTY]["hash"]["digest"] == (
        "c3765c1ea8dd53a3753af85f853d37e2d2d2465fdfff88de2b3cd28181009433"
    )


def test_cty_version_line():
    data = (ROOT / CTY).read_bytes()
    assert any(b",=VER20261130," in line for line in data.splitlines())


def test_cty_license_is_on_about_page():
    license_text = (ROOT / LICENSE).read_text(encoding="utf-8")
    about = unescape((ROOT / "web/licenses.html").read_text(encoding="utf-8"))
    cty_notice = about.split("Amateur Radio Country Files permission notice</summary>", 1)[1]
    cty_notice = cty_notice.split("</details>", 1)[0]
    assert 'href="cty-LICENSE.txt"' in cty_notice
    assert "Permission is hereby granted" in cty_notice
    for paragraph in license_text.strip().split("\n\n")[2:]:
        assert paragraph in cty_notice
