"""Planning-only replay of complete, acknowledged turns from measured receiver outcomes."""

import argparse
import csv
import gzip
from pathlib import Path
import numpy as np

LEVELS = ("robust", "middle", "wide")
SIZE = (112, 32, 32)
DURATION = (18.616, 0.988, 0.494)
GUARD = 0.5
FEEDBACK = 6.328
SETUP = 2 * (19.640 + GUARD)
AGES = (0, 30, 60, 120, 240, 480, 900, 1800)
DB = (-6, 0, 6, 15)
CH = ("digital", "digital_path", "cold718_path")


class Ladder:
    def __init__(self):
        self.level = 0
        self.high = self.misses = 0

    def observe(self, report):
        if report is None:
            self.high = 0
            self.misses += 1
            if self.misses >= 2:
                self.level = 0
            return
        self.misses = 0
        thresholds = (10, 14)
        if self.level and report < (8, 11)[self.level - 1]:
            self.level -= 1
            self.high = 0
        elif self.level < 2 and report >= thresholds[self.level]:
            self.high += 1
            if self.high == 2:
                self.level += 1
                self.high = 0
        else:
            self.high = 0


def read(path):
    result = {}
    with gzip.open(path, "rt") as f:
        for r in csv.DictReader(f):
            age = int(r.get("age", -1))
            result[r["channel"], int(r["draw"]), age, int(r["db"]), r["level"]] = (
                bool(int(r["exact"])),
                int(np.clip(round(float(r["reported_db"])), -32, 31)),
            )
            if (
                r["level"] in LEVELS
                and abs(float(r["seconds"]) - DURATION[LEVELS.index(r["level"])]) > 1e-8
            ):
                raise ValueError("update timing vector for the measured waveform")
    return result


def groups(pending, max_bytes, limit):
    blocks = []
    for i in sorted(pending):
        if blocks and i == blocks[-1][-1] + 1 and len(blocks[-1]) < max_bytes:
            blocks[-1].append(i)
        elif len(blocks) < limit:
            blocks.append([i])
        else:
            break
    return blocks


def session(data, ch, db, policy, body, rep, persistent):
    rng = np.random.default_rng([93777, rep, body])
    pair = rep % 32
    elapsed = SETUP
    # Timing begins at the OFFER. Both local clocks count only this communication.
    id_clock = [0.0, 0.0]
    results = []
    ladders = [Ladder(), Ladder()]

    def observation(level, now):
        snr = DB[int(now // 75) % 4] if db == "cycle" else int(db)
        if persistent:
            age = min(AGES, key=lambda t: abs(t - now))
            return data[ch, pair, age, snr, level]
        return data[ch, int(rng.integers(128)), -1, snr, level]

    for turn in range(8):
        start = elapsed
        needed = set(range(body))
        heard = set()
        attempts = np.zeros(body, int)
        # Two endpoints alternate who sends DATA versus the return ACK.
        sender, receiver = turn % 2, 1 - turn % 2
        ladder = ladders[sender]
        while needed and max(attempts[i] for i in needed) < 4:
            level = ladder.level if policy == "adaptive" else LEVELS.index(policy)
            pieces = groups(needed, SIZE[level], 1 if level == 0 else 16)
            reports = []
            for piece in pieces:
                exact, report = observation(LEVELS[level], elapsed)
                attempts[piece] += 1
                elapsed += DURATION[level]
                if exact:
                    heard.update(piece)
                    reports.append(report)
            if elapsed - id_clock[sender] >= 550:
                elapsed += 3.9
                id_clock[sender] = elapsed
            elapsed += GUARD
            exact, _ = observation("feedback", elapsed)
            report = None
            if reports and exact:
                report = min(reports)
                for piece in pieces:
                    needed.difference_update(heard.intersection(piece))
            # Reserve the complete return grant, including timeout on a missed frame.
            elapsed += FEEDBACK
            if reports and elapsed - id_clock[receiver] >= 550:
                elapsed += 3.9
                id_clock[receiver] = elapsed
            elapsed += GUARD
            ladder.observe(report)
        if turn == 7:
            elapsed += 2 * 3.9  # both operators close on their final opportunity
        results.append((not needed, elapsed - start))
    return results


def evaluate(paths, out, reps):
    data = {}
    for path in paths:
        data.update(read(path))
    with out.open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "history channel db policy bytes sessions turns confirmed payload_Bps setup_inclusive_Bps seconds_per_confirmed turns_per_min median_success_s p95_success_s".split()
        )
        for persistent in (False, True):
            for ch in CH:
                for db in (*DB, "cycle"):
                    for body in (99, 337):
                        for policy in (*LEVELS, "adaptive"):
                            rows = [
                                r
                                for i in range(reps if not persistent else 32)
                                for r in session(
                                    data, ch, db, policy, body, i, persistent
                                )
                            ]
                            seconds = sum(t for _, t in rows)
                            ok = [t for exact, t in rows if exact]
                            sessions = len(rows) // 8
                            w.writerow(
                                (
                                    "fixed_station" if persistent else "resampled",
                                    ch,
                                    db,
                                    policy,
                                    body,
                                    sessions,
                                    len(rows),
                                    len(ok),
                                    round(body * len(ok) / seconds, 4),
                                    round(
                                        body * len(ok) / (seconds + sessions * SETUP), 4
                                    ),
                                    round(seconds / len(ok), 3) if ok else "",
                                    round(60 * len(ok) / seconds, 4),
                                    *(
                                        tuple(np.round(np.percentile(ok, [50, 95]), 3))
                                        if ok
                                        else ("", "")
                                    ),
                                )
                            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("traces", nargs="+", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--sessions", type=int, default=128)
    a = p.parse_args()
    evaluate(a.traces, a.out, a.sessions)
