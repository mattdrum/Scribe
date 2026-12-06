"""Observe the transport CRC on actual post-LDPC retry bytes before grammar/CRC rejection."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
from pathlib import Path
import sys
from unittest.mock import patch
from zlib import crc32

import numpy as np

from experiment import Draw, FS, dd_retry, packet_for, synthesize, waveform
import receiver
from transport import BINDING, CHUNK, COMPACT, CRC

FIELDS = "population policy case db draw mode retry converged wrong evaluable crc_pass_wrong delivered_wrong".split()


def crc_pass(raw, mode):
    if mode == "ack15":
        return crc32(raw[:-4]) == CRC.unpack(raw[-4:])[0]
    _, _, seq, last, _ = COMPACT.unpack_from(raw)
    used = COMPACT.size + (last if seq >> 4 == seq & 15 else CHUNK)
    if used + 4 > len(raw):
        return None
    return crc32(BINDING.pack(1, 1) + raw[:used]) == CRC.unpack(raw[used : used + 4])[0]


def audit(task):
    population, policy, case, db, i, mode = task
    family = 735103 if population == "natural" else 735109
    data, fw, rv, ph = np.random.SeedSequence([family, i]).spawn(4)
    rng = np.random.default_rng(data)
    packets = [packet_for(m, rng) for m in ("HF250", "ack15")]
    k = int(mode == "ack15")
    expected = packets[k]
    sent = expected
    if population == "stale_crc":
        # Random substitution upstream of FEC. Keep framing, tag and the transport CRC.
        a, b = (COMPACT.size, len(sent) - CRC.size) if not k else (len(sent) - 6, len(sent) - 4)
        while sent == expected:
            sent = expected[:a] + rng.bytes(b - a) + expected[b:]
    wave = synthesize(mode, sent)
    n = len(synthesize("HF250", packets[0])) + 2 * FS
    draw = Draw(n, (fw, rv)[k])
    sig, noise = waveform(draw, wave, case, np.random.default_rng(ph).uniform(-np.pi, np.pi, 2)[k])
    iq = sig + noise * np.sqrt(FS / (2500 * 10 ** (db / 10)))
    seen = []
    validate = receiver.valid

    def observe(raw, wire):
        seen.append(raw)
        return validate(raw, wire)

    with patch.object(receiver, "valid", observe):
        r = receiver.trial(iq, len(sent))
    retried = r.slope is not None
    converged = retried and r.candidate_stage in ("valid", "crc")
    candidate = r.candidate
    if policy == "dd" and retried:
        seen.clear()
        with patch.object(receiver, "valid", observe):
            candidate = dd_retry(iq, len(sent), r.onset, r.carrier)
        converged = bool(seen)
    wrong = converged and seen[-1] != expected
    crc = crc_pass(seen[-1], mode) if wrong else None
    return (
        population,
        policy,
        case,
        db,
        i,
        mode,
        int(retried),
        int(converged),
        int(wrong),
        int(crc is not None),
        int(crc is True),
        int(retried and candidate is not None and candidate != expected),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("population", choices=("natural", "stale_crc"))
    p.add_argument("--traces", type=Path)
    p.add_argument("--policy", choices=("marker", "dd"), default="marker")
    args = p.parse_args()
    if args.population == "natural":
        if args.policy != "marker":
            p.error("The natural CRC audit uses the recorded marker-stage trace")
        if not args.traces:
            p.error("--traces required for natural errors")
        with gzip.open(args.traces, "rt") as f:
            tasks = [
                ("natural", args.policy, r["case"], int(r["db"]), int(r["draw"]), r["mode"])
                for r in csv.DictReader(f)
                if r["retried"] == "1" and (r["marker_stage"] == "crc" or r["marker_wrong"] == "1")
            ]
    else:
        tasks = [
            ("stale_crc", args.policy, "combined", 6, i, m)
            for i in range(256)
            for m in ("HF250", "ack15")
        ]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(FIELDS)
    with ProcessPoolExecutor(2) as pool:
        for row in pool.map(audit, tasks, chunksize=2):
            writer.writerow(row)
            sys.stdout.flush()
