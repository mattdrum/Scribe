"""Exercise the file modem through its public entry points and grant clock."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import numpy as np

from .__main__ import main
from .capture import read_capture, write_capture
from .phy import CHUNK, RATE, WIRE, decode_frame, encode, fragments, normal_burst, render
from .radio import Grant, SimRadio
from transport import protect


FIXTURE = Path(__file__).parent / "fixtures" / "m1-seed8101"
BODY = b"QUILL M1\x00\xff\n"
GRANT = Grant(1, RATE, 22 * RATE)


def command(*args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        status = main(list(map(str, args)))
    return status, json.loads(output.getvalue())


class FileModemTests(unittest.TestCase):
    def test_frozen_replay_and_repeated_render(self):
        first, samples = read_capture(FIXTURE)
        self.assertEqual(len(samples), 43280)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "opaque.bin"
            source.write_bytes(BODY)
            for attempt in (1, 2):
                capture = root / f"capture{attempt}"
                destination = root / f"output{attempt}"
                status, tx = command("tx", source, capture, "--seed", 8101)
                self.assertEqual(status, 0)
                self.assertEqual(tx["events"], [["ptt_on", 2000], ["waveform", 3000],
                                                ["ptt_off", 42280], ["rx_ready", 43280]])
                for name in ("samples.wav", "index.json"):
                    self.assertEqual((capture / name).read_bytes(), (FIXTURE / name).read_bytes())
                status, rx = command("rx", FIXTURE if attempt == 1 else capture, destination)
                self.assertEqual((status, rx["bytes"], rx["onset_tick"]), (0, len(BODY), first + 3000))
                self.assertEqual(destination.read_bytes(), BODY)
            self.assertEqual(command("tx", source, capture)[0], 1)
            self.assertEqual(command("rx", capture, source)[0], 1)
            self.assertEqual(source.read_bytes(), BODY)

    def test_payload_limits_and_clock_origin(self):
        for payload in (b"", bytes(range(CHUNK))):
            radio = SimRadio(tick=400000)
            first, iq = radio.capture(render(payload), Grant(2, 402000, 444000), 8102)
            got = decode_frame(iq, first)
            self.assertEqual((got.status, got.payload, got.onset), ("delivered", payload, 403000))
        with self.assertRaisesRegex(ValueError, "one DATA fragment"):
            render(bytes(CHUNK + 1))

    def test_integrity_checks_after_successful_fec(self):
        packet, = fragments(BODY, (1, 1, 1))
        bad_frame_crc = packet[:-1] + bytes([packet[-1] ^ 1])
        bad_body = bytearray(packet[:-4])
        bad_body[-1] ^= 1
        for frame, reason in ((bad_frame_crc, "frame_crc_rejected"),
                              (protect(bad_body), "object_rejected"),
                              (packet + b"\xff", "invalid_padding")):
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as tmp:
                wave = normal_burst(encode(frame, WIRE), WIRE)
                first, iq = SimRadio().capture(wave, GRANT, 8103)
                path = Path(tmp) / "capture"
                output = Path(tmp) / "out"
                write_capture(path, first, iq)
                if reason == "frame_crc_rejected":
                    frozen = FIXTURE.parent / "m1-bad-crc-seed8103"
                    self.assertEqual((path / "samples.wav").read_bytes(),
                                     (frozen / "samples.wav").read_bytes())
                    path = frozen
                status, log = command("rx", path, output)
                self.assertEqual((status, log["status"]), (1, reason))
                self.assertFalse(output.exists())

    def test_capture_discontinuity_and_truncation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "capture"
            shutil.copytree(FIXTURE, path)
            index = path / "index.json"
            original = index.read_bytes()
            for delta in (1, -1):
                meta = json.loads(original)
                meta["blocks"][1][0] += delta
                index.write_text(json.dumps(meta))
                status, log = command("rx", path, Path(tmp) / "out")
                self.assertEqual(status, 1)
                self.assertIn("sample discontinuity", log["reason"])
            index.write_bytes(original)
            wav = path / "samples.wav"
            wav.write_bytes(wav.read_bytes()[:-4])
            with self.assertRaisesRegex(ValueError, "truncated WAV"):
                read_capture(path)

    def test_no_frame_or_incomplete_burst(self):
        self.assertEqual(decode_frame([], 0).status, "short_capture")
        noise = np.random.default_rng(8104).normal(size=12000)
        self.assertIsNone(decode_frame(noise, 0).payload)
        first, samples = read_capture(FIXTURE)
        self.assertEqual(decode_frame(samples[:20000], first).status, "truncated_frame")

    def test_grant_deadlines_and_half_duplex(self):
        radio = SimRadio(keyup=2, tail=3)
        samples = np.ones(7)
        with self.assertRaisesRegex(ValueError, "deadline"):
            radio.dispatch(samples, Grant(1, 10, 21))
        self.assertEqual((radio.tick, radio.events, radio.used), (0, [], set()))
        self.assertEqual(radio.dispatch(samples, Grant(1, 10, 22)), 12)
        self.assertEqual(radio.tick, 22)
        with self.assertRaisesRegex(ValueError, "consumed"):
            radio.dispatch(samples, Grant(1, 22, 100))
        with self.assertRaisesRegex(ValueError, "deadline"):
            radio.dispatch(samples, Grant(2, 20, 33))
        self.assertEqual(len(radio.events), 4)
        self.assertEqual(radio.dispatch(samples, Grant(2, 20, 34)), 24)
        self.assertEqual(radio.events[3:5], [("rx_ready", 22), ("ptt_on", 22)])

    def test_rendered_echo_deadline_on_simulated_radio(self):
        from echo_trials import ECHO, NET_ID, TAG
        raw = ECHO.pack(TAG, NET_ID, 1, 0, bytes.fromhex("0082"))
        grant = Grant(1, 82 * RATE, 89 * RATE)
        for fields, extra_ms in ((raw, 184), (raw[1:], 440)):
            frame = protect(fields)
            samples = normal_burst(encode(frame, len(frame)), len(frame))
            # Add the excess to the nominal tail, with no uncertainty or dispatch delay.
            tail = RATE // 2 + extra_ms * RATE // 1000
            radio = SimRadio(tail=tail)
            radio.dispatch(samples, grant)
            self.assertEqual(radio.events[-1], ("rx_ready", grant.clear_by))
            radio = SimRadio(tail=tail + RATE // 1000)
            with self.assertRaisesRegex(ValueError, "deadline"):
                radio.dispatch(samples, grant)
            self.assertEqual(radio.events, [])
