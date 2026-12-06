"""Summarize completed or timed-out radio sessions, including failures.

One CSV record per scheduled trial, with keys mode, version, channel,
channel_seed, payload_bytes, snr_2500_db, power_basis (avg or pep), target_tx_dbm, tx_avg_dbm,
tx_pep_dbm, elapsed_s, useful_bytes, first_decode, done_by_deadline.
Use the trial deadline for elapsed_s when the trial does not finish. Do not
include corrupt or duplicate data in useful_bytes. First decode means correct
first structured message/packet, as specified in the test plan.
"""
import argparse
import csv
import json
import math
from collections import defaultdict

FIELDS = ("mode", "version", "channel", "payload_bytes", "snr_2500_db",
          "power_basis", "target_tx_dbm")


def wilson(k, n, z=1.959963984540054):
    p = k / n
    d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d
    w = z * math.sqrt((p*(1-p) + z*z/(4*n))/n) / d
    return max(0., c-w), min(1., c+w)


def boolean(text):
    if text not in ("0", "1"):
        raise ValueError("first_decode and done_by_deadline must be 0 or 1")
    return int(text)


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        basis = row["power_basis"]
        if basis not in {"avg", "pep"}:
            raise ValueError("power_basis must be avg or pep")
        tx_dbm = float(row["target_tx_dbm"])
        measured = float(row[f"tx_{basis}_dbm"])
        size = int(row["payload_bytes"])
        snr = float(row["snr_2500_db"])
        length = float(row["elapsed_s"])
        useful = int(row["useful_bytes"])
        first, done = boolean(row["first_decode"]), boolean(row["done_by_deadline"])
        if (not all(math.isfinite(x) for x in (tx_dbm, measured, snr, length))
                or length <= 0 or size <= 0 or useful < 0 or useful > size
                or (done and useful != size)):
            raise ValueError("Invalid SNR, power, time, length, or completion")
        key = (row["mode"], row["version"], row["channel"], size, snr, basis, tx_dbm)
        groups[key].append((length, useful, first, done, row["channel_seed"], measured))
    for key, group in sorted(groups.items()):
        n = len(group)
        if len({g[4] for g in group}) != n:
            raise ValueError(f"Repeated channel seed inside configuration: {key}")
        f = sum(g[2] for g in group)
        k = sum(g[3] for g in group)
        yield dict(zip(FIELDS, key), trials=n, actual_power_dbm_range=(min(g[5] for g in group), max(g[5] for g in group)),
                   first_decode=f/n, first_decode_wilson95=wilson(f, n),
                   delivered_by_deadline=k/n, delivered_wilson95=wilson(k, n),
                   wall_goodput_Bps=sum(g[1] for g in group)/sum(g[0] for g in group))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sessions", help="CSV as defined above")
    a = p.parse_args()
    with open(a.sessions, newline="", encoding="utf-8") as source:
        print(json.dumps(list(summarize(csv.DictReader(source))), indent=2))


if __name__ == "__main__":
    main()
