"""Discrete-event simulation with the REAL Sender and Receiver objects (real packets, real Reed-Solomon, real
NACK timers) over a lossy LoRa link with airtime and optional duty-cycle spacing."""
from __future__ import annotations
import heapq
import random
from dataclasses import dataclass

from .loss import TimeChannel
from .presets import LORA, lora_toa, phy_bytes
from .receiver import Receiver
from .sender import Sender


def session(data: bytes, link: str = "meshtastic", lora: str = "LongFast", repair=0, kind: str = "random",
            p: float = 0.1, seed: int = 0, duty: float = 1.0, prop: float = 1.0, on_demand: bool = True,
            nack: str = "direct", horizon: float = 20000.0, burst_s: float = 10.0, recv_kw: dict | None = None,
            send_kw: dict | None = None) -> dict:
    rng = random.Random(seed)
    fwd = TimeChannel(kind, p, rng, burst_s)
    rev = TimeChannel("random", p, rng)
    lp = LORA[lora]
    snd = Sender(data, link, repair=repair, on_demand=on_demand, msgid=rng.randrange(65536), **(send_kw or {}))
    toa_max = lora_toa(phy_bytes(link, snd.mtu), lp)
    rk = dict(nack=nack, seed=seed, idle_min=max(8.0, 4 * toa_max))
    if duty < 1.0:        # the receiver knows the regional duty cycle: the sender's packets will be airtime/duty apart
        rk.update(idle_max=20000.0, idle_initial=3.0 * 2.5 * toa_max / duty, idle_min=max(8.0, 2.5 * toa_max / duty),
                  ttl=max(900.0, 8.0 * snd.n_initial * toa_max / duty))
    rk.update(recv_kw or {})
    rcv = Receiver(**rk)

    heap: list = []
    seq = 0

    def push(t, kind_, payload=None):
        nonlocal seq
        seq += 1
        heapq.heappush(heap, (t, seq, kind_, payload))

    radio = {"s": 0.0, "r": 0.0}                # when each radio may start its next transmission
    air = {"s": 0.0, "r": 0.0}
    stat = dict(data_pkts=0, ctl_pkts=0, data_bytes=0)

    def transmit(who: str, t: float, pkt: bytes, chan: TimeChannel, to: str):
        start = max(t, radio[who])
        toa = lora_toa(phy_bytes(link, len(pkt)), lp)
        air[who] += toa
        radio[who] = start + max(toa, toa / duty) if duty < 1 else start + toa
        if who == "s":
            stat["data_pkts"] += 1
            stat["data_bytes"] += len(pkt)
        else:
            stat["ctl_pkts"] += 1
        if not chan.lost_at(start):
            push(start + toa + prop, "rx_" + to, pkt)

    for pk in snd.initial_packets():
        transmit("s", 0.0, pk, fwd, "r")
    done_t = None
    now = 0.0
    final_msg = None
    while heap:
        t, _, k_, pl = heapq.heappop(heap)
        if t > horizon:
            break
        now = t
        if k_ == "rx_r":
            for e in rcv.feed(pl, now):
                if e.kind == "send":
                    transmit("r", now, e.data, rev, "s")
                elif e.kind == "complete" and done_t is None:
                    done_t, final_msg = now, e.data
            w = rcv.next_wakeup()
            if w is not None:
                push(max(w, now), "poll")
        elif k_ == "poll":
            for e in rcv.poll(now):
                if e.kind == "send":
                    transmit("r", now, e.data, rev, "s")
            w = rcv.next_wakeup()
            if w is not None and w > now:
                push(w, "poll")
        elif k_ == "rx_s":
            for rp in snd.on_control(pl, now):
                transmit("s", now, rp, fwd, "r")
        if done_t is not None and not any(x[2] in ("rx_r", "rx_s") for x in heap):
            break
    ok = done_t is not None and final_msg == data
    return dict(ok=ok, time=done_t, data_pkts=stat["data_pkts"], ctl_pkts=stat["ctl_pkts"],
                data_bytes=stat["data_bytes"], airtime_sender=air["s"], airtime_receiver=air["r"],
                k=snd.k, n_initial=snd.n_initial, nacks=rcv.stats["nacks"])
