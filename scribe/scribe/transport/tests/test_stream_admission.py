from scribe.transport import Receiver, wire


def test_open_parts_stream_rejects_conflicting_count_without_eviction():
    receiver = Receiver(max_msgs=1, nack="off")

    def send(index, count, payload, now):
        return receiver.feed(wire.encode_part(wire.Part(7, index, count, payload, src=1)), now)

    assert send(0, 2, b"hello", 0)[-1].kind == "partial"
    notices = send(0, 3, b"other", 1)
    assert [event.kind for event in notices] == ["notice"]
    assert list(receiver.slots) == [(1, 7, 2)]
    done = send(1, 2, b"!", 2)[0]
    assert (done.kind, done.data) == ("complete", b"hello!")
