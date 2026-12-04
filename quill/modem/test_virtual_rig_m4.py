"""Only in-memory effects are observed. No radio, sound card, socket or GPIO."""
from dataclasses import replace
import json
import unittest

import numpy as np

from . import net_m3 as hf
from .radio import Grant
from .virtual_rig_m4 import (Authority, MockRig, Permit, RadioService, Timing,
                             audit_export, permit_from_station, prepare_echo)


class VirtualRigTest(unittest.TestCase):
    def setup_rig(self, kind="cat", faults=(), replies=()):
        backend=MockRig(kind,faults,replies)
        svc=RadioService(backend,2000)
        authority=Authority(1,1,2,"N0SIM")
        svc.set_authority(authority)
        p=Permit(authority,Grant(24,1000,1500))
        t=Timing(kind,2000,100,100,10,2000)
        return svc,backend,p,t

    def test_guard_at_exact_tick_and_one_tick_late_for_each_backend(self):
        for kind in ("cat","serial","vox"):
            with self.subTest(kind=kind):
                s,b,p,t=self.setup_rig(kind)
                wave=np.zeros(290)
                self.assertTrue(s.execute(p,wave,t,now=900))
                self.assertEqual(s.tick,1490)
                self.assertFalse(b.asserted)
                self.assertEqual([r[1] for r in b.events if r[0]!="reply"],[1000,1100,1390,1490])
                again,empty,p,t=self.setup_rig(kind)
                self.assertFalse(again.execute(p,wave,t,now=1001))
                self.assertEqual(empty.events,[])
                self.assertEqual(json.loads(again.export())["actions"][-1]["reason"],"would_exceed_guard")

    def test_bad_input_and_missing_authority_add_no_backend_event(self):
        for key,wave,timing in (
            ("missing",np.zeros(24),None),
            ("wrong",np.zeros(24),Timing("vox",2000,100,100,10,2000)),
            ("stale",np.zeros(24),Timing("cat",2000,100,100,10,1200)),
            ("nan",np.array([np.nan]),Timing("cat",2000,100,100,10,2000)),
            ("clip",np.array([1.1]),Timing("cat",2000,100,100,10,2000)),
            ("dtype",np.array(["bad"]),Timing("cat",2000,100,100,10,2000)),
        ):
            with self.subTest(key=key):
                s,b,p,t=self.setup_rig()
                self.assertFalse(s.execute(p,wave,timing,now=1000))
                self.assertEqual(b.events,[])
        s,b,p,t=self.setup_rig()
        s.set_authority(None)
        self.assertFalse(s.execute(p,np.zeros(8),t,now=1000))
        self.assertEqual(b.events,[])

    def test_cat_nonzero_reply_attempts_release_and_disarms(self):
        s,b,p,t=self.setup_rig(replies=("RPRT -5","RPRT 0"))
        self.assertFalse(s.execute(p,np.zeros(8),t,now=1000))
        self.assertEqual([r[0] for r in b.events],["key","reply","release","reply","probe"])
        self.assertFalse(b.asserted)
        self.assertTrue(s.fault)
        self.assertIsNone(s.authority)
        self.assertFalse(s.set_authority(p.authority))
        self.assertTrue(s.recover())
        self.assertTrue(s.set_authority(p.authority))
        self.assertFalse(s.execute(p,np.zeros(8),t,now=1100)) # grant consumed on ambiguous key.
        self.assertEqual(s.events[-1]["reason"],"grant_consumed")

    def test_release_failure_never_reports_ready_until_explicit_recovery(self):
        for kind in ("cat","serial","vox"):
            with self.subTest(kind=kind):
                s,b,p,t=self.setup_rig(kind,("release","release"))
                self.assertFalse(s.execute(p,np.zeros(10),t,now=1000))
                self.assertTrue(s.fault)
                self.assertTrue(b.asserted)
                self.assertFalse(s.recover())
                self.assertTrue(s.recover())
                self.assertIsNone(s.authority)
                self.assertFalse(b.asserted)
                self.assertNotIn("rx_ready",[e["event"] for e in s.events])

    def test_audio_failure_still_releases_and_revokes_authority(self):
        s,b,p,t=self.setup_rig("vox",("audio",))
        self.assertFalse(s.execute(p,np.zeros(10),t,now=1000))
        self.assertFalse(b.asserted)
        self.assertTrue(s.fault)
        self.assertEqual([x[0] for x in b.events],["key","audio","release","probe"])

    def test_real_echo_waveforms_through_mock_cat_rts_and_vox(self):
        from .phy import RATE
        for compact,tail in ((True,940),(False,684)):
            station=hf.Station("N3SIM","N0SIM",("N1SIM","N4SIM"),compact=compact)
            station.advance(0)
            with self.assertRaisesRegex(ValueError,"no current direct"):
                prepare_echo(station)
            station.hear_beacon(hf.Beacon(1,1,0,"N0SIM",0x82,
                                          admissions=(station.call,),delegate=station.call))
            permit,wave=prepare_echo(station)
            for kind in ("cat","serial","vox"):
                for delta in (0,1):
                    b=MockRig(kind)
                    s=RadioService(b,RATE)
                    s.set_authority(permit.authority)
                    timing=Timing(kind,RATE,RATE//2,(tail+delta)*RATE//1000,0,100*RATE)
                    self.assertEqual(s.execute(permit,wave,timing,now=82*RATE),delta==0)
                    if delta:
                        self.assertEqual(b.events,[])
                    else:
                        self.assertEqual(s.tick,89*RATE)
            station.advance(1)
            with self.assertRaisesRegex(ValueError,"no current direct"):
                prepare_echo(station)

    def test_diagnostics_audit_rejects_tampered_guard_or_terminal_event(self):
        s,b,p,t=self.setup_rig()
        self.assertTrue(s.execute(p,np.zeros(24),t,now=1000))
        self.assertEqual(audit_export(s.export()),dict(accepted=1,ready=1,suppressed=0,faulted=0))
        record=json.loads(s.export())
        record["actions"][1]["guard"]=1100
        with self.assertRaisesRegex(ValueError,"violates grant"):
            audit_export(json.dumps(record))
        record=json.loads(s.export())
        record["actions"].pop()
        with self.assertRaisesRegex(ValueError,"incomplete"):
            audit_export(json.dumps(record))

    def test_integrated_cli_records_and_audits_safe_scenarios(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from pathlib import Path
        import tempfile
        from .__main__ import main
        with tempfile.TemporaryDirectory() as tmp:
            trace=Path(tmp)/"trace.json"
            for scenario, status, events in (
                ("pass",0,4),("late",1,0),("clipped",1,0),
                ("missing-beacon",1,0),("stale-calibration",1,0),
                ("release-failure",2,3),("audio-failure",2,4),
            ):
                with self.subTest(scenario=scenario):
                    with redirect_stdout(StringIO()):
                        self.assertEqual(main(["bench-sim","--ptt","vox","--scenario",scenario,
                                               "--trace",str(trace)]),status)
                    self.assertEqual(len(json.loads(trace.read_text())["backend_actions"]),events)
                    with redirect_stdout(StringIO()) as out:
                        self.assertEqual(main(["audit-sim",str(trace)]),0)
                    self.assertEqual(json.loads(out.getvalue())["faulted"],int(status==2))
                    trace.unlink()

    def test_only_live_station_grant_can_authorize_the_offline_service(self):
        station=hf.Station("N3SIM","N0SIM",("N1SIM","N4SIM"))
        station.advance(1)
        slot=hf.Slot(station.call,7,22000,42000)
        with self.assertRaisesRegex(ValueError,"no usable"):
            permit_from_station(station,slot,8000)
        station.hear_beacon(hf.Beacon(1,1,1,"N0SIM",0x82,(slot,),(station.call,)))
        p=permit_from_station(station,slot,8000)
        self.assertEqual((p.grant.start,p.grant.clear_by),(896000,1056000))
        rig=MockRig("cat")
        s=RadioService(rig,8000)
        s.set_authority(p.authority)
        newer=replace(p.authority,generation=2,cycle=2,controller="N1SIM")
        self.assertTrue(s.set_authority(newer))
        self.assertFalse(s.set_authority(p.authority))
        self.assertFalse(s.execute(p,np.zeros(8),Timing("cat",8000,1,1,1,1100000),now=p.grant.start))
        self.assertEqual(rig.events,[])
        station.advance(2)
        with self.assertRaisesRegex(ValueError,"no usable"):
            permit_from_station(station,slot,8000)


if __name__=="__main__":
    unittest.main()
