#!/usr/bin/env python3
"""Build the weather dictionary (dictionary id 5, SPEC 32.7) from spec/weather/*.csv and the tables below.

    python tools/build_weather.py [--check]

The CSVs come from tools/weather_seed.py (cited sources there and in spec/weather/SOURCES.md). The text list
("texts") is what lexicon sub 5 indexes; it is append-only: new entries go at the end, never reorder.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WX = ROOT / "spec" / "weather"
OUT = WX / "weather-v1.json"
VERSION = 1

# WMO International Cloud Atlas, the ten genera (https://cloudatlas.wmo.int/en/clouds-genera.html): abbr, name, etage
CLOUDS = [["Ci", "Cirrus", "high"], ["Cc", "Cirrocumulus", "high"], ["Cs", "Cirrostratus", "high"],
          ["Ac", "Altocumulus", "middle"], ["As", "Altostratus", "middle"], ["Ns", "Nimbostratus", "middle"],
          ["Sc", "Stratocumulus", "low"], ["St", "Stratus", "low"], ["Cu", "Cumulus", "low"], ["Cb", "Cumulonimbus", "low"]]
# Spotter features named in the NWS Weather Spotter's Field Guide (2011)
FEATURES = ["Wall Cloud", "Rotating Wall Cloud", "Funnel Cloud", "Shelf Cloud", "Roll Cloud", "Rain-Free Base",
            "Mammatus", "Scud", "Inflow Bands", "Beaver Tail", "Tail Cloud", "Overshooting Top", "Anvil"]
# SKYWARN report: WHO / WHAT / WHEN / WHERE plus the per-hazard details of the Field Guide, section 1
EVENTS = ["Tornado", "Funnel Cloud", "Wall Cloud", "Rotating Wall Cloud", "Hail", "Wind", "Wind Damage", "Flash Flooding",
          "Flooding", "Heavy Rain", "Lightning", "Freezing Rain", "Ice Accumulation", "Heavy Snow", "Blizzard",
          "Waterspout", "Squall Line", "Heavy Freezing Spray", "Tsunami", "Coastal Flooding", "Lakeshore Flooding",
          "High Surf", "Dense Fog", "Dust Storm", "Other"]
SKYWARN_FIELDS = [
    ["who", "WHO you are: trained spotter (name, call sign or spotter ID)"],
    ["what", "WHAT you have witnessed: the specific weather event"],
    ["when", "WHEN the event occurred (not when you make your report)"],
    ["where", "WHERE the event occurred (not necessarily your location), using well known roads or landmarks"],
    ["hail", "Hail: the size of the largest stone and any damage (compare to coins or balls, not marbles, or measure)"],
    ["wind", "Wind: estimated or measured speed and wind damage (tree: height, diameter, healthy or decayed, type; "
             "structure: well built or outbuilding, material, mobile home anchored)"],
    ["tornado", "Tornado: damage observed, time on the ground (start and end), width, path length"],
    ["flood", "Flash flooding: flooded roads, rivers, streams with approximate depth; standing or flowing; rising, "
              "steady or falling; known flood-prone area; damage or mud slides"],
    ["wall_cloud", "Wall cloud: rotating or not, and how long it has existed"],
    ["funnel", "Funnel cloud: organization, persistence and rotation"],
    ["lightning", "Lightning: only when damage or injuries occur"],
    ["winter", "Winter: freezing rain, ice accumulation and damage; heavy snow accumulation and damage; blizzard "
               "(winds 35 mph or more and visibility 1/4 mile or less)"],
    ["marine", "Marine: waterspouts (rotation observed), squall lines, heavy freezing spray, waves and winds unlike "
               "the forecast, tsunami inundation, coastal and lakeshore flooding, high surf"],
    ["other", "Dense fog or dust storm: visibility 1/4 mile or less"],
]
THRESHOLDS = {"severe_hail_in": 1.0, "severe_gust_mph": 58, "severe_gust_kt": 50, "blizzard_wind_mph": 35,
              "blizzard_visibility_mi": 0.25, "dense_fog_visibility_mi": 0.25}


def rd(name):
    with open(WX / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build():
    wmo = [[r["code"], r["meaning"]] for r in rd("wmo4677.csv")]
    pp = [[r["pp"], r["phenomenon"]] for r in rd("vtec_phenomena.csv")]
    sig = [[r["s"], r["significance"]] for r in rd("vtec_significance.csv")]
    bf = [[int(r["force"]), r["knots"], r["name"], r["effects_sea_then_land"]] for r in rd("beaufort.csv")]
    hail = [[r["object"], r["diameter"]] for r in rd("hail_sizes.csv")]
    texts, seen = [], set()

    def add(t, kind, ref):
        if t and t not in seen:
            seen.add(t)
            texts.append([t, kind, ref])

    for code, name in pp:                                    # headline names, title and upper case
        for s, sname in sig:
            if s in "WAY":
                add(f"{name} {sname}", "vtec", f"{code}.{s}")
                add(f"{name} {sname}".upper(), "vtec", f"{code}.{s}")
    for code, name in pp:
        add(name, "vtec_phenomenon", code)
        add(name.upper(), "vtec_phenomenon", code)
    for s, sname in sig:
        add(sname, "vtec_significance", s)
    for f, kt, name, _ in bf:
        add(name, "beaufort", str(f))
        add(f"Beaufort {f}", "beaufort", str(f))
        add(f"Force {f}", "beaufort", str(f))
    for abbr, name, _ in CLOUDS:
        add(name, "cloud", abbr)
    for ft in FEATURES:
        add(ft, "feature", ft)
        add(ft.lower(), "feature", ft)
    for ev in EVENTS:
        add(ev, "skywarn_event", ev)
    for obj, dia in hail:
        o = obj.lower()
        for t in (f"{o} size hail", f"{o}-size hail", f"{o} size", f"{o}-size", f"{obj} size hail", f"{o.capitalize()} size hail",
                  f"{o.capitalize()}-size hail"):
            add(t, "hail", obj)
    for code, meaning in wmo:
        if not meaning.startswith("-"):
            add(meaning, "wmo4677", code)
    for t in ("SKYWARN", "SKYWARN spotter", "spotter report", "storm report", "NWS", "Storm Prediction Center"):
        add(t, "term", t)
    return {"dictionary": "SCRIBE weather", "id": 5, "version": VERSION, "format": "SPEC section 32.7",
            "wmo4677": wmo, "clouds": CLOUDS, "features": FEATURES,
            "vtec": {"phenomena": pp, "significance": sig, "format": "PP.S, e.g. TO.W = Tornado Warning"},
            "beaufort": bf, "hail_sizes": hail,
            "skywarn": {"events": EVENTS, "fields": SKYWARN_FIELDS, "thresholds": THRESHOLDS},
            "texts": texts}


def main():
    d = build()
    js = json.dumps(d, ensure_ascii=False, indent=0, separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        assert [t[0] for t in d["texts"]][:len(old["texts"])] == [t[0] for t in old["texts"]], "weather texts not append-only"
        assert OUT.read_text(encoding="utf-8") == js, "weather-v1.json is stale: run tools/build_weather.py"
        print("weather ok")
        return
    OUT.write_text(js, encoding="utf-8")
    print({k: len(v) for k, v in d.items() if isinstance(v, list)}, OUT.stat().st_size)


if __name__ == "__main__":
    main()
