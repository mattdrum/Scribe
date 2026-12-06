"""Boundary checks for receive-side PARTS control fields."""

import pytest

from scribe.transport import wire


@pytest.mark.parametrize("wrap", [bytes, bytearray, memoryview])
@pytest.mark.parametrize("origin", [None, "N0SIM"])
def test_fetch_fields_fit_exactly(wrap, origin):
    fetch = wire.Fetch((b"abcd", b"efgh"), origin, 4)
    assert wire.parse(wrap(wire.encode_fetch(fetch))) == fetch


def test_fetch_rejects_ordinary_truncation_at_both_field_boundaries():
    packet = wire.encode_fetch(wire.Fetch((b"abcd", b"efgh"), "N0SIM"))
    # All the fields are small and well-formed in the original; remove bytes at
    # each boundary to check the diagnostic.
    with pytest.raises(wire.WireError, match="truncated FETCH origin"):
        wire.parse(memoryview(packet[:6]))
    with pytest.raises(wire.WireError, match="truncated FETCH ids"):
        wire.parse(memoryview(packet[:-1]))


def test_relay_accepts_fetch_with_the_same_field_checks():
    inner = wire.encode_fetch(wire.Fetch((b"abcd",), "N0SIM"))
    relay = wire.Relay(ttl=3, hops=1, inner=inner, src=4)
    assert wire.parse(bytearray(wire.encode_relay(relay))) == relay


def test_fetch_accepts_a_strided_byte_view_without_flattening_the_packet():
    fetch = wire.Fetch((b"abcd",), "N0SIM")
    packet = wire.encode_fetch(fetch)
    buffer = bytearray(2 * len(packet))
    buffer[::2] = packet
    assert wire.parse(memoryview(buffer)[::2]) == fetch
