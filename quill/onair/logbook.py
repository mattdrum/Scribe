"""Append-only local observations. Field test exports mirror fixed-pair trials."""

import csv
import fcntl
from datetime import datetime, timezone
import os
from pathlib import Path

FIELDS = (
    "utc session exchange net source event burst mode lane dial_hz watts duration_s id_sent "
    "state result offset_hz override snr_db bytes elapsed_s"
).split()
PAIR = (
    "profile rf_mhz draw db policy bytes delivered rx_s ideal_ack_s data_sent data_ok "
    "ack_sent ack_ok first_data first_ack"
).split()


def append(path, **row):
    path = Path(path)
    with os.fdopen(
        os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o600), "a+", newline=""
    ) as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        header = next(csv.reader(f), None)
        if header is not None and header != FIELDS:
            raise ValueError("burst-log schema differs; start a fresh station log")
        writer = csv.DictWriter(f, FIELDS)
        if header is None:
            writer.writeheader()
        writer.writerow(dict(utc=datetime.now(timezone.utc).isoformat(), **row))
        f.flush()
        os.fsync(f.fileno())


def export(paths, out):
    """Join operator reports from both ends by the agreed exchange and burst numbers."""
    exchanges = {}
    for path in paths:
        with Path(path).open() as f:
            for row in csv.DictReader(f):
                exchanges.setdefault(row["exchange"], []).append(row)
    w = csv.DictWriter(out, PAIR, lineterminator="\n")
    w.writeheader()
    for name, rows in exchanges.items():
        sent = [r for r in rows if r["event"] == "end" and r["state"] == "sent"]
        if not sent:
            continue
        sent.sort(key=lambda r: r["utc"])
        if len({r["burst"] for r in sent}) != len(sent):
            raise ValueError("duplicate burst identifiers across station logs")
        reports = {r["burst"]: r["result"] for r in rows if r["event"] == "far"}
        ends = [r for r in rows if r["event"] == "object"]
        final = ends[-1] if ends else {}
        row = dict(
            profile="onair",
            rf_mhz=float(sent[0]["dial_hz"]) / 1e6,
            draw=name,
            db=final.get("snr_db", ""),
            policy="peer",
            bytes=final.get("bytes", ""),
            delivered=final.get("result", ""),
            rx_s=final.get("elapsed_s", ""),
        )
        for mode in ("data", "ack"):
            parts = [r for r in sent if r["mode"] == mode]
            valid = [reports.get(r["burst"]) for r in parts]
            row[mode + "_sent"] = len(parts)
            row[mode + "_ok"] = (
                sum(v == "ok" for v in valid)
                if all(v in ("ok", "miss") for v in valid)
                else ""
            )
            row["first_" + mode] = (
                int(valid[0] == "ok") if valid and valid[0] in ("ok", "miss") else ""
            )
        w.writerow(row)
