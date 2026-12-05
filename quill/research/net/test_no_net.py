import unittest

from discovery import HORIZON, simulate
from no_net import Heartbeat, LocalStation, Message, REPLY, STALE_S, token


class NoNetTests(unittest.TestCase):
    def test_heartbeat_and_shared_list(self):
        a, b, c = [LocalStation(x) for x in ("A0SIM", "B1SIM", "C2SIM")]
        hb = Heartbeat(a.call, "FN31", 255, True, report=(token(b.call), -9), interest=0x11)
        raw = hb.pack()
        self.assertEqual(len(raw), 28)
        self.assertEqual(Heartbeat.unpack(raw), hb)
        with self.assertRaises(ValueError):
            Heartbeat.unpack(raw[:-1]+bytes([raw[-1]^1]))
        b.hear(raw, -5, 1.)
        c.receive_list(b.call, b.heard_list(24.), 24.)
        self.assertEqual(c.indirect[b.call, token(a.call)], (4., -5))
        with self.assertRaises(ValueError):
            c.answer(a.call, 7, b"hello", 25)
        with self.assertRaises(ValueError):
            b.answer(a.call, 7, b"hello", STALE_S+2)

    def test_answer_reply_and_net_transition(self):
        a, b = LocalStation("A0SIM"), LocalStation("B1SIM")
        b.hear(Heartbeat(a.call, "FN31", 0, True).pack(), 1, 0)
        response = b.answer(a.call, 42, b"hello", 10)
        from transport import fragments, Inbox
        inbox = Inbox()
        for part in fragments(response, (1, 2, 42)):
            _, envelope = inbox.accept(part)
        self.assertEqual(a.receive(envelope, 11).body, b"hello")
        self.assertFalse(a.heartbeat_due_allowed or b.heartbeat_due_allowed)
        reply = Message(a.call, b.call, 42, b"ready", REPLY).pack()
        self.assertEqual(b.receive(reply, 12).body, b"ready")
        self.assertIsNone(b.receive(reply, 13))
        beacon = a.form_net(123, 100, ["R1SIM", "R2SIM"])
        self.assertEqual(len(beacon), 42)
        self.assertEqual(b.follow_offer(beacon, a.call, 100), (123, 1, 190))
        with self.assertRaises(ValueError):
            b.follow_offer(beacon, a.call, 195)
        a.close_qso(b.call)
        b.close_qso(a.call)
        self.assertFalse(a.heartbeat_due_allowed or b.heartbeat_due_allowed)
        b.leave_net()
        self.assertTrue(b.heartbeat_due_allowed)

    def test_relay_is_opt_in_one_forward_per_copy_and_expires(self):
        relay = LocalStation("R0SIM")
        m = Message("A0SIM", "B1SIM", 10, b"hello", hops=1)
        raw = m.pack()
        relay.receive(raw, 0)
        self.assertFalse(relay.queue)
        relay.receive(raw, 0, relay=True)
        key = next(iter(relay.queue))
        out = relay.forward(key, 3)
        self.assertEqual(Message.unpack(out).hops, 0)
        relay.receive(raw, 4, relay=True)
        self.assertFalse(relay.queue)
        self.assertEqual(LocalStation("B1SIM").receive(out, 5).body, b"hello")
        r = LocalStation("R2SIM")
        r.receive(raw, 0, relay=True)
        self.assertIsNone(r.forward(key, STALE_S))

    def test_discovery_accounting(self):
        r = simulate(4100, 12, 240, True)
        self.assertLessEqual(r["discovered_pairs"], r["reachable_pairs"])
        self.assertEqual(r["sent"]+r["cca_deferred"], r["opportunities"])
        self.assertLessEqual(r["sent"], 12*(1+HORIZON//240))
