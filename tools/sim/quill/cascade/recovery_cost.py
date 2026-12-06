"""Warm full-grant CPU on the four reviewed bursts under both receiver policies."""

import argparse
import csv
from pathlib import Path
import resource
import sys
import time

from evaluate_recovery import original
from test_recovery import first_burst
from quill.modem import hf250


def run(path):
    old = original(path)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        "draw mhz direction snr repetition policy cpu_ms peak_kib attempts exact".split()
    )
    for draw, mhz, k, db in (
        (245, 10, 0, 6),
        (147, 10, 1, 6),
        (147, 28, 1, 6),
        (30, 21, 0, -6),
    ):
        iq, packet = first_burst(draw, mhz, k, db)
        for i in range(-1, 16):
            for name, impl in (("prior", old), ("peer", hf250)):
                state = impl.PeerCarrier()
                t = time.process_time_ns()
                out = impl.receive(iq, len(packet), peer=state)
                elapsed = (time.process_time_ns() - t) / 1e6
                if i >= 0:
                    w.writerow(
                        (
                            draw,
                            mhz,
                            ("DATA", "ACK")[k],
                            db,
                            i,
                            name,
                            round(elapsed, 3),
                            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                            out.attempts,
                            int(out.raw == packet),
                        )
                    )


def lost_ack_replays(path, trials):
    """Attribute the paired, held-out blind first-ACK losses without changing policy."""
    from collections import defaultdict
    from unittest.mock import patch
    import gzip
    from persistent import FS, channel, np, packet_for, synthesize

    prior = original(path)
    paired = defaultdict(dict)
    with gzip.open(trials, "rt") as f:
        for r in csv.DictReader(f):
            if (r["seed"], r["profile"], r["db"], r["bytes"]) == (
                "930671",
                "cold718_blind_path",
                "-6",
                "200",
            ):
                paired[int(r["draw"])][r["policy"]] = int(r["first_ack"])
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(("draw", "prior_stage", "corrected_attempts", "primary_only_stage"))
    actual = hf250.acquisition_candidates

    def single(iq, radius, second):
        return actual(iq, radius, False)

    for draw, policies in sorted(paired.items()):
        if policies != {"prior": 1, "peer": 0}:
            continue
        payload, rig, link = np.random.SeedSequence([930671, draw]).spawn(3)
        rng = np.random.default_rng(payload)
        packet_for("HF250", rng)
        pkt = packet_for("ack15", rng)
        sig, noise = channel(
            synthesize("ack15", pkt),
            "cold718_blind_path",
            rig,
            link.spawn(1)[0].spawn(2)[1],
            True,
            19.116,
            10e6,
            reverse_total=True,
        )
        iq = sig + noise * np.sqrt(FS / (2500 * 10 ** (-0.6)))
        old = prior.receive(iq, 15, peer=prior.PeerCarrier())
        new = hf250.receive(iq, 15, peer=hf250.PeerCarrier())
        with patch.object(hf250, "acquisition_candidates", single):
            alternate = hf250.receive(iq, 15, peer=hf250.PeerCarrier())
        if old.raw != pkt or new.raw is not None:
            raise ValueError("recorded paired loss failed to reproduce")
        w.writerow(
            (
                draw,
                old.stage,
                new.attempts,
                alternate.stage if alternate.raw == pkt else "lost",
            )
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prior", type=Path)
    p.add_argument("--lost-acks", type=Path, metavar="TRIALS_GZ")
    args = p.parse_args()
    if args.lost_acks:
        lost_ack_replays(args.prior, args.lost_acks)
    else:
        run(args.prior)
