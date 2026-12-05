"""Common receiver limits and normal capped PARTS receive behavior."""
import pytest

from scribe import reassembly as guard
from scribe.transport.receiver import Receiver
from scribe.transport.sender import Sender


def test_reassembly_arithmetic_at_public_limits():
    guard.check_count(guard.MAX_PARTS)
    guard.check_index(guard.MAX_PARTS - 1, guard.MAX_PARTS)
    with pytest.raises(guard.ReassemblyError):
        guard.check_index(guard.MAX_PARTS, guard.MAX_PARTS)
    with pytest.raises(guard.ReassemblyError):
        guard.check_count(guard.MAX_PARTS + 1)
    assert guard.reconstruction_size(2, guard.MAX_INPUT_BYTES // 2) == guard.MAX_INPUT_BYTES
    assert guard.add_bytes(guard.MAX_INPUT_BYTES - 1, 1) == guard.MAX_INPUT_BYTES
    with pytest.raises(guard.ReassemblyError, match="receive limit"):
        guard.add_bytes(guard.MAX_INPUT_BYTES, 1)


def test_valid_part_is_admitted_only_when_reconstruction_fits_configured_limit():
    data = b"ordinary content " * 6
    sender = Sender(data, mtu=42, repair="0", msgid=7)
    assert sender.k > 1
    first = sender.initial_packets()[0]

    small = Receiver(max_bytes=sender.s * sender.k - 1, nack="off")
    assert [event.kind for event in small.feed(first, 1)] == ["notice"]
    assert not small.slots

    enough = Receiver(max_bytes=sender.s * sender.k, nack="off")
    events = [event for i, packet in enumerate(sender.initial_packets())
              for event in enough.feed(packet, i)]
    assert [event.data for event in events if event.kind == "complete"] == [data]


def test_parts_cli_can_join_and_salvage_normal_packets(tmp_path):
    from scribe.transport.cli import main

    data = b"ordinary content " * 6
    sender = Sender(data, mtu=42, repair="0", msgid=7)
    for i, p in enumerate(sender.initial_packets()):
        (tmp_path / f"pkt_{i:03}.bin").write_bytes(p)
    out = tmp_path / "whole"
    assert main(["join", str(tmp_path), "-o", str(out)]) == 0
    assert out.read_bytes() == data
    assert main(["join", str(tmp_path), "--drop", "1"]) == 2
