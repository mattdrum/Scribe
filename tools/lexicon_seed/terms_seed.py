#!/usr/bin/env python3
"""One-off: build spec/lexicon/terms.csv (ham terms, phrases, greetings) from the cited public sources.

    python tools/lexicon_seed/terms_seed.py SOURCE_DIR

SOURCE_DIR holds the fetched source files (text extracted with pdftotext -layout):
  m1172.txt   ITU-R M.1172 (Q codes QOA-QUZ, Section II miscellaneous abbreviations)
  fsd218.txt  ARRL FSD-218 (amateur Q signals with question forms, QN net signals, HX handling codes, prosigns)
  qsig.txt    ARRL "Communicating with Other Hams - Q Signals" (amateur Q-signal meanings, ITU phonetic alphabet)
  fsd3.txt    ARRL FSD-3 (ARL numbered radiogram texts, precedences)
  fdrules.txt ARRL Field Day rules 2026 (operating classes)
  sections.html ARRL section abbreviations page
  w5zpv.txt   Laster, The Beginner's Handbook of Amateur Radio, table 11.5 (prosigns, popular abbreviations)
Term lists the sources do not carry as text (US states, Canadian provinces, bands, modes, greetings, holiday names)
are written out here with their source keys.
"""
import csv
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "spec" / "lexicon" / "terms.csv"

# the most frequent tokens of CW/FT8/net traffic first, so they get the shortest codes (index < 16: one byte)
PRIORITY = ["CQ", "DE", "K", "73", "TNX", "UR", "RST", "5NN", "TU", "ES", "QTH", "NAME", "OP", "FB", "HR", "BK",
            "KN", "SK", "AR", "QSL", "AGN", "PSE", "HW", "CPY", "RIG", "ANT", "PWR", "WX", "GM", "GA", "GE", "GN", "GL",
            "CUL", "OM", "YL", "XYL", "88", "BT", "QRZ?", "QRZ", "QSY", "QRL?", "QRL", "QRM", "QRN", "QSB", "QRP", "QRO",
            "QRT", "QRS", "QRQ", "QSO", "QRV", "QRX", "DX", "CONDX", "SIG", "RPT", "FER", "ABT", "SRI", "HPE", "CU",
            "de", "es", "tnx", "ur", "73 ES", "TEST", "RR73", "RRR", "R", "QNI", "QNC", "QND", "QNF", "QRU", "QTC",
            "NR", "CK", "ARL", "ROUTINE", "WELFARE", "PRIORITY", "EMERGENCY"]

SRC = {
    "itu": ("ITU-R M.1172 (1995), Q code and miscellaneous abbreviations",
            "https://www.itu.int/dms_pubrec/itu-r/rec/m/R-REC-M.1172-0-199510-I!!PDF-E.pdf"),
    "fsd218": ("ARRL FSD-218, radiogram components, Q signals, prosigns", "https://www.arrl.org/files/file/Public%20Service/fsd218.pdf"),
    "arrlq": ("ARRL, Communicating with Other Hams: Q Signals (and ITU phonetic alphabet)",
              "https://www.arrl.org/files/file/Get%20on%20the%20Air/Comm%20w%20Other%20Hams-Q%20Signals.pdf"),
    "fsd3": ("ARRL FSD-3, numbered radiograms and precedences", "https://www.arrl.org/files/file/Public%20Service/FSD_3.pdf"),
    "fd": ("ARRL Field Day rules 2026, section 4 (classes)", "https://www.arrl.org/files/file/Field-Day/2026/2026-Field-Day-Rules.pdf"),
    "sections": ("ARRL section abbreviations", "https://www.arrl.org/section-abbreviations"),
    "w5zpv": ("C. Laster W5ZPV, The Beginner's Handbook of Amateur Radio, table 11.5",
              "https://www.qsl.net/sp9hzx/img/The%20Beginner%27s%20Handbook%20of%20Amateur%20Radio.pdf"),
    "k4na": ("K4NA, CW - Mode for the Ages (commonly used CW abbreviations)",
             "http://www.n4idx.com/wp-content/uploads/2017/05/CW-Information-K4NA-May-2017.pdf"),
    "usps": ("USPS Publication 28, Appendix B, state abbreviations", "https://pe.usps.com/text/pub28/28apb.htm"),
    "canadapost": ("Canada Post, provinces and territories symbols",
                   "https://www.canadapost-postescanada.ca/cpc/en/support/kb/sending/general-information/province-and-territory-symbols"),
    "fcc97": ("47 CFR 97.301 (amateur bands)", "https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.301"),
    "modes": ("SCRIBE equipment dictionary, modes category (spec/equipment/modes.csv)", ""),
    "opm": ("US OPM, federal holidays (5 U.S.C. 6103)", "https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/"),
    "ac6v": ("AC6V, Morse Code Operating Aids (CW abbreviations, after ARRL MPG304A)", "https://ac6v.com/morseaids.php"),
    "common": ("Common greeting or well-wish (no single source; listed for coding only)", ""),
}


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def parse_two_col(text, pat=r"^\s*([A-Z0-9?/]{1,6})\s{2,}(\S.*)$"):
    out = []
    for ln in text.splitlines():
        m = re.match(pat, ln)
        if m:
            out.append((m.group(1), clean(m.group(2))))
    return out


def main(src):
    S = Path(src)
    rows = []
    seen = set()

    def add(term, kind, meaning, source, slots=""):
        if not term or term in seen:
            return
        seen.add(term)
        rows.append({"term": term, "kind": kind, "meaning": meaning, "source": source, "slots": slots})

    fsd218 = (S / "fsd218.txt").read_text()
    m1172 = (S / "m1172.txt").read_text()
    qsig = (S / "qsig.txt").read_text()
    # amateur Q signals (FSD-218: the question form) and ARRL meanings
    aq = {}
    for code, mean in parse_two_col(fsd218, r"^\s*(Q[A-Z]{2})\*?\s+(\S.*)$"):
        aq.setdefault(code, mean)
    arrl = {}
    for code, mean in parse_two_col(qsig, r"^\s*(Q[A-Z]{2})\s+(\S.*?)(?:\s{3,}[A-Z]\s{3,}.*)?$"):
        arrl.setdefault(code, mean)
    itu_q = sorted(set(re.findall(r"^\s*(Q[O-U][A-Z])\b", m1172, re.M)))
    hx = re.findall(r"^\s*(HX[A-G])--(.*)$", fsd218, re.M)
    sec2 = m1172[m1172.index("Section II. Miscellaneous"):]
    misc = parse_two_col(sec2, r"^\s*([A-Z]{1,6})\s{3,}(\S.*)$")
    w5 = (S / "w5zpv.txt").read_text()
    t115 = w5[w5.index("TABLE 11.5"):w5.index("TABLE 11.5") + 2500]
    w5rows = parse_two_col(t115, r"^\s*([A-Za-z0-9]{1,4})\s{3,}(\S.*)$")
    w5map = {a.upper(): b for a, b in w5rows}

    k4na = {"ABT": "about", "PSE": "please", "AGN": "again", "PWR": "power", "BK": "break", "RX": "receive", "BTR": "better",
            "RPT": "report", "CONDX": "conditions", "SIG": "signal", "SRI": "sorry", "ES": "and", "TFC": "traffic",
            "FB": "fine business", "TT": "that", "FER": "for", "TNX": "thanks", "GG": "going", "URS": "yours", "GUD": "good",
            "WID": "with", "HR": "here", "WKD": "worked", "HV": "have", "WUD": "would", "LID": "poor operator",
            "NR": "number", "XCVR": "transceiver", "XYL": "wife", "OM": "old man", "YL": "young lady"}

    def meaning_of(t):
        u = t.upper().rstrip("?")
        for d in (arrl, aq, w5map, k4na):
            if u in d:
                return d[u]
        for a, b in misc:
            if a == u:
                return b
        return ""

    def src_of(t):
        u = t.upper().rstrip("?")
        if u in aq or u in arrl:
            return "fsd218" if u in aq else "arrlq"
        if u in w5map:
            return "w5zpv"
        if u in k4na:
            return "k4na"
        if any(a == u for a, _ in misc) or u in itu_q:
            return "itu"
        return ""

    for t in PRIORITY:
        src = src_of(t) or {"5NN": "common", "RR73": "common", "RRR": "itu", "TEST": "ac6v", "NAME": "common", "OP": "common",
                            "RIG": "w5zpv", "ANT": "ac6v", "WX": "w5zpv", "GE": "ac6v", "GN": "ac6v", "GL": "common",
                            "CPY": "common", "HW": "ac6v", "CU": "ac6v", "HPE": "ac6v", "KN": "ac6v", "SK": "w5zpv",
                            "RST": "common", "73 ES": "w5zpv", "CK": "fsd218", "ARL": "fsd3",
                            "ROUTINE": "fsd3", "WELFARE": "fsd3", "PRIORITY": "fsd3", "EMERGENCY": "fsd3"}.get(t, "")
        kind = "q" if re.match(r"^Q[A-Z]{2}\??$", t) else "precedence" if t in ("ROUTINE", "WELFARE", "PRIORITY", "EMERGENCY") else "abbr"
        mean = meaning_of(t)
        if t == "5NN":
            mean = "599 with cut numbers (N = 9)"
        if t == "RR73":
            mean = "roger, 73 (FT8 / FT4 final message)"
        add(t, kind, mean, src)
    # all amateur and ITU Q codes, plain and question form
    for code in sorted(set(aq) | set(arrl)):
        add(code, "q", meaning_of(code).replace(".*.", "."), "fsd218" if code in aq else "arrlq")
        add(code + "?", "q", "question: " + meaning_of(code) if meaning_of(code) else "", "fsd218" if code in aq else "arrlq")
    for code in itu_q:
        add(code, "q-itu", "", "itu")
        add(code + "?", "q-itu", "", "itu")
    for code, mean in hx:
        add(code, "hx", clean(mean), "fsd218")
    for a, b in misc:
        if len(a) >= 2:
            add(a, "abbr-itu", b, "itu")
    for a, b in w5rows:
        add(a.upper() if a != "Rig" else "RIG", "abbr", b, "w5zpv")
    for a, b in k4na.items():
        add(a, "abbr", b, "k4na")
    for p in ("AR", "SK", "BT", "KN", "AS", "BK", "HH", "SOS", "CL", "KA", "VA"):
        add(p, "prosign", meaning_of(p), src_of(p) or "w5zpv")
    # ITU phonetics (ARRL table)
    for letter, word in re.findall(r"\s{3,}([A-Z])\s{3,}([A-Z][a-z]+(?:-[A-Z][a-z]+)?)\s{3,}[A-Z]", qsig):
        add(word, "phonetic", f"letter {letter}", "arrlq")
        add(word.upper(), "phonetic", f"letter {letter}", "arrlq")
    # precedences and ARL texts (FSD-3)
    for p in ("EMERGENCY", "PRIORITY", "WELFARE", "ROUTINE"):
        add(p, "precedence", "", "fsd3")
    f3 = (S / "fsd3.txt").read_text()
    for num, text in re.findall(r"^\*?([A-Z]+(?: [A-Z]+)?)\s{3,}(\S.*)$", f3, re.M):
        if re.match(r"^(ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE|TEN|ELEVEN|TWELVE|THIRTEEN|FOURTEEN|FIFTEEN|SIXTEEN|"
                    r"SEVENTEEN|EIGHTEEN|NINETEEN|TWENTY|THIRTY|FORTY|FIFTY|SIXTY|SEVENTY|EIGHTY|NINETY)( [A-Z]+)?$", num):
            add("ARL " + num, "arl", clean(text), "fsd3")
    # QN net signals (FSD-218) and net phrases
    for code, mean in re.findall(r"^\s*(QN[A-Z])\*?\s+(\S.*)$", fsd218, re.M):
        add(code, "qn", clean(mean).rstrip("*.") + ".", "fsd218")
        add(code + "?", "qn", "", "fsd218")
    for ph in ("NET CONTROL", "NET CONTROL STATION", "NO TRAFFIC", "WITH TRAFFIC", "SHORT TIME", "CHECK IN", "CHECKING IN",
               "RECHECKS", "SECURE THE NET", "THIS IS", "FOR THE NET", "LISTINGS", "Net control", "No traffic", "This is"):
        add(ph, "net", "", "fsd218" if ph in ("NO TRAFFIC",) else "common")
    # ARRL / RAC sections
    s = (S / "sections.html").read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s)))
    i = t.index("Section Abbreviations Call Sign Area 1")
    j = t.index("Includes Yukon", i)
    body = re.sub(r"Call Sign Area \d|Canadian Area Call Sign|Abbreviation|Section Abbreviations", " ", t[i:j])
    for name, ab in re.findall(r"([A-Z][A-Za-z.\-/() ]+?) ([A-Z]{2,3})(?= |$)", body):
        add(ab, "section", clean(name), "sections")
    states = ("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND "
              "OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY PR VI GU AS MP").split()
    for st in states:
        add(st, "state", "", "usps")
    for pv in "AB BC MB NB NL NS NT NU ON PE QC SK YT".split():
        add(pv, "province", "", "canadapost")
    for b in ("2200m 630m 160m 80m 60m 40m 30m 20m 17m 15m 12m 10m 6m 2m 1.25m 70cm 33cm 23cm 13cm").split():
        add(b, "band", "", "fcc97")
        add(b.upper(), "band", "", "fcc97")
    modes = []
    with open(ROOT / "spec" / "equipment" / "modes.csv", newline="") as f:
        modes = [r["name"] for r in csv.DictReader(f)]
    for m in modes:
        tok = m.split()[0].upper()
        if re.fullmatch(r"[A-Z0-9-]+", tok) and tok != "YAESU":
            add(tok, "mode", "", "modes")
    for tok in ("SSB", "USB", "LSB", "AM", "FM", "DIGI", "PKT", "C4FM", "FUSION"):
        add(tok, "mode", "", "modes")
    # greetings and well-wishes, ham variants; {slots} are words that follow, coded normally
    greet = ["Merry Christmas", "Happy New Year", "Happy Holidays", "Happy holidays", "Happy Birthday", "Happy birthday",
             "Congratulations", "Get well soon", "Condolences", "Best wishes", "Season's Greetings", "Season's greetings",
             "Happy Thanksgiving", "Happy Easter", "Happy Hanukkah", "Happy Diwali", "Eid Mubarak", "Happy Lunar New Year",
             "Happy Independence Day", "Happy Mother's Day", "Happy Father's Day", "Happy Anniversary", "With sympathy",
             "MERRY CHRISTMAS", "HAPPY NEW YEAR", "HAPPY HOLIDAYS", "HAPPY BIRTHDAY", "CONGRATULATIONS", "GET WELL SOON",
             "BEST WISHES", "SEASONS GREETINGS", "MERRY XMAS", "HNY", "73 and Merry Christmas", "73 and Happy New Year",
             "73 ES MERRY XMAS", "73 ES HNY", "73 ES MERRY CHRISTMAS", "73 ES HAPPY NEW YEAR"]
    for g in greet:
        add(g, "greeting", "", "common")
    for g, slot in (("Happy New Year de", "call"), ("Merry Christmas de", "call"), ("HAPPY NEW YEAR DE", "call"),
                    ("MERRY CHRISTMAS DE", "call"), ("Happy Birthday,", "name"), ("Happy New Year", "year"),
                    ("Season's Greetings from", "name|call"), ("Best wishes for", "year"), ("Greetings from", "name|call")):
        if g in seen:
            for r in rows:
                if r["term"] == g:
                    r["slots"] = slot
        add(g, "greeting", "", "common", slot)
    holidays = ["New Year's Day", "Martin Luther King Jr. Day", "Washington's Birthday", "Presidents Day", "Memorial Day",
                "Juneteenth", "Independence Day", "Labor Day", "Columbus Day", "Veterans Day", "Thanksgiving", "Thanksgiving Day",
                "Christmas", "Christmas Day", "Christmas Eve", "New Year's Eve", "Easter", "Good Friday", "Eid al-Fitr",
                "Eid al-Adha", "Diwali", "Hanukkah", "Chanukah", "Lunar New Year", "Chinese New Year", "Ramadan",
                "Passover", "Rosh Hashanah", "Yom Kippur", "Holi", "Vesak", "Canada Day", "Boxing Day", "Halloween",
                "Valentine's Day", "Mother's Day", "Father's Day", "Field Day"]
    for h in holidays:
        add(h, "holiday", "", "opm" if h in ("New Year's Day", "Martin Luther King Jr. Day", "Washington's Birthday",
                                             "Memorial Day", "Juneteenth", "Independence Day", "Labor Day", "Columbus Day",
                                             "Veterans Day", "Thanksgiving Day", "Christmas Day") else "common")
    # on-air programmes and the generic words of park names (not the park list itself, see spec/lexicon/POTA.md)
    for t in ("POTA", "SOTA", "WWFF", "IOTA", "QRP", "P2P", "State Park", "National Park", "National Forest",
              "State Forest", "National Wildlife Refuge", "Wildlife Refuge", "Wildlife Management Area",
              "Recreation Area", "National Historic Site", "State Historic Site", "Historic Site", "National Monument",
              "National Recreation Area", "Wilderness", "Conservation Area", "Nature Preserve", "Provincial Park",
              "Regional Park", "County Park", "Trail", "National Scenic Trail", "Lake", "River", "Mountain"):
        add(t, "place-word", "", "common")
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "term", "kind", "meaning", "slots", "source"])
        for i, r in enumerate(rows):
            w.writerow([i, r["term"], r["kind"], r["meaning"], r["slots"], r["source"]])
    import json
    (OUT.parent / "term_sources.json").write_text(json.dumps({k: {"title": a, "url": b} for k, (a, b) in SRC.items()}, indent=1) + "\n")
    from collections import Counter
    print(len(rows), Counter(r["kind"] for r in rows))


if __name__ == "__main__":
    main(sys.argv[1])
