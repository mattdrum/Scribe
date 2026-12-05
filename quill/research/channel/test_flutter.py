import unittest
import numpy as np

from flutter import (CHUNK, FS, Inbox, Preset, accept, encode, flutter_burst, flutter_receive,
                     fragments, modem, normal_burst, normal_known)


class FragmentProfileTests(unittest.TestCase):
    def test_one_object_crosses_grants_intact_in_both_modes(self):
        body = np.random.default_rng(70).bytes(1000)
        frames = fragments(body, (9, 3, 27))
        self.assertEqual(len(frames), 9)
        inboxes = [Inbox(), Inbox()]
        deliveries = [[], []]
        rng = np.random.default_rng(71)
        for packet in frames:
            coded = encode(packet)
            for i, wave in enumerate((normal_burst(coded), flutter_burst(coded))):
                self.assertLessEqual(len(wave)/FS + 1, 60)
                y = np.pad(wave, (2000, 1000))
                y += .01*(rng.normal(size=len(y)) + 1j*rng.normal(size=len(y)))
                got = flutter_receive(y)[0] if i else normal_known(y, 2000, 0, Preset(2, 1))
                self.assertEqual(got, packet)
                _, obj = inboxes[i].accept(got)
                if obj is not None:
                    deliveries[i].append(obj)
        self.assertEqual(deliveries, [[body], [body]])

    def test_discovery_airtime_matches_encoded_heartbeat(self):
        from discovery import HEARTBEAT_S
        from no_net import Heartbeat
        packet = Heartbeat("A0SIM", "FN31", 1).pack()
        wave = normal_burst(encode(packet, len(packet)), len(packet))
        self.assertAlmostEqual(len(wave)/FS, HEARTBEAT_S)

    def test_frame_crc_survives_channel_coding_but_detects_bad_packet(self):
        packet = fragments(bytes(CHUNK), (1, 2, 3))[0]
        coded = encode(packet[:-1]+bytes([packet[-1]^1]))
        llr = np.empty(len(coded))
        llr[modem().perm] = 20*(1-2.*coded)
        self.assertIsNone(accept(llr))


if __name__ == "__main__":
    unittest.main()
