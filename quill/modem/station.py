"""Bound file-session receiver and rate-limited no-net station discovery."""
from dataclasses import dataclass
import math

from . import announce
from .capture import WIDE_RATE
from .hf250 import PeerCarrier
from .lanes import CENTERS, COMPACT_WIRE
from discovery import keyed_seconds
from no_net import COMPACT_HEART_BYTES, HEART, Heartbeat, LocalStation, UnknownCall
from transport import ACK, CHUNK, COMPACT, CRC, Inbox, read_ack


@dataclass
class HeartbeatClock:
    call: str
    grid: str
    minimum: int = 240
    sent: int = 0
    last_start: float = -math.inf
    last_slot: int = -1

    def offer(self, slot, rng, *, wanted=False):
        """One randomized opportunity in a 30 s slot. A busy lane defers this beat."""
        if slot <= self.last_slot:
            return None
        self.last_slot = slot
        hb = Heartbeat(self.call, self.grid, self.sent % 256, wanted)
        packet = hb.pack_compact(full_every=2, identity_index=self.sent)
        duration = keyed_seconds(len(packet))
        start = slot * 30 + rng.uniform(0, 30 - duration)
        lane = int(rng.integers(len(CENTERS)))
        if start < self.last_start + self.minimum:
            return None
        return start, lane, packet

    def transmitted(self, start):
        self.sent += 1
        self.last_start = start


class Receiver:
    def __init__(self, binding=(1, 1), call="N0RX"):
        self.binding = binding
        self.station = LocalStation(call)
        self.inbox = Inbox()
        self.carrier = PeerCarrier()

    def accept(self, reception):
        raw = reception.raw
        event = dict(lane=reception.lane, tick=reception.tick, end_tick=reception.end_tick, snr_db=reception.snr_db)
        now = reception.end_tick / WIDE_RATE
        try:
            if len(raw) in announce.LENGTHS:
                call, text = announce.unpack(raw)
                return dict(event, kind="announcement", call=call, text=text)
            if len(raw) in (COMPACT_HEART_BYTES, HEART.size + CRC.size):
                beat = self.station.hear(raw, reception.snr_db, now)
                return dict(event, kind="heartbeat", call=beat.call, grid=beat.grid,
                            wanted=beat.wanted, sequence=beat.seq, capable=beat.capable,
                            report=beat.report, interest=beat.interest)
            if len(raw) == ACK.size + CRC.size:
                key, bitmap = read_ack(raw)
                return dict(event, kind="ack", key=key, bitmap=bitmap, packet=raw)
            if len(raw) != COMPACT_WIRE:
                raise ValueError("unsupported frame length")
            hint, obj, seq, last, _ = COMPACT.unpack_from(raw)
            index, count = seq >> 4, (seq & 15) + 1
            if index >= count or last > CHUNK or (count > 1 and last == 0):
                raise ValueError("invalid compact fragment")
            used = COMPACT.size + (last if index + 1 == count else CHUNK) + CRC.size
            if any(raw[used:]):
                raise ValueError("nonzero DATA padding")
            ack, body = self.inbox.accept(raw[:used], binding=self.binding)
            return dict(event, kind="data", key=(*self.binding, obj), fragment=index,
                        count=count, hint=hint, ack=ack, body=body)
        except UnknownCall:
            return dict(event, kind="unknown_call")
        except ValueError as exc:
            return dict(event, kind="rejected", reason=str(exc))
