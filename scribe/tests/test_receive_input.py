"""Admission checks on valid, ordinary SCRIBE bytes and buffer boundaries."""

import pytest

from scribe import format as F, refs


@pytest.mark.parametrize("entry", [F.decode, F.set_caps, refs.canonical, refs.full_digest,
                                   refs.message_id, refs.parse_message, refs.Store().add])
def test_file_limit_precedes_magic_slicing(entry, monkeypatch):
    raw = F.encode(F.Doc(), file=False)
    file = F.as_file(raw)
    monkeypatch.setattr(F, "MAX_INPUT_BYTES", len(file))
    entry(file)

    # The contents are a valid stream; only the actual file size is at issue.
    monkeypatch.setattr(F, "MAX_INPUT_BYTES", len(file) - 1)
    with pytest.raises(ValueError, match=F.INPUT_LIMIT_NOTE):
        entry(memoryview(file))
    entry(raw)


def test_admission_counts_buffer_bytes_instead_of_elements(monkeypatch):
    view = memoryview(b"12345678").cast("I")
    assert len(view) == 2
    monkeypatch.setattr(F, "MAX_INPUT_BYTES", 7)
    with pytest.raises(F.ReceiveInputLimit, match=F.INPUT_LIMIT_NOTE):
        F.receive_bytes(view)
    monkeypatch.setattr(F, "MAX_INPUT_BYTES", 8)
    assert F.receive_bytes(view) == b"12345678"


def test_actual_raw_boundary_inclusive_without_copying_immutable_input():
    raw = bytes(F.MAX_INPUT_BYTES)
    assert F.receive_bytes(raw) is raw
    with pytest.raises(F.ReceiveInputLimit, match=F.INPUT_LIMIT_NOTE):
        F.receive_bytes(memoryview(bytearray(F.MAX_INPUT_BYTES + 1)))


def test_payload_and_ref_entry_limits(monkeypatch):
    monkeypatch.setattr(F, "MAX_INPUT_BYTES", 1)
    assert F.parse_payload("D", b"\0").ops == []
    with pytest.raises(F.ReceiveInputLimit, match=F.INPUT_LIMIT_NOTE):
        F.parse_payload("D", b"\0\0")
    assert refs.decode_entries(b"") == ([], True)
    with pytest.raises(F.ReceiveInputLimit, match=F.INPUT_LIMIT_NOTE):
        refs.decode_entries(refs.encode_entries([refs.Ref("reply", b"abcd")]))
