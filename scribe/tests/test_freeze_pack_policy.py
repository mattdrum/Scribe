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


@pytest.mark.parametrize("case", PINS["cases"], ids=lambda v: v["name"])
def test_local_pin_resolution(case):
    digests = [hashlib.sha256(o["bytes_utf8"].encode()).hexdigest() for o in PINS["objects"]]
    assert digests == [o["sha256"] for o in PINS["objects"]]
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
    unresolved = set()
    for kind, number in ids.items():
        if namespace < 4096 and not 12288 <= number <= 16383:
            continue
        matches = pins.get(kind, [])
        if len(matches) != 1 or matches[0][:1] != b"\x01" or len(matches[0]) != 9:
            unresolved.add(kind)
            continue
        assert sum(h.startswith(matches[0][1:].hex()) for h in digests) == 1
    expected = case["expect"]
    if expected == "unresolved":
        assert 3 in unresolved
    elif "fallback" in expected:
        assert unresolved == ({4} if "style" in expected else {5})
    else:
        assert not unresolved
