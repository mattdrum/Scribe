"""Lexicon text coding, names, ham terms, holidays and the shared matcher policy (SPEC section 30)."""
import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(ROOT / "tools"))

from scribe import equip as E  # noqa: E402
from scribe import format as F  # noqa: E402
from scribe import lexicon as L  # noqa: E402
from scribe import matcher as M  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.render import render_png  # noqa: E402

LX = L.load()
LEXDIR = ROOT / "spec" / "lexicon"

TEXTS = [
    "CQ CQ DE N0SIM K",
    "W1AW DE N0SIM TNX FER CALL UR RST 599 599 NAME HR CAMERON QTH TN HW? W1AW DE N0SIM KN",
    "CQ N0SIM FN42\nN0SIM W1AW FN31\nW1AW N0SIM RR73",
    "NET CONTROL THIS IS N0SIM CHECKING IN NO TRAFFIC",
    "John Smith", "Cameron Callahan", "Cameron Notlisted", "CAMERON CALLAHAN", "mary smith",
    "73 and Merry Christmas de N0SIM", "Happy New Year 2027 de N0SIM",
    "N0SIM 14.074 FT8 US-2942 Davy Crockett Birthplace State Park TN FN42cd",
    "Rig: Icom IC-7300 into a Rohn 25G tower, 73 W out", 'He said "QRZ? CQ" twice', "café QSL ✓", "", " ", "a  b",
    "US-02942 US-1234 XX-12345", "QRZ?QRZ?",
]


# ------------------------------------------------------------------ data
def test_tables_and_coverage():
    assert len(LX.names) > 13000 and LX.names[:2] == ["James", "John"]
    assert len(LX.terms) > 700 and LX.terms[0] == "CQ"
    c = LX.data["coverage"]
    assert c["ssa_top_given_births"] / c["ssa_births_total"] > 0.94
    assert c["census_top_surnames_cum_prop100k"] > 68000
    assert "McDonald" in LX.name_index and "Mcdonald" not in LX.name_index


def test_terms_cover_the_brief():
    for t in ("QTH", "QTH?", "QRZ?", "QSL", "QNI", "HXA", "CQ", "DE", "73", "88", "RST", "FB", "OM", "YL", "XYL",
              "TNX", "HR", "UR", "WX", "ES", "BK", "K", "AR", "SK", "KN", "BT", "20m", "FT8", "CW", "ENY", "ONS",
              "TN", "QC", "ROUTINE", "PRIORITY", "WELFARE", "EMERGENCY", "ARL FIFTY", "Alfa", "ZULU",
              "NET CONTROL", "NO TRAFFIC", "Merry Christmas", "Happy New Year", "Happy Holidays", "Happy Birthday",
              "Congratulations", "Get well soon", "Condolences", "Best wishes", "Season's Greetings",
              "73 and Merry Christmas", "Happy New Year de", "Thanksgiving Day", "Eid al-Fitr", "Diwali", "Hanukkah",
              "Lunar New Year"):
        assert t in LX.term_index, t
    srcs = LX.data["term_sources"]
    assert {LX.data["term_source"][i] for i in range(len(LX.terms))} <= set(srcs)
    assert "itu.int" in srcs["itu"]["url"] and "arrl.org" in srcs["fsd218"]["url"]
    assert LX.slots["Happy New Year de"] == "call"


def test_committed_lexicon_is_current():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "build_lexicon.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_no_uls_or_pota_data_bundled():
    blob = "".join(p.read_text(encoding="utf-8", errors="ignore") for p in LEXDIR.glob("*.*") if p.suffix in (".json", ".csv"))
    assert "Davy Crockett" not in blob and "FN42cd" not in blob       # no park list
    assert "|EN|" not in blob                                        # no ULS records


# ------------------------------------------------------------------ codec
@pytest.mark.parametrize("s", TEXTS)
def test_round_trip_is_lossless(s):
    t = L.code_text(s, box=(1, 2, 300, 40))
    t2 = L.decode(L.encode(t))
    assert L.render(t2) == s and t2.box == (1, 2, 300, 40)


def test_tokens_used_and_canonical_case_only():
    seg = L.code_text("John Smith").segments
    assert [s.kind for s in seg] == ["name", "name"] and seg[1].space
    assert all(s.kind == "lit" for s in L.code_text("jOHN").segments)
    t = L.code_text("CAMERON CALLAHAN")
    assert t.upper_names and [s.kind for s in t.segments] == ["name", "name"]


def test_first_last_savings():
    for s in ("John Smith", "Cameron Callahan"):
        w = F.W()
        w.str(s)
        assert len(L.encode(L.code_text(s))) - 3 < len(w.b) - 1          # segments beat the str body
    assert any(s.kind == "lit" for s in L.code_text("Cameron Notlisted").segments)   # falls back to text


def test_park_reference_codec():
    for ref in ("US-2942", "US-12345", "VE-0001", "K-0001"):
        t = L.code_text(ref)
        assert [s.kind for s in t.segments] == ["ref"] and L.render(L.decode(L.encode(t))) == ref
    table = {"parks": {"US-2942": ["Davy Crockett Birthplace State Park", "US-TN", 36.2069, -82.6564, "FN42cd"]}}
    t = L.code_text("POTA US-2942")
    assert L.park_refs(t) == ["US-2942"] and L.park_info("US-2942", table)[4] == "FN42cd"
    assert L.park_info("US-2942", None) is None


def test_equipment_names_in_text():
    t = L.code_text("Icom IC-7300 and IC-7300")
    assert [s.kind for s in t.segments if s.kind != "lit"] == ["equip", "model"]


def test_protected_spans_are_not_coded():
    t = L.code_text('"CQ DX" 73 W N0SIM')
    assert [s.kind for s in t.segments] == ["lit"]
    assert any(s.kind == "term" for s in L.code_text("73 ES GL").segments)


def test_newer_codes_render_as_unknown_and_warn():
    t = L.Text([L.Seg("term", 0), L.Seg("term", 99999, True)])
    unk = []
    assert L.render(t, LX, unk) == "CQ [term #99999]" and unk
    doc = Builder(200, 100).build()
    t.box = (5, 5, 190, 40)
    doc.append(L.chunk(t))
    info = {}
    render_png(F.decode(F.encode(doc, file=True)), info=info)
    assert any("Upgrade recommended" in w for w in info["warnings"])


def test_future_phrase_shows_prefix_and_preserves_opaque_suffix():
    unknown = L.Seg("phrase", (99999, False, [[L.Seg("lit", "W1AW")]]), True)
    text = L.Text([L.Seg("lit", "CQ"), unknown, L.Seg("term", 0)])
    raw = L.encode(text)
    received = L.decode(raw)
    assert L.render(received, LX) == "CQ [phrase #99999]"
    assert L.encode(received) == raw


def test_reserved_flags_and_damage_are_ignorable():
    with pytest.raises(ValueError):
        L.decode(bytes([1, 0x80, 0]))
    doc = Builder(200, 100).build()
    c = L.chunk(L.code_text("CQ"))
    c.data = b"\x07"
    doc.append(c)
    info = {}
    render_png(F.decode(F.encode(doc, file=True)), info=info)
    assert any("damaged" in w for w in info["warnings"])


def test_advisory_cap_follows_spec_3_1_1():
    doc = Builder(200, 100).build()
    doc.append(L.chunk(L.code_text("CQ DE N0SIM")))
    assert L.CAP == 65536 and F.ADVISORY_CAPS & 65536 and F.OPTIONAL_CAP_MASK & 65536
    assert F.compute_caps(doc) & 65536 == 0
    doc.advisory_caps = True
    assert F.compute_caps(doc) & 65536
    doc.advisory_caps = False
    assert F.set_caps(F.encode(doc), remove=0, add=65536) != F.encode(doc)
    assert F.decode(F.set_caps(F.encode(doc), remove=0, add=65536)).warnings == F.decode(F.encode(doc)).warnings


# ------------------------------------------------------------------ smallest on air (rule E)
def test_smallest_on_air_picks_the_minimum_of_every_option():
    for s in ("CQ CQ DE N0SIM K", "OK", "TEST " * 60, "NET CONTROL THIS IS N0SIM CHECKING IN NO TRAFFIC"):
        ch = L.smallest(s)
        assert {f for f, _, _ in ch.table} == {"plain", "lexicon"} and len(ch.table) == 6
        assert ch.size == min(n for _, _, n in ch.table)
        assert len(F.encode(ch.doc, compress=ch.compress)) == ch.size
        d = F.decode(F.encode(ch.doc, compress=ch.compress))
        texts = [L.render(t) for t in L.find_texts(d)] or \
            ["\n".join(op[2] for c in d if c.type == "D" for op in c.ops if op[0] == "TEXT")]
        assert texts == [s]
    assert L.smallest("TEST " * 60).compress in ("robust", "dict")      # chunk compression wins on repetition


def test_plain_wins_when_tokens_do_not_pay():
    b = Builder(200, 100)
    b.text(10, 20, "hello", size=10)
    ch = L.place(b.build(), "zq", (10, 40, 100, 20))
    assert ch.form == "plain"


# ------------------------------------------------------------------ holidays
@pytest.mark.parametrize("name,year,date", [
    ("Easter", 2027, dt.date(2027, 3, 28)), ("Easter", 2024, dt.date(2024, 3, 31)),
    ("Orthodox Easter", 2027, dt.date(2027, 5, 2)), ("Orthodox Easter", 2024, dt.date(2024, 5, 5)),
    ("Good Friday", 2027, dt.date(2027, 3, 26)), ("Thanksgiving Day", 2026, dt.date(2026, 11, 26)),
    ("Memorial Day", 2026, dt.date(2026, 5, 25)), ("Martin Luther King Jr. Day", 2027, dt.date(2027, 1, 18)),
    ("Labor Day", 2026, dt.date(2026, 9, 7)), ("Field Day", 2026, dt.date(2026, 6, 27)),
])
def test_holiday_rules(name, year, date):
    assert L.holiday_date(name, year) == date


def test_observed_and_lunar():
    assert L.holiday_date("Independence Day", 2026, observed=True) == dt.date(2026, 7, 3)
    assert L.holiday_date("Christmas Day", 2027, observed=True) == dt.date(2027, 12, 24)
    for n in ("Eid al-Fitr", "Eid al-Adha", "Diwali", "Hanukkah", "Lunar New Year"):
        assert L.holiday_date(n, 2027) is None
        assert next(h for h in LX.holidays if h["name"] == n)["notes"]


def test_greeting_slots_code_losslessly():
    s = L.greeting_text("Happy New Year", year=2027, call="N0SIM")
    assert s == "Happy New Year 2027 de N0SIM"
    t = L.code_text(s)
    assert t.segments[0].kind == "term" and L.render(t) == s
    assert L.greeting_text("Happy Birthday,", name="John") == "Happy Birthday, John"


# ------------------------------------------------------------------ matcher policy
def test_ic7300_vs_ic730():
    a, b = E.decide("IC-7300"), E.decide("IC-730")
    assert a.action == b.action == M.REPLACE
    assert a.candidate.text == "Icom IC-7300" and b.candidate.text == "Icom IC-730"
    assert E.decide("ic7300").reason == "normalized"
    assert E.decide("Icom 7300").action == M.SUGGEST


def test_rohn_25_vs_25g():
    d = E.decide("Rohn 25")
    assert d.action == M.SUGGEST and d.candidate.text == "Rohn 25G" and 0.75 <= d.score < 0.97
    assert E.decide("Rohn 25G").action == M.REPLACE


def test_low_confidence_keeps():
    d = E.decide("my homebrew thing")
    assert d.action == M.KEEP


def test_preserve_exact_wording():
    p = M.Policy(preserve_exact_wording=True)
    assert E.decide("ic7300", p).action == M.SUGGEST
    assert E.decide("ic7300", p).reason == "preserve-exact-wording"


def test_thresholds_are_configurable():
    assert E.decide("Rohn 25", M.Policy(auto_threshold=0.9)).action == M.REPLACE
    assert E.decide("Rohn 25", M.Policy(suggest_threshold=0.95)).action == M.KEEP


def test_protected_spans():
    kinds = {k for _, _, k in M.protected_spans('"Rohn 25" N0SIM 73 W 14.074 MHz')}
    assert kinds == {"quote", "callsign", "number+unit"}
    txt = 'tower is "Rohn 25"'
    i = txt.index("Rohn")
    assert E.decide("Rohn 25", context=txt, span=(i, i + 7)).reason == "protected:quote"
    assert not any(k == "callsign" for _, _, k in M.protected_spans("FT8 PSK31 5NN QRZ IC7300 M17"))


PLACES = [M.Entry("Mobile", common_word=True, key=3), M.Entry("Redford", key=1), M.Entry("Knoxville", key=2)]
PHRASES = [M.Entry("Happy New Year", key=5), M.Entry("Merry Christmas", key=6), M.Entry("Thank you", key=7),
           M.Entry("Happy Birthday", key=8)]


def test_place_that_is_a_common_word():
    ds = M.scan("operating mobile near Mobile today", PLACES)
    by = {d.original: d for d in ds}
    assert by["mobile"].action == M.KEEP and by["mobile"].reason == "common-word"
    assert "Mobile" not in by or by["Mobile"].action != M.SUGGEST
    assert M.apply("operating mobile near Knoxvile", M.scan("operating mobile near Knoxvile", PLACES)) \
        == "operating mobile near Knoxvile"                 # a near-miss is only suggested
    assert any(d.action == M.SUGGEST and d.candidate.text == "Knoxville"
               for d in M.scan("operating mobile near Knoxvile", PLACES))


def test_phrase_book_near_misses():
    ds = M.scan("Happy New Yaer and merry christmas", PHRASES)
    by = {d.original: d for d in ds}
    assert by["Happy New Yaer"].action == M.SUGGEST                     # typo: suggest, never rewrite
    assert by["merry christmas"].action == M.REPLACE and by["merry christmas"].reason == "normalized"
    assert M.apply("Happy New Yaer and merry christmas", ds) == "Happy New Yaer and Merry Christmas"
    assert M.apply("Happy New Yaer", M.scan("Happy New Yaer", PHRASES, M.Policy(preserve_exact_wording=True))) \
        == "Happy New Yaer"
    assert not [d for d in M.scan("Happy days", PHRASES) if d.action == M.REPLACE]


def test_ambiguity_keeps():
    ents = [M.Entry("Rohn 45G", key=1), M.Entry("Rohn 55G", key=2)]
    d = M.decide("Rohn 5G", [M.Candidate(e.text, 0.8, "fuzzy", 2, e) for e in ents], 8)
    assert d.action == M.KEEP and d.reason == "ambiguous" and d.alternatives


def test_replace_only_when_shorter():
    c = M.Candidate("QSL", 1.0, "exact", 5)
    assert M.decide("QSL", [c], 4).reason == "not-shorter"
    assert M.decide("QSL", [c], 6).action == M.REPLACE


# ------------------------------------------------------------------ ULS hint tool (local only)
def test_uls_hint_parser_on_a_synthetic_line():
    import uls_hint
    line = "EN|1|||K0XYZ|L|L00000000|JANE Q PUBLIC|JANE|Q|PUBLIC|||||||||||||||000|"
    assert uls_hint.parse_line(line) == ("K0XYZ", "Jane Public")
    assert uls_hint.hint("k0xyz/p", {"K0XYZ": "Jane Public"}) == "Jane Public (per FCC ULS)"
    assert uls_hint.parse_line("HD|1|x") is None


def test_pota_import_tool(tmp_path):
    import pota_import
    p = tmp_path / "parks.csv"
    p.write_text('"reference","name","active","entityId","locationDesc","latitude","longitude","grid"\n'
                 '"US-9999","Test Park","1","291","US-TN","36.1","-82.6","FN42"\n'
                 '"US-9998","Old Park","0","291","US-TN","36.1","-82.6","FN42"\n')
    out = tmp_path / "t.json"
    assert pota_import.main([str(p), str(out)]) == 0
    t = json.loads(out.read_text())
    assert list(t["parks"]) == ["US-9999"] and L.park_info("US-9999", t)[0] == "Test Park"
