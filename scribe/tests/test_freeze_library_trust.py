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
