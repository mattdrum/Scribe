"""Dynamic admission checks before any simulated DATA or identity dispatch."""
from pathlib import Path
import struct
import tempfile
import unittest

from . import admission_m3 as a, hf_control_m3 as w, net_m3 as hf
from .phy import RATE
from .radio import SimRadio


class AdmissionTest(unittest.TestCase):
    def request(self,controller,call="N3SIM",sequence=9,cycle=0):
        return controller.hear(hf.hand_raise(call,sequence),cycle=cycle,lane=1,start=24000,end=31000)

    def test_cold_request_gets_a_wire_grant_then_real_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            observed=a.demo(Path(tmp))
        self.assertEqual((observed["join_cycle"],observed["identity_cycle"],observed["data_cycle"]),
                         (0,1,2))
        self.assertEqual((observed["raw_bytes"],observed["lane"]),(96,7))
        self.assertGreaterEqual(observed["identity_ms"][0],22000)
        self.assertLessEqual(observed["identity_ms"][1],42000)

    def test_unknown_token_is_pending_not_data_and_does_not_get_same_cycle_grant(self):
        ctrl=a.Admission("N0SIM")
        self.assertTrue(self.request(ctrl))
        self.assertEqual(ctrl.schedule(0).responses,())
        b=ctrl.schedule(1)
        roster={1:"N0SIM",2:"N1SIM",3:"N4SIM"}
        kw=dict(expected_backups=("N1SIM","N4SIM"),sessions={},expected_net=1,expected_cycle=1)
        raw=w.encode_beacon(b,roster,kw["expected_backups"],{})
        self.assertEqual(w.decode_beacon(raw,roster,**kw),b)
        member=hf.Station("N3SIM","N0SIM",kw["expected_backups"])
        member.advance(1)
        member.hear_beacon(b)
        self.assertEqual(member.grants(),())
        self.assertEqual(member.identity_grant(9),b.responses[0])
        self.assertIsNone(member.identity_grant(8))
        # CRC-valid pending ACK may not authorize a nonzero DATA short ID.
        prefix=w.PREFIX.size+w.TRAFFIC.size+w.MAP.size+8+w.ACK.size
        corrupt=bytearray(raw[:-4])
        corrupt[prefix:prefix+2]=struct.pack("!H",2)
        with self.assertRaisesRegex(ValueError,"unresolved HF data grant"):
            w.decode_beacon(w.protect(corrupt),roster,**kw)

    def test_missed_beacon_or_deadline_never_keys_the_identity_burst(self):
        ctrl=a.Admission("N0SIM")
        self.assertTrue(self.request(ctrl))
        b=ctrl.schedule(1)
        member=hf.Station("N3SIM","N0SIM",("N1SIM","N4SIM"))
        member.advance(1)
        r=SimRadio()
        with self.assertRaisesRegex(ValueError,"no current"):
            a.send_identity(member,9,72,r)
        self.assertEqual(r.events,[])
        self.assertTrue(member.hear_beacon(b))
        late=SimRadio(tick=(hf.PERIOD+b.responses[0].end)*RATE//1000)
        with self.assertRaisesRegex(ValueError,"deadline"):
            a.send_identity(member,9,72,late)
        self.assertEqual(late.events,[])
        member.advance(2)
        with self.assertRaisesRegex(ValueError,"no current"):
            a.send_identity(member,9,72,r)

    def test_identity_requires_current_context_and_reserved_lane(self):
        ctrl=a.Admission("N0SIM")
        self.assertTrue(self.request(ctrl))
        b=ctrl.schedule(1)
        r,=b.responses
        args=dict(cycle=1,lane=r.lane,start=r.start,end=r.end)
        pkt=w.encode_identity("N3SIM",1,1,1,9,84)
        self.assertFalse(ctrl.bind(pkt,**(args|dict(cycle=0))))
        self.assertFalse(ctrl.bind(pkt,**(args|dict(lane=1))))
        self.assertFalse(ctrl.bind(pkt,**(args|dict(end=r.end+1))))
        self.assertTrue(ctrl.bind(pkt,**args))
        self.assertTrue(ctrl.bind(pkt,**args)) # duplicate is idempotent.
        conflict=w.encode_identity("N3SIM/QRP",1,1,1,9,99)
        self.assertFalse(ctrl.bind(conflict,**args))
        self.assertEqual(ctrl.schedule(2).admissions,()) # detected ambiguity holds admission.

    def test_duplicate_requests_do_not_extend_the_pending_lease(self):
        ctrl=a.Admission("N0SIM")
        self.assertTrue(self.request(ctrl))
        self.assertTrue(ctrl.schedule(1).responses)
        self.assertTrue(self.request(ctrl,cycle=2))
        self.assertTrue(ctrl.schedule(2).responses)
        self.assertEqual(ctrl.schedule(3).responses,())

    def test_busy_net_keeps_an_identity_only_slot(self):
        ctrl=a.Admission("N0SIM")
        # Seed established load only through already-confirmed fixture state.
        ctrl.queue.confirmed[(1,1)]=("N5SIM",55)
        ctrl.queue.confirmed[(2,1)]=("N6SIM",56)
        self.assertTrue(self.request(ctrl))
        b=ctrl.schedule(1)
        self.assertEqual(len(b.responses),1)
        self.assertEqual(len(b.slots),2)
        self.assertEqual(len(b.admissions),1)
        b.validate()


if __name__=="__main__":
    unittest.main()
