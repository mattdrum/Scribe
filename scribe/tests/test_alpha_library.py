"""Run ADR 0013's alpha admission examples through the Python reader and updater."""
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import dicts, dictupdate, format as F, starter_bundle as bundle, templates, tplref

VECTORS = ROOT / "conformance/freeze"
ALPHA = json.loads((VECTORS / "alpha-library.json").read_bytes())
KEY_CASES = json.loads((VECTORS / "key-transitions.json").read_bytes())


def set_release(root, inventory, monkeypatch):
    """Model an app update that installs both its resources and its inventory pin."""
    raw = json.dumps(inventory).encode()
    path = root / bundle.INVENTORY
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    monkeypatch.setattr(bundle, "RESOURCE_ROOT", root)
    monkeypatch.setattr(bundle, "INVENTORY_SHA256", hashlib.sha256(raw).hexdigest())


@pytest.mark.parametrize("case", ALPHA["cases"], ids=lambda case: case["name"])
def test_alpha_admission(case, tmp_path, monkeypatch):
    artifact, source = case["artifact"], case["source"]
    inventory = ALPHA["inventory"]
    theme = ALPHA["theme_utf8"].encode()
    entry, = inventory["objects"]
    assert hashlib.sha256(theme).hexdigest() == entry["hash"]["digest"]
    assert entry["hash"]["digest"].startswith(ALPHA["card_pin_sha256_prefix"])
    cache = tmp_path / "cache"
    monkeypatch.setenv("SCRIBE_DICT_CACHE", str(cache))
    installed = tplref.get_pack()
    assert installed is not None

    if source == "installed-app" and artifact == "inventory":
        set_release(tmp_path, inventory, monkeypatch)
        assert bundle.inventory() == inventory
        result = "use-bundle"
    elif source in ("installed-app", "updated-app"):
        # A bundle carries themes inside its palette. A one-byte change keeps its size.
        palette = b'{"themes":[' + theme + b']}'
        meta = {"path": bundle.PALETTE, "size": len(palette),
                "hash": {"alg": 1, "digest": hashlib.sha256(palette).hexdigest()}}
        set_release(tmp_path, {**inventory, "files": [meta]}, monkeypatch)
        path = tmp_path / bundle.PALETTE
        path.parent.mkdir(parents=True)
        if artifact == "damaged-theme":
            path.write_bytes(palette.replace(theme, ALPHA["damaged_theme_utf8"].encode()))
            with pytest.raises(ValueError, match="SHA-256"):
                templates.manifest()
            result = "refuse"
        else:
            path.write_bytes(palette)
            assert templates.manifest()["themes"] == [json.loads(theme)]
            result = "use-bundle"
    elif source == "https":
        if artifact == "theme":
            fetch = Mock(return_value=dictupdate.Response(200, theme))
            report = dictupdate.update(cache=cache, names=["starter"], fetch=fetch)
            fetch.assert_not_called()
            assert report.failed == [("starter", 1, bundle.BUNDLE_ONLY)]
        else:
            raw = json.dumps(inventory).encode()
            keys = []
            if artifact == "initial_release":
                release = next(c for c in KEY_CASES["cases"] if c["name"] == artifact)
                raw = release["manifest_utf8"].encode()
                keys = [KEY_CASES["anchors"][0]["public_key"]]
                assert dictupdate.verify_signature(raw, release["signature_b64"].encode(), keys)
            fetch = Mock(return_value=dictupdate.Response(200, raw))
            report = dictupdate.update(cache=cache, keys=keys, fetch=fetch)
            assert report.manifest == "rejected: " + bundle.BUNDLE_ONLY
            assert report.failed == [("starter", 1, bundle.BUNDLE_ONLY)]
        assert not cache.exists()
        result = "refuse"
    elif source in ("file-import", "update-cache"):
        directory = (cache / "starter/v2") if source == "update-cache" else (tmp_path / "import")
        directory.mkdir(parents=True)
        for filename in (tplref.MANIFEST_NAME, tplref.SBTP_NAME):
            (directory / filename).write_bytes((tplref.PACK_DIR / filename).read_bytes())
        (directory / "starter-pack-v2.json").write_bytes((directory / tplref.MANIFEST_NAME).read_bytes())
        with pytest.raises(ValueError, match="app-bundled only"):
            tplref.load_pack(directory)
        with pytest.raises(ValueError, match="app-bundled only"):
            tplref.load_sbtp(directory / tplref.SBTP_NAME)
        with pytest.raises(ValueError, match="app-bundled only"):
            tplref.install(tplref.Pack(installed.manifest, installed.compiled))
        # A newer cached palette must never shadow the installed one on implicit lookup.
        (directory / "starter-pack-v2.json").write_bytes(theme)
        assert dicts.data(7) == installed.manifest
        assert dicts.installed_versions(7) == []
        assert dicts.path(7) == tplref.PACK_DIR / tplref.MANIFEST_NAME
        assert templates.manifest() == installed.manifest
        assert tplref.load_pack().compiled == installed.compiled
        result = "refuse"
    else:
        assert source == "ext-69"
        raw = bytes.fromhex(ALPHA["streams_hex"][artifact])
        report = []
        doc = F.decode(raw, report=report)
        assert any(bundle.BUNDLE_ONLY in warning for warning in doc.warnings)
        assert report == [("x", "library-update-refused"), ("D", "ok")]
        assert doc[-1].pass_ == 1 and F.encode(doc) == raw
        assert not cache.exists()
        result = "refuse"

    assert tplref.get_pack() is installed
    assert result == case["expected"]


def test_general_dictionary_update_skips_starter(tmp_path):
    # Ordinary dictionary updates must not download the template palette or its companion.
    catalog = {"dictionaries": [{"name": "starter", "dict_ids": [7], "versions": [{"version": 2}]}]}
    fetch = Mock(return_value=dictupdate.Response(200, json.dumps(catalog).encode()))
    report = dictupdate.update(cache=tmp_path, fetch=fetch)
    fetch.assert_called_once()
    assert report.fetched == [] and report.present == [] and report.failed == []
    assert not (tmp_path / "starter").exists()


def test_standalone_theme_cannot_replace_a_dictionary_catalog(tmp_path):
    raw = ALPHA["theme_utf8"].encode()
    fetch = Mock(return_value=dictupdate.Response(200, raw))
    report = dictupdate.update(cache=tmp_path, fetch=fetch)
    assert report.failed == [("starter", 1, bundle.BUNDLE_ONLY)]
    assert not (tmp_path / "manifest.json").exists()


def test_cached_library_manifest_is_refused_offline(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(ALPHA["inventory"]))
    report = dictupdate.update(cache=tmp_path, offline=True)
    assert report.failed == [("starter", 1, bundle.BUNDLE_ONLY)]
    assert list(tmp_path.iterdir()) == [path]
