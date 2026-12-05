import unittest
from dataclasses import replace

from no_net import Heartbeat, LocalStation, UnknownCall
from transport import BINDING, COMPACT, Inbox, Transfer, fragments, protect


class CompactTests(unittest.TestCase):
    def test_fragment_shape_binding_crc_order_duplicates_and_ack(self):
        for size in (0,1,112,113,1000,1792):
            body = bytes(i % 253 for i in range(size))
            sender = Transfer(body, (221,413,255), 4, compact=True)
            box = Inbox()
            delivered = []
            for frame in reversed(sender.frames):
                self.assertLessEqual(len(frame),124)
                with self.assertRaises(ValueError):
                    box.accept(frame, binding=(221,414))
                ack, complete = box.accept(frame, binding=(221,413))
                if complete is not None:
                    delivered.append(complete)
                sender.apply_ack(ack)
            self.assertEqual(delivered,[body])
            self.assertTrue(sender.confirmed)
            self.assertIsNone(box.accept(sender.frames[0], binding=(221,413))[1])
        self.assertEqual(COMPACT.size,8)
        with self.assertRaises(ValueError):
            fragments(b"a",(1,1,256),compact=True)

    def test_malformed_valid_crc_and_conflicting_metadata(self):
        frames = fragments(bytes(113), (1,2,7), compact=True)
        box = Inbox()
        box.accept(frames[0],binding=(1,2))
        for seq, last, crc in ((0x21,1,0),(0x11,0,0),(0x11,1,37)):
            ctx = BINDING.pack(1,2)
            bad = protect(ctx+COMPACT.pack(0,7,seq,last,crc)+b"a")[4:]
            with self.assertRaises(ValueError):
                box.accept(bad,binding=(1,2))

    def test_packed_identity_and_fields(self):
        for call in ("A","N0SIM","M0XYZ/P","1234567"):
            for report in (None,(0,-128),(65535,127)):
                h = Heartbeat(call,"RR99",255,True,True,report,255)
                packet = h.pack_compact()
                self.assertEqual(len(packet),16)
                self.assertEqual(h,Heartbeat.unpack(packet))
        with self.assertRaises(ValueError):
            Heartbeat.unpack(protect(bytes(12)))

    def test_long_identity_cadence_and_freshness(self):
        h = Heartbeat("N0SIM/QRP","AA00",1)
        a = LocalStation("A1SIM")
        with self.assertRaises(UnknownCall):
            a.hear(h.pack_compact(),-5,0)
        for seq in (0,4,252):
            full = replace(h,seq=seq).pack_compact()
            self.assertEqual(len(full),28)
            a.hear(full, -6, 1)
        a.hear(h.pack_compact(),-5,2)
        self.assertEqual(a.direct[h.call][2],h)
        with self.assertRaises(UnknownCall):
            a.hear(h.pack_compact(),-4,902)

    def test_ambiguous_reference_after_both_full_identities(self):
        # Distinct canonical strings with the same IEEE CRC-32.
        first = Heartbeat("NU41UFFW/P", "FN31", 0)
        second = Heartbeat("N9J3EA9I/P", "FN31", 0)
        listener = LocalStation("A1SIM")
        for beat in (first, second):
            listener.hear(beat.pack_compact(), -5, 0)
        reference = replace(first, seq=1).pack_compact()
        self.assertEqual(reference, replace(second, seq=1).pack_compact())
        with self.assertRaises(UnknownCall):
            listener.hear(reference, -5, 1)
