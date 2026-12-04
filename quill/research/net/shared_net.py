"""Established HF net sharing the discovery passband and collision engine."""
from collections import Counter, OrderedDict
import random

from discovery import keyed_seconds
from traffic import Authority, N, SIZES
from transport import Inbox, Transfer


class SharedNet:
    def __init__(self, seed, first, lanes):
        self.seed = seed
        self.first = first
        self.lanes = lanes
        self.base = first+N
        self.authority = Authority(2, 2, 0)
        self.inbox = Inbox()
        self.acks = OrderedDict()
        self.counts = Counter()
        self.heard_grant = {}
        self.delivered = set()
        self.bodies = [random.Random(f"body/{seed}/{i}").randbytes(SIZES[i%3]) for i in range(N)]
        self.senders = [Transfer(body, (1,i+1,1), 4, compact=True) for i,body in enumerate(self.bodies)]
        self.controller = {}
        self.broad_window_s = 20
        self.control_lane = 0
        self.data_lanes = (1, lanes//2, lanes-2)

    def positions(self):
        rng = random.Random(f"net_positions/{self.seed}")
        return [(rng.uniform(.3,.7), rng.uniform(.3,.7)) for _ in self.senders] + [(.5,.5),(.52,.51)]

    def join_start(self, cycle):
        return 22

    def data_start(self, cycle):
        return self.join_start(cycle) + (self.broad_window_s if cycle%3 == 0 else 0)

    def data_rows(self, cycle):
        return min(2, int((89-self.data_start(cycle))//20))

    def opportunities(self):
        rotation = 0
        for cycle in range(24):
            start = cycle*90
            beacon, allow = self.authority.cycle(cycle)
            if not beacon:
                continue
            controller = self.base + int(self.authority.epoch > 1)
            self.controller[cycle] = controller
            yield start, controller, cycle, self.control_lane, 0., "beacon" if allow else "recovery_beacon"
            if not allow:
                continue
            data = start + self.data_start(cycle)
            for row in range(self.data_rows(cycle)):
                for lane in self.data_lanes:
                    yield data+20*row, self.first+rotation, cycle, lane, 0., "data"
                    rotation = (rotation+1)%N

    def prepare(self, kind, source, cycle):
        if kind.endswith("beacon"):
            records = dict(list(self.acks.items())[:2])
            for member in records:
                del self.acks[member]
            size = 46 + (48 if kind=="beacon" else 0) + 15*len(records)
            keyed = keyed_seconds(size)
            assert keyed <= 22
            return records, keyed
        member = source-self.first
        sender = self.senders[member]
        index = sender.next_index()
        if self.heard_grant.get(member) != cycle or index is None:
            return None
        sender.tries[index] += 1
        self.counts["data_tx"] += 1
        self.counts["retries"] += sender.tries[index] > 1
        return (index, sender.frames[index]), keyed_seconds(124)

    def member_heard(self, burst, snr, member):
        dst = self.first+member
        good = random.Random(f"beacon/{self.seed}/{burst.sequence}/{member}").random() < .96
        return good and not burst.blocked[dst] and snr[burst.source][dst] >= -8

    def receive(self, burst, snr):
        cycle = burst.sequence
        if burst.kind.endswith("beacon"):
            for member, sender in enumerate(self.senders):
                if not self.member_heard(burst, snr, member):
                    self.counts["missed_beacons"] += 1
                    continue
                if burst.kind == "beacon":
                    self.heard_grant[member] = cycle
                if member in burst.packet:
                    sender.apply_ack(burst.packet[member])
            return
        member = burst.source-self.first
        index, packet = burst.packet
        dst = self.controller[cycle]
        sender = self.senders[member]
        good = random.Random(f"data/{self.seed}/{member}/{index}/{sender.tries[index]}").random() < .85
        if burst.blocked[dst]:
            self.counts["blocked_data"] += 1
        if good and not burst.blocked[dst] and snr[burst.source][dst] >= -8:
            ack, body = self.inbox.accept(packet,binding=(1,member+1))
            self.acks[member] = ack
            if body is not None:
                assert body == self.bodies[member] and member not in self.delivered
                self.delivered.add(member)

    def results(self):
        return dict(net_offered=N, net_delivered=len(self.delivered), net_confirmed=sum(s.confirmed for s in self.senders),
                    net_bytes=sum(len(self.bodies[i]) for i in self.delivered),
                    net_tx=self.counts["data_tx"],net_retries=self.counts["retries"],
                    net_blocked=self.counts["blocked_data"], missed_beacons=self.counts["missed_beacons"])
