"""Metering checks with small, ordinary chunks and deliberately small test budgets."""
import pytest

from scribe import format as fmt
from scribe.transport import chunkmap, progressive


def test_explicit_library_header_checks_minimum_span_before_walking():
    header = bytes([fmt.CORE_VERSION, 0, 0, 1, 1, 1, 0, 0])
    fuel = fmt.ReceiveFuel(8)
    assert chunkmap.header_len(header, fuel=fuel) == len(header)
    assert fuel.remaining == 0

    fuel = fmt.ReceiveFuel(8)
    assert chunkmap.header_len(header, len(header) - 1, fuel=fuel) is None
    assert fuel.remaining == 4  # Only version, caps, libset, count consumed.


def test_availability_and_crc_are_debited_before_the_work(monkeypatch):
    frame = fmt._frame("H", b"demo")
    accesses = []
    checks = []

    def availability(offset):
        accesses.append(offset)
        return True

    # An ordinary checksum failure still expends its full attempted work.
    def crc(body):
        checks.append(len(body))
        return fmt.crc16(body) ^ 1

    monkeypatch.setattr(chunkmap, "crc16", crc)
    fuel = fmt.ReceiveFuel(2)
    with pytest.raises(fmt.ReceiveWorkLimit):
        chunkmap.chunk_at(frame, 0, avail=availability, fuel=fuel)
    assert accesses == [0, 1]  # No candidate span scan without fuel.
    assert checks == []

    accesses.clear()
    fuel = fmt.ReceiveFuel(2 + len(frame))
    with pytest.raises(fmt.ReceiveWorkLimit):
        chunkmap.chunk_at(frame, 0, avail=availability, fuel=fuel)
    assert accesses == [0, 1, *range(len(frame))]
    assert checks == []

    fuel = fmt.ReceiveFuel(2 + 2 * len(frame))
    assert chunkmap.chunk_at(frame, 0, avail=availability, fuel=fuel)[0] == "crc"
    assert checks == [len(frame) - 2]
    assert fuel.remaining == 0


def test_partial_budget_preserves_verified_chunk_and_stops(monkeypatch):
    header = bytes([fmt.CORE_VERSION, 0, fmt.DEFAULT_LIBSET])
    first = fmt._frame("H", b"one")
    second = fmt._frame("H", b"two")
    stream = header + first + second
    fuel = fmt.ReceiveFuel(3 + 2 + 2 * len(first))
    checked = []
    original = chunkmap.crc16

    def record_crc(body):
        checked.append(bytes(body))
        return original(body)

    monkeypatch.setattr(chunkmap, "crc16", record_crc)
    result = progressive.salvage({0: stream}, 1, len(stream), len(stream), fuel=fuel)
    assert result.stream == header + first
    assert len(checked) == 1
    assert not result.complete
    assert "work budget reached" in result.notice
    assert fuel.remaining == 0
