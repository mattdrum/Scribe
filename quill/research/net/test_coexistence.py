import unittest
from dataclasses import replace

from discovery import simulate
from no_net import Heartbeat, LocalStation, UnknownCall
from shared_net import SharedNet
from shared_qso import DirectedPairs


class SharedMediumTests(unittest.TestCase):
    def test_deferred_identity_remains_due_on_next_transmission(self):
        station = LocalStation("A1SIM")
        beat = Heartbeat("N0SIM/QRP", "FN20", 1)
        first_actual = beat.pack_compact(2, identity_index=0)
        second_actual = replace(beat, seq=2).pack_compact(2, identity_index=1)
        self.assertEqual((len(first_actual), len(second_actual)), (28,16))
        with self.assertRaises(UnknownCall):
            station.hear(second_actual,-4,90)
        station.hear(first_actual,-4,100)
        station.hear(second_actual,-4,200)
        self.assertEqual(station.direct[beat.call][2].seq,2)

    def test_net_shares_airtime_with_discovery(self):
        n, seed = 48, 4100
        config = dict(compact=True,lanes=9,adjacent_db=40.,long_calls=True,
                      full_every=2,sent_cadence=True,identity_stats=True)
        shared = simulate(seed,n,240,True,net=SharedNet(seed,n,9),**config)
        alone = simulate(seed,n,240,True,net=SharedNet(seed,n,9),heartbeats=False,**config)
        discovery = simulate(seed,n,240,True,**config)
        self.assertEqual(alone["net_blocked"],0)
        self.assertGreater(shared["net_blocked"],0)
        self.assertGreater(shared["cca_deferred"],discovery["cca_deferred"])
        self.assertEqual(shared["opportunities"],discovery["opportunities"])
        self.assertLessEqual(shared["net_confirmed"],shared["net_delivered"])
        self.assertEqual(alone["sent"],0)

    def test_directed_replies_need_received_requests(self):
        seed, n = 4100, 24
        pairs = DirectedPairs(seed,n,9)
        row = simulate(seed,n,240,True,compact=True,lanes=9,adjacent_db=40.,
                       long_calls=True,full_every=2,sent_cadence=True,
                       net=SharedNet(seed,n,9),qso=pairs)
        self.assertGreater(row["qso_confirmed"],0)
        self.assertLessEqual(row["qso_confirmed"],row["qso_delivered"])
        self.assertLessEqual(row["qso_delivered"],row["qso_offered"])
        self.assertLessEqual(row["qso_reply_tx"],row["qso_requests"])
        self.assertTrue(all(n<=4 for n in pairs.attempts.values()))
