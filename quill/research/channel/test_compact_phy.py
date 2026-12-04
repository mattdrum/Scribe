import unittest
import numpy as np
from flutter import (COMPACT_WIRE, FS, Inbox, Preset, encode, flutter_burst, flutter_receive,
                     fragments, normal_burst, normal_known)
from heartbeat_rx import receive
from no_net import Heartbeat


class CompactPhyTests(unittest.TestCase):
    def test_compact_card_reassembly_after_physical_padding(self):
        rng = np.random.default_rng(7400)
        body = rng.bytes(1000)
        w = COMPACT_WIRE
        ctx = (10,20)
        boxes = [Inbox(), Inbox()]
        for packet in fragments(body, (*ctx,23), compact=True):
            coded = encode(packet,w)
            for i, wave in enumerate((normal_burst(coded,w),flutter_burst(coded))):
                y = np.pad(wave,(2000,1000))
                y += .01*(rng.normal(size=len(y))+1j*rng.normal(size=len(y)))
                got = flutter_receive(y,w,ctx)[0] if i else normal_known(y,2000,0,Preset(2,1),w,ctx)
                self.assertEqual(got,packet)
                _, assembled = boxes[i].accept(got,binding=ctx)
                if assembled is not None:
                    self.assertEqual(assembled,body)
        self.assertTrue(all(box.objects[(*ctx,23)].complete for box in boxes))

    def test_short_heartbeat_decodes_and_matches_simulator_airtime(self):
        from discovery import keyed_seconds
        h = Heartbeat("N1SIM","FN31",253,True,report=(52,-11),interest=17)
        p = h.pack_compact()
        x = normal_burst(encode(p,len(p)),len(p))
        self.assertAlmostEqual(len(x)/FS+1,keyed_seconds(len(p)))
        rng = np.random.default_rng(7400)
        y = np.pad(x,(2000,1000))
        y += .03*(rng.normal(size=len(y))+1j*rng.normal(size=len(y)))
        self.assertEqual(receive(y),h)

    def test_echo_scheduler_budget_matches_rendered_samples(self):
        from echo_trials import ECHO, NET_ID, TAG, WAVEFORM_MS
        from transport import protect
        packet = protect(ECHO.pack(TAG,NET_ID,1,0,bytes.fromhex("0082")))
        wave = normal_burst(encode(packet,len(packet)),len(packet))
        self.assertEqual(1000*len(wave),FS*WAVEFORM_MS)
        self.assertEqual(WAVEFORM_MS,5816)

    def test_short_echo_render_and_blind_decode(self):
        from echo_trials import ECHO, NET_ID, TAG, unpack_echo
        from heartbeat_rx import decode_information
        from transport import protect
        raw = ECHO.pack(TAG, NET_ID, 1, 0, bytes.fromhex("0082"))
        packet = protect(raw[1:])
        wave = normal_burst(encode(packet, len(packet)), len(packet))
        self.assertEqual(1000 * len(wave), FS * 5560)
        y = np.pad(wave, (2000, 1000))
        rng = np.random.default_rng(8105)
        y += .025 * (rng.normal(size=len(y)) + 1j*rng.normal(size=len(y)))
        got, onset, reason = decode_information(y, (11,))
        self.assertEqual((got, onset, reason), (packet, 2000, "decoded"))
        self.assertEqual(unpack_echo(got, 0, 82, 7, compact=True), (1, raw[-2:]))
