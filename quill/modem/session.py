"""Offline two-peer HF exchanges and replay of independent wideband capture windows."""
from contextlib import contextmanager
from pathlib import Path
import tempfile

import numpy as np

from .capture import WIDE_RATE, read_capture, write_capture
from .hf250 import SUPPORTED
from .lanes import CENTERS, COMPACT_WIRE, mix, modulate, scan
from .radio import Grant, SimRadio
from .station import HeartbeatClock, Receiver
from discovery import keyed_seconds
from no_net import Heartbeat
from transport import Transfer


@contextmanager
def new_session(path):
    path = Path(path)
    if path.exists():
        raise ValueError("session destination already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "session"
        stage.mkdir()
        yield stage
        stage.rename(path)


def replay(path, receiver, *, scheduled_lanes=None):
    path = Path(path)
    windows = [path] if (path / "index.json").is_file() else sorted(path.glob("window-*"))
    if not windows:
        raise ValueError("no wideband windows")
    previous_end = 0
    for window in windows:
        first, iq = read_capture(window, rate=WIDE_RATE)
        if first < previous_end:
            raise ValueError("overlapping or out-of-order window timestamps")
        previous_end = first + len(iq)
        for reception in scan(iq, first, receiver.binding, scheduled_lanes=scheduled_lanes,
                              peer=receiver.carrier if scheduled_lanes else None):
            yield receiver.accept(reception)


class FileLink:
    """Two peers take turns. Every decision at the receiver comes from replayed PCM."""
    def __init__(self, path, seed):
        self.path = path
        self.rng = np.random.default_rng(seed)
        self.radio = SimRadio(keyup=WIDE_RATE // 2, tail=WIDE_RATE // 2)
        self.number = 0

    def send(self, packet, wire, lane, receiver, *, erase=False, wait_ticks=WIDE_RATE):
        first = self.radio.tick
        base = modulate(packet, wire)
        start = first + wait_ticks
        grant = Grant(self.number, start, start + 20 * WIDE_RATE)
        onset = self.radio.dispatch(base, grant)
        bursts = [] if erase else [(onset - first, lane, base)]
        iq = mix(bursts, self.radio.tick - first, self.rng)
        window = self.path / f"window-{self.number:04}"
        self.number += 1
        write_capture(window, first, iq, rate=WIDE_RATE)
        schedule = {lane: wire} if wire in SUPPORTED else None
        return list(replay(window, receiver, scheduled_lanes=schedule))


def exchange(body, path, *, seed=8202, key=(1, 1, 1), impaired=False,
             from_call=None, to_call=None, drop=None):
    """Run capped selective repeat. A fault callback may erase a DATA or ACK window."""
    if bool(from_call) != bool(to_call):
        raise ValueError("a directed exchange needs both endpoint calls")
    if not (all(0 <= v <= 65535 for v in key[:2]) and 0 <= key[2] <= 255):
        raise ValueError("invalid compact transfer key")
    sender = Receiver(key[:2], from_call or "N0TX")
    receiver = Receiver(key[:2], to_call or "N0RX")
    with new_session(path) as stage:
        link = FileLink(stage, seed)
        directed_lane = None
        if to_call:
            hello = Heartbeat(to_call, "FN31", 0, True).pack_compact(full_every=2)
            lane = int(link.rng.integers(len(CENTERS)))
            wait = round(link.rng.uniform(0, 30 - keyed_seconds(len(hello))) * WIDE_RATE)
            heard = link.send(hello, len(hello), lane, sender, wait_ticks=wait)
            directed_lane = next((e["lane"] for e in heard
                                  if e["kind"] == "heartbeat" and e["call"] == to_call), None)
            body = sender.station.answer(to_call, key[2], body, link.radio.tick / WIDE_RATE)
        transfer = Transfer(body, key, 4, compact=True)
        n = len(transfer.frames)
        delivered = ack_bursts = data_bursts = 0
        order = list(range(n))
        if impaired:
            order.reverse()
        while order:
            ack = None
            for index in order:
                transfer.tries[index] += 1
                attempt = transfer.tries[index]
                erase = (impaired and index == n // 2 and attempt == 1
                         or drop is not None and drop("data", index, attempt))
                packet = transfer.frames[index]
                lane = directed_lane if directed_lane is not None else int(link.rng.integers(len(CENTERS)))
                # One additional replay on the link exercises receiver deduplication.
                copies = 2 if impaired and index == n-1 and attempt == 1 and n > 1 else 1
                for _ in range(copies):
                    data_bursts += 1
                    for event in link.send(packet, COMPACT_WIRE, lane, receiver, erase=erase):
                        if event["kind"] != "data" or event["key"] != key:
                            continue
                        ack, ack_lane = event["ack"], event["lane"]
                        if event["body"] is not None:
                            if to_call and receiver.station.receive(event["body"], event["end_tick"]/WIDE_RATE) is None:
                                raise ValueError("directed object did not reach its destination")
                            delivered += 1
            if ack is not None:
                ack_bursts += 1
                erased = drop is not None and drop("ack", 0, ack_bursts)
                for event in link.send(ack, len(ack), ack_lane, sender, erase=erased):
                    if event["kind"] == "ack" and event["key"] == key:
                        transfer.apply_ack(event["packet"])
            # Each missing fragment gets one turn per round, capped across all rounds.
            order = [i for i, tries in enumerate(transfer.tries)
                     if tries < transfer.cap and not transfer.bitmap & (1 << i)]
        return dict(fragments=n, delivered=delivered, confirmed=transfer.confirmed,
                    data_bursts=data_bursts, ack_bursts=ack_bursts, tries=transfer.tries,
                    bitmap=transfer.bitmap)


def heartbeat_session(path, calls, grid, beats, seed, minimum=240, wanted=False):
    if not calls or len(set(calls)) != len(calls) or not 1 <= beats <= 256:
        raise ValueError("use distinct calls and 1–256 heartbeat opportunities per station")
    if minimum not in (120, 240):
        raise ValueError("supported minimum heartbeat intervals are 120 and 240 s")
    clocks = [HeartbeatClock(call, grid, minimum) for call in calls]
    rng = np.random.default_rng(seed)
    stride = minimum // 30 + 1
    slots = {}
    for clock in clocks:
        phase = int(rng.integers(stride))
        for i in range(beats):
            slots.setdefault(phase + i * stride, []).append(clock)
    with new_session(path) as stage:
        for slot, candidates in sorted(slots.items()):
            # Collect randomized intentions first, then do CCA in actual start order.
            # Skip an occupied lane without consuming the identity transmission count.
            offers = []
            for clock in candidates:
                offer = clock.offer(slot, rng, wanted=wanted)
                if offer is not None:
                    offers.append((*offer, clock))
            busy_until = [0.] * len(CENTERS)
            bursts = []
            for start, lane, packet, clock in sorted(offers, key=lambda offer: offer[0]):
                if start < busy_until[lane]:
                    continue
                clock.transmitted(start)
                busy_until[lane] = start + keyed_seconds(len(packet))
                offset = round((start - slot*30 + .5) * WIDE_RATE)
                bursts.append((offset, lane, modulate(packet, len(packet))))
            first = slot * 30 * WIDE_RATE
            iq = mix(bursts, 30*WIDE_RATE, rng)
            write_capture(stage / f"window-{slot:06}", first, iq, rate=WIDE_RATE)
    return dict(transmissions={clock.call: clock.sent for clock in clocks})
