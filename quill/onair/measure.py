"""Measure all locally selectable emissions and lanes without opening any device."""

import csv
import sys

from . import audio
from no_net import Heartbeat
from transport import Inbox


def cases():
    call = "WA4XAB"
    raw = audio.data_frames(call, "W1QTH", 1, (1, 1), "Public field test." * 10)[0][2]
    ack, _ = Inbox().accept(raw, binding=(1, 1))
    identity = Heartbeat(call, "FN31", 0).pack()
    for lane in range(9):
        for mode, packet in (
            ("data", raw),
            ("ack", ack),
            ("identity", identity),
            ("tone", None),
            ("two-tone", None),
        ):
            for placement in ("none", "start", "end", "both"):
                yield lane, mode, placement, audio.pcm(
                    mode, lane, call, packet, id_at=placement
                )
        yield lane, "id", "only", audio.pcm("id", lane, call)


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        "lane center_audio_hz mode id_at duration_s obw99_hz low26_hz high26_hz width26_hz".split()
    )
    for lane, mode, placement, pcm in cases():
        s = audio.spectrum(pcm)
        writer.writerow(
            (
                lane,
                1500 + audio.CENTERS[lane],
                mode,
                placement,
                round(len(pcm) / audio.RATE, 4),
                *(round(n, 2) for n in (s.obw99, s.low, s.high, s.width)),
            )
        )
        if s.width > 2800 or s.obw99 > 2800:
            raise ValueError("above the per-station HF bandwidth limit")


if __name__ == "__main__":
    main()
