import random
import unittest

from net_sim import HF, HF4, VHF, Station, contend, jain, run


class NetSimTests(unittest.TestCase):
    def test_jain(self):
        self.assertIsNone(jain([0,0]))
        self.assertAlmostEqual(jain([100,100]),1)
        self.assertAlmostEqual(jain([100,0]),.5)

    def test_same_lane_overlap_even_on_hidden_nodes(self):
        ss = [Station(0),Station(0)]
        counters = []
        decodes = []
        got = contend(random.Random(1),HF,ss,[[True,False],[False,True]],0,6000,(0,),0,1,
                      counters,lambda i: decodes.append(i) or True)
        self.assertEqual(counters,[True,True])
        self.assertEqual(got,set())
        self.assertEqual(decodes,[])

    def test_visible_can_defer(self):
        # Seed 0 starts the two initial CCA events in different mini-slots.
        ss = [Station(0),Station(200)]
        counters = []
        got = contend(random.Random(0),HF,ss,[[True,True],[True,True]],0,10000,(0,),0,1,
                      counters,lambda i: True)
        self.assertEqual(counters,[False,False])
        self.assertEqual(got,{0,1})

    def test_no_room_for_entire_burst(self):
        ss = [Station(0)]
        counters = []
        self.assertEqual(contend(random.Random(1),HF,ss,[[True]],0,1000,(0,),0,1,
                                 counters,lambda i: True),set())
        self.assertEqual(counters,[])

    def test_repeatability_and_metrics(self):
        for profile in (HF,HF4,VHF):
            args = dict(profile=profile,n=24,cycle_s=90 if profile.lanes>1 else 15,
                        window_s=20 if profile.lanes>1 else 3,every=3,hidden="full",seed=7)
            a = run(**args)
            self.assertEqual(a,run(**args))
            self.assertGreaterEqual(a["join_fraction"],0)
            self.assertLessEqual(a["join_fraction"],1)
            if a["jain_all"] is not None:
                self.assertTrue(0 <= a["jain_all"] <= a["jain_joined"] <= 1)
            self.assertLessEqual(a["throughput_Bps"],a["offered_Bps"])
            self.assertLessEqual(a["offered_Bps"],profile.lanes*profile.data_Bps)


if __name__ == "__main__":
    unittest.main()
