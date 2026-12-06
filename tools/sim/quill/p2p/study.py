"""File-only planning model. Output physical successes and receiver-measured margins."""

from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
from functools import lru_cache
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np

# Installed nowhere: run in a checkout containing the frozen G reference.
root = Path.cwd()
sys.path[:0] = [str(root / "tools/sim/quill/cascade"), str(root / "tools/sim/quill")]
from persistent import channel, packet_for
import profiles
import compare
from quill.modem import hf250
from watterson import fading

LEVELS = ("robust", "middle", "wide", "feedback")
DB = (-6, 0, 6, 15)
CH = ("digital", "digital_path", "cold718_path")


# A turn begins at an established nominal center. Cold rig progresses after centering.
@lru_cache(None)
def modem(level):
    n, cutoff = {"middle": (64, 1020), "wide": (32, 1230)}[level]
    profile = compare.Profile("OFDM", 2800, symbol_samples=n, cutoff=cutoff)
    code = compare.IRA(compare.INFO_BITS, 0.5, seed=17)
    perm = np.random.default_rng(19).permutation(code.n)
    return profile, code, perm


def ratio(y, at, n, noise, fs, backoff):
    blocks = np.array_split(np.abs(y[at : at + n]) ** 2, 4)
    power = np.quantile([b.mean() for b in blocks], 0.25)
    return np.clip(
        10 * np.log10(max(1e-8, (power / noise - 1) * fs / 2500)) + backoff, -32, 32
    )


def wide_trial(level, ch, dbs, seed, rigseed, slot, *, clock_scale=1.0):
    p, code, perm = modem(level)
    rng = np.random.default_rng(seed)
    bits = compare.make_bits(rng)
    wave = p.frame(code.encode(bits)[perm])
    wave /= np.max(abs(wave))
    fs = round(compare.FS * clock_scale)
    lead = fs // 2 + int(rng.integers(0, 2 * p.n + 1))
    x = np.pad(wave, (lead, fs // 5))
    n = len(x)
    if ch.endswith("_path"):
        x = (
            x * fading(n, fs, 0.5, rng)
            + np.r_[np.zeros(round(fs/1000)), x[:-round(fs/1000)]] * fading(n, fs, 0.5, rng)
        ) / np.sqrt(2)
    t = (np.arange(n) - lead) / fs
    freq = profiles.errors(
        t, ch, np.random.default_rng(rigseed), False, slot, 14e6, reverse_total=True
    )
    x *= np.exp(2j * np.pi * np.cumsum(freq) / fs)
    z = (rng.normal(size=n) + 1j * rng.normal(size=n)) / np.sqrt(2)
    vals = []
    for db in dbs:
        y = x + z * np.sqrt(fs / (2500 * 10 ** (db / 10)))
        noise = np.mean(abs(y[: fs // 3]) ** 2)
        at, hz, trigger = p.acquire(y[fs // 2 :], noise)
        at += fs // 2
        ok = False
        margin = -32
        if trigger:
            start = at + len(p.preamble) + len(p.fir) // 2
            body = y[start:] * np.exp(-2j * np.pi * hz * np.arange(len(y) - start) / compare.FS)
            llr = np.empty(code.n)
            llr[perm] = p.soft_bits(body, noise, code.n)
            hard, _, syndrome = compare.decode(code.H, np.clip(llr, -25, 25), maxit=40)
            ok = bool(syndrome and np.array_equal(hard[: code.k], bits))
            # Fixed predicted OFDM backoff for the unmodified published pilot design.
            margin = ratio(y, at, len(wave), noise, fs, 9.0)
        vals.append((db, level, int(ok), round(margin, 2), len(wave) / fs))
    return vals


def physical(task):
    ch, i, age = task
    rig, forward, reverse, content = np.random.SeedSequence([827191, i]).spawn(4)
    # Same pair per bank index, both ends; sample the first ten minutes of warm-up.
    slot = np.random.default_rng(content).uniform(0, 600) if age is None else age
    if age is not None:
        # Hold both radios fixed. New noise and fading at each sampled age.
        forward, reverse, content = np.random.SeedSequence([827192, i, age]).spawn(3)
    out = []
    for level in LEVELS:
        if level in ("middle", "wide"):
            rows = wide_trial(level, ch, DB, forward, rig, slot)
        else:
            mode = "HF250" if level == "robust" else "ack16"
            pkt = packet_for("HF250", np.random.default_rng(content))
            if level == "feedback":
                # Use the existing modeled CRC-protected 16-byte feedback waveform.
                from object_phy import packet_for as control

                pkt = control("ack16", np.random.default_rng(content))
            from object_phy import synthesize as synth

            wave = synth(mode, pkt)
            rev = level == "feedback"
            sig, z = channel(
                wave,
                ch,
                rig,
                reverse if rev else forward,
                rev,
                slot + 19.116 * rev,
                14e6,
                reverse_total=True,
            )
            rows = []
            for db in DB:
                iq = sig + z * np.sqrt(2000 / (2500 * 10 ** (db / 10)))
                if rev:
                    # G's binding-aware parser supports 15-byte ACKs only; decode the
                    # local research grant with the same wide acquisition and bound ACK header.
                    from transport import ACK, checked

                    def report_header(raw):
                        body = checked(raw)
                        tag, net, source, obj, bitmap = ACK.unpack(body[:-1])
                        if tag != 0x11:
                            raise ValueError("feedback type")
                        return (net, source, obj), bitmap

                    with patch.object(hf250, "read_ack", report_header):
                        r = hf250.receive_peer(
                            iq, 16, (1, 1), "cascade", hf250.PeerCarrier(), 0, 0, 400
                        )
                    raw, at = r.raw, r.onset
                else:
                    result = hf250.receive(iq, len(pkt), peer=hf250.PeerCarrier())
                    raw, at = result.raw, result.onset
                ok = raw is not None and raw == pkt
                margin = (
                    ratio(iq, at, len(wave), np.mean(abs(iq[:1000]) ** 2), 2000, 0)
                    if ok
                    else -32
                )
                rows.append((db, level, int(ok), round(margin, 2), len(wave) / 2000))
        out.extend((ch, i, *([] if age is None else [age]), *r) for r in rows)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--draws", type=int, default=128)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--ages", action="store_true")
    args = p.parse_args()
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(
        (
            "channel draw "
            + ("age " if args.ages else "")
            + "db level exact reported_db seconds"
        ).split()
    )
    with ProcessPoolExecutor(args.jobs) as pool:
        for r in pool.map(
            physical,
            (
                (ch, i, age)
                for ch in CH
                for i in range(args.draws)
                for age in (
                    (0, 30, 60, 120, 240, 480, 900, 1800) if args.ages else (None,)
                )
            ),
            chunksize=2,
        ):
            w.writerows(r)
            sys.stdout.flush()
