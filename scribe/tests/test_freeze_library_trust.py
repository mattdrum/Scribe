"""Known answers for manifest transitions and ext 69. Keys here are fixture-only."""
import base64
import hashlib
import json
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from scribe.format import R

ROOT = Path(__file__).resolve().parents[2] / "conformance/freeze"
KEYS = json.loads((ROOT / "key-transitions.json").read_bytes())
OTA = json.loads((ROOT / "ota.json").read_bytes())


def verify(key, signature, data):
    raw = bytes.fromhex(key["public_key"])
    assert key["id"] == hashlib.sha256(raw).hexdigest()[:16]
    try:
        Ed25519PublicKey.from_public_bytes(raw).verify(signature, data)
    except InvalidSignature:
        return False
    return True


@pytest.mark.parametrize("v", KEYS["cases"], ids=lambda v: v["name"])
def test_transition(v):
    data = v["manifest_utf8"].encode()
    signature = base64.b64decode(v["signature_b64"], validate=True)
    prior = v["previous"]
    new = json.loads(data)
    old_keys = prior["keys"] if prior else dict(zip(("primary", "backup"), KEYS["anchors"]))
    signer = next((role for role in ("primary", "backup") if verify(old_keys[role], signature, data)), None)
    accepted = signer is not None
    if prior:
        accepted &= new["keys"]["sequence"] > old_keys["sequence"]
        if signer == "backup":
            accepted &= bool(new["keys"]["rollovers"] or new["keys"]["revocations"])
            accepted &= all(prior[k] == new[k] for k in prior if k != "keys")
            accepted &= prior["keys"]["endorsements"] == new["keys"]["endorsements"]
        for change in new["keys"]["rollovers"]:
            role = change["role"]
            accepted &= (old_keys[role]["id"], new["keys"][role]["id"]) == (change["from"], change["to"])
        if signer:
            accepted &= old_keys[signer]["id"] not in {item["id"] for item in old_keys["revocations"]}
    assert bool(accepted) == v["accept"]


def reply_result(data, revoked):
    r = R(data)
    assert r.raw(2) == bytes([1, 1])
    assert r.raw(r.u()) == b"W1AW"
    assert r.u() == 2
    flags = r.u8()
    namespace = r.u() if flags & 1 else 1
    kind, obj, version = r.u(), r.u(), r.u()
    if r.u8() != 1:
        return "opaque reply"
    digest = r.raw(32)
    body = r.raw(r.u())
    if hashlib.sha256(body).digest() != digest:
        return "reject digest"
    if not flags & 8:
        assert r.p == r.end
        return "local only"
    assert r.u8() == 1
    key_id = r.raw(8).hex()
    size = r.u()
    if size != 64:
        return "reject signature length"
    preimage = b"SCRIBE-OTA69\0" + data[:r.p]
    signature = r.raw(size)
    assert r.p == r.end
    if key_id in revoked:
        return "reject revoked signer"
    key = next(k for k in OTA["test_keys"] if k["id"] == key_id)
    if not verify(key, signature, preimage):
        return "reject signature"
    identity = dict(namespace=namespace, kind=kind, id=obj, version=version, size=len(body), sha256=digest.hex())
    if identity in OTA["trusted_objects"]:
        if namespace == 1 and key == OTA["test_keys"][0]:
            return "master-verified against trusted entry"
        if namespace == 64 and key == OTA["test_keys"][1]:
            return "namespace-verified for pack 64"
    return f"unverified for pack {namespace}"


@pytest.mark.parametrize("v", [v for v in OTA["cases"] if v["body_hex"].startswith("0101")],
                         ids=lambda v: v["name"])
def test_signed_and_unsigned_replies(v):
    assert reply_result(bytes.fromhex(v["body_hex"]), v.get("revoked_ids", [])) == v["expect"]


@pytest.mark.parametrize("v", [v for v in OTA["cases"] if not v["body_hex"].startswith("0101")],
                         ids=lambda v: v["name"])
def test_other_messages(v):
    r = R(bytes.fromhex(v["body_hex"]))
    version, kind = r.u8(), r.u8()
    if version != 1 or kind > 4:
        assert v["expect"] == "skip chunk"
        return
    if kind == 4:
        assert (r.u(), r.u()) == (2, 63) and r.p == r.end
        return
    if kind == 0:
        assert r.raw(r.u()) == b"W1AW"
    if kind in (0, 3):
        assert r.u() == (1 if kind == 0 else 2)
    count = r.u()
    selectors = []
    for _ in range(count):
        length = r.u()
        if length > r.end - r.p:
            assert v["expect"] == "malformed"
            return
        item = R(r.raw(length))
        flags = item.u8()
        if flags & 0xf0:
            continue
        namespace = item.u() if flags & 1 else 1
        typ, number = item.u(), item.u()
        scope = item.u() if flags & 2 else None
        if flags & 4:
            if item.u8() != 1:
                continue
            assert item.raw(8).hex() == OTA["trusted_objects"][0]["sha256"][:16]
        assert item.p == item.end
        selectors.append((namespace, typ, number, scope))
    assert r.p == r.end
    expected = (2, 1, 1) if v["name"] in ("ota_request_style", "ota_offer") else (3, 7, None)
    if v["name"] == "ota_request_template":
        expected = (1, 27, None)
    assert selectors == [(1, *expected)]


def test_stored_pin_after_library_change():
    state = json.loads((ROOT / "library-state.json").read_bytes())
    for style in state["styles"]:
        raw = json.dumps(style["definition"], sort_keys=True, separators=(",", ":")).encode()
        raw += bytes.fromhex(style["t_chunk_hex"])
        assert len(raw) == style["size"] and hashlib.sha256(raw).hexdigest() == style["sha256"]
    for case in state["cases"]:
        if "card" not in case["input"]:
            continue
        raw = bytes.fromhex(case["input"]["card"])
        r = R(raw)
        assert (r.u8(), r.u(), r.u(), r.u(), r.u()) == (0x98, 27, 1, 1, 4)
        assert r.u() == 9 and r.u8() == 1
        prefix = r.raw(8).hex()
        assert r.u() == 0 and r.p == r.end
        assert [s["definition"]["version"] for s in state["styles"] if s["sha256"].startswith(prefix)] == [1]
        assert raw.hex() == case["expected"]["forward_hex"]


ALPHA = json.loads((ROOT / "alpha-library.json").read_bytes())


@pytest.mark.parametrize("case", ALPHA["cases"], ids=lambda case: case["name"])
def test_alpha_library_admission(case):
    """Check the admission vectors against ADR 0013 §8.1, independent of updater code."""
    from scribe.format import decode, encode

    manifest = ALPHA["inventory"]
    assert "keys" not in manifest
    entry, = manifest["objects"]
    artifact = case["artifact"]
    source = case["source"]
    eligible = source in {"installed-app", "updated-app"}

    if artifact in {"theme", "damaged-theme"}:
        field = "theme_utf8" if artifact == "theme" else "damaged_theme_utf8"
        body = ALPHA[field].encode()
        digest = hashlib.sha256(body).hexdigest()
        matches = len(body) == entry["size"] and {"alg": 1, "digest": digest} == entry["hash"]
        assert matches == (artifact == "theme")
        if matches:
            assert digest.startswith(ALPHA["card_pin_sha256_prefix"])
        eligible &= matches
    elif artifact == "initial_release":
        release = next(v for v in KEYS["cases"] if v["name"] == artifact)
        assert verify(KEYS["anchors"][0], base64.b64decode(release["signature_b64"]),
                      release["manifest_utf8"].encode())
        eligible = False
    elif source == "ext-69":
        raw = bytes.fromhex(ALPHA["streams_hex"][artifact])
        doc = decode(raw)
        extension, draw = doc
        reply = next(v for v in OTA["cases"] if v["name"] == artifact)
        assert (extension.type, extension.ext_id, extension.data.hex()) == ("x", 69, reply["body_hex"])
        assert (draw.type, draw.pass_) == ("D", 1)
        assert encode(doc) == raw
    else:
        assert artifact == "inventory"

    assert ("use-bundle" if eligible else "refuse") == case["expected"]
