"""Fixed, single pass at 7/8 sample clock after pricing the non-OFDM return options."""

import csv
import gzip
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

import numpy as np
import turns
from study import CH, DB, compare, modem, wide_trial
from spectrum import widths

HERE = Path(__file__).resolve().parent
SCALE = 7 / 8


def trial(task):
    ch, i, age = task
    rig = np.random.SeedSequence([827191, i]).spawn(4)[0]
    seed = np.random.SeedSequence([827192, i, age]).spawn(3)[0]
    rows = wide_trial("wide", ch, DB, seed, rig, age, clock_scale=SCALE)
    # Same seed and information bits as wide_trial, measured before admission.
    p, code, perm = modem("wide")
    wave = p.frame(code.encode(compare.make_bits(np.random.default_rng(seed)))[perm])
    _, lo, hi = widths(wave, round(compare.FS * SCALE))
    return [
        (
            ch,
            i,
            age,
            db,
            level,
            int(ok and hi - lo <= 2500),
            margin,
            duration,
            round(hi - lo, 3),
        )
        for db, level, ok, margin, duration in rows
    ]


def main():
    out = HERE / "capped_wide_physical.csv.gz"
    import io

    with (
        out.open("wb") as f,
        gzip.GzipFile(fileobj=f, mode="wb", filename="", mtime=0) as gz,
        io.TextIOWrapper(gz) as text,
    ):
        w = csv.writer(text, lineterminator="\n")
        w.writerow(
            "channel draw age db level exact reported_db seconds width26_hz".split()
        )
        with ProcessPoolExecutor(3) as pool:
            for rows in pool.map(
                trial,
                ((ch, i, t) for ch in CH for i in range(32) for t in turns.AGES),
                chunksize=2,
            ):
                w.writerows(rows)
    data = turns.read(HERE / "histories.csv.gz")
    with patch.object(turns, "DURATION", (18.616, 0.988, 0.494 / SCALE)):
        data.update(turns.read(out))
        with (HERE / "capped_wide_results.csv").open("w") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(
                "channel db bytes policy confirmed turns seconds_per_turn turns_per_min Bps".split()
            )
            for ch in CH:
                for db in DB:
                    for body in (99, 337):
                        for policy in ("wide", "adaptive"):
                            events = [
                                e
                                for i in range(32)
                                for e in turns.session(
                                    data, ch, db, policy, body, i, True
                                )
                            ]
                            seconds = sum(t for _, t in events)
                            ok = sum(done for done, _ in events)
                            w.writerow(
                                (
                                    ch,
                                    db,
                                    body,
                                    policy,
                                    ok,
                                    len(events),
                                    round(seconds / ok, 3) if ok else "",
                                    round(60 * ok / seconds, 4),
                                    round(body * ok / seconds, 4),
                                )
                            )


if __name__ == "__main__":
    main()
