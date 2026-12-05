"""Exercise the ordinary QUILL receiver through the mono soundcard front end."""
from pathlib import Path
import unittest

import numpy as np
from scipy.signal import resample_poly

from .capture import read_capture
from .lanes import COMPACT_WIRE, WIDE_RATE, mix, modulate, scan
from .ssb import AudioReceiver
from .station import Receiver
from no_net import Heartbeat, Message
from transport import fragments


class MonoSsbTests(unittest.TestCase):
    def decode(self, bursts, seconds, binding=1):
        iq = mix(bursts, seconds * WIDE_RATE, np.random.default_rng(8205))
        carrier = np.exp(2j * np.pi * 1500 * np.arange(len(iq)) / WIDE_RATE)
        audio = np.real(iq * carrier)
        pcm = audio * (0.8 / np.max(np.abs(audio)))
        result = []
        for event in AudioReceiver(binding=(binding, 1), call="N0RX").window(pcm, 0):
            if event["type"] == "heard":
                result.append(["heard", event["lane"], event["call"], event["grid"]])
            if event["type"] == "object":
                result.append(["object", event["sender"], event["destination"], event["addressed_body"].decode()])
        # Compare direct audio input and the normal wideband I/Q path.
        reference = Receiver((binding, 1))
        original = [reference.accept(frame) for frame in scan(iq, 0)]
        self.assertEqual(sorted(e[2] for e in result if e[0] == "heard"),
                         sorted(e["call"] for e in original if e["kind"] == "heartbeat"))
        self.assertEqual(sum(e[0] == "object" for e in result),
                         sum(e["kind"] == "data" and e["body"] is not None for e in original))
        return result

    def test_frozen_m1_and_bad_crc_on_both_sidebands(self):
        for name, valid in [("m1-seed8101", True), ("m1-bad-crc-seed8103", False)]:
            _, base = read_capture(Path(__file__).parent / "fixtures" / name)
            up = resample_poly(base, 4, 1)
            carrier = np.exp(2j * np.pi * 300 * np.arange(len(up)) / WIDE_RATE)
            for sideband, signal, lane in [("USB", up, 0), ("LSB", up.conj(), 8)]:
                receiver = AudioReceiver(sideband=sideband)
                events = list(receiver.window(np.real(signal * carrier), 0))
                self.assertEqual(events, [dict(type="object", lane=lane, bytes=b"QUILL M1\0\xff\n")] if valid else [])

    def test_overlapping_lanes_and_long_callsign_reference(self):
        calls = [f"N{i}SIM" for i in range(8)] + ["N8SIM/QRP"]
        bursts = []
        for lane, call in enumerate(calls):
            packet = Heartbeat(call, "FN31", 0, report=(123, -8)).pack_compact()
            bursts.append((WIDE_RATE + lane*143, lane, modulate(packet, len(packet))))
        repeat = Heartbeat(calls[-1], "FN31", 1).pack_compact()
        bursts.append((20*WIDE_RATE, 8, modulate(repeat, len(repeat))))
        self.assertCountEqual(self.decode(bursts, 29),
                              [["heard", lane, call, "FN31"] for lane, call in enumerate(calls)]
                              + [["heard", 8, calls[-1], "FN31"]])

    def test_bound_fragments_reassemble_one_addressed_utf8_message(self):
        text = "Dépôt " * 24
        message = Message("W1SIM", "N0RX", 3, text.encode("utf-8")).pack()
        chunks = fragments(message, (1, 1, 3), compact=True)
        self.assertEqual(len(chunks), 3)
        bursts = [(WIDE_RATE + i*97, 8-i*4, modulate(chunk, COMPACT_WIRE))
                  for i, chunk in enumerate(reversed(chunks))]
        self.assertEqual(self.decode(bursts, 23), [["object", "W1SIM", "N0RX", text]])
        self.assertEqual(self.decode(bursts, 23, binding=2), [])


if __name__ == "__main__":
    unittest.main()
