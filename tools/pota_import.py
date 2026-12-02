#!/usr/bin/env python3
"""Build a LOCAL Parks on the Air table from your own download of the POTA park export. Not bundled with SCRIBE.

    curl -o all_parks_ext.csv https://pota.app/all_parks_ext.csv      # your own copy, under POTA's terms
    python tools/pota_import.py all_parks_ext.csv ~/.scribe/pota-parks.json [--all]

Why local: the POTA park list is published by Parks on the Air (copyright 2018-2026, a registered service mark) and the
SCRIBE project found no licence that allows redistributing it (spec/lexicon/POTA.md). SCRIBE codes the *reference*
("US-2942") structurally, with no table at all (SPEC 30.4); a receiver that has imported its own table can show the
park name, state, grid and position next to it (lexicon.park_info).

Output: {"source": ..., "imported": ISO date, "count": n, "parks": {"US-2942": [name, location, lat, lon, grid]}}.
Inactive parks are skipped unless --all.
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path


def load_csv(path, include_inactive=False):
    parks = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if not include_inactive and str(r.get("active", "1")).strip() not in ("1", "true", "True"):
                continue
            try:
                lat, lon = round(float(r["latitude"]), 5), round(float(r["longitude"]), 5)
            except (TypeError, ValueError):
                lat = lon = None
            parks[r["reference"].strip()] = [r["name"].strip(), r.get("locationDesc", "").strip(), lat, lon,
                                             r.get("grid", "").strip()]
    return parks


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    parks = load_csv(argv[0], "--all" in argv)
    out = {"source": "user download of https://pota.app/all_parks_ext.csv (not redistributed)",
           "imported": dt.date.today().isoformat(), "count": len(parks), "parks": parks}
    Path(argv[1]).expanduser().parent.mkdir(parents=True, exist_ok=True)
    Path(argv[1]).expanduser().write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(parks)} parks -> {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
