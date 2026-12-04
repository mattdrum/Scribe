"""Paired hidden-station measurements for a single-hop reservation echo."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from dataclasses import replace
import math
import random
import struct

from discovery import keyed_seconds, simulate
from reservation import CYCLE, ReservationNet, decode_map
from reservation_trials import write
from shared_qso import DirectedPairs
from traffic import N
from transport import checked, protect

# Experimental control record. One recognized net, continuous cycle numbers.
ECHO = struct.Struct("!BHBH2s")
TAG = 0x32
NET_ID = 1
OFFSET = 82
GUARD_START = 89
DURATION = keyed_seconds(ECHO.size+4)  # nominal occupancy for archived trials
WAVEFORM_MS = round(1000 * (DURATION - 1.0))
WINDOW_MS = 1000 * (GUARD_START - OFFSET)


def allowed_echo_ms(transition_ms, uncertainty_ms, late_ms, *, waveform_ms=round(1000*(keyed_seconds(11)-1)), window_ms=WINDOW_MS):
    """Return the bounded occupied time; None means suppress before PTT.

    transition_ms covers PTT request to waveform start, then waveform end to
    carrier clear and required RX recovery. Keep clock/measurement allowance
    and actual nonnegative dispatch lateness separate from radio occupancy.
    """
    values = (transition_ms, uncertainty_ms, late_ms)
    if any(x is None or not math.isfinite(x) or x < 0 for x in values):
        return None
    occupied = waveform_ms + math.ceil(transition_ms)
    if occupied + math.ceil(uncertainty_ms) + math.ceil(late_ms) > window_ms:
        return None
    return occupied


def unpack_echo(packet, cycle, start, lane, end=None, *, offset=OFFSET, window_ms=WINDOW_MS, compact=True):
    raw = checked(packet)
    if compact:
        raw = bytes([TAG]) + raw
    if len(raw) != ECHO.size:
        raise ValueError("invalid echo length")
    tag, net_id, generation, origin, bitmap = ECHO.unpack(raw)
    lanes = decode_map(bitmap)
    if end is None:
        end = start + keyed_seconds(len(packet))
    if (tag != TAG or net_id != NET_ID or generation == 0 or origin != cycle
            or not cycle*CYCLE+offset <= start < end <= cycle*CYCLE+offset+window_ms/1000
            or end-start + 1e-9 < keyed_seconds(len(packet))-1
            or 1 not in lanes or lane != lanes[-1]):
        raise ValueError("invalid reservation echo")
    return generation, bitmap


class EchoStudy(ReservationNet):
    def __init__(self, seed, stations, count=2, *, cold=False, echo=None,
                 transition_ms=None, uncertainty_ms=0, option="compact"):
        super().__init__(seed,stations,count,cold=cold)
        self.offset, self.window_ms = {
            "original": (82,7000), "compact": (82,7000),
            "earlier": (81.75,7250), "next": (CYCLE+22,8000),
        }[option]
        self.option = option
        if option == "earlier":
            self.broad_window_s = 19.75
        self.echo = count == 2 if echo is None else echo
        self.transition_ms = transition_ms
        self.uncertainty_ms = uncertainty_ms
        self.direct_copy = {}
        self.generation = [0]*stations
        self.hidden_victims = set()

    def next_slot(self, cycle):
        return (self.option == "next" and cycle-1 in self.controller
                and self.controller[cycle-1] == self.controller[cycle])

    def join_start(self, cycle):
        return 30 if self.next_slot(cycle) else 22

    def opportunities(self):
        for event in super().opportunities():
            yield event
            start, _, cycle, _, _, kind = event
            if kind.endswith("beacon"):
                origin = cycle-1 if self.option == "next" else cycle
                if self.echo and (self.option != "next" or self.next_slot(cycle)):
                    # Only the named member can prepare a packet.
                    for i in range(N):
                        yield origin*CYCLE+self.offset,self.first+i,origin,self.selected[-1],0.,"echo"
                yield start+89,0,cycle,0,0.,"lease_sample"

    def prepare(self, kind, source, cycle, *, start=None):
        if kind == "echo":
            packet = self.direct_copy.get((source,cycle))
            if packet is None:
                return None
            if self.option == "next" and self.heard_grant.get(source-self.first) != cycle+1:
                return None
            scheduled = cycle*CYCLE + self.offset
            late_ms = 1000*(start-scheduled) if start is not None else 0
            occupied = allowed_echo_ms(self.transition_ms,self.uncertainty_ms,late_ms,
                                       waveform_ms=round(1000*(keyed_seconds(len(packet))-1)),
                                       window_ms=self.window_ms)
            if occupied is None:
                self.counts["echo_suppressed"] += 1
                return None
            self.counts["echo_tx"] += 1
            return packet, occupied/1000
        result = super().prepare(kind,source,cycle)
        if not self.echo or not kind.endswith("beacon"):
            return result
        beacon, _ = result
        roster = sorted(self.rotation) if self.cold else list(range(N))
        member = roster[cycle%len(roster)] if roster else None
        grants = (sum(c==cycle for c,slot in self.grants) if self.cold
                  else self.data_rows(cycle)*len(self.data_lanes) if kind=="beacon" else 0)
        # Always charge the one-byte assignment, including "no delegate".
        size = 49 + 8*grants + 6*len(beacon.admissions) + sum(map(len,beacon.acks.values()))
        keyed = keyed_seconds(size)
        assert keyed <= 22 and OFFSET+DURATION <= 89
        return replace(beacon,echo_member=member),keyed

    def receive(self, burst, snr):
        cycle = burst.sequence
        if burst.kind == "echo":
            try:
                cycle = int(burst.start//CYCLE) - int(self.option == "next")
                generation, bitmap = unpack_echo(burst.packet,cycle,burst.start,burst.lane,burst.end,
                                                 offset=self.offset,window_ms=self.window_ms,
                                                 compact=self.option=="compact")
            except ValueError:
                return
            for i, lease in enumerate(self.leases):
                good = random.Random(f"echo/{self.seed}/{cycle}/{i}").random()<.96
                if (good and not burst.blocked[i] and snr[burst.source][i]>=-8
                        and generation>=self.generation[i]):
                    lease.refresh(bitmap,cycle,self.control_lane)
                    self.generation[i] = generation
            return
        if burst.kind.endswith("beacon"):
            generation = 1 + (burst.source-self.base)
            if self.echo:
                member = burst.packet.echo_member
                eligible = not self.cold or member in self.admitted or member in burst.packet.admissions
                if member is not None and eligible and self.member_heard(burst,snr,member):
                    raw = ECHO.pack(TAG,NET_ID,generation,cycle,burst.packet.field)
                    self.direct_copy[self.first+member,cycle] = protect(raw[1:] if self.option=="compact" else raw)
            super().receive(burst,snr)
            for i, lease in enumerate(self.leases):
                if lease.cycle==cycle:
                    self.generation[i] = generation
        else:
            super().receive(burst,snr)

    def sample_leases(self, cycle, time, snr):
        ctl = self.controller[cycle]
        for i,lease in enumerate(self.leases):
            group = "hidden" if snr[ctl][i]<-8 else "visible"
            self.counts[group+"_samples"] += 1
            self.counts[group+"_uncovered"] += not lease.blocks(self.control_lane,time)

    def observe_heartbeat(self, burst, snr):
        ctl = self.controller.get(int(burst.start//CYCLE))
        if ctl is None or snr[ctl][burst.source]>=-8:
            return
        for dst in range(self.first):
            if dst!=burst.source and snr[burst.source][dst]>=-8:
                self.counts["hidden_hb_rx"] += 1
                self.counts["hidden_hb_blocked"] += burst.blocked[dst]

    def observe_overlap(self, first, second, snr):
        if first.lane != second.lane:
            return
        net, outsider = (first,second) if first.source>=self.first else (second,first)
        if outsider.source>=self.first or net.kind not in ("data","beacon","recovery_beacon"):
            return
        ctl = self.controller[net.sequence]
        if snr[ctl][outsider.source]>=-8:
            return
        destinations = (ctl,) if net.kind=="data" else range(self.first,self.base)
        for dst in destinations:
            if snr[outsider.source][dst]>=-10:
                self.hidden_victims.add((net.kind,net.start,net.source,dst))

    def results(self):
        names = ("hidden_samples","hidden_uncovered","visible_samples","visible_uncovered",
                 "hidden_hb_rx","hidden_hb_blocked","echo_tx")
        return dict(**super().results(), **{k:self.counts[k] for k in names},
                    hidden_data_blocks=sum(kind=="data" for kind,*_ in self.hidden_victims),
                    hidden_beacon_blocks=sum(kind!="data" for kind,*_ in self.hidden_victims))


def trial(task):
    seed, n, count, cold, echo = task
    net = EchoStudy(seed,n,count,cold=cold,echo=echo,transition_ms=1000,option="original")
    row = simulate(seed,n,240,True,compact=True,lanes=9,adjacent_db=40.,long_calls=True,
                   full_every=2,sent_cadence=True,net=net,qso=DirectedPairs(seed,n,9))
    return dict(count=count,cold=int(cold),echo=int(echo),**row)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=4100)
    p.add_argument("--runs",type=int,default=24)
    p.add_argument("--output",type=Path,default=Path("results/echo.csv"))
    a = p.parse_args()
    tasks = ((seed,n,count,cold,echo) for n in (12,24,48) for count in (2,3)
             for cold in (False,True) for echo in (False,True) for seed in range(a.seed,a.seed+a.runs))
    with ProcessPoolExecutor(4) as workers:
        write(a.output,workers.map(trial,tasks))
