import binascii
import json
from pathlib import Path

import pytest
from scribe.format import R, ScribeReject, decode

ROOT = Path(__file__).resolve().parents[2] / "conformance/freeze"


@pytest.mark.parametrize("case", json.loads((ROOT / "streams.json").read_bytes()), ids=lambda c: c["name"])
def test_complete_stream_boundaries(case):
    data = bytes.fromhex(case["stream_hex"])
    r = R(data)
    version = r.u8()
    assert version in (1, 2)
    r.u()
    assert r.u() in (1, 2)
    types = []
    while r.p < r.end:
        start = r.p
        types.append(chr(r.u8()))
        r.raw(r.u())
        crc = binascii.crc_hqx(data[start:r.p], 0xffff)
        assert int.from_bytes(r.raw(2), "big") == crc
    assert types[0] == "H" and types[-1] == "D"
    if case["name"] == "unknown_X":
        with pytest.raises(ScribeReject, match="must-understand"):
            decode(data)
        return
    if version == 2:
        # The alpha freeze used 2 as an unassigned version. Exercise its
        # forward-compatibility rule with today's unassigned version byte.
        data = bytes([3]) + data[1:]
    report = []
    doc = decode(data, report=report)
    if case["name"] == "reserved_e0_v1":
        assert [c.type for c in doc] == ["H"]
        assert any("unknown opcode 0xe0" in message for _, message in report)
        assert not any("Skipped" in warning for warning in doc.warnings)
    else:
        assert doc[-1].type == "D"
        if case["name"] == "stream_v2":
            assert any("0xe0" in warning for warning in doc.warnings)
        elif case["name"] == "libset_2":
            assert any("library set 2" in warning for warning in doc.warnings)


@pytest.mark.parametrize("case", json.loads((ROOT / "skip.json").read_bytes()), ids=lambda c: c["name"])
def test_skip_boundaries(case):
    r = R(bytes.fromhex(case["hex"]))
    form = case["format"]
    if form == "ext66":
        r.raw(3)
        assert r.u() >> 3 >= 7
    elif form == "ext65":
        r.raw(3)
        assert r.u8() >> 6 == 3
    elif r.u8() & 15 == 6:
        r.raw(3)
        assert r.u8() == 27
    if case["name"].startswith("truncated"):
        with pytest.raises((ValueError, IndexError, EOFError)):
            r.raw(r.u())
        return
    r.raw(r.u())
    tail = r.raw(r.end - r.p)
    if form == "ext66":
        assert tail == b"\x01"  # term zero, CQ
    elif form == "ext65":
        assert tail == bytes.fromhex("400857314157")
    elif case["name"] == "param_future":
        assert tail == bytes.fromhex("9b0443540501")
    else:
        assert tail == bytes(3)  # SETUP mm
