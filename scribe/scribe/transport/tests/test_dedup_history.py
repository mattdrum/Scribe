import pytest

from scribe.transport import Receiver, wire
from scribe.transport.receiver import MAX_DEDUP_ENTRIES


def _single(message_id):
    return wire.encode_single(wire.Single(bytes([message_id]), src=1))


def _parts(message_id):
    # One data shard is not a complete PARTS reception on its own.
    return (
        wire.encode_part(wire.Part(message_id, 0, 2, b"hi", src=1)),
        wire.encode_part(wire.Part(message_id, 1, 2, b"!", src=1)),
    )


@pytest.mark.parametrize("kind", ["singles", "done"])
def test_receive_histories_bound_lru_and_expire_since_delivery(kind):
    receiver = Receiver(nack="off", dedup_ttl=10, dedup_max_entries=2)
    history = getattr(receiver, kind)

    def deliver(message_id, now):
        packets = (_single(message_id),) if kind == "singles" else _parts(message_id)
        return any(event.kind == "complete" for packet in packets for event in receiver.feed(packet, now))

    assert deliver(1, 0)
    assert deliver(2, 1)
    assert not deliver(1, 2)  # Touch #1 so #2 is least recently used.
    assert deliver(3, 3)
    assert len(history) == 2
    assert not deliver(1, 9)  # LRU retained #1; receiving it again did not extend its TTL.
    receiver.poll(10)
    assert len(history) == 1
    assert deliver(1, 10)
    assert len(history) == 2
    receiver.poll(21)
    assert len(history) == 0


@pytest.mark.parametrize("kind", ["singles", "done"])
def test_lru_evicts_before_ttl(kind):
    receiver = Receiver(nack="off", dedup_ttl=100, dedup_max_entries=2)
    def deliver(message_id):
        packets = (_single(message_id),) if kind == "singles" else _parts(message_id)
        return any(event.kind == "complete" for packet in packets for event in receiver.feed(packet, 0))

    assert deliver(1)
    assert deliver(2)
    assert not deliver(1)
    assert deliver(3)
    assert not deliver(1)
    assert deliver(2)  # Was evicted despite being younger than #1 and within TTL.
    assert len(getattr(receiver, kind)) == 2


def test_dedup_capacity_ceiling_cannot_be_configured_away():
    with pytest.raises(ValueError, match="dedup_max_entries"):
        Receiver(dedup_max_entries=MAX_DEDUP_ENTRIES + 1)
