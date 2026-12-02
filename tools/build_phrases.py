#!/usr/bin/env python3
"""Build the phrase book (dictionary id 6, SPEC 32.8): message templates with slots.

    python tools/build_phrases.py [--check]

A template is literal text with "{}" slots. Lexicon sub 4 sends a phrase index and, per slot, the slot's own
lexicon segments, so "Am in {} hospital. ..." with "Johnson City Medical Center" costs the index plus that name.
Append-only: new phrases go at the end. Sources, in spec/phrases/SOURCES.md:
  arl.csv       ARRL FSD-3 (5/05) numbered radiogram texts, "_____" blanks become slots
  prowords.csv  USCG Radiotelephone Handbook CGTTP 6-01.1A prowords as compiled for FEMA SHARES (NEARES list); the
                ACP 125(F) procedure words are the same set (CCEB, 2001); "(...)" becomes a slot
  SAFE_WELL     American Red Cross Safe and Well standard messages (brochure H21270-05/12)
  OPS           logistics and status phrases written for SCRIBE from ICS 213/214 and ARES net practice
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PD = ROOT / "spec" / "phrases"
OUT = PD / "phrases-v1.json"
VERSION = 1

ARL_CATEGORY = {**{n: "welfare" for n in (1, 2, 3, 4, 5, 6, 7, 12, 15, 18, 19, 20)},
                **{n: "emergency" for n in (8, 9, 10, 11, 13, 14, 16, 17, 21, 22, 23, 24, 25, 26)},
                **{n: "greeting" for n in (46, 50, 51, 52, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 68, 69)},
                **{n: "logistics" for n in (47, 53, 64, 65, 66, 67)}}
SAFE_WELL = ["I am safe and well.", "Family and I are safe and well.", "I am at a shelter.", "I am currently at home.",
             "I am safe and well. I will contact you when I am able.", "Family and I are safe and well. We are at {}.",
             "I am at a shelter: {}.", "I am staying with {}."]
OPS = {
    "welfare": ["All family members accounted for.", "{} is safe and well.", "{} are safe and well.",
                "Please tell {} that I am safe and well.", "No injuries here.", "Minor injuries only. Treated on site.",
                "Request welfare check on {} at {}.", "Unable to reach {}. Please check on them.",
                "Pets are safe.", "House damaged but we are fine.", "Phone service is out. Contact me by radio."],
    "emergency": ["Need medical assistance at {}.", "Ambulance needed at {}.", "{} patients need transport.",
                  "Fire at {}.", "Building collapse at {}.", "People trapped at {}.", "Gas leak reported at {}.",
                  "Hazardous materials spill at {}.", "Road impassable at {}.", "Bridge out at {}.",
                  "Water rising at {}. Evacuation needed.", "Request search and rescue at {}.",
                  "Mass casualty incident at {}. Estimated {} patients.", "START triage: {} immediate, {} delayed, {} minor, {} expectant.",
                  "Shelter in place.", "Evacuate now.", "Life safety emergency at {}."],
    "logistics": ["Request {} at {} by {}.", "Need {} at {}.", "Need {} at {} before {}.", "{} delivered to {}.",
                  "{} delivered to {} at {}.", "Logistics copies. ETA {}.", "ETA {}.", "En route to {}. ETA {}.",
                  "Arrived at {}.", "Departing {} for {}.", "Fuel remaining about {} hours.", "Request {} gal diesel at {}.",
                  "Request {} gal gasoline at {}.", "Need {} cots and {} blankets at {}.", "Need {} meals at {} by {}.",
                  "Need drinking water for {} people at {}.", "Need {} radio operators at {}.", "Need relief operator at {} by {}.",
                  "Supplies received. Thank you.", "Request cancelled.", "Resource request number {}.",
                  "Pick up at {}.", "Staging at {}.", "Report to {}.", "Generator online.", "On generator power."],
    "status": ["Net opened on {}.", "Net closed.", "Net control is {}.", "{} stations checked in.", "No traffic.",
               "Traffic for {}.", "Standing by on {}.", "Moving to {}.", "Back on {}.", "QRT at {}.",
               "Relayed to {}.", "Relayed to NWS.", "Message delivered.", "Message received.", "Copy all.",
               "Shelter {} open. Census {}.", "Shelter {} closed.", "Shelter {} on generator.", "Shelter {} at capacity.",
               "Commercial power out at {}.", "Commercial power restored at {}.", "Cell service out at {}.",
               "Internet down at {}.", "Repeater {} is down.", "Repeater {} is back up.", "Roads clear to {}.",
               "All stations safe.", "No damage seen.", "All quiet.", "Situation stable.", "Situation improving.",
               "Situation worsening.", "Operating on battery.", "Operating on emergency power.",
               "Operational period {} to {}.", "Next check-in at {}.", "Log filed."],
}


def rd(name):
    with open(PD / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def build():
    lex = json.loads((ROOT / "spec/lexicon/lexicon-v1.json").read_text(encoding="utf-8"))
    phrases, seen = [], set()

    def add(t, cat, src, ref=""):
        if t not in seen:
            seen.add(t)
            phrases.append([t, cat, src, ref])

    for r in rd("arl.csv"):
        n = int(r["n"])
        add(r["text"].replace("_____", "{}").replace("____", "{}"), ARL_CATEGORY[n], "arl", f"ARL {r['arl']}")
    for t in SAFE_WELL:
        add(t, "welfare", "safe-and-well" if "{}" not in t and SAFE_WELL.index(t) < 4 else "safe-and-well-style")
    for cat, ts in OPS.items():
        for t in ts:
            add(t, cat, "ops")
    for r in rd("prowords.csv"):
        add(r["proword"].replace("(...)", "{}").replace(" (REPEATED THREE OR MORE TIMES)", ""), "proword", "prowords", r["n"])
    greetings = [t[0] for t in lex["terms"] if t[1] == "greeting"]
    return {"dictionary": "SCRIBE phrase book", "id": 6, "version": VERSION, "format": "SPEC section 32.8",
            "slot": "{}", "categories": ["emergency", "welfare", "logistics", "status", "greeting", "proword"],
            "sources": {"arl": "ARRL FSD-3 (5/05) numbered radiogram texts",
                        "safe-and-well": "American Red Cross Safe and Well standard messages",
                        "safe-and-well-style": "Safe and Well style messages with a place slot (SCRIBE)",
                        "ops": "SCRIBE logistics/status phrases (ICS 213/214 and ARES net practice)",
                        "prowords": "USCG CGTTP 6-01.1A prowords for FEMA SHARES; ACP 125(F) procedure words"},
            "phrases": phrases,
            "proword_meanings": {r["proword"]: r["meaning"] for r in rd("prowords.csv")},
            "greetings": {"lexicon_terms": greetings, "note": "Greetings and holiday phrases are lexicon terms (dictionary 1, "
                          "SPEC 30.5); greeting_text() fills their slots. The ARL greeting texts above are phrases."}}


def main():
    d = build()
    js = json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"
    if "--check" in sys.argv:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        assert [p[0] for p in d["phrases"]][:len(old["phrases"])] == [p[0] for p in old["phrases"]], "phrases not append-only"
        assert OUT.read_text(encoding="utf-8") == js, "phrases-v1.json is stale: run tools/build_phrases.py"
        print("phrases ok")
        return
    OUT.write_text(js, encoding="utf-8")
    from collections import Counter
    print(len(d["phrases"]), Counter(p[1] for p in d["phrases"]), OUT.stat().st_size)


if __name__ == "__main__":
    main()
