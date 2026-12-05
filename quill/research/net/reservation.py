"""Protected HF beacon lane map and per-listener reservation expiry."""
from collections import Counter, OrderedDict, deque
from dataclasses import dataclass, replace
import random

from discovery import keyed_seconds
from net_sim import percentile
from shared_net import SharedNet
from traffic import N

CYCLE = 90


def decode_map(field):
    mask = int.from_bytes(field, "big")
    if len(field) != 2 or mask >> 9 or mask.bit_count() not in (2, 3):
        raise ValueError("invalid HF reservation map")
    return tuple(i for i in range(9) if mask & (1 << i))


@dataclass(frozen=True)
class Beacon:
    acks: dict
    field: bytes
    admissions: tuple
    echo_member: int | None = None


class LaneLease:
    def __init__(self, renewal_window=0):
        self.renewal_window = renewal_window
        self.until = 0
        self.cycle = -1
        self.reserved = ()

    def refresh(self, field, cycle, beacon_lane):
        reserved = decode_map(field)
        if beacon_lane not in reserved:
            raise ValueError("beacon lane missing from reservation")
        if cycle > self.cycle:
            self.reserved = reserved
            self.cycle = cycle
            self.until = (cycle+3)*CYCLE + self.renewal_window

    def blocks(self, lane, time):
        return time < self.until and lane in self.reserved


class ReservationNet(SharedNet):
    def __init__(self, seed, first, count=2, *, avoid=True, cold=False, listen_first=False):
        super().__init__(seed, first, 9)
        self.selected = {2:(1,7), 3:(1,4,7)}[count]
        self.control_lane = self.selected[0]
        self.data_lanes = self.selected[1:] if cold else self.selected
        self.field = sum(1 << lane for lane in self.selected).to_bytes(2, "big")
        self.listen_first = listen_first
        self.leases = [LaneLease(22 if listen_first else 0) for _ in range(first)]
        self.avoid = avoid
        self.cold = cold
        self.rotation = deque()
        self.waiting = OrderedDict()
        self.admitted = {}
        self.grants = {}
        self.retry_cycle = Counter()
        self.tries = Counter()
        self.busy_retries = Counter()

    def select_lane(self, source, kind, seq, original, time):
        if self.listen_first and time < 22:
            return None
        lease = self.leases[source]
        if not self.avoid or not lease.blocks(original, time):
            return original
        if kind == "reply":
            self.counts["reply_deferred"] += 1
            return None
        free = [i for i in range(self.lanes) if not lease.blocks(i,time)]
        self.counts["reselected"] += 1
        return random.Random(f"free/{self.seed}/{source}/{seq}/{kind}").choice(free)

    def opportunities(self):
        if not self.cold:
            yield from super().opportunities()
            return
        # Candidate time slots only. Actual senders depend on heard requests,
        # announced admissions and grants, resolved at dispatch.
        for cycle in range(24):
            start = cycle*CYCLE
            beacon, allow = self.authority.cycle(cycle)
            if not beacon:
                continue
            controller = self.base + int(self.authority.epoch > 1)
            self.controller[cycle] = controller
            yield start, controller, cycle, self.control_lane, 0., "beacon" if allow else "recovery_beacon"
            if not allow:
                continue
            wide = cycle%3 == 0
            data_start = start+self.data_start(cycle)
            for slot in range(self.data_rows(cycle)*len(self.data_lanes)):
                row, index = divmod(slot,len(self.data_lanes))
                yield data_start+20*row, slot, cycle, self.data_lanes[index], 0., "grant"
            # One contention window per candidate per cycle. Wide joins select any
            # announced lane. The narrow channel stays clear of DATA.
            for member in range(N):
                rng = random.Random(f"hf_join/{self.seed}/{cycle}/{member}")
                broad = wide and rng.random()<.7
                lane = rng.choice(self.selected) if broad else self.control_lane
                end = self.data_start(cycle) if broad else 89
                t = start + rng.uniform(self.join_start(cycle),end-keyed_seconds(12))
                yield t,self.first+member,cycle,lane,0., "wide_join" if broad else "narrow_join"

    def try_join(self, kind, source, cycle, lane, time, busy):
        member = source-self.first
        if member in self.admitted or cycle < self.retry_cycle[member]:
            return None, None
        if kind == "wide_join" and self.heard_grant.get(member)!=cycle:
            return None, None
        rng = random.Random(f"persist/{self.seed}/{cycle}/{member}/{time:.6f}")
        keyed = keyed_seconds(12)
        if busy or rng.random() >= .25:
            delay = .2
            if busy:
                key = (cycle,member)
                self.busy_retries[key] = min(4,self.busy_retries[key]+1)
                delay *= rng.randint(1,2**self.busy_retries[key])
            end = cycle*CYCLE + (self.data_start(cycle) if kind=="wide_join" else 89)
            retry = (time+delay,source,cycle,lane,0.,kind) if time+delay+keyed<=end else None
            return None, retry
        self.tries[member] += 1
        self.retry_cycle[member] = cycle + rng.randint(1,min(4,2**self.tries[member]))
        return (member,keyed), None

    def prepare(self, kind, source, cycle):
        if kind == "data" and self.cold and source-self.first not in self.admitted:
            return None
        payload = super().prepare(kind, source, cycle)
        if not kind.endswith("beacon"):
            return payload
        acks, _ = payload
        admissions = ()
        grant_count = 0
        if kind == "beacon":
            grant_count = self.data_rows(cycle)*len(self.data_lanes)
            if self.cold:
                admissions = tuple(list(self.waiting)[:2])
                for member in admissions:
                    del self.waiting[member]
                    if member not in self.rotation:
                        self.rotation.append(member)
                grant_count = 0
                for row in range(self.data_rows(cycle)):
                    for i in range(min(len(self.data_lanes), len(self.rotation))):
                        member = self.rotation[0]
                        self.rotation.rotate(-1)
                        self.grants[cycle,row*len(self.data_lanes)+i] = self.first+member
                        grant_count += 1
        size = 46 + len(self.field) + 8*grant_count + 6*len(admissions) + sum(map(len,acks.values()))
        keyed = keyed_seconds(size)
        assert keyed<=22
        return Beacon(acks,self.field,admissions), keyed

    def receive(self, burst, snr):
        if burst.kind in ("wide_join","narrow_join"):
            dst = self.controller[burst.sequence]
            if burst.blocked[dst] or snr[burst.source][dst]<-8:
                self.counts["joins_blocked"] += 1
            else:
                self.waiting[burst.packet] = None
            return
        if burst.kind.endswith("beacon"):
            message = burst.packet
            for i, lease in enumerate(self.leases):
                good = random.Random(f"lease/{self.seed}/{burst.sequence}/{i}").random()<.96
                if good and not burst.blocked[i] and snr[burst.source][i]>=-8:
                    lease.refresh(message.field, burst.sequence, burst.lane)
                    self.counts["leases_heard"] += 1
            for member in message.admissions:
                if self.member_heard(burst,snr,member):
                    self.admitted.setdefault(member,burst.end)
            burst = replace(burst,packet=message.acks)
        super().receive(burst,snr)

    def results(self):
        return dict(**super().results(), leases_heard=self.counts["leases_heard"],
                    reselected=self.counts["reselected"],reply_deferred=self.counts["reply_deferred"],
                    joined=len(self.admitted) if self.cold else N,
                    join_attempts=sum(self.tries.values()), joins_blocked=self.counts["joins_blocked"],
                    join_p95_s=percentile(list(self.admitted.values()),.95),
                    **{f"joined_{m}m":sum(t<=m*60 for t in self.admitted.values()) if self.cold else N
                       for m in (5,10,20,36)})
