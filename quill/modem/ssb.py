"""Receive normal QUILL HF bursts from 8 kHz mono USB or LSB receiver audio."""
import numpy as np

from .capture import WIDE_RATE
from .lanes import LENGTHS, scan
from .phy import WIRE, accept_explicit
from .station import Receiver
from no_net import Message


def receiver_iq(samples, first, center=1500, sideband="USB"):
    """Translate real audio into QUILL's wideband I/Q input clock and orientation."""
    if not 1350 <= center <= 2600 or sideband not in ("USB", "LSB"):
        raise ValueError("choose USB or LSB and a passband center from 1350 to 2600 Hz")
    # The standard channel-bank filter discards the negative-frequency image.
    phase = -2j * np.pi * center / WIDE_RATE * (np.arange(len(samples)) + first % WIDE_RATE)
    iq = 2 * np.asarray(samples) * np.exp(phase)
    return iq if sideband == "USB" else iq.conj()


class AudioReceiver:
    """Maintain the ordinary QUILL inbox across overlapping audio windows."""
    def __init__(self, *, center=1500, sideband="USB", binding=(1, 1), call=""):
        self.center, self.sideband, self.call = center, sideband, call
        self.receiver = Receiver(binding)
        self.last_onset = {}
        self.buffer = np.empty(self.window_samples, dtype="<i2")
        self.filled = 0
        self.stream_tick = 0

    def window(self, samples, first, *, search_until=None):
        iq = receiver_iq(samples, first, self.center, self.sideband)
        for reception in scan(iq, first, (*LENGTHS, WIRE), search_until=search_until):
            # Separate acquisitions of the same burst can differ by a few samples.
            if reception.tick <= self.last_onset.get(reception.lane, -WIDE_RATE) + WIDE_RATE // 2:
                continue
            self.last_onset[reception.lane] = reception.tick
            lane = reception.lane
            if len(reception.raw) == WIRE:
                explicit = accept_explicit(reception.raw, reception.tick)
                if explicit.status == "delivered":
                    yield self.object(lane, explicit.payload)
                continue
            event = self.receiver.accept(reception)
            kind = event["kind"]
            if kind == "heartbeat":
                yield dict(type="heard", lane=lane, call=event["call"], grid=event["grid"], snr=event["snr_db"])
            elif kind == "unknown_call":
                yield dict(type="reference", lane=lane)
            elif kind == "ack":
                yield dict(type="ack", lane=lane, object=event["key"][-1])
            elif kind == "data":
                yield dict(type="fragment", lane=lane, object=event["key"][-1],
                           index=event["fragment"], count=event["count"])
                if event["body"] is not None:
                    yield self.object(lane, event["body"])

    def object(self, lane, body):
        event = dict(type="object", lane=lane, bytes=body)
        try:
            message = Message.unpack(body)
        except (ValueError, UnicodeError):
            return event
        event["sender"] = message.source
        event["destination"] = message.destination
        if message.destination == self.call:
            event["addressed_body"] = message.body
        return event

    # The reference acquisition searches up to six seconds from the window
    # start. A four-second hop leaves a noise prefix for the next window.
    window_samples = 26 * WIDE_RATE
    hop_samples = 4 * WIDE_RATE

    def stream(self, pcm):
        """Push contiguous little-endian PCM16. Keep only the overlapping window."""
        samples = np.frombuffer(pcm, dtype="<i2")
        events = []
        while len(samples):
            take = min(len(samples), self.window_samples - self.filled)
            self.buffer[self.filled:self.filled + take] = samples[:take]
            self.filled += take
            samples = samples[take:]
            if self.filled == self.window_samples:
                block = self.buffer.astype(float) / 32768
                events.extend(self.window(block, self.stream_tick, search_until=self.hop_samples))
                self.filled -= self.hop_samples
                self.buffer[:self.filled] = self.buffer[self.hop_samples:]
                self.stream_tick += self.hop_samples
        return events
