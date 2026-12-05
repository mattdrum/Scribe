import unittest

from discovery import Airborne
from reservation import Beacon, LaneLease, ReservationNet, decode_map
from reservation_trials import hf, vhf
from traffic import CASES


class ReservationTests(unittest.TestCase):
    def test_bitmap_replacement_expiry_and_stale_beacons(self):
        lease = LaneLease()
        lease.refresh(bytes.fromhex("0092"), 7, 1)
        self.assertTrue(lease.blocks(4,899.9))
        self.assertFalse(lease.blocks(4,900))
        lease.refresh(bytes.fromhex("0082"),10,1)
        lease.refresh(bytes.fromhex("0092"),9,1)
        self.assertFalse(lease.blocks(4,901))
        self.assertTrue(lease.blocks(7,901))
        with self.assertRaises(ValueError):
            lease.refresh(bytes.fromhex("0082"),11,4)
        for field in (b"", b"\x03", b"\x02\x01", b"\x00\x10", b"\x00\xff"):
            with self.assertRaises(ValueError):
                decode_map(field)

    def test_only_heard_beacon_updates_receiver_and_reply_waits(self):
        net = ReservationNet(4100,3,3)
        levels = [[0.]*17 for _ in range(17)]
        levels[net.base][1] = -11
        blocked = [False]*17
        blocked[2] = True
        packet = Beacon({}, net.field, ())
        burst = Airborne(0,17,net.base,1,packet,blocked,"beacon",0)
        net.receive(burst,levels)
        self.assertIn(net.select_lane(0,"direct",2,4,30), (0,2,3,5,6,8))
        self.assertIsNone(net.select_lane(0,"reply",2,4,30))
        for dst in (1,2):
            self.assertEqual(net.select_lane(dst,"heartbeat",2,4,30),4)
        self.assertEqual(net.select_lane(0,"reply",2,4,270),4)

    def test_cold_admission_and_full_carrier_budget(self):
        row = hf((4100,3,12,"reserved",True))
        self.assertGreater(row["join_attempts"],0)
        self.assertLessEqual(row["joined_5m"],row["joined_36m"])
        self.assertLessEqual(row["net_delivered"],row["joined"])
        slow = (*CASES[4][:-1],3200)
        self.assertEqual(vhf((4100,slow,3000,15000))["joined"],0)
        self.assertGreater(vhf((4100,slow,4000,18000))["joined"],0)
