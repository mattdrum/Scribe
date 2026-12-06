"""Physical intervals and M2 completion/confirmation clocks on paired PHY outcomes."""

import argparse
import csv
import gzip
from pathlib import Path

import numpy as np
from numba import njit
from scipy.stats import beta

from experiment import CASES, HERE
from object_experiment import replay

POLICIES = ("stock", "marker", "dd")
DATA_S = 18.616
ACK_S = 6.072
GUARD = 0.5
SIZES = (200, 500, 2048)


def interval(k, n, alpha=0.05):
    """Two-sided exact binomial interval, also defined at zero and all successes."""
    return (
        float(beta.ppf(alpha / 2, k, n - k + 1)) if k else 0.0,
        float(beta.ppf(1 - alpha / 2, k + 1, n - k)) if k < n else 1.0,
    )


def object_interval(data, ack, size):
    # Four independent opportunities per missing fragment. For a one-part object
    # receiver delivery does not require the final ACK.
    n = (size + 111) // 112
    gain = lambda p: 1 - (1 - p) ** 4
    alpha = 0.025 if n > 16 else 0.05
    plo, phi = interval(int(data.sum()), len(data), alpha)
    if n <= 16:
        return gain(plo) ** n, gain(phi) ** n
    # Sufficient event: each first-part fragment gets a successful DATA+ACK
    # within its four latent attempts (or is cumulatively confirmed earlier).
    # Necessary event: each fragment gets DATA somewhere in its four attempts.
    blo, _ = interval(int((data & ack).sum()), len(data), alpha)
    return gain(blo) ** 16 * gain(plo) ** (n - 16), gain(phi) ** n


@njit(cache=True)
def simulate(data, ack, draws, n):
    # Same round-robin ordering as Transfer.next_index, with a cumulative ACK.
    # Continue after receiver delivery to time actual sender confirmation too.
    result = np.full((len(draws), 5), -1.0)
    for i in range(len(draws)):
        elapsed = 0.0
        attempts = dups = lost = 0
        for offset in range(0, n, 16):
            blocks = min(16, n - offset)
            mask = (1 << blocks) - 1
            receiver = sender = 0
            for attempt in range(4):
                for j in range(blocks):
                    bit = 1 << j
                    if sender & bit:
                        continue
                    idx = draws[i, offset + j, attempt]
                    attempts += 1
                    elapsed += DATA_S
                    if data[idx]:
                        dups += int(bool(receiver & bit))
                        receiver |= bit
                        if receiver == mask and offset + blocks == n and result[i, 0] < 0:
                            result[i, 0] = elapsed
                            result[i, 2] = attempts
                            result[i, 3] = dups
                            result[i, 4] = lost
                        if ack[idx]:
                            sender = receiver
                        else:
                            lost += 1
                    elapsed += 2 * GUARD + ACK_S
                if sender == mask:
                    break
            if sender != mask:
                break
            if offset + blocks == n:
                result[i, 1] = elapsed - GUARD
    return result


def check_replay(data, ack, draws, size, result):
    bank = [{"HF250": (d, 0, DATA_S), "ack15": (a, 0, ACK_S)} for d, a in zip(data, ack)]
    for i in range(min(12, len(draws))):
        ok, elapsed, attempts, *_ = replay(bytes(size), "HF250", bank, draws[i])
        assert ok == (result[i, 0] >= 0)
        if ok:
            assert abs(elapsed - result[i, 0]) < 1e-7 and attempts == result[i, 2]


def write(path, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as f:
        return list(csv.DictReader(f))


def summary(data, ack, draws, size, meta, validate=False):
    n = (size + 111) // 112
    x = simulate(data, ack, draws, n)
    if validate:
        check_replay(data, ack, draws, size, x)
    ok = x[:, 0] >= 0
    conf = x[:, 1] >= 0
    lo, hi = object_interval(data, ack, size)
    out = dict(
        **meta,
        bytes=size,
        physical_draws=len(data),
        replays=len(x),
        delivered=int(ok.sum()),
        delivered_lo=lo,
        delivered_hi=hi,
        confirmed=int(conf.sum()),
    )
    for label, vals in [("rx", x[ok, 0]), ("sender", x[conf, 1])]:
        for pct in (50, 95):
            out[f"{label}_p{pct}_s"] = round(float(np.percentile(vals, pct)), 3) if len(vals) else ""
    out["mean_duplicates_to_rx"] = round(float(x[ok, 3].mean()), 4) if ok.any() else ""
    return out, x


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("--out", type=Path, default=HERE)
    p.add_argument("--replays", type=int, default=10000)
    args = p.parse_args()
    rows = read(args.trace)
    groups = {}
    for r in rows:
        grp = groups.setdefault((r["case"], int(r["db"]), r["mode"]), {})
        i = int(r["draw"])
        if i in grp:
            raise ValueError("duplicate draw")
        grp[i] = r
    stages = []
    objects = []
    costs = []
    for case in CASES:
        for db in (-6, 6):
            banks = {}
            for mode in ("HF250", "ack15"):
                grp = groups[case, db, mode]
                if set(grp) != set(range(256)):
                    raise ValueError("incomplete physical cell")
                marker = np.array([int(grp[i]["marker"]) for i in range(256)], np.int8)
                for pol in POLICIES:
                    v = np.array([int(grp[i][pol]) for i in range(256)], np.int8)
                    banks[mode, pol] = v
                    k = int(v.sum())
                    lo, hi = interval(k, len(v))
                    wins, losses = int((v > marker).sum()), int((v < marker).sum())
                    win_ci, loss_ci = interval(wins, len(v), 0.025), interval(losses, len(v), 0.025)
                    stages.append(
                        dict(
                            case=case,
                            db=db,
                            mode=mode,
                            policy=pol,
                            n=len(v),
                            exact=k,
                            lo=round(lo, 5),
                            hi=round(hi, 5),
                            only_policy=wins,
                            only_marker=losses,
                            delta_pp=round(100 * (wins - losses) / len(v), 3),
                            delta_lo_pp=round(100 * (win_ci[0] - loss_ci[1]), 3)
                            if pol != "marker"
                            else 0.0,
                            delta_hi_pp=round(100 * (win_ci[1] - loss_ci[0]), 3)
                            if pol != "marker"
                            else 0.0,
                        )
                    )
            for size in SIZES:
                draws = np.random.default_rng([735107, size]).integers(
                    256, size=(args.replays, 19, 4), dtype=np.int32
                )
                for pol in POLICIES:
                    meta = dict(case=case, db=db, policy=pol)
                    data, ack = banks["HF250", pol], banks["ack15", pol]
                    r, x = summary(data, ack, draws, size, meta, validate=case == "combined")
                    objects.append(r)
                    if pol == "marker" and case == "combined":
                        for ack_name, feedback in [
                            ("measured", ack),
                            ("perfect", np.ones_like(ack)),
                            ("stock", banks["ack15", "stock"]),
                        ]:
                            rec, actual = summary(
                                data, feedback, draws, size, dict(case="E", db=db, ack=ack_name)
                            )
                            common = (actual[:, 0] >= 0) & (x[:, 0] >= 0)
                            rec["paired_common"] = int(common.sum())
                            rec["mean_delta_rx_s"] = (
                                round(float((actual[common, 0] - x[common, 0]).mean()), 3)
                                if common.any()
                                else ""
                            )
                            costs.append(rec)
    original = [
        r
        for r in read(HERE.parent / "stress/traces.csv.gz")
        if r["suite"] == "anchor_stress" and r["db"] == "6"
    ]
    arrays = {
        (m, k): np.array(
            [int(r[k]) for r in sorted(original, key=lambda x: int(x["draw"])) if r["mode"] == m],
            np.int8,
        )
        for m in ("HF250", "ack15")
        for k in ("baseline", "candidate")
    }
    for size in SIZES:
        draws = np.random.default_rng([735107, size]).integers(
            64, size=(args.replays, 19, 4), dtype=np.int32
        )
        reference = None
        for name, feedback in [
            ("measured", arrays["ack15", "candidate"]),
            ("perfect", np.ones(64, np.int8)),
            ("stock", arrays["ack15", "baseline"]),
        ]:
            rec, actual = summary(
                arrays["HF250", "candidate"], feedback, draws, size, dict(case="D", db=6, ack=name), True
            )
            if reference is None:
                reference = actual
            common = (actual[:, 0] >= 0) & (reference[:, 0] >= 0)
            rec["paired_common"] = int(common.sum())
            rec["mean_delta_rx_s"] = (
                round(float((actual[common, 0] - reference[common, 0]).mean()), 3)
                if common.any()
                else ""
            )
            costs.append(rec)
    write(args.out / "physical.csv", stages)
    write(args.out / "objects.csv", objects)
    write(args.out / "ack_cost.csv", costs)


if __name__ == "__main__":
    main()
