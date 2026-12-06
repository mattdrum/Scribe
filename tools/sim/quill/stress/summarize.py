"""Summarize physical draws and reproduce the #90 complete-object timing model."""

import argparse
from collections import defaultdict
import csv
from dataclasses import asdict
import gzip
from pathlib import Path
from statistics import median

import numpy as np

from sweep import settings
from object_experiment import replay, wilson

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent
SIZE = (200, 500, 2048)
DURATIONS = {"HF250": 18.616, "ack15": 6.072}
STAGES = ("acquisition", "header", "length", "truncated", "fec", "crc", "valid")


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def mid(values):
    return round(median(values), 4) if values else ""


def physical(rows):
    grouped = defaultdict(list)
    for r in rows:
        grouped[(r["suite"], r["setting"], r["channel"], int(r["db"]), r["mode"])].append(r)
    output = []
    for (suite, name, ch, db, mode), rr in sorted(grouped.items()):
        record = dict(suite=suite, setting=name, channel=ch, db=db, mode=mode, n=len(rr))
        for key, stage in [("baseline", "base_stage"), ("candidate", "fix_stage")]:
            ok = sum(int(r[key]) for r in rr)
            record[key] = ok
            lo, hi = wilson(ok, len(rr))
            record.update({key + "_lo": round(lo, 4), key + "_hi": round(hi, 4)})
            for reason in STAGES:
                record[key + "_" + reason] = sum(r[stage] == reason for r in rr)
        fitted = [r for r in rr if r["est_slope"]]
        record.update(
            retries=len(fitted),
            wrong_crc_valid=sum(r["fix_stage"] == "valid" and r["candidate"] == "0" for r in rr),
            oracle=sum(int(r["oracle"]) for r in rr) if rr[0]["oracle"] else "",
            median_fit_abs_error=mid([abs(float(r["est_slope"]) - float(r["drift"])) for r in fitted]),
            median_abs_onset_ms=mid([abs(int(r["onset_error"])) / 2 for r in rr]),
            median_abs_cfo_error=mid([abs(float(r["cfo_error"])) for r in rr]),
            median_base_cpu_ms=mid([float(r["base_ms"]) for r in rr]),
            median_retry_cpu_ms=mid([float(r["retry_ms"]) for r in fitted]),
        )
        output.append(record)
    return output


def verify_reference(rows):
    previous = {
        (r["channel"], float(r["snr"]), int(r["stress"]), int(r["draw"]), r["mode"]): r
        for r in read(PREVIOUS / "object_traces.csv.gz")
    }
    for r in rows:
        if r["suite"].startswith("anchor"):
            old = previous[
                (
                    r["channel"],
                    int(r["db"]),
                    int(r["suite"] == "anchor_stress"),
                    int(r["draw"]),
                    r["mode"],
                )
            ]
            if r["baseline"] != old["decoded"] or DURATIONS[r["mode"]] != float(old["seconds"]):
                raise ValueError(f"#90 mismatch: {r}")


def banks(rows):
    cells = defaultdict(dict)
    for r in rows:
        key = (r["suite"], r["setting"], r["channel"], int(r["db"]))
        d = cells[key].setdefault(int(r["draw"]), {})
        if r["mode"] in d:
            raise ValueError(f"duplicate mode in {key}")
        d[r["mode"]] = r
    out = {}
    for key, cell in cells.items():
        if sorted(cell) != list(range(len(cell))) or any(
            d.keys() != DURATIONS.keys() for d in cell.values()
        ):
            raise ValueError(f"unpaired physical draws in {key}")
        out[key] = {
            policy: [
                {m: (int(cell[i][m][policy]), 0.0, sec) for m, sec in DURATIONS.items()}
                for i in range(len(cell))
            ]
            for policy in ("baseline", "candidate")
        }
    return out


def objects(rows):
    cells = banks(rows)
    scenarios = [(key, bank, None) for key, bank in cells.items()]
    weak = cells.get(("anchor_clean", "clean", "mid_moderate", -6))
    strong = cells.get(("anchor_clean", "clean", "awgn", 12))
    if weak and strong:
        scenarios.append((("anchor_alternating", "alternating", "alternating", "−6/+12"), weak, strong))
    random_inputs = {}
    out = []
    for (suite, name, ch, db), bank, alt in sorted(scenarios):
        n = len(bank["baseline"])
        for size in SIZE:
            if (n, size) not in random_inputs:
                inputs = []
                for i in range(400):
                    rng = np.random.default_rng([9068, size, i])
                    inputs.append((rng.bytes(size), rng.integers(n, size=(32, 4)), rng.uniform(0, 180)))
                random_inputs[n, size] = inputs
            paired = []
            row = dict(suite=suite, setting=name, channel=ch, db=db, bytes=size, draws=n, objects=400)
            for policy in ("baseline", "candidate"):
                trials = [
                    replay(body, "HF250", bank[policy], draws, alt[policy] if alt else None, phase)
                    for body, draws, phase in random_inputs[n, size]
                ]
                ok = np.array([t[0] for t in trials], int)
                times = [t[1] for t in trials if t[0]]
                k = int(ok.sum())
                lo, hi = wilson(k, len(ok))
                row.update(
                    {
                        policy: k,
                        policy + "_lo": round(lo, 4),
                        policy + "_hi": round(hi, 4),
                        policy + "_median_s": round(float(np.median(times)), 3) if times else "",
                        policy + "_p95_s": round(float(np.quantile(times, 0.95)), 3) if times else "",
                    }
                )
                paired.append(ok)
            diff = paired[1] - paired[0]
            boot = np.random.default_rng(2302).choice(diff, (1000, len(diff))).mean(axis=1) * 100
            row.update(
                delta_pp=round(float(diff.mean() * 100), 2),
                paired_lo_pp=round(float(np.quantile(boot, 0.025)), 2),
                paired_hi_pp=round(float(np.quantile(boot, 0.975)), 2),
            )
            out.append(row)
    return out


def verify_objects(rows):
    previous = {
        (r["channel"], r["peak_snr_db"], int(r["stress"]), int(r["bytes"])): r
        for r in read(PREVIOUS / "object_results.csv")
        if r["profile"] == "HF250"
    }
    for row in rows:
        if not row["suite"].startswith("anchor") or row["draws"] != 64:
            continue
        snr = str(float(row["db"])) if isinstance(row["db"], int) else row["db"]
        old = previous[row["channel"], snr, int(row["suite"] == "anchor_stress"), row["bytes"]]
        for key, reference in [
            ("baseline", "delivered"),
            ("baseline_median_s", "median_s"),
            ("baseline_p95_s", "p95_s"),
        ]:
            if str(row[key]) != old[reference]:
                raise ValueError(f"#90 object {key} mismatch: {row}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("traces", type=Path, nargs="+")
    p.add_argument("--out", type=Path, default=HERE)
    args = p.parse_args()
    rows = [r for path in args.traces for r in read(path)]
    verify_reference(rows)
    write(args.out / "settings.csv", [asdict(s) for s in settings()])
    write(args.out / "stages.csv", physical(rows))
    results = objects(rows)
    verify_objects(results)
    write(args.out / "objects.csv", results)


if __name__ == "__main__":
    main()
