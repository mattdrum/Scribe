"""Multi-lane file modem and loss recovery at the sample and transport boundaries."""
from pathlib import Path
import random
import tempfile
import unittest

import numpy as np

from .capture import WIDE_RATE, write_capture
from .lanes import CENTERS, COMPACT_WIRE, Reception, mix, modulate
from .session import exchange, replay
from .station import HeartbeatClock, Receiver
from .test_m1 import command
from no_net import Heartbeat
from transport import fragments, read_ack


class WideModemTests(unittest.TestCase):
    def test_nine_overlapping_heartbeats_and_late_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = [f"N{i}SIM" if i != 8 else "N8SIM/QRP" for i in range(9)]
            bursts = []
            for i, call in enumerate(calls):
                hb = Heartbeat(call, "FN31", 0, bool(i % 2), report=(123, -8))
                frame = hb.pack_compact(full_every=2)
                start = WIDE_RATE + i*143
                bursts.append((start, i, modulate(frame, len(frame))))
            short = Heartbeat(calls[8], "FN31", 1).pack_compact(full_every=2)
            bursts.append((20*WIDE_RATE, 8, modulate(short, len(short))))
            # Deliberately put the second identity on the far edge and beyond the first search.
            iq = mix(bursts, 28*WIDE_RATE, np.random.default_rng(8204))
            path = Path(tmp) / "wide"
            first = 100*WIDE_RATE
            write_capture(path, first, iq, rate=WIDE_RATE)
            receiver = Receiver()
            events = list(replay(path, receiver))
            self.assertEqual([r["call"] for r in events], calls + [calls[8]])
            self.assertEqual([r["lane"] for r in events], list(range(9)) + [8])
            self.assertEqual(events[0]["report"], (123, -8))
            self.assertEqual(events[-1]["sequence"], 1)
            self.assertLess(abs(events[-1]["tick"] - first - 20*WIDE_RATE), 16)
            self.assertEqual(set(receiver.station.direct), set(calls))
            self.assertEqual(CENTERS, tuple(range(-1200, 1201, 300)))

    def test_heartbeat_deferral_and_expiry(self):
        clock = HeartbeatClock("N0SIM/QRP", "FN31")
        rng = np.random.default_rng(8203)
        rejected = clock.offer(0, rng)
        self.assertIsNone(clock.offer(0, rng))
        first = clock.offer(1, rng)
        self.assertEqual((len(rejected[2]), len(first[2])), (28, 28))
        clock.transmitted(first[0])
        self.assertIsNone(clock.offer(2, rng))
        second = clock.offer(10, rng)
        self.assertEqual(len(second[2]), 16)
        clock.transmitted(second[0])
        self.assertGreaterEqual(second[0] - first[0], clock.minimum)
        self.assertEqual(len(clock.offer(20, rng)[2]), 28)
        receiver = Receiver()
        def hear(t, packet):
            return receiver.accept(Reception(t*WIDE_RATE, 0, packet, -8))["kind"]
        self.assertEqual(hear(0, second[2]), "unknown_call")
        self.assertEqual(hear(1, first[2]), "heartbeat")
        self.assertEqual(hear(300, second[2]), "heartbeat")
        self.assertEqual(hear(1200, second[2]), "unknown_call")

    def test_selective_repeat_file_round_trip(self):
        body = random.Random(8202).randbytes(1000)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src, session, dest = root/"in", root/"session", root/"out"
            src.write_bytes(body)
            status, log = command("tx", src, session, "--impaired", "--seed", 8202)
            self.assertEqual(status, 0)
            self.assertEqual((log["delivered"], log["confirmed"], log["fragments"]), (1, True, 9))
            self.assertEqual(log["tries"], [1, 1, 1, 1, 2, 1, 1, 1, 1])
            self.assertEqual((log["data_bursts"], log["ack_bursts"], log["bitmap"]), (11, 2, 511))
            status, _ = command("rx", session, dest)
            self.assertEqual(status, 0)
            self.assertEqual(dest.read_bytes(), body)

    def test_retry_exhaustion_and_lost_final_ack(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for kind, delivered in (("data", 0), ("ack", 1)):
                result = exchange(b"one", path/kind, drop=lambda k, i, n: k == kind)
                self.assertEqual(result["tries"], [4])
                self.assertFalse(result["confirmed"])
                self.assertEqual(result["delivered"], delivered)

    def test_directed_exchange_and_address_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            payload = b"direct\x00" * 20
            (path/"in").write_bytes(payload)
            status, log = command("tx", path/"in", path/"session", "--from-call", "N1ABC",
                                  "--to-call", "N2SIM/QRP", "--source", 7)
            self.assertEqual((status, log.get("confirmed")), (0, True))
            status, _ = command("rx", path/"session", path/"other", "--source", 7, "--to-call", "N1ZZZ")
            self.assertEqual(status, 1)
            self.assertFalse((path/"other").exists())
            status, _ = command("rx", path/"session", path/"out", "--source", 7, "--to-call", "N2SIM/QRP")
            self.assertEqual(status, 0)
            self.assertEqual((path/"out").read_bytes(), payload)

    def test_fragment_bounds_binding_padding_and_idempotence(self):
        key = (3, 4, 255)
        receiver = Receiver(key[:2])
        for body in (b"", bytes(range(112))*16):
            receiver = Receiver(key[:2])
            packets = fragments(body, key, compact=True)
            def deliver(i, station=receiver, extra=b""):
                raw = (packets[i] + extra).ljust(COMPACT_WIRE, b"\x00")
                return station.accept(Reception(0, 0, raw, 20))
            self.assertEqual(deliver(0, Receiver((3, 5)))["kind"], "rejected")
            if not body:
                self.assertEqual(deliver(0, extra=b"bad")["kind"], "rejected")
            for i in reversed(range(len(packets))):
                event = deliver(i)
                self.assertEqual(event["body"], None if i else body)
            event = deliver(0)
            self.assertIsNone(event["body"])
            self.assertEqual(read_ack(event["ack"]), (key, (1 << len(packets)) - 1))
        with self.assertRaises(ValueError):
            fragments(bytes(1793), key, compact=True)

    def test_shared_if_mixed_data_ack_and_discovery(self):
        from .lanes import scan
        from transport import ACK, protect
        body = b"opaque\xff" * 16
        packet, = fragments(body, (1, 1, 3), hint=7, compact=True)
        ack = protect(ACK.pack(0x11, 1, 1, 4, 7))
        bursts = [(WIDE_RATE, 0, modulate(packet, COMPACT_WIRE)),
                  (WIDE_RATE, 8, modulate(ack, len(ack)))]
        for lane in range(1, 8):
            beat = Heartbeat(f"N{lane}Q", "FN31", 0).pack_compact()
            bursts.append((WIDE_RATE, lane, modulate(beat, len(beat))))
        receiver = Receiver()
        iq = mix(bursts, 21 * WIDE_RATE, np.random.default_rng(8205))
        events = [receiver.accept(r) for r in scan(iq, 0)]
        self.assertEqual(len(events), 9)
        by_lane = {e["lane"]: e for e in events}
        self.assertEqual((by_lane[0]["body"], by_lane[0]["hint"]), (body, 7))
        self.assertEqual(by_lane[8]["bitmap"], 7)
        self.assertTrue(all(by_lane[i]["kind"] == "heartbeat" for i in range(1, 8)))
