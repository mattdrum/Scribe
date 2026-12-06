import hashlib
import json
from pathlib import Path

import brotli
import pytest
from scribe.format import R

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "conformance/freeze"
CAPS = json.loads((FIXTURES / "pack-admission.json").read_bytes())
PINS = json.loads((FIXTURES / "local-pins.json").read_bytes())


@pytest.mark.parametrize("case", CAPS)
def test_admission_limits(case):
    r = R(bytes.fromhex(case["count_uleb_hex"]))
    count = r.u()
    assert count == case["entries"] and r.p == r.end
    assert (1 <= count <= 4096 and case["decoded_bytes"] <= 4 * 1024**2) == case["within_caps"]


def test_published_pack_measurement():
    archive = (ROOT / "spec/starter/starter-pack-v1.sbtp").read_bytes()
    assert archive[:6] == b"SBTP\x01\x01"
    body = brotli.decompress(archive[6:])
    assert len(body) == 265120 and R(body).u() == 364
    assert 26 * (14 + 18) == 832


def identity(entry):
    return (entry["namespace"], entry["kind"], entry["set"], entry["id"],
            entry["algorithm"], entry["sha256"])


def resolve(cache, scope, pins):
    if len(pins) != 1 or len(pins[0]) != 9 or pins[0][0] != 1:
        return None
    prefix = pins[0][1:].hex()
    hits = [key for key in cache if key[:4] == scope and key[4] == 1 and key[5].startswith(prefix)]
    return hits[0] if len(hits) == 1 else None


def test_fixture_digests():
    digests = {hashlib.sha256(o["bytes_utf8"].encode()).hexdigest() for o in PINS["objects"]}
    assert digests == {o["sha256"] for o in PINS["objects"]}
    assert {entry["sha256"] for entry in PINS["cache_entries"].values()} == digests


@pytest.mark.parametrize("case", PINS["cases"], ids=lambda v: v["name"])
def test_local_pin_resolution(case):
    entries = PINS["cache_entries"]
    cache = {identity(entry) for entry in entries.values()}
    sets = {(s["namespace"], s["template"]): s["set"] for s in PINS["template_style_sets"]}
    r = R(bytes.fromhex(case["payload_hex"]))
    flags = r.u8()
    namespace = r.u() if flags & 4 else 1
    ids = {3: r.u()}
    if flags & 16:
        ids[4] = r.u()
    if flags & 1:
        ids[5] = r.u()
    assert (namespace, ids[3]) == (case["pack"], case["template"])
    pins = {}
    for _ in range(r.u() if flags & 128 else 0):
        pins.setdefault(r.u(), []).append(r.raw(r.u()))
    assert r.u() == 0 and r.p == r.end
    actual = {}
    for header, number in ids.items():
        if namespace < 4096 and not 12288 <= number <= 16383 and header not in pins:
            continue
        kind = {3: "template", 4: "style", 5: "theme"}[header]
        style_set = sets[namespace, ids[3]] if kind == "style" else None
        actual[kind] = resolve(cache, (namespace, kind, style_set, number), pins.get(header, []))
    assert actual == {kind: identity(entries[name]) if name else None
                      for kind, name in case["expected_pins"].items()}


@pytest.mark.parametrize("case", PINS["cache_cases"], ids=lambda c: c["expect"])
def test_cache_cases(case):
    entries = [PINS["cache_entries"][name] for name in case["insert"]]
    # Exercise a colliding prefix in the cache index without assuming a SHA-256 preimage.
    if "synthetic_full_digest" in case:
        entries.append({**entries[0], "sha256": case["synthetic_full_digest"]})
    keys = [identity(entry) for entry in entries]
    cache = set(keys)
    assert len(cache) == len(keys) == 2
    if "different" in case:
        a, b = [dict(entry, hash=(entry["algorithm"], entry["sha256"])) for entry in entries]
        assert all(a[field] == b[field] for field in case["same"])
        assert a[case["different"]] != b[case["different"]]
    for key in keys:
        pin = bytes([key[4]]) + bytes.fromhex(key[5])[:8]
        match = resolve(cache, key[:4], [pin])
        if case["expect"] == "unresolved":
            assert len([k for k in cache if k[:5] == key[:5] and k[5][:16] == key[5][:16]]) == case["matches_for_truncated_pin"]
            assert match is None
        else:
            assert case["expect"] in ("retain both", "distinct entries")
            assert match == key
