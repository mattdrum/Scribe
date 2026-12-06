"""Offline Phase 1c test 10: model existing ext 69 exchange; never transmits.

Synthetic feature schemas are counted as candidate kind 4 (slot/type-def objects)
with a provisional feature-to-object binding for arithmetic only. Production
feature mapping and compiled schema conventions are not defined or installed.
"""
from binascii import crc_hqx
from dataclasses import dataclass, field
from hashlib import sha256
from math import ceil

from core_probe import (
    LOCAL_SCHEMA, NONE, STREAM_SCHEMA, WX, encode, inspect_old_core, pack_types,
    read_stream_schema, signature, sized, u,
)

FEATURE = 200
OBJ_TYPE = 4
EXT = 69


def extension(body):
    # Default 01 / no advisory bits / libset 1; x then its framed ext 69 data.
    payload = u(EXT) + body
    raw = b"x" + sized(payload)
    return b"\x01\x00\x01" + raw + crc_hqx(raw, 0xffff).to_bytes(2, "big")


def request(prior_digest=None):
    # One object, lib_have=1, no type-specific scope in this test. An optional
    # known pin adds alg and 8-byte digest; missing object need not have it.
    return extension(b"\x01\x00" + u(1) + u(1) + u(OBJ_TYPE) + u(FEATURE)
                     + (b"\x01" + prior_digest[:8] if prior_digest else b""))


def reply(compiled, obj_version=1):
    return extension(b"\x01\x01" + u(1) + u(OBJ_TYPE) + u(FEATURE) + u(obj_version)
                     + b"\x01" + sha256(compiled).digest() + sized(compiled))


@dataclass
class Cache:
    manifest: dict                 # loaded from local trusted source, NOT learned from reply
    verified: dict = field(default_factory=dict)

    def install(self, feature_id, version, alg, claimed_digest, body):
        expected = self.manifest.get((feature_id, version))
        if alg != 1 or expected is None or len(body) > 4096:
            return "unknown / not verified"
        if expected != (len(body), claimed_digest) or sha256(body).digest() != claimed_digest:
            return "rejected"
        # Keep historic meaning and bytes; this never overwrites a different verified object.
        key = (feature_id, claimed_digest)
        self.verified.setdefault(key, body)
        return "verified in pretrusted-manifest model"

    def lookup(self, feature_id, digest):
        # Never use "latest" to reinterpret old unversioned or differently pinned bytes.
        return self.verified.get((feature_id, digest))


def run_exchange(response_bytes, cycle, slot_wave_s):
    # Same 112 application bytes per data fragment for both profiles as an
    # explicit illustrative VHF assumption. One accepted fragment per cycle,
    # first request at next grant, first reply no sooner than a later grant.
    request_frags, reply_frags = ceil(len(request())/112), ceil(response_bytes/112)
    total = request_frags + reply_frags
    best = (total-1)*cycle + slot_wave_s
    # Uniform phase at operator-approved instant; add [0,cycle) wait.
    return {"fragments_req_rep": (request_frags, reply_frags),
            "lower_s": best, "mean_s": best + cycle/2, "upper_s": best + cycle,
            "mean_with_independent_5pct_loss_s": best + cycle/2 + total*cycle*(.05/.95),
            "compact_transport_overhead_B": total * 12,
            "fixed_phy_information_B": total * 124}


def cases():
    schema = pack_types(signature([WX]))
    blob_hash = sha256(schema).digest()
    manifest = {(FEATURE,1): (len(schema),blob_hash)}
    requester, listener, late = Cache(manifest), Cache(manifest), Cache(manifest)
    unknown = Cache({})
    assert len(request()) == 15 and len(request(blob_hash)) == 24
    assert len(reply(schema)) == 53
    assert requester.install(FEATURE, 1, 1, blob_hash, schema).startswith("verified")
    assert listener.install(FEATURE, 1, 1, blob_hash, schema).startswith("verified")
    assert not late.verified and requester.verified == listener.verified
    assert listener.install(FEATURE, 1, 2, blob_hash, schema) == "unknown / not verified"
    assert unknown.install(FEATURE, 1, 1, blob_hash, schema) == "unknown / not verified"
    # Different well-formed synthetic schema bytes: valid data, wrong immutable content pin.
    alternate = bytes([schema[0], schema[1], schema[2], schema[3]^1])
    assert listener.install(FEATURE, 1, 1, sha256(alternate).digest(), alternate) == "rejected"
    assert listener.verified[(FEATURE,blob_hash)] == schema
    hot_object = encode(FEATURE, [WX], STREAM_SCHEMA)
    assert inspect_old_core(hot_object).rung == 6
    hit = listener.lookup(FEATURE, blob_hash)
    assert inspect_old_core(hot_object, read_stream_schema(u(0)+hit)).rung == 3
    assert late.lookup(FEATURE, blob_hash) is None
    assert listener.lookup(FEATURE, sha256(alternate).digest()) is None
    assert inspect_old_core(encode(FEATURE,[WX], LOCAL_SCHEMA)).rung == 3
    assert inspect_old_core(encode(FEATURE,[WX], NONE)).rung == 6
    return [("type-vector only", schema), ("compact enriched hypothesis", schema+b"dictionary labels;"*3),
            ("longer enriched hypothesis", schema+b"dictionary labels;"*12),
            ("large rule/data hypothesis", schema+b"dictionary labels;"*32)]


if __name__ == "__main__":
    print("request without / with 8-byte pin:",len(request()),len(request(sha256(b"schema").digest())))
    for name, compiled in cases():
        tx = len(reply(compiled))
        print(name, "compiled",len(compiled),"reply",tx,
              "HF",run_exchange(tx,90,19.616),
              "VHF candidate",run_exchange(tx,18,5.560))
