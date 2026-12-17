"""Phase 4 protective intake and cache policy vectors (synthetic objects only)."""
from binascii import crc_hqx

import pytest

from scribe import format as F
from scribe import refs as R


RECT = bytes.fromhex("0100014803201802b5cb440a00100111003402040a0817e4")
RECT_ID = "1e47b3b2b95ee1beaa565456fbe6ffc1f616e84ccc91e27efaf157d6b072017f"


def _rect(caps=0, wrapper=False):
    doc = F.decode(RECT)
    doc.caps = caps
    return F.encode(doc, file=wrapper)


def test_complete_preserves_known_answer_and_file_wrapper():
    for raw in (RECT, F.as_file(RECT)):
        message = R.parse_message(raw)
        assert message.digest.hex() == RECT_ID
        assert message.raw == RECT
    assert R.full_digest(bytes.fromhex("01008100") + RECT[3:]) != R.full_digest(RECT)
    # Previously accepted explicit list: known answer published independently in #65.
    explicit = bytes.fromhex("0100000101011234") + RECT[3:]
    assert R.full_digest(explicit).hex() == "4870153887f6c2f4e8133560487918418e80b3f2ddf070aeab93bc98c7c40df7"


@pytest.mark.parametrize("case", ("bad-crc", "short-crc", "incomplete-transfer", "bad-wrapper"))
def test_incomplete_or_invalid_intake_never_populates_received_store(case):
    wire, complete = {
        "bad-crc": (RECT[:-1] + bytes([RECT[-1] ^ 1]), True),
        "short-crc": (RECT[:-1], True),
        "incomplete-transfer": (RECT, False),
        "bad-wrapper": (b"\x89notfile" + RECT, True),
    }[case]
    store = R.Store()
    with pytest.raises(R.MessageIntegrityError):
        store.add(wire, transfer_complete=complete)
    assert len(store) == 0
    assert store.find(R.Ref(R.REL["reply"], bytes.fromhex(RECT_ID)[:8])) is None


def test_bounded_crc_valid_unsupported_presentation_has_carried_identity():
    chunk = b"Z\x01x"  # unknown required type with a bounded, otherwise valid frame
    raw = RECT + chunk + crc_hqx(chunk, 0xFFFF).to_bytes(2, "big")
    message = R.Store().add(raw)
    assert message.digest == R.full_digest(raw)
    assert [c.type for c in message.doc] == ["H", "D", "Z"]
    assert F.decode(raw, policy="best-effort")


@pytest.mark.parametrize("first_caps, later_caps", ((0, 1 << 30), (1 << 30, 0)))
def test_receipts_with_different_requirements_are_not_cached_as_each_other(first_caps, later_caps):
    store = R.Store()
    first = store.add(_rect(first_caps))
    later = store.add(_rect(later_caps))
    ref = R.Ref(R.REL["reply"], first.digest[:8])
    assert first.digest == later.digest
    assert (first.doc.caps, later.doc.caps) == (first_caps, later_caps)
    assert any("unknown capability bits" in w for w in later.doc.warnings) == bool(later_caps)
    assert store.msgs[first.digest].raw == _rect(first_caps)
    assert store.find(ref) is None and store.ambiguous(ref)


@pytest.mark.parametrize("accept_first", (True, False))
def test_strict_receipts_do_not_collapse_conflicting_requirements(accept_first):
    store = R.Store(policy="reject")
    if accept_first:
        accepted = store.add(RECT)
    with pytest.raises(F.ScribeReject, match="unknown capability"):
        store.add(_rect(1 << 30))
    if not accept_first:
        assert len(store) == 0
        accepted = store.add(RECT)
    ref = R.Ref(R.REL["reply"], accepted.digest[:8])
    assert len(store) == 1
    assert store.find(ref) is None and store.ambiguous(ref)


def test_advisory_only_change_preserves_identity_and_valid_reference():
    store = R.Store()
    first = store.add(RECT)
    new = F.set_caps(RECT, add=8192)
    second = store.add(new)
    ref = R.Ref(R.REL["reply"], first.digest[:8])
    assert first.digest == second.digest
    assert second.raw == new and second.doc.caps == 8192
    assert store.find(ref) is first and not store.ambiguous(ref)
    assert F.set_caps(new) == RECT


def test_forwarding_rewrites_neither_unknown_optional_nor_required_caps():
    for mask in (1, 1 << 25, 1 << 30):
        with pytest.raises(ValueError, match="advisory"):
            F.set_caps(RECT, add=mask)
        original = _rect(mask | 8192)
        if mask >> 30:
            with pytest.raises(F.ScribeReject, match="unknown capability"):
                F.set_caps(original)
        else:
            assert F.decode(F.set_caps(original)).caps == mask


def test_forwarding_preserves_a_cryptographically_signed_prefix():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from scribe.records import sign_stream, verify_stream

    base = _rect(8192)
    signature = sign_stream(base, Ed25519PrivateKey.generate(), "SIM01", full_key=True)
    signed = base + F.frame_chunk(F.Chunk("r", ops=[signature]))
    assert verify_stream(signed, {}) == [("SIM01", True)]
    with pytest.raises(ValueError, match="signed prefix"):
        F.set_caps(signed)
    assert F.set_caps(signed, remove=0) == signed


@pytest.mark.parametrize("alg", [0, 2, 255])
def test_unsupported_signature_algorithms_skip_ed25519(alg):
    from unittest.mock import patch
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from scribe.records import verify_stream

    records = [("SIG", alg, "W1AW", bytes(n), bytes(64)) for n in (8, 32)]
    wire = RECT + F.frame_chunk(F.Chunk("r", ops=records))
    with patch.object(Ed25519PublicKey, "from_public_bytes") as ed25519:
        assert verify_stream(wire, {bytes(8): bytes(32)}) == [("W1AW", False)] * 2
        ed25519.assert_not_called()


def test_damaged_receipt_cannot_create_a_capability_conflict():
    store = R.Store(policy="reject")
    intact = store.add(RECT)
    unrelated_caps = _rect(1 << 30)
    with pytest.raises(R.MessageIntegrityError):
        store.add(unrelated_caps, transfer_complete=False)
    assert store.find(R.Ref(R.REL["reply"], intact.digest[:8])) is intact


def test_history_eviction_preserves_conflicts_and_bounds_retired_markers(monkeypatch):
    store = R.Store()
    monkeypatch.setattr(store, "MAX_MESSAGES", 1)
    monkeypatch.setattr(store, "MAX_RETIRED", 1)
    other = bytes.fromhex("01008100") + RECT[3:]
    first = store.add(RECT)
    store.add(_rect(1 << 30))
    store.add(other)
    assert not store.cap_conflicts and len(store._retired) == 1
    store.add(RECT)
    ref = R.Ref("reply", first.digest[:8])
    assert store.ambiguous(ref) and store.find(ref) is None
    assert first.digest in store.cap_conflicts and not store.history_incomplete
    explicit = bytes.fromhex("0100000101011234") + RECT[3:]
    newest = store.add(explicit)
    assert store.history_incomplete and len(store._retired) == 1
    assert store.find(R.Ref("reply", newest.id)) is None
