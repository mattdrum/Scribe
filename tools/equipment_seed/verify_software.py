#!/usr/bin/env python3
"""Check each software URL and keep only the claimed modes that the page text actually names.

Writes url_status ('200', '403', 'unreachable', ...) and the verified modes back into spec/equipment/software.csv.
Claimed-but-unverified modes are removed (a blank field is better than an unchecked one).
"""
import csv
import html
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "spec" / "equipment" / "software.csv"
KEYS = {"FT8": "FT8", "FT4": "FT4", "JT65": "JT65", "JT9": "JT9", "WSPR": "WSPR", "MSK144": "MSK144", "Q65": "Q65",
        "FST4": "FST4", "JS8": "JS8", "PSK31": "PSK31", "RTTY": "RTTY", "Olivia": "Olivia", "MFSK": "MFSK",
        "THOR": "THOR", "Hellschreiber": "Hell", "DominoEX": "Domino", "Contestia": "Contestia", "FreeDV": "FreeDV",
        "VARA HF": "VARA", "VARA FM": "VARA", "ARDOP": "ARDOP", "PACTOR": "PACTOR", "VARA": "VARA", "APRS": "APRS",
        "Meshtastic": "Meshtastic", "D-STAR": "D-STAR", "DMR": "DMR", "P25": "P25", "NXDN": "NXDN", "SSTV": "SSTV",
        "SCRIBE": "SCRIBE"}


def fetch(url):
    r = subprocess.run(["curl", "-sL", "-m", "25", "-A", "Mozilla/5.0", "-w", "\n%{http_code}", url], capture_output=True)
    body = r.stdout.decode("utf-8", "ignore")
    code = body.rsplit("\n", 1)[-1].strip() if body else "000"
    body = body.rsplit("\n", 1)[0]
    return code, re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))


def main():
    rows = list(csv.DictReader(open(P, newline="", encoding="utf-8")))
    cols = list(rows[0].keys())
    for r in rows:
        code, text = fetch(r["url"])
        r["url_status"] = "unreachable" if code in ("000", "") else code
        claimed = [m for m in r["modes"].split(";") if m]
        keep = [m for m in claimed if code == "200" and KEYS.get(m, m).lower() in text.lower()]
        if claimed and keep != claimed:
            r["note"] = (r["note"] + "; " if r["note"] else "") + "modes not confirmed on the page: " + ",".join(m for m in claimed if m not in keep)
        r["modes"] = ";".join(keep)
        print(r["name"], r["url_status"], r["modes"])
    with open(P, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
