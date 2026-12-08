"""Check the frozen card bytes, or compare projections supplied by three receivers."""
import argparse
import binascii
import hashlib
import json
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "scribe"))
from scribe.format import R, parse_payload

FIXTURES = json.loads((HERE / "field-recovery.json").read_bytes())
FIELD_NOTICE = "some fields could not be read"
CARD_NOTICE = "damaged card"


def read_card(case):
    """Check actual SCRIBE framing and any proof over the original byte prefix."""
    raw = bytes.fromhex(case["stream_hex"])
    r = R(raw)
    proof = case["protection"]
    assert (r.u8(), r.u(), r.u()) == (1, 0 if proof == "none" else 1024, 1)
    parts = []
    while r.more():
        start = r.p
        kind = chr(r.u8())
        body = r.raw(r.u())
        crc = binascii.crc_hqx(raw[start:r.p], 0xffff)
        assert r.raw(2) == crc.to_bytes(2, "big")
        parts.append((kind, body, start))
    assert [k for k, _, _ in parts] == (["H", "x"] if proof == "none" else ["H", "x", "r"])
    if proof != "none":
        _, body, start = parts[-1]
        record, = parse_payload("r", body).ops
        assert record[:2] == (proof, 1)
        if proof == "SIG":
            _, _, signer, pub, signature = record
            assert signer == "W1AW" and pub.hex() == FIXTURES["trusted_fixture_public_key_hex"]
            Ed25519PublicKey.from_public_bytes(pub).verify(signature, raw[:start])
        else:
            assert record[2:] == (0, hashlib.sha256(raw[:start]).digest())
    r = R(parts[1][1])
    assert (r.u(), r.u8(), r.u()) == (67, 8, 1)
    return r


def value_of(slot, wc, data):
    """The semantic rules used by these examples. None denotes a silent skip."""
    if wc == 3:
        # The semantic-version varint is mandatory even for opaque types.
        type_id, raw = data
        body = R(raw)
        version = body.u()
        if type_id == 60 or version > 0:
            return None
        raise AssertionError("unexpected type in fixture")
    if slot in (1, 111) and wc == 2:
        if not re.fullmatch(rb"[A-Z0-9/]+", data):
            raise ValueError("invalid callsign")
        return data.decode("ascii")
    if slot == 3 and wc == 2:
        return data.decode("utf-8")
    if slot == 19 and wc == 0:
        return data
    if slot == 167 and wc == 0:
        if data > 100:
            raise ValueError("percent out of range")
        return data
    if slot == 171 and wc == 2 and data[:2] == bytes([4, 1]):
        if len(data) != 10:
            raise ValueError("SHA-256 image prefix must be eight bytes")
        return data[2:].hex()
    return None


def projection(case):
    r = read_card(case)
    rendered, notices = [], []
    stopped_at = None
    for ordinal in range(r.u()):
        slot = None
        try:
            slot, wc = divmod(r.u(), 4)
            if wc < 2:
                data = r.u() if wc == 0 else r.s()
            elif wc == 2:
                data = r.raw(r.u())
            else:
                type_id = r.u()
                data = (type_id, r.raw(r.u()))
        except ValueError:
            stopped_at = dict(ordinal=ordinal, slot=slot)
            notices.append(CARD_NOTICE)
            break
        try:
            value = value_of(slot, wc, data)
        except ValueError:
            rendered.append(dict(ordinal=ordinal, slot=slot, error="unreadable field"))
            if FIELD_NOTICE not in notices:
                notices.append(FIELD_NOTICE)
        else:
            if value is not None:
                rendered.append(dict(ordinal=ordinal, slot=slot, value=value))
    if stopped_at is None:
        assert r.p == r.end
    verification = "unchecked" if case["protection"] == "none" else "verified"
    return dict(rendered=rendered, stopped_at=stopped_at, notices=notices,
                verification="unverified" if notices else verification)


def check_results(expected, results, backend):
    if results.keys() != expected.keys():
        raise ValueError(f"{backend} case names differ: {sorted(results.keys() ^ expected.keys())}")
    for name in expected:
        # JSON booleans and integers are distinct field values.
        if json.dumps(results[name], sort_keys=True) != json.dumps(expected[name], sort_keys=True):
            raise ValueError(f"{backend} {name}: expected {expected[name]!r}, got {results[name]!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", nargs=3, type=Path, metavar=("PYTHON", "RUST", "WASM"))
    args = parser.parse_args()
    cases = FIXTURES["cases"]
    expected = {c["name"]: c["expected"] for c in cases}
    assert len(expected) == len(cases)
    check_results(expected, {c["name"]: projection(c) for c in cases}, "wire fixture")
    print(f"{len(cases)} field-recovery vectors checked")
    if args.results:
        for backend, path in zip(("Python", "Rust", "WASM"), args.results):
            check_results(expected, json.loads(path.read_bytes()), backend)
            print(f"{backend}: {len(cases)} matching projections")
