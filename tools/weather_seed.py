#!/usr/bin/env python3
"""One-off: parse the cited weather sources in RAW_DIR into spec/weather/*.csv.

    python tools/weather_seed.py RAW_DIR

  wmo4677.htm  WMO code table 4677 (present weather, manned station), NOAA NCEI archive copy
               https://www.nodc.noaa.gov/archive/arc0021/0002199/1.1/data/0-data/HTML/WMO-CODE/WMO4677.HTM
  vtec.txt     NWS Instruction 10-1703 (VTEC), appendix A tables (pdftotext -layout)
               https://www.weather.gov/media/directives/010_pdfs/pd01017003curr.pdf
  beaufort.html  SPC Beaufort Wind Scale, https://www.spc.noaa.gov/faq/tornado/beaufort.html
  sky3.txt     NWS Weather Spotter's Field Guide (pdftotext -layout), https://www.weather.gov/media/owlie/SGJune6-11.pdf
"""
import csv
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "spec" / "weather"
CUT = [r" ww ?= ", r" Code figure", r" \* French", r" \*\* Hail", r" \* Hail", r" \* The expression",
       r" Characteristic change of the state of sky", r" Thunderstorm at time of observation$",
       r" Precipitation at the station", r" Fog or ice fog at the time", r" Drizzle$", r" Rain$", r" Solid precipitation not in showers",
       r" Thunderstorm during the preceding hour but not at time of observation", r" Showery precipitation, or precipitation with current or recent thunderstorm", r" Precipitation, fog, ice fog or thunderstorm"]


def write(name, cols, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)
    print(name, len(rows))


def wmo4677(raw):
    s = (raw / "wmo4677.htm").read_text(encoding="latin-1")
    t = re.sub(r"[ \t\r]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))
    parts = re.split(r"\n\s*(\d{2})\s", "\n" + t)
    codes = {}
    for i in range(1, len(parts) - 1, 2):
        d = re.sub(r"\s+", " ", parts[i + 1]).strip()
        for c in CUT:
            m = re.search(c, " " + d)
            if m:
                d = (" " + d)[:m.start()].strip()
        d = re.sub(r"\s\*{1,2}(\s|$)", " ", d).strip().replace(" ,", ",")
        codes.setdefault(parts[i], d)
    return [[c, codes[c]] for c in sorted(codes)]


def vtec(raw):
    t = (raw / "vtec.txt").read_text()
    a = t.index("5.2       Phenomenon (pp) codes in alphabetical order")
    b = t.index("6     Significance (s)", a)
    pp = {}
    for ln in t[a:b].splitlines():
        for code, name in re.findall(r"(?:^|\s{2,})([A-Z]{2})\s{2,}([A-Z][A-Za-z ()]+?)(?=\s{2,}|$)", ln):
            pp[code] = name.strip()
    sig = dict(re.findall(r"([A-Z])\s{2,}(Warning|Watch|Advisory|Statement|Forecast|Outlook|Synopsis)", t[b:b + 600]))
    return sorted(pp.items()), sorted(sig.items())


def beaufort(raw):
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", (raw / "beaufort.html").read_text(encoding="latin-1"))))
    names = ["Calm", "Light Air", "Light Breeze", "Gentle Breeze", "Moderate Breeze", "Fresh Breeze", "Strong Breeze",
             "Near Gale", "Gale", "Strong Gale", "Storm", "Violent Storm", "Hurricane"]
    rows = []
    for f, n in enumerate(names):
        m = re.search(rf"\b{f} (Less than 1|\d+-\d+|64\+) {re.escape(n)} (.*?)(?= {f + 1} (?:\d+-\d+|64\+) |&nbsp| Back to)", t)
        assert m, (f, n)
        rows.append([f, m.group(1), n, m.group(2).strip()])
    return rows


def hail(raw):
    t = (raw / "sky3.txt").read_text()
    a = t.index("hail size can be related loosely")
    rows = []
    for ln in t[a:a + 1200].splitlines()[1:]:
        m = re.match(r"\s+([A-Z][A-Za-z -]+?)\s*\t+\s*(.+)$", ln) or re.match(r"\s+(Walnut or Ping-Pong Ball) (.+)$", ln)
        if m:
            rows.append([m.group(1).strip(), m.group(2).strip()])
    return rows


def main(raw):
    raw = Path(raw)
    write("wmo4677.csv", ["code", "meaning"], wmo4677(raw))
    pp, sig = vtec(raw)
    write("vtec_phenomena.csv", ["pp", "phenomenon"], pp)
    write("vtec_significance.csv", ["s", "significance"], sig)
    write("beaufort.csv", ["force", "knots", "name", "effects_sea_then_land"], beaufort(raw))
    write("hail_sizes.csv", ["object", "diameter"], hail(raw))


if __name__ == "__main__":
    main(sys.argv[1])
