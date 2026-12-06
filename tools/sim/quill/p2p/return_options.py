"""Price return-path alternatives on the same fixed-station draws and age grid as Package I."""

import argparse
import csv
import gzip
from pathlib import Path

from turns import AGES, CH, DB, GUARD, SETUP, read

SIZES = (99, 337)
POLICIES = (
    "robust",
    "piggy",
    "gmsk500",
    "double",
    "short",
    "short500_manual",
    "auto",
    "bench_auto",
)
WAVE = {
    "robust": 18.616,
    "reverse250": 18.616,
    "gmsk500": 9.308,
    "reverse500": 9.308,
    "forward_ack400": 3.955,
    "forward_ack250": 6.328,
    "ack15": 6.072,
    "forward_ack15": 6.072,
    "feedback": 6.328,
    "ack400": 3.955,
    "ack500": 3.164,
    "forward_ack500": 3.164,
}
TIMEOUT = 2.0


class Turn:
    def __init__(self, size, capacity):
        self.blocks = (size + capacity - 1) // capacity
        self.tries = [0] * self.blocks
        self.seen = set()
        self.confirmed = set()
        self.prepaid = None

    def request(self, count):
        allowed = [
            i
            for i in range(self.blocks)
            if self.tries[i] < 4 and i not in self.confirmed
        ]
        return sorted(allowed, key=self.tries.__getitem__)[:count]

    @property
    def done(self):
        return len(self.confirmed) == self.blocks


def replay(traces, widths, channel, db, pair, size, policy, manual_s):
    now = SETUP
    clocks = [0.0, 0.0]
    quality = [None, None]
    # Reserve four bytes for bound object, bitmap and margin on piggyback DATA.
    turns = [Turn(size, 108 if policy == "piggy" else 112) for _ in range(8)]
    actions = {"standalone": 0, "piggy": 0, "fast_ack": 0, "double": 0}
    auto = policy in ("auto", "bench_auto", "short")

    def hear(level):
        age = min(AGES, key=lambda age: abs(age - now))
        key = (channel, pair, age, db, level)
        return traces[key]

    def data(target, sender, ids, level):
        nonlocal now
        # All DATA needs local SEND. Human preparation time is an explicit scenario input.
        now += manual_s
        reports = []
        for i in ids:
            exact, margin = hear(level)
            now += WAVE[level]
            target.tries[i] += 1
            if exact:
                target.seen.add(i)
                reports.append(margin)
        if now - clocks[sender] >= 550:
            now += 3.9
            clocks[sender] = now
        now += GUARD
        return reports

    def ack(target, sender, reports, count):
        nonlocal now
        level = "forward_ack250" if sender else "feedback"
        fast = "forward_ack400" if sender else "ack400"
        if policy == "short500_manual":
            fast = "forward_ack500" if sender else "ack500"
        if (
            policy in ("short", "short500_manual")
            and quality[sender] is not None
            and quality[sender] >= 10
        ):
            age = min(AGES, key=lambda age: abs(age - now))
            if not auto or widths[channel, pair, age, db, fast] <= 500:
                level = fast
        # Reservation survives a missing DATA or ACK. No spontaneous reply is inferred.
        if not auto:
            now += manual_s
        if policy == "bench_auto":
            level = "forward_ack15" if sender else "ack15"
            # H captures 26 s before decoding, then listens 2 s for a clear channel.
            now += max(0, 26 - count * 18.616 - GUARD) + 2
        heard, _ = hear(level)
        now += WAVE[level]
        if not reports:
            quality[sender] = None
        if reports:
            actions["standalone"] += 1
            actions["fast_ack"] += int(level == fast)
            if heard:
                target.confirmed.update(target.seen)
                quality[sender] = min(reports)
            elif policy in ("short", "short500_manual"):
                quality[sender] = None
            receiver = 1 - sender
            if now - clocks[receiver] >= 550:
                now += 3.9
                clocks[receiver] = now
        now += GUARD

    for j, turn in enumerate(turns):
        sender = j % 2
        level = "reverse250" if sender else "robust"
        if policy == "gmsk500":
            level = "reverse500" if sender else "gmsk500"
        while not turn.done:
            if turn.prepaid is None:
                ids = turn.request(2 if policy == "double" else 1)
                if not ids:
                    break
                # A two-frame grant is 37.232 s, or 41.132 s with a due 3.9 s ID.
                actions["double"] += int(len(ids) == 2)
                reports = data(turn, sender, ids, level)
            else:
                ids, reports = turn.prepaid
                turn.prepaid = None
            if policy == "piggy":
                nxt = turns[j + 1] if j < 7 else None
                if (
                    reports
                    and len(turn.seen) == turn.blocks
                    and nxt is not None
                    and nxt.request(1)
                ):
                    # The peer has the whole object, a queued reply and its own human SEND.
                    nids = nxt.request(1)
                    rr = data(
                        nxt, 1 - sender, nids, "reverse250" if not sender else "robust"
                    )
                    actions["piggy"] += 1
                    if rr:
                        turn.confirmed.update(turn.seen)
                        nxt.prepaid = nids, rr
                        continue
                now += TIMEOUT
            ack(turn, sender, reports, len(ids))
    now += 2 * 3.9
    return sum(t.done for t in turns), now - SETUP, actions


def materialize(history, extra, output):
    traces = read(history)
    widths = {}
    with gzip.open(extra, "rt") as f:
        for r in csv.DictReader(f):
            key = r["channel"], int(r["draw"]), int(r["age"]), int(r["db"]), r["level"]
            report = min(31, max(-32, round(float(r["reported_db"]))))
            traces[key] = bool(int(r["exact"])), report
            widths[key] = float(r["width26_hz"])
    with output.open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            "channel db bytes policy human_s turns confirmed seconds_per_turn turns_per_min Bps standalone piggy fast_ack double".split()
        )
        for ch in CH:
            for db in DB:
                for size in SIZES:
                    for manual in (0, 2):
                        for policy in POLICIES:
                            runs = [
                                replay(traces, widths, ch, db, i, size, policy, manual)
                                for i in range(32)
                            ]
                            confirmed = sum(r[0] for r in runs)
                            sec = sum(r[1] for r in runs)
                            w.writerow(
                                [
                                    ch,
                                    db,
                                    size,
                                    policy,
                                    manual,
                                    256,
                                    confirmed,
                                    round(sec / confirmed, 3) if confirmed else "",
                                    round(60 * confirmed / sec, 4),
                                    round(size * confirmed / sec, 4),
                                    *(
                                        sum(r[2][k] for r in runs)
                                        for k in (
                                            "standalone",
                                            "piggy",
                                            "fast_ack",
                                            "double",
                                        )
                                    ),
                                ]
                            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("history", "extra", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    materialize(a.history, a.extra, a.output)
