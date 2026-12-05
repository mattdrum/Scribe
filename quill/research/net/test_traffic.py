import unittest

from traffic import Authority, CASES, FAULT, callsign_hash, run
from transport import ACK, CRC, DATA, Inbox, Transfer, fragments


class TrafficTests(unittest.TestCase):
    def test_length_crc_duplicate_reorder_and_lost_ack(self):
        for n in (0, 1, 112, 113, 1000, 1792):
            body = bytes(i % 251 for i in range(n))
            sender = Transfer(body, (1, 7, 42), 4)
            inbox = Inbox()
            seen = []
            for packet in reversed(sender.frames):
                ack, delivered = inbox.accept(packet)
                if delivered is not None:
                    seen.append(delivered)
            self.assertEqual(seen, [body])
            self.assertEqual(len(ack), ACK.size + CRC.size)
            ack, duplicate = inbox.accept(sender.frames[0])
            self.assertIsNone(duplicate)
            sender.apply_ack(ack)
            self.assertTrue(sender.confirmed)
            self.assertIsNone(sender.next_index())
            damaged = bytearray(sender.frames[0])
            damaged[-1] ^= 1
            with self.assertRaises(ValueError):
                inbox.accept(damaged)
        self.assertEqual(DATA.size + CRC.size, 22)
        self.assertEqual(ACK.size + CRC.size, 15)
        with self.assertRaises(ValueError):
            fragments(bytes(1793), (1, 7, 42))

    def test_takeover_and_grant_expiration(self):
        for backups, misses in ((2, 2), (3, 3)):
            authority = Authority(backups, misses, 0)
            states = [authority.cycle(c) for c in range(FAULT+misses+2)]
            self.assertEqual(states[FAULT:], [(False, False)]*misses + [(True, False), (True, True)])
            self.assertEqual(authority.winner, min(authority.roster, key=callsign_hash))
            self.assertEqual(authority.epoch, 2)

    def test_gaps_and_transfer_accounting(self):
        for case in CASES:
            row = run(4100, case)
            self.assertLessEqual(row["confirmed"], row["objects"])
            self.assertLessEqual(row["objects"], row["joined"])
            self.assertEqual(row["resume_cycle"]-FAULT, row["misses"]+row["absent"]+1)
            if row["cap"] == 1:
                self.assertEqual(row["retries"], 0)
