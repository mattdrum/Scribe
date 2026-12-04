"""Offline bridge from M3's current HF grant to the M2 wideband PCM receiver."""
from pathlib import Path

import numpy as np

from .capture import WIDE_RATE, read_capture, write_capture
from .lanes import COMPACT_WIRE, mix, modulate, scan
from .net_m3 import PERIOD
from .radio import Grant, SimRadio


def ticks(ms):
    return ms * WIDE_RATE // 1000


def bounds(station, slot):
    if slot not in station.grants():
        raise ValueError("no fresh recognized grant for this station")
    cycle_start = station.cycle * PERIOD
    return ticks(cycle_start+slot.start), ticks(cycle_start+slot.end)


def send_data(station, slot, packet, path, radio, *, seed=8207, erase=False):
    """Admit exactly one bound-format M2 DATA waveform to this granted lane."""
    from transport import COMPACT, CRC

    if type(radio) is not SimRadio:
        raise TypeError("only the offline radio is allowed")
    start, end = bounds(station,slot)
    if not COMPACT.size+CRC.size <= len(packet) <= COMPACT_WIRE:
        raise ValueError("outside M2 compact DATA frame size")
    path = Path(path)
    if path.exists():
        raise ValueError("capture destination already exists")
    first = max(0,start-WIDE_RATE)
    waveform = modulate(packet, COMPACT_WIRE)
    # Stable per-slot ID. A duplicate invocation with the same radio cannot
    # consume the grant twice, even if no decoded data is received.
    unique = start*9 + slot.lane
    onset = radio.dispatch(waveform,Grant(unique,start,end))
    bursts = [] if erase else [(onset-first,slot.lane,waveform)]
    iq = mix(bursts, radio.tick-first, np.random.default_rng(seed))
    write_capture(path,first,iq,rate=WIDE_RATE)
    return dict(lane=slot.lane,first_tick=first,clear_by_tick=radio.tick)


def scan_data(station, slot, path):
    """Revalidate lane, protected length and sample timing once per I/Q capture."""
    start,end = bounds(station,slot)
    first,iq = read_capture(path,rate=WIDE_RATE)
    if not max(0,start-WIDE_RATE) <= first < start or first+len(iq) > end:
        raise ValueError("capture is outside the granted slot and its receive lead-in")
    for reception in scan(iq,first):
        if (reception.lane != slot.lane or len(reception.raw) != COMPACT_WIRE
                or not start <= reception.tick < reception.end_tick <= end):
            continue
        yield reception


def receive_data(station, slot, path, receiver):
    for reception in scan_data(station,slot,path):
        event = receiver.accept(reception)
        if event["kind"]=="data":
            yield event
