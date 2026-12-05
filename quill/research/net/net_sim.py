#!/usr/bin/env python3
"""Seeded discrete-event study of QUILL's scheduled net (simulation only)."""
import argparse
import csv
import hashlib
import heapq
import math
import random
import statistics
from collections import deque
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path


@dataclass(frozen=True)
class Profile:
    name: str
    lanes: int
    control_Bps: float
    join_Bps: float
    data_Bps: float
    burst_ms: int
    guard_ms: int
    data_slot_ms: int
    normal_window_ms: int

    def air(self, payload, rate):
        return self.burst_ms + math.ceil(1000 * payload / rate)


HF = Profile("HF", 5, 17, 8, 17, 450, 200, 12000, 0)
HF4 = replace(HF, lanes=4)
VHF = Profile("VHF FM", 1, 80, 80, 80, 350, 150, 2000, 1800)


@dataclass
class Station:
    arrival: int
    joined: int | None = None
    bytes: int = 0
    retry_cycle: int = 0
    ack_misses: int = 0
    good: bool = True
    heard_beacon: bool = False


@dataclass
class Burst:
    station: int
    end: int
    collision: bool = False


def jain(xs):
    return sum(xs)**2 / (len(xs)*sum(x*x for x in xs)) if xs and any(xs) else None


def percentile(values, q):
    if not values:
        return None
    xs = sorted(values)
    k = (len(xs)-1)*q
    a, b = math.floor(k), math.ceil(k)
    return xs[a] + (xs[b]-xs[a])*(k-a)


def contend(rng, profile, stations, hear, start, stop, lanes, cycle, p, attempts, decode,
            *, eligible=None, airtime_ms=None):
    """Half-open TX intervals; events at the same instant cannot sense each other."""
    if not lanes or stop <= start:
        return set()
    rng_shuffle = list(range(len(stations)))
    rng.shuffle(rng_shuffle)
    first, sequence = [], 0
    slot = 200
    accepted = set()
    active = {ch: [] for ch in lanes}

    # 8-byte hand-raise + assumed 4-byte per-burst framing; no separate ACK packet.
    airtime = profile.air(12, profile.join_Bps) if airtime_ms is None else airtime_ms
    for i in rng_shuffle:
        s = stations[i]
        if eligible is not None and i not in eligible:
            continue
        if s.joined is not None or s.retry_cycle > cycle or s.arrival >= stop:
            continue
        # HF narrow discovery is allowed without a beacon; the caller prefilters
        # broad-window and FM stations via eligibility.
        t = max(start, s.arrival)
        t = start + ((t-start+slot-1)//slot)*slot + rng.randrange(2**(1+s.ack_misses))*slot
        sequence += 1
        heapq.heappush(first, (t, sequence, i, rng.choice(lanes), 0))

    while first:
        t = first[0][0]
        if t + airtime > stop:
            break
        group = []
        while first and first[0][0] == t:
            group.append(heapq.heappop(first))
        for ch in lanes:
            remaining = []
            for x in active[ch]:
                if x.end <= t:
                    attempts.append(x.collision)
                    if not x.collision and decode(x.station):
                        accepted.add(x.station)
                else:
                    remaining.append(x)
            active[ch] = remaining
        starts = {ch: [] for ch in lanes}
        for _, _, i, ch, exponent in group:
            if any(hear[i][x.station] for x in active[ch]):
                delay = rng.randint(1, min(16, 2**(exponent+1))) * slot
                sequence += 1
                heapq.heappush(first, (t+delay, sequence, i, ch, min(exponent+1, 3)))
            elif rng.random() >= p:
                sequence += 1
                heapq.heappush(first, (t+slot, sequence, i, ch, exponent))
            else:
                # Once transmitted, wait for the relevant ACK before retrying.
                stations[i].retry_cycle = cycle+1
                stations[i].ack_misses = min(3,stations[i].ack_misses+1)
                starts[ch].append(Burst(i, t+airtime))
        for ch in lanes:
            if starts[ch]:
                all_bursts = active[ch]+starts[ch]
                if len(all_bursts)>1:
                    for x in all_bursts:
                        x.collision = True
                active[ch] = all_bursts
    for remaining in active.values():
        for x in remaining:
            attempts.append(x.collision)
            if not x.collision and decode(x.station):
                accepted.add(x.station)
    return accepted


def run(*, profile, n, cycle_s, window_s, every, hidden, seed, cycles=24,
        p=.375, fade_bad_fraction=.18, coherence_s=35, cohorts=1):
    rng = random.Random(seed)
    period, wide_window = int(cycle_s*1000), int(window_s*1000)
    stations = [Station(rng.randrange(2*period)) for _ in range(n)]
    cohort_ids = [int.from_bytes(hashlib.blake2s(f"station:{i}".encode(), digest_size=4).digest(), "little") % cohorts
                  for i in range(n)]
    hear = [[i==j or hidden=="none" or (hidden=="partial" and i//4==j//4)
             for j in range(n)] for i in range(n)]
    pending, rr = set(), deque()
    attempts, data_frames, lost_frames = [], 0, 0
    air_control, offered_data_bytes = 0, 0
    for s in stations:
        s.good = rng.random() >= fade_bad_fraction
    memory = math.exp(-cycle_s/coherence_s)
    for c in range(cycles):
        start, end = c*period, (c+1)*period
        wide = c % every == 0 and wide_window > 0
        for i, s in enumerate(stations):
            if c and rng.random() >= memory:
                s.good = rng.random() >= fade_bad_fraction
            s.heard_beacon = s.arrival <= start and rng.random() < (.995 if s.good else .65)

        def join_decode(i):
            return rng.random() < (.985 if stations[i].good else .40)

        def join_phase(left, right, lanes, beacon_required):
            # Contention works on the actual stations; temporarily park ineligible ones.
            parked = {}
            for i, s in enumerate(stations):
                if ((beacon_required and not s.heard_beacon) or cohort_ids[i]!=c%cohorts) and s.retry_cycle <= c:
                    parked[i] = s.retry_cycle
                    s.retry_cycle = c+1
            got = contend(rng, profile, stations, hear, left, right, lanes, c, p, attempts, join_decode)
            for i, retry in parked.items():
                stations[i].retry_cycle = retry
            return got

        def apply_acks(now):
            ids = sorted(pending)
            rng.shuffle(ids)
            ids = ids[:min(12,n)]
            for i in ids:
                if stations[i].heard_beacon and rng.random() < (.995 if stations[i].good else .65):
                    if stations[i].joined is None:
                        stations[i].joined = now
                        rr.append(i)
                    pending.discard(i)
            return ids

        # Control reserves space for 12 ACK tokens and one short grant per usable
        # data grid cell. Counts are fixed maxima so peers can predict boundaries.
        w = wide_window if wide else profile.normal_window_ms
        phase = profile.data_slot_ms
        hf = profile.name == "HF"
        data_lanes = profile.lanes-1 if hf else 1
        est_grid = max(0,(period-w-profile.air(20+4*min(12,n),profile.control_Bps)
                          -2*profile.guard_ms)//phase)*data_lanes
        control = profile.air(20+4*min(12,n)+5*est_grid,profile.control_Bps)
        if hf:
            data_start = start+control+profile.guard_ms+w
            apply_acks(start+control)
            if wide:
                pending.update(join_phase(start+control+profile.guard_ms,
                                          min(data_start,end), tuple(range(profile.lanes)), True))
            # Lane 0 carries narrow contention in the normal/data phase. Controller
            # cannot receive it during beacon, wide-reservation guard or its own TX.
            pending.update(join_phase(data_start,end-profile.guard_ms,(0,),False))
        else:
            beacon = profile.air(20, profile.control_Bps)
            sched = profile.air(4*min(12,n)+5*est_grid,profile.control_Bps)
            data_start = start+beacon+2*profile.guard_ms+w+sched
            pending.update(join_phase(start+beacon+profile.guard_ms,
                                      min(start+beacon+profile.guard_ms+w,end),(0,),True))
            apply_acks(data_start-profile.guard_ms)
            control = beacon+sched
        air_control += control
        grid = max(0,(end-data_start-profile.guard_ms)//phase)*data_lanes
        assert grid <= est_grid
        # Fill each time row from the round-robin queue; a station is never
        # assigned two simultaneous lanes (single half-duplex transceiver).
        schedule_count = (grid // data_lanes)*min(data_lanes,len(rr))
        for _ in range(schedule_count):
            i = rr.popleft()
            rr.append(i)
            s = stations[i]
            rate = profile.data_Bps * (1 if s.good else .5)
            usable = max(0,math.floor((phase-profile.burst_ms-profile.guard_ms)*rate/1000)-12)
            offered_data_bytes += usable
            data_frames += 1
            if not s.heard_beacon or rng.random() >= (.98 if s.good else .65):
                lost_frames += 1
            else:
                s.bytes += usable
    latency = [(s.joined-s.arrival)/1000 for s in stations if s.joined is not None]
    seen = [s.bytes for s in stations if s.joined is not None]
    return dict(profile=profile.name,lanes=profile.lanes,n=n,cycle_s=cycle_s,window_s=window_s,every=every,
                hidden=hidden,seed=seed,p=p,cohorts=cohorts,join_fraction=len(latency)/n,
                join_p50_s=percentile(latency,.5),join_p95_s=percentile(latency,.95),
                attempts=len(attempts),collision_fraction=sum(attempts)/len(attempts) if attempts else None,
                data_frames=data_frames,frame_loss=lost_frames/data_frames if data_frames else None,
                throughput_Bps=sum(s.bytes for s in stations)/(cycles*cycle_s),
                offered_Bps=offered_data_bytes/(cycles*cycle_s),
                jain_all=jain([s.bytes for s in stations]),jain_joined=jain(seen),
                control_fraction=air_control/(period*cycles))


def sweep(out, seeds, cycles):
    rows = []
    for profile, cycle_options, settings in (
        (HF,(60,90,120),((0,3),(20,3),(30,3),(20,2),(20,4))),
        (HF4,(60,90,120),((0,3),(20,3),(30,3),(20,2),(20,4))),
        (VHF,(10,15,20),((0,3),(3,3),(5,3),(3,2),(3,4))),
    ):
        for n, cycle, (window,every), hidden, seed in product(
            (8,24,48),cycle_options,settings,("none","partial","full"),range(seeds)
        ):
            rows.append(run(profile=profile,n=n,cycle_s=cycle,window_s=window,every=every,
                            hidden=hidden,seed=seed,cycles=cycles))
    out.mkdir(parents=True, exist_ok=True)
    with (out/"net_sweep.csv").open("w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    sensitivity = []
    for profile, cycle, window in ((HF,90,20),(HF4,90,20),(VHF,15,3)):
        for n, cohorts, hidden, seed in product((24,48),(1,4,8,16),("partial","full"),range(seeds)):
            sensitivity.append(run(profile=profile,n=n,cycle_s=cycle,window_s=window,
                                   every=3,hidden=hidden,seed=seed,cycles=cycles,cohorts=cohorts))
    with (out/"net_cohort_sensitivity.csv").open("w",newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sensitivity[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sensitivity)
    return rows


def plot(rows, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(3, 3, figsize=(13,9), sharex="col")
    for col, (profile, lanes, period, wide) in enumerate((("HF",5,90,20),("HF",4,90,20),("VHF FM",1,15,3))):
        for mode, ws, ls in (("narrow/base only",0,"--"),("periodic wide",wide,"-")):
            for hidden,color in (("none","#12788e"),("partial","#9f6c16"),("full","#a34152")):
                xx = [8,24,48]
                for ax, metric in zip(axes[:,col], ("collision_fraction","throughput_Bps","join_p95_s")):
                    yy = []
                    for n in xx:
                        subset = [r[metric] for r in rows if r["profile"]==profile and
                                  r["lanes"]==lanes and r["n"]==n and r["cycle_s"]==period and r["window_s"]==ws
                                  and r["every"]==3 and r["hidden"]==hidden and r[metric] is not None]
                        yy.append(statistics.mean(subset) if subset else float("nan"))
                    ax.plot(xx,yy,linestyle=ls,color=color,marker="o",label=f"{hidden} hidden / {mode}")
        axes[0,col].set_title(f"{profile} ({lanes} lanes): {period} s cycle")
        axes[0,col].set_ylabel("Overlapped hand-raises / attempts")
        axes[0,col].set_ylim(0,1)
        axes[1,col].set_ylabel("Delivered goodput (B/s)")
        axes[2,col].set_ylabel("Join p95 given success (s)")
        axes[2,col].set_xlabel("Stations")
        for ax in axes[:,col]:
            ax.grid(alpha=.25)
    handles, labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="lower center",ncol=3,fontsize=8)
    fig.suptitle("QUILL net simulation: hidden terminals and check-in capacity")
    fig.tight_layout(rect=(0,.09,1,.95))
    fig.savefig(out/"net_sweep.png",dpi=145)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path("net-results"))
    p.add_argument("--seeds",type=int,default=12)
    p.add_argument("--cycles",type=int,default=24)
    p.add_argument("--no-plot",action="store_true")
    args = p.parse_args()
    if args.seeds<1 or args.cycles<3:
        p.error("Need >=1 seed and >=3 cycles")
    rows = sweep(args.out,args.seeds,args.cycles)
    if not args.no_plot:
        plot(rows,args.out)
    print(f"{len(rows)} baseline runs plus {48*args.seeds} cohort sensitivity runs written to {args.out}")


if __name__=="__main__":
    main()
