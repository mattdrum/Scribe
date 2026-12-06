"""Compare the fixed-pair receiver clock against the actual cumulative-bitmap transport."""

import numpy as np
import pytest

from persistent import SLOT, TransferClock
from transport import Inbox, Transfer


def reference(size, data, feedback):
    body = bytes(i % 256 for i in range(size))
    inbox = Inbox()
    tick = 0
    parts = [body[i : i + 1792] for i in range(0, size, 1792)]
    for number, part in enumerate(parts):
        tx = Transfer(part, (1, 1, number + 1), 4, compact=True)
        while not tx.confirmed:
            chosen = tx.next_index()
            if chosen is None:
                return -1.0
            tx.tries[chosen] += 1
            if data[tick]:
                ack, received = inbox.accept(tx.frames[chosen], binding=(1, 1))
                if received is not None:
                    assert received == part
                    if number == len(parts) - 1:
                        return tick * SLOT + 18.616
                if feedback[tick]:
                    tx.apply_ack(ack)
            tick += 1
    raise AssertionError("missing delivery")


@pytest.mark.parametrize("size", [200, 500, 2048])
def test_persistent_clock(size):
    for seed in range(24):
        rng = np.random.default_rng(seed)
        data = rng.random(77) < 0.75
        feedback = rng.random(77) < 0.6
        clock = TransferClock(size)
        for tick, (ok, ack) in enumerate(zip(data, feedback)):
            clock.slot(ok, ack, tick * SLOT)
            if clock.done is not None:
                break
        assert clock.done == reference(size, data, feedback)
