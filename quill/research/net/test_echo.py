import unittest
from dataclasses import replace

from discovery import Airborne
from echo_trials import CYCLE, DURATION, ECHO, NET_ID, OFFSET, TAG, EchoStudy, allowed_echo_ms, unpack_echo
from reservation import ReservationNet
from traffic import CASES, run
from transport import protect


class EchoTests(unittest.TestCase):
    def test_wire_validation_and_original_expiry(self):
        field = bytes.fromhex("0082")
        packet = protect(ECHO.pack(TAG,NET_ID,1,0,field))
        self.assertEqual(len(packet),12)
        self.assertEqual(unpack_echo(packet,0,OFFSET,7,compact=False),(1,field))
        for bad, cycle, start, lane in (
                (packet[:-1],0,OFFSET,7), (protect(b"x"),0,OFFSET,7),
                (packet,1,CYCLE+OFFSET,7), (packet,0,OFFSET-1,7), (packet,0,OFFSET,1),
                (protect(ECHO.pack(TAG,NET_ID,1,0,b"\x00\x81")),0,OFFSET,7)):
            with self.assertRaises(ValueError):
                unpack_echo(bad,cycle,start,lane,compact=False)
        net = EchoStudy(4100,1,transition_ms=1000,option="original")
        levels = [[0.]*15 for _ in range(15)]
        echo = Airborne(OFFSET,OFFSET+DURATION,1,7,packet,[False]*15,"echo",0)
        net.receive(echo,levels)
        self.assertEqual(net.leases[0].until,3*CYCLE)
        self.assertFalse(net.direct_copy)  # echo recipients cannot echo again
        net.receive(replace(echo,start=OFFSET+CYCLE,end=OFFSET+CYCLE+DURATION),levels)
        self.assertEqual(net.leases[0].until,3*CYCLE)

    def test_only_designated_direct_receiver_can_echo(self):
        net = EchoStudy(4100,1,transition_ms=1000)
        levels = [[0.]*15 for _ in range(15)]
        wire, duration = net.prepare("beacon",net.base,0)
        self.assertIsNotNone(wire.echo_member)
        delegate = net.first+wire.echo_member
        blocked = [False]*15
        blocked[delegate] = True
        beacon = Airborne(0,duration,net.base,1,wire,blocked,"beacon",0)
        net.receive(beacon,levels)
        self.assertIsNone(net.prepare("echo",delegate,0))
        net.receive(replace(beacon,blocked=[False]*15),levels)
        self.assertIsNotNone(net.prepare("echo",delegate,0))
        self.assertIsNone(net.prepare("echo",delegate,1))
        self.assertIsNone(net.prepare("echo",delegate+1,0))

    def test_guard_inclusive_boundary_and_fail_closed(self):
        self.assertEqual(allowed_echo_ms(1440,0,0),7000)
        self.assertIsNone(allowed_echo_ms(1440.01,0,0))
        self.assertEqual(allowed_echo_ms(1356,50,34),6916)
        self.assertIsNone(allowed_echo_ms(1356,50,35))
        for value in (None,-1,float("nan"),float("inf")):
            self.assertIsNone(allowed_echo_ms(value,0,0))
        net = EchoStudy(4100,1,option="original")
        self.assertTrue(net.echo)
        self.assertFalse(EchoStudy(4100,1,3).echo)
        packet = protect(ECHO.pack(TAG,NET_ID,1,0,bytes.fromhex("0082")))
        net.direct_copy[1,0] = packet
        self.assertIsNone(net.prepare("echo",1,0,start=OFFSET))
        net.transition_ms = 1184
        self.assertIsNone(net.prepare("echo",1,0,start=OFFSET+.001))
        self.assertEqual(net.prepare("echo",1,0,start=OFFSET),(packet,7))
        with self.assertRaises(ValueError):
            unpack_echo(packet,0,OFFSET,7,OFFSET+7.001,compact=False)
        with self.assertRaises(ValueError):
            unpack_echo(packet,0,OFFSET,7,OFFSET+5,compact=False)
        self.assertEqual(net.counts["echo_suppressed"],2)
        self.assertEqual(net.counts["echo_tx"],1)

    def test_approved_defaults(self):
        self.assertEqual(ReservationNet(1,12).selected,(1,7))
        self.assertEqual(ReservationNet(1,12,3).selected,(1,4,7))
        slow = (*CASES[4][:-1],3200)
        default = run(4100,slow)
        self.assertEqual(default,run(4100,slow,vhf_slot_ms=4000,vhf_period_ms=18000))
        self.assertEqual(default["cycles"],120)
        self.assertGreater(default["joined"],0)

    def test_compact_echo_wire_and_guard(self):
        field = bytes.fromhex("0082")
        raw = ECHO.pack(TAG, NET_ID, 1, 0, field)
        packet = protect(raw[1:])
        self.assertEqual(len(packet), 11)
        self.assertEqual(unpack_echo(packet, 0, OFFSET, 7, compact=True), (1, field))
        for bad in (protect(raw), packet[:-1] + bytes([packet[-1] ^ 1])):
            with self.assertRaises(ValueError):
                unpack_echo(bad, 0, OFFSET, 7, compact=True)
        with self.assertRaises(ValueError):
            unpack_echo(packet, 0, OFFSET, 7, compact=False)
        net = EchoStudy(4100, 1, transition_ms=1440)
        levels = [[0.] * 15 for _ in range(15)]
        beacon, duration = net.prepare("beacon", net.base, 0)
        net.receive(Airborne(0, duration, net.base, 1, beacon, [False]*15, "beacon", 0), levels)
        delegate = net.first + beacon.echo_member
        self.assertEqual(net.prepare("echo", delegate, 0, start=82), (packet, 7.))
        self.assertIsNone(net.prepare("echo", delegate, 0, start=82.001))

    def test_alternate_slot_boundaries_and_original_expiry(self):
        earlier = EchoStudy(4100, 1, option="earlier")
        self.assertEqual(earlier.data_start(3) + 20 * earlier.data_rows(3), earlier.offset)
        self.assertEqual(earlier.offset + earlier.window_ms / 1000, 89)
        net = EchoStudy(4100, 1, option="next", transition_ms=2184)
        net.controller.update({2: net.base, 3: net.base, 4: net.base + 1})
        self.assertEqual((net.join_start(2), net.join_start(3), net.join_start(4)), (22, 30, 22))
        self.assertEqual(net.data_rows(3), 1)
        raw = ECHO.pack(TAG, NET_ID, 1, 2, bytes.fromhex("0082"))
        packet = protect(raw)
        start = 2*CYCLE + net.offset
        net.direct_copy[1, 2] = packet
        self.assertIsNone(net.prepare("echo", 1, 2, start=start))
        net.heard_grant[0] = 3
        self.assertEqual(net.prepare("echo", 1, 2, start=start), (packet, 8.))
        echo = Airborne(start, start+8, 1, 7, packet, [False]*15, "echo", 2)
        net.receive(echo, [[0.]*15 for _ in range(15)])
        self.assertEqual(net.leases[0].until, 5*CYCLE)
