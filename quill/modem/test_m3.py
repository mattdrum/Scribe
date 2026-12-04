"""Tests exercise offline boundaries; no real radio or audio device is used."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from . import net_m3 as hf, vhf_m3 as vhf
from .phy import RATE
from .radio import SimRadio


def radio(tail, *, tick=0):
    return SimRadio(tick=tick*RATE//1000, tail=tail*RATE//1000)


def own_station(*, compact=True):
    station = hf.Station("N3SIM","N0SIM",("N1SIM","N4SIM"),compact=compact)
    station.advance(0)
    station.hear_beacon(hf.Beacon(1,1,0,"N0SIM",0x82,
                                 admissions=("N3SIM",),delegate="N3SIM"))
    return station


class NetM3Test(unittest.TestCase):
    def test_crc_flags_queue_identity_collision_and_schedule(self):
        raw = hf.hand_raise("N3SIM/QRP",3,2,64)
        self.assertEqual(len(raw),8)
        self.assertEqual(hf.read_join(raw),(hf.call_token("N3SIM"),3,2,64))
        self.assertEqual(hf.crc8(b"123456789"),0xf4)
        with self.assertRaises(ValueError):
            hf.read_join(raw[:-1]+bytes([raw[-1]^1]))
        queue = hf.JoinQueue(capacity=2)
        self.assertFalse(queue.hear(raw,cycle=1,lane=7,start=22000,end=30000))
        self.assertFalse(queue.hear(raw,cycle=0,lane=7,start=40000,end=43000))
        self.assertTrue(queue.hear(raw,cycle=0,lane=7,start=22000,end=31000))
        self.assertEqual(queue.schedule(1,0x82),((),()))
        self.assertTrue(queue.bind("N3SIM",3,1))
        self.assertFalse(queue.bind("N3SIM/QRP",3,2))
        self.assertFalse(queue.bind("N3SIM",3,1)) # remains held
        other = hf.hand_raise("N6SIM",2)
        self.assertTrue(queue.hear(other,cycle=1,lane=1,start=23000,end=32000))
        self.assertTrue(queue.bind("N6SIM",2,42))
        slots, admitted = queue.schedule(2,0x82)
        self.assertEqual(admitted,("N6SIM",))
        hf.Beacon(1,1,2,"N0SIM",0x82,slots,admitted).validate()
        with self.assertRaises(ValueError):
            hf.Beacon(1,1,2,"N0SIM",0x82,slots+slots).validate()

    def test_fresh_grants_and_expiry_are_independent(self):
        result = hf.hidden_replay()
        self.assertEqual(result["echoed_clear_by_ms"],89000)
        self.assertEqual([c["delegate_grants"] for c in result["replay"]],[0,0,0,1])
        self.assertEqual([c["hidden_avoids_lane_7"] for c in result["replay"]],
                         [True,True,False,False])

    def test_actual_echo_gate_and_guard_boundaries(self):
        cases = [(82000,940,0,0,True),(82000,941,0,0,False),
                 (82034,856,50,0,True),(82035,856,50,0,False),
                 (0,940,0,0,True),(81900,940,0,1,False),
                 (82000,940,None,0,False)]
        for now,tail,uncertainty,cycle,want in cases:
            with self.subTest(now=now,tail=tail,uncertainty=uncertainty,cycle=cycle):
                s,r = own_station(),radio(tail)
                result = s.dispatch_echo(r,now_ms=now,transitions_ms=500+tail,
                                         uncertainty_ms=uncertainty,valid_cycle=cycle)
                self.assertEqual(result is not None,want)
                self.assertEqual(len(r.events),4 if want else 0)
                if want:
                    self.assertTrue(r.tick <= 89*RATE)
                    self.assertIsNone(s.dispatch_echo(r,now_ms=82000,transitions_ms=500+tail,
                                                     uncertainty_ms=0,valid_cycle=0))
        # A busy virtual radio consumes the same budget as explicit lateness.
        s,r = own_station(),radio(940,tick=82001)
        self.assertIsNone(s.dispatch_echo(r,now_ms=82000,transitions_ms=1440,
                                         uncertainty_ms=0,valid_cycle=0))
        self.assertEqual(r.events,[])

    def test_legacy_echo_is_explicitly_profile_bound(self):
        sender = own_station(compact=False)
        result = sender.dispatch_echo(radio(684),now_ms=82000,transitions_ms=1184,
                                      uncertainty_ms=0,valid_cycle=0)
        self.assertEqual(len(result[0]),12)
        self.assertEqual(result[-1],89000)
        sender = own_station(compact=False)
        r = radio(685)
        self.assertIsNone(sender.dispatch_echo(r,now_ms=82000,transitions_ms=1185,
                                               uncertainty_ms=0,valid_cycle=0))
        self.assertEqual(r.events,[])
        compact = hf.Station("N2SIM","N0SIM",("N1SIM","N4SIM"))
        legacy = hf.Station("N2SIM","N0SIM",("N1SIM","N4SIM"),compact=False)
        for listener in compact,legacy:
            listener.advance(0)
        self.assertFalse(compact.hear_echo(*result))
        self.assertTrue(legacy.hear_echo(*result))

    def test_echo_needs_direct_beacon_and_never_creates_grant(self):
        sender = own_station()
        packet, lane, start, end = sender.dispatch_echo(radio(940),now_ms=82000,transitions_ms=1440,
                                                        uncertainty_ms=0,valid_cycle=0)
        listener = hf.Station("N2SIM","N0SIM",("N1SIM","N4SIM"))
        listener.advance(0)
        self.assertFalse(listener.hear_echo(packet[:-1],lane,start,end))
        self.assertFalse(listener.hear_echo(packet,1,start,end))
        self.assertTrue(listener.hear_echo(packet,lane,start,end))
        self.assertFalse(listener.hear_echo(packet,lane,start,end))
        self.assertEqual(listener.grants(),())
        r = radio(940)
        self.assertIsNone(listener.dispatch_echo(r,now_ms=82000,transitions_ms=1440,
                                                uncertainty_ms=0,valid_cycle=0))
        self.assertEqual(r.events,[])
        listener.advance(3)
        self.assertFalse(listener.blocks(7))
        self.assertFalse(listener.hear_echo(packet,lane,start,end))

    def test_failover_holdoff_loop_and_spoofed_generation(self):
        primary, first, second = "N0SIM","N1SIM","N4SIM"
        follower = hf.Station("N3SIM",primary,(first,second))
        follower.advance(0)
        follower.hear_beacon(hf.Beacon(1,1,0,primary,0x82))
        follower.advance(2)
        self.assertFalse(follower.hear_claim(hf.Claim(second,primary,2,0,2)))
        self.assertFalse(follower.hear_claim(hf.Claim(first,primary,99,0,2)))
        self.assertFalse(follower.hear_beacon(hf.Beacon(1,2,2,first,0x82)))
        follower.advance(3)
        for c in (second,first):
            self.assertTrue(follower.hear_claim(hf.Claim(c,primary,2,0,3)))
        winner = min((first,second),key=lambda c:(hf.call_token(c),c))
        self.assertEqual(follower.pending.source,winner)
        follower.advance(4)
        forbidden = hf.Slot("N3SIM",7,22000,42000)
        self.assertFalse(follower.hear_beacon(hf.Beacon(1,2,4,winner,0x82,(forbidden,))))
        self.assertTrue(follower.hear_beacon(hf.Beacon(1,2,4,winner,0x82)))
        self.assertEqual(follower.grants(),())
        follower.advance(5)
        self.assertFalse(follower.hear_beacon(hf.Beacon(1,1,5,primary,0x82)))
        self.assertTrue(follower.hear_beacon(hf.Beacon(1,2,5,winner,0x82,(forbidden,),("N3SIM",))))
        self.assertEqual(follower.grants(),(forbidden,))

    def test_hf_wire_control_rejects_stale_and_ambiguous_records(self):
        from . import hf_control_m3 as w
        roster = ("N1SIM","N4SIM")
        station_names = {1:"N0SIM",2:"N1SIM",3:"N4SIM",4:"N3SIM"}
        slot = hf.Slot("N3SIM",7,22000,42000)
        beacon = hf.Beacon(1,1,1,"N0SIM",0x82,(slot,),("N3SIM",),"N3SIM")
        frame = w.encode_beacon(beacon,station_names,roster,{"N3SIM":5})
        expected = dict(expected_backups=roster, sessions={"N3SIM":5},
                        expected_net=1,expected_cycle=1)
        self.assertEqual(w.decode_beacon(frame,station_names,**expected),beacon)
        for change in (dict(expected_cycle=2),dict(expected_backups=roster[::-1]),
                       dict(sessions={"N3SIM":6})):
            with self.assertRaises(ValueError):
                w.decode_beacon(frame,station_names,**(expected|change))
        with self.assertRaises(ValueError):
            w.decode_beacon(frame,{**station_names,5:"N3SIM/QRP"},**expected)
        corrupt = frame[:-1]+bytes([frame[-1]^1])
        with self.assertRaises(ValueError):
            w.decode_beacon(corrupt,station_names,**expected)
        identity = w.encode_identity("N3SIM/QRP",1,1,1,5,86501)
        self.assertEqual(w.decode_identity(identity,net=1,generation=1,cycle=1),
                         ("N3SIM/QRP",5,86501))
        with self.assertRaises(ValueError):
            w.decode_identity(identity,net=1,generation=2,cycle=1)

    def test_hf_real_grant_controls_m2_data_replay(self):
        from . import granted_m3 as bridge
        from .capture import WIDE_RATE
        from .station import Receiver
        from transport import fragments

        member = hf.Station("N3SIM","N0SIM",("N1SIM","N4SIM"))
        member.advance(1)
        slot = hf.Slot(member.call,7,22000,42000)
        body = bytes(range(96))
        packet, = fragments(body,(1,3,9),compact=True)
        radio = SimRadio(keyup=WIDE_RATE//2,tail=WIDE_RATE//2)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"granted"
            with self.assertRaisesRegex(ValueError,"no fresh"):
                bridge.send_data(member,slot,packet,path,radio)
            self.assertEqual(radio.events,[])
            member.hear_beacon(hf.Beacon(1,1,1,"N0SIM",0x82,(slot,),(member.call,)))
            result = bridge.send_data(member,slot,packet,path,radio)
            self.assertEqual(result["lane"],7)
            self.assertLessEqual(result["clear_by_tick"],bridge.ticks(132000))
            receiver = Receiver((1,3),"N0SIM")
            events = list(bridge.receive_data(member,slot,path,receiver))
            self.assertEqual([e["body"] for e in events],[body])
            self.assertEqual(list(bridge.receive_data(member,slot,path,Receiver((1,4),"N0SIM"))),[])
            with self.assertRaisesRegex(ValueError,"consumed"):
                bridge.send_data(member,slot,packet,Path(tmp)/"retry",radio)
            member.advance(2)
            with self.assertRaisesRegex(ValueError,"no fresh"):
                list(bridge.receive_data(member,slot,path,receiver))

    def test_vhf_exact_pcm_wav_and_time_windows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"offline.wav"
            observed = vhf.demo(path)
            self.assertTrue(path.stat().st_size > 1000)
            self.assertEqual(observed["bytes"],64)
            self.assertEqual(observed["join_slot_ms"],(5800,9800))
            self.assertEqual(observed["idle_guard_ms"],500)
            with self.assertRaises(FileExistsError):
                vhf.demo(path)
        with self.assertRaises(ValueError):
            vhf.decode(np.zeros(2400,dtype="<i2"))
        pcm = vhf.encode(b"crc check")
        # Replace a payload symbol with the opposite tone, leaving CRC alone.
        i = (len(vhf.EXPECT)+16)*vhf.SPS
        block = pcm[i:i+vhf.SPS]
        own = np.argmin(np.square(vhf.TONE*12000-block).sum(axis=1))
        pcm[i:i+vhf.SPS] = (vhf.TONE[1-own]*12000).astype("<i2")
        with self.assertRaises(ValueError):
            vhf.decode(pcm)

    def test_vhf_grants_reject_wrong_request_and_out_of_window(self):
        timing = vhf.Timing(1)
        request = (hf.call_token("N3SIM"),4)
        packet = vhf.control(timing,"N0SIM",admitted=request)
        self.assertEqual(vhf.read_control(packet,expected_call="N0SIM",expected_cycle=1,
                                          request=request),(7800,17500))
        for kwargs in (dict(request=(request[0],5)),dict(expected_cycle=2),
                       dict(expected_call="N1SIM")):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                vhf.read_control(packet,**(dict(expected_call="N0SIM",expected_cycle=1,
                                               request=request)|kwargs))
        # A CRC-valid grant on a second channel is still rejected.
        from zlib import crc32
        raw = bytearray(packet[:-4])
        raw[vhf.CONTROL.size+vhf.ACK.size+3] = 1
        with self.assertRaises(ValueError):
            vhf.read_control(raw+crc32(raw).to_bytes(4,"big"), expected_call="N0SIM",
                             expected_cycle=1,request=request)

    def test_vhf_group_hidden_collisions_and_bound(self):
        timing = vhf.Timing(3)
        candidates = [f"N{i}SIM" for i in range(1,100)]
        rows = [c for c in candidates if timing.join(c)==(5800,9800)]
        opposite = next(c for c in candidates if timing.join(c)==(1800,5800))
        not_allowed = next(c for c in candidates if timing.join(c) is None)
        def attempt(c, **kwargs):
            return vhf.try_join(timing,c,1,**({"heard_beacon":True,"clock_ok":True}|kwargs))
        a,b,c = attempt(rows[0]),attempt(rows[1]),attempt(opposite)
        self.assertTrue(vhf.collides(a,b))
        self.assertFalse(vhf.collides(a,c))
        self.assertEqual(vhf.receive_joins(a,b,c),((hf.call_token(opposite),1,0,0),))
        self.assertIsNone(attempt(rows[0],busy=True))
        self.assertIsNone(attempt(rows[0],heard_beacon=False))
        self.assertIsNone(attempt(rows[0],clock_ok=False))
        self.assertIsNone(attempt(not_allowed))
        # 8 B control candidate plus sync/length/CRC = 140 ms of PCM.
        self.assertIsNotNone(attempt(rows[0],lead=3500,tail=360))
        self.assertIsNone(attempt(rows[0],lead=3500,tail=361))


if __name__ == "__main__":
    unittest.main()
