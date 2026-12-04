"""Exercise new-generation ACK replacement and IQ-backed scheduled transfers."""
from pathlib import Path
import tempfile
import unittest

from . import net_m3 as hf, hf_control_m3 as wire
from .net_transfer_m3 import Sender, replay
from transport import ACK, Transfer, protect


class ScheduledTransferTest(unittest.TestCase):
    def test_recovered_receiver_only_retries_what_it_did_not_hear(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = replay(Path(tmp),size=1000,backup_misses=(0,))
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["deliveries"],[result["body"]])
        self.assertEqual(result["tries"],[2,2,1,1,1,1,1,1,1])
        self.assertEqual(result["simulated_ptt"],11)
        self.assertEqual([r["fragment"] for r in result["trace"][3:6]],[None]*3)
        self.assertEqual(result["trace"][2]["acked"],1)
        self.assertEqual(result["trace"][5]["acked"],4)

    def test_replicated_receiver_keeps_confirmed_fragments(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = replay(Path(tmp),size=337)
        self.assertTrue(result["confirmed"])
        self.assertEqual(result["deliveries"],[result["body"]])
        self.assertEqual(result["tries"],[1,2,1,1])
        self.assertEqual(result["trace"][5]["acked"],5)

    def test_wrong_generation_beacon_cannot_change_the_ack_bitmap(self):
        call,primary,back,alternate = "N2SIM","N0SIM","N1SIM","N3SIM"
        station = hf.Station(call,primary,(back,alternate))
        transfer = Transfer(bytes(337),(1,3,9),4,compact=True)
        sender = Sender(station,transfer)
        good = protect(ACK.pack(0x11,1,3,9,3))
        ignored = protect(ACK.pack(0x11,1,4,9,15))
        station.advance(0)
        self.assertTrue(station.hear_beacon(hf.Beacon(1,1,0,primary,0x82,
                                                      acknowledgements=(good,ignored))))
        sender.feedback()
        self.assertEqual(transfer.bitmap,3)
        station.advance(1)
        self.assertFalse(station.hear_beacon(hf.Beacon(1,9,1,back,0x82,
                                                       acknowledgements=(good,))))
        sender.feedback()
        self.assertEqual(transfer.bitmap,3)

    def test_ack_outer_crc_does_not_hide_corrupt_inner_ack(self):
        calls = {1:"N0SIM",2:"N1SIM",3:"N2SIM",4:"N3SIM"}
        kwargs = dict(expected_backups=("N1SIM","N3SIM"),sessions={},
                      expected_net=1,expected_cycle=0)
        ack = protect(ACK.pack(0x11,1,3,9,5))
        b = hf.Beacon(1,1,0,"N0SIM",0x82,acknowledgements=(ack,))
        good = wire.encode_beacon(b,calls,kwargs["expected_backups"],{})
        self.assertEqual(wire.decode_beacon(good,calls,**kwargs),b)
        raw = good[:-5]+bytes((good[-5]^1,))
        with self.assertRaisesRegex(ValueError,"CRC"):
            wire.decode_beacon(wire.protect(raw),calls,**kwargs)

    def test_ack_count_cannot_silently_overrun_the_control_frame(self):
        calls = {i:f"N{i}SIM" for i in range(1,10)}
        slots = tuple(hf.Slot(calls[i],(4,7)[(i-4)%2],22000+20000*((i-4)//2),42000+20000*((i-4)//2))
                      for i in range(4,10))
        ack = protect(ACK.pack(0x11,1,3,9,5))
        many = hf.Beacon(1,1,1,calls[1],0x92,slots,(calls[4],calls[5]),calls[4],(ack,ack))
        with self.assertRaisesRegex(ValueError,"cap exceeded"):
            wire.encode_beacon(many,calls,(calls[2],calls[3]),{calls[4]:1,calls[5]:1})


if __name__ == "__main__":
    unittest.main()
