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


def test_reverse_offset_and_measured_pair():
    from profiles import errors
    from persistent import channel
    rig = np.random.SeedSequence(71356)
    times = np.linspace(0, 1, 30)
    def offset(reverse):
        return errors(times, "digital_path", np.random.default_rng(rig), reverse, 28,
                      rf_hz=28e6, reverse_total=True)
    np.testing.assert_allclose(offset(False), -offset(True))

    trace_t = np.arange(100, dtype=float)
    tx, rx = (trace_t, trace_t * 0 + 17), (trace_t, trace_t * 0 + 4)
    for reverse in (False, True):
        sig, _ = channel(np.ones(2000), "measured", rig, 7, reverse, 19.116,
                         traces=(tx, rx, 40))
        nonzero = sig[sig != 0]
        hz = np.angle(nonzero[1:] / nonzero[:-1]) * 2000 / (2*np.pi)
        np.testing.assert_allclose(hz, -13 if reverse else 13)
