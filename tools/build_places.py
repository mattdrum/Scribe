#!/usr/bin/env python3
"""Build the places dictionary (dictionary id 3, SPEC 32.5) from public-domain and CC0 sources.

    python tools/build_places.py --seed RAW_DIR    # re-read the raw downloads into spec/places/*.csv (one-off)
    python tools/build_places.py                   # build places-v1.json, STATS.md from the CSVs
    python tools/build_places.py --check           # committed JSON current, indexes append-only

RAW_DIR holds:
  airports.csv            OurAirports (public domain), https://davidmegginson.github.io/ourairports-data/airports.csv
  APT_BASE.csv            FAA NASR 28-day subscription APT_BASE (US Government work), 26 Nov 2026 cycle
  c_16ap26.dbf            NWS counties shapefile attributes (US Government work), https://www.weather.gov/gis/Counties
  z_16ap26.dbf            NWS public forecast zones attributes (US Government work), https://www.weather.gov/gis/PublicZones
  wd_P297.csv, wd_P300.csv  Wikidata (CC0) ISO 3166-1 alpha-2 and ISO 3166-2 codes with coordinates (current codes only)

Not included, by licence: POTA parks (spec/lexicon/POTA.md), SOTA summits (General Rules 3.17: no copying of data for
website use without permission), IOTA islands (directory licensed for personal non-commercial home use only).
"""
import csv
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PL = ROOT / "spec" / "places"
OUT = PL / "places-v1.json"
VERSION = 1
CATS = {"country": 0, "subdivision": 1, "airport": 2, "county": 3, "nws_zone": 4}
FILES = [("countries.csv", "country"), ("subdivisions.csv", "subdivision"), ("airports.csv", "airport"),
         ("counties.csv", "county"), ("nws_zones.csv", "nws_zone")]
COLS = ["code", "name", "qual", "lat", "lon", "extra"]


def dbf(path):
    b = Path(path).read_bytes()
    n, hl, rl = struct.unpack("<IHH", b[4:12])
    fields, o = [], 32
    while b[o] != 0x0D:
        fields.append((b[o:o + 11].split(b"\0")[0].decode(), b[o + 16]))
        o += 32
    for i in range(n):
        r = b[hl + i * rl: hl + (i + 1) * rl]
        if r[:1] == b"*":
            continue
        p, d = 1, {}
        for name, ln in fields:
            d[name] = r[p:p + ln].decode("latin-1").strip()
            p += ln
        yield d


def r5(v):
    return round(float(v), 5)


def wd_point(s):
    m = re.match(r"Point\(([-0-9.eE]+) ([-0-9.eE]+)\)", s or "")
    return (r5(m.group(2)), r5(m.group(1))) if m else (None, None)


def title_faa(s):
    s = s.title()
    return re.sub(r"\b(Muni|Rgnl|Intl|Co|Arpt|Fld)\b", lambda m: {"Muni": "Municipal", "Rgnl": "Regional",
                  "Intl": "International", "Co": "County", "Arpt": "Airport", "Fld": "Field"}[m.group(1)], s)


def seed(raw):
    raw = Path(raw)
    out = {}
    # countries and subdivisions (Wikidata, CC0): one row per code, the first with coordinates
    for fn, key, cat in (("wd_P297.csv", "country", "countries.csv"), ("wd_P300.csv", "subdivision", "subdivisions.csv")):
        seen = {}
        for r in csv.DictReader(open(raw / fn, encoding="utf-8")):
            code = r["code"].strip()
            ok = re.fullmatch(r"[A-Z]{2}", code) if key == "country" else re.fullmatch(r"[A-Z]{2}-[A-Z0-9]{1,3}", code)
            if not ok:
                continue
            lat, lon = wd_point(r["coord"])
            if code not in seen or (seen[code][3] is None and lat is not None):
                seen[code] = [code, r["itemLabel"].strip(), code.split("-")[0] if key == "subdivision" else "", lat, lon, ""]
        out[cat] = sorted(seen.values(), key=lambda x: x[0])
    countries = {r[0] for r in out["countries.csv"]}
    out["subdivisions.csv"] = [r for r in out["subdivisions.csv"] if r[2] in countries]
    # airports: OurAirports large + medium worldwide, plus US public-use (FAA facility use PU, status O, site type A)
    oa = list(csv.DictReader(open(raw / "airports.csv", encoding="utf-8")))
    faa = [r for r in csv.DictReader(open(raw / "APT_BASE.csv", encoding="latin-1"))
           if r["SITE_TYPE_CODE"] == "A" and r["FACILITY_USE_CODE"] == "PU" and r["ARPT_STATUS"] == "O"]
    pu_ids = {r["ARPT_ID"] for r in faa}
    rows, have = [], set()
    rank = {"large_airport": 0, "medium_airport": 1, "small_airport": 2, "seaplane_base": 3}
    for a in sorted(oa, key=lambda a: (rank.get(a["type"], 9), a["ident"])):
        us_pu = a["iso_country"] == "US" and a["local_code"] in pu_ids
        if a["type"] not in ("large_airport", "medium_airport") and not us_pu:
            continue
        ident = a["icao_code"] or a["gps_code"] or a["ident"]
        extra = ";".join(x for x in (f"iata={a['iata_code']}" if a["iata_code"] else "",
                                       f"faa={a['local_code']}" if a["iso_country"] == "US" and a["local_code"] else "",
                                       a["type"], "public-use" if us_pu else "") if x)
        rows.append([ident, a["name"], a["iso_region"], r5(a["latitude_deg"]), r5(a["longitude_deg"]), extra])
        have.add(a["local_code"] if a["iso_country"] == "US" else None)
    for r in sorted(faa, key=lambda r: r["ARPT_ID"]):
        if r["ARPT_ID"] in have:
            continue
        rows.append([r["ICAO_ID"] or r["ARPT_ID"], title_faa(r["ARPT_NAME"]), f"US-{r['STATE_CODE']}", r5(r["LAT_DECIMAL"]),
                     r5(r["LONG_DECIMAL"]), f"faa={r['ARPT_ID']};public-use;source=FAA NASR"])
    out["airports.csv"] = rows
    # counties (NWS, FIPS), deduplicated by FIPS (a county split between forecast offices appears more than once)
    cty = {}
    for d in dbf(next(raw.glob("c_*.dbf"))):
        if d["FIPS"] not in cty:
            cty[d["FIPS"]] = [d["FIPS"], f"{d['COUNTYNAME']} County" if d["STATE"] not in ("LA", "AK", "PR", "VI", "GU", "AS", "MP") and not re.search(r"(City|Borough|Parish|Municipality)$", d["COUNTYNAME"]) else d["COUNTYNAME"],
                              d["STATE"], r5(d["LAT"]), r5(d["LON"]), f"cwa={d['CWA']}"]
    out["counties.csv"] = sorted(cty.values(), key=lambda x: x[0])
    zones = {}
    for d in dbf(next(raw.glob("z_*.dbf"))):
        code = f"{d['STATE']}Z{d['ZONE']}"
        if code not in zones:
            zones[code] = [code, d["NAME"], d["STATE"], r5(d["LAT"]), r5(d["LON"]), f"cwa={d['CWA']}"]
    out["nws_zones.csv"] = sorted(zones.values(), key=lambda x: x[0])
    for fn, rows in out.items():
        with open(PL / fn, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(COLS)
            w.writerows(rows)
        print(fn, len(rows))


def build():
    entries, counts = [], {}
    for fn, cat in FILES:
        with open(PL / fn, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        counts[cat] = len(rows)
        for r in rows:
            entries.append([CATS[cat], r["code"], r["name"], r["qual"], float(r["lat"]) if r["lat"] else None,
                            float(r["lon"]) if r["lon"] else None, r["extra"]])
    return {"dictionary": "SCRIBE places", "id": 3, "version": VERSION, "format": "SPEC section 32.5",
            "cats": CATS, "columns": ["cat", "code", "name", "qual", "lat", "lon", "extra"],
            "text_forms": {"0": "name", "1": "code", "2": "name, qual"}, "counts": counts, "entries": entries}


def main():
    if "--seed" in sys.argv:
        seed(sys.argv[sys.argv.index("--seed") + 1])
    d = build()
    js = json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        o = [(e[0], e[1]) for e in old["entries"]]
        assert [(e[0], e[1]) for e in d["entries"]][:len(o)] == o, "places: committed codes changed (append-only)"
        assert OUT.read_text(encoding="utf-8") == js, "places-v1.json is stale: run tools/build_places.py"
        print("places ok")
        return
    OUT.write_text(js, encoding="utf-8")
    lines = ["# Places statistics (generated by tools/build_places.py)", "", f"Places dictionary id 3, version {VERSION}: "
             f"{len(d['entries'])} entries, {OUT.stat().st_size:,} bytes JSON.", "", "| category | entries |", "|---|---:|"]
    lines += [f"| {k} | {v:,} |" for k, v in d["counts"].items()]
    (PL / "STATS.md").write_text("\n".join(lines) + "\n")
    print(d["counts"], OUT.stat().st_size)


if __name__ == "__main__":
    main()
