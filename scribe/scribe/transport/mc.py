"""Fast Monte-Carlo of delivery under loss. Uses the MDS property of the Reed-Solomon code (any k distinct shards
decode) and the exact index bookkeeping of Sender/Receiver, so it can run millions of trials; endtoend.py runs the real
objects and tests/test_transport.py checks the two agree."""
from __future__ import annotations
import math
import random
from dataclasses import dataclass

from .loss import Channel


def trial_oneshot(k: int, n: int, chan: Channel, passes: int = 1) -> bool:
    """Send shards 0..n-1 (optionally the whole sequence `passes` times); success if >= k distinct shards arrive."""
    have = set()
    for _ in range(passes):
        for i in range(n):
            if not chan.lost():
                have.add(i)
        chan.new_epoch()
    return len(have) >= k


def trial_single(repeat: int, chan: Channel) -> bool:
    return any(not chan.lost() for _ in range(1 + repeat))


def trial_nack(k: int, m0: int, chan: Channel, ctl: Channel, mode: str = "fec", max_nacks: int = 4,
               margin: bool = True, max_repair_frac: float = 1.0) -> dict:
    """One message with feedback. Returns dict(ok, rounds_done, data_pkts, ctl_pkts, attempts, unaware)."""
    have: set = set()
    hi = -1
    n0 = k + m0
    data_pkts = n0
    for i in range(n0):
        if not chan.lost():
            have.add(i)
            hi = max(hi, i)
    out = dict(ok=len(have) >= k, rounds=0, data_pkts=data_pkts, ctl_pkts=0, attempts=0, unaware=False,
               done_round=0 if len(have) >= k else None)
    if out["ok"]:
        return out
    if not have:
        out["unaware"] = True     # the receiver never heard of the message: it cannot ask
        return out
    nextpar = n0
    cap = max(4, math.ceil(k * max_repair_frac))
    repaired = 0
    while len(have) < k and out["attempts"] < max_nacks:
        need = k - len(have)
        if margin and hi >= 0:
            p_est = min(0.5, max(0.0, 1.0 - len(have) / (hi + 1)))
            need = math.ceil(need / (1.0 - p_est))
        need = min(need, 255)
        out["attempts"] += 1
        out["ctl_pkts"] += 1
        chan.new_epoch()
        ctl.new_epoch()
        if ctl.lost():
            continue                              # NACK lost: receiver times out and asks again (backoff)
        n = min(need, cap - repaired)
        if n <= 0:
            break
        repaired += n
        if mode == "fec":
            idxs = []
            for _ in range(n):
                idxs.append(nextpar)
                nextpar = nextpar + 1 if nextpar < 255 else k
        else:                                      # selective repeat: resend the data fragments reported missing
            missing = [i for i in range(k) if i not in have]
            idxs = missing[:n]
            while len(idxs) < n:
                idxs.append(nextpar)
                nextpar = nextpar + 1 if nextpar < 255 else k
        chan.new_epoch()
        for i in idxs:
            if not chan.lost():
                have.add(i)
                hi = max(hi, i)
        out["data_pkts"] += n
        out["rounds"] += 1
        if len(have) >= k:
            out["ok"] = True
            out["done_round"] = out["rounds"]
    return out


def run_cell(k: int, m0: int, kind: str, p: float, strategy: str, trials: int, seed: int, burst: float = 3.0,
             single: bool = False, repeat: int = 0) -> dict:
    """strategy: 'none' | 'rep2' | 'fec' (m0 parity, one shot) | 'nack-fec' | 'nack-sr'."""
    rng = random.Random(seed)
    ch = Channel(kind, p, rng, burst)
    ct = Channel("random", p, rng)         # NACK is one small packet; model its loss at the same average rate
    ok = 0
    agg = dict(rounds=0, data=0, ctl=0, attempts=0, unaware=0)
    by_round = [0] * 6
    for _ in range(trials):
        ch.new_epoch()
        if single:
            r = trial_single(repeat, ch)
            ok += r
            agg["data"] += 1 + repeat
            continue
        if strategy == "none":
            r = trial_oneshot(k, k, ch)
            agg["data"] += k
        elif strategy == "rep2":
            r = trial_oneshot(k, k, ch, passes=2)
            agg["data"] += 2 * k
        elif strategy == "fec":
            r = trial_oneshot(k, k + m0, ch)
            agg["data"] += k + m0
        else:
            o = trial_nack(k, m0, ch, ct, mode="fec" if strategy == "nack-fec" else "sr")
            r = o["ok"]
            agg["rounds"] += o["rounds"]
            agg["data"] += o["data_pkts"]
            agg["ctl"] += o["ctl_pkts"]
            agg["attempts"] += o["attempts"]
            agg["unaware"] += o["unaware"]
            if r:
                by_round[min(o["done_round"], 5)] += 1
        ok += r
    res = dict(delivered=ok / trials, mean_data_pkts=agg["data"] / trials)
    if strategy.startswith("nack"):
        res.update(mean_rounds=agg["rounds"] / trials, mean_ctl_pkts=agg["ctl"] / trials,
                   mean_nack_attempts=agg["attempts"] / trials, unaware=agg["unaware"] / trials,
                   p_by_round=[sum(by_round[:i + 1]) / trials for i in range(4)])
    return res
