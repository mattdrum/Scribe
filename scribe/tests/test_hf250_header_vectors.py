"""Dispatch known-answer protected words without constructing a waveform."""
import binascii
import json
from pathlib import Path

import pytest

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "conformance/freeze/hf250-header.json").read_bytes())
PROFILES = {
    1: ("compact DATA", 124),
    2: ("ACK", 15),
    3: ("explicit DATA", 134),
    4: ("compact heartbeat", 16),
    5: ("full heartbeat", 28),
}


def classify(header, legacy_context):
    word, crc = header[:2], int.from_bytes(header[2:], "big")
    if len(header) != 4 or binascii.crc_hqx(word, 0xffff) != crc:
        return "reject"
    tag, size = word
    if tag == 0:
        if legacy_context is None:
            return "unclassified"
        return legacy_context if (legacy_context, size) in PROFILES.values() else "reject"
    version, profile = divmod(tag, 16)
    if version != 1 or profile not in PROFILES:
        return "reject"
    kind, expected_size = PROFILES[profile]
    return kind if size == expected_size else "reject"


@pytest.mark.parametrize("case", VECTORS, ids=lambda c: c["name"])
def test_protected_word(case):
    assert classify(bytes.fromhex(case["pre_fec_hex"]), case["legacy_context"]) == case["expect"]
