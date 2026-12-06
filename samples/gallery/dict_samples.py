"""Gallery samples for the SPEC section 32 dictionaries: forms, places, weather and the phrase book.

The ICS forms carry the same content as the drawn gallery samples (ics213, ics205, ics214) so the byte counts compare
like with like: the drawn sample sends every rule, label and cell as drawing ops; the form record sends the filled
values against the forms dictionary and the receiver draws the form. Callsigns and people are the gallery's usual
stand-ins. The SKYWARN drill uses an authored training zone, not a jurisdiction or published warning.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import forms as FM  # noqa: E402
from scribe import lexicon as L  # noqa: E402
from scribe import records as RC  # noqa: E402
from scribe.builder import Builder  # noqa: E402

CALL = "K2XYZ"
HOME = (42.0625, -71.9583)  # fictional sample station, grid FN42ab

ICS213 = {"incident_name": "Exercise Lantern", "to": "Net Control", "from": "Shelter 3 / Op A",
          "subject": "Generator fuel", "date": "2026-12-02", "time": "1515L",
          "message": "Shelter 3 at the Demo Cay site is on generator. Fuel remaining about 6 hours. Request 50 gal diesel "
                     "before 2100. Census 40.",
          "approved_name": "Op A, K2XYZ, FN42", "reply": "Logistics copies. ETA 1900.", "replied_name": "Net Control"}
ICS205 = {"incident_name": "Exercise Lantern", "prepared_name": "K2XYZ", "date_prepared": "2026-12-02", "time_prepared": "1600",
          "channels": [{"ch": "1", "function": "Command", "rx": "146.520", "tx": "146.520", "mode": "FM", "remarks": "Simplex NCS"},
                       {"ch": "2", "function": "Tactical", "rx": "146.940", "tx": "146.340", "mode": "FM", "remarks": "WA4XAB -0.6 100.0"},
                       {"ch": "3", "function": "Logistics", "rx": "147.300", "tx": "147.900", "mode": "FM", "remarks": "County machine"},
                       {"ch": "4", "function": "Digital", "rx": "145.070", "tx": "145.070", "mode": "VARA", "remarks": "Winlink RMS"},
                       {"ch": "5", "function": "HF", "rx": "3.925", "tx": "3.925", "mode": "LSB", "remarks": "ARES net 1930 local"},
                       {"ch": "6", "function": "Air", "rx": "123.100", "tx": "123.100", "mode": "AM", "remarks": "SAR coordination"}],
          "special_instructions": "ID with tactical call and K2XYZ. Keep transmissions under 30 seconds."}
ICS214 = {"name": "Op A K2XYZ", "station": "Demo Cay", "position": "net control", "date": "2026-12-02",
          "log": [{"time": "1500", "activity": "Net opened on 146.520. 12 stations checked in."},
                  {"time": "1530", "activity": "Shelter 3 reports generator online. ICS-213 sent."},
                  {"time": "1600", "activity": "Repeater WA4XAB linked. Tactical moved to ch 2."},
                  {"time": "1710", "activity": "SKYWARN spot: pea-size hail FN42. Copied by training desk."},
                  {"time": "1830", "activity": "Logistics diesel delivered. Shelter 3 fuel 18 hours."},
                  {"time": "2000", "activity": "Net closed. Log filed. Operator K2XYZ."}]}
SKYWARN = {"who": "Op A, trained spotter", "call": CALL, "event": "Hail", "date": "2026-12-02", "time": "1710L",
           "where": "Demo Cay, 1 mi W of the sample crossroads", "latlon": "42.06250, -71.95830", "zone": "DRILL-A",
           "county": "00000", "hail": "Pea", "hail_in": "1/4", "wind_mph": "25", "wind_basis": "estimated", "gust_mph": "35",
           "wind_dir": "NW", "damage": "No damage seen.", "relayed": "Training desk via SKYWARN net"}
WELFARE = {"number": "12", "precedence": "WELFARE", "station": CALL, "check": "32", "place": "Demo Cay",
           "time_filed": "1745L", "date": "DEC 2", "to": "Exercise Contact", "city": "Demo Cay",
           "text": "I am safe and well. I am at a shelter: Training Shelter 3. Only slight property damage here. "
                   "Do not be concerned about disaster reports. Will contact you as soon as possible.",
           "signature": "Op A"}
# Authored polygon for a fictional inland exercise. There is no correspondence to county boundaries.
TRAINING_ZONE = [(42.02, -72.05), (42.06, -72.08), (42.12, -72.04), (42.14, -71.98),
                 (42.11, -71.89), (42.04, -71.91), (42.00, -71.98)]


def _meta(b, title, desc=""):
    b.record("META", RC.kv(RC.META, TITLE=title, AUTHOR=CALL, CREATED=1764547200 // 60,
                           LICENSE="CC0", LANG="en", SOFTWARE="scribe gallery", DESC=desc or None))


def form_doc(form, values, w, h, meta=None):
    b = Builder(w, h, bg="#fffdf8")
    if meta:
        _meta(b, *meta)
    doc = b.build()
    doc.append(FM.chunk(FM.Record(form, values, (0, 0, w, h))))
    return doc


def ics213_form():
    return form_doc(1, ICS213, 640, 520, ("ICS-213", "General message, Exercise Lantern."))


def ics205_form():
    return form_doc(3, ICS205, 720, 420)


def ics214_form():
    return form_doc(2, ICS214, 680, 440)


def skywarn_report():
    b = Builder(720, 420, bg="#eef3ea")
    b.mapview(8, 8, 340, 404, 42.24, -72.22, 41.89, -71.77, basemap="land", graticule=True)
    b.geopath(TRAINING_ZONE, q=2, closed=True, filled=True, stroke="#b45309", fill="#fde68a99", width=2)
    b.geomark(42.10, -72.02, "DRILL-A", sym=0, stroke=None, fill=None, size=9, tcolor="#7a2e0e")
    b.geomark(42.02, -72.08, "Gate A", sym=0, stroke="#1d3557", fill="#1d3557", size=5, tcolor="#1d3557")
    b.geomark(42.09, -71.87, "Gate B", sym=0, stroke="#1d3557", fill="#1d3557", size=5, tcolor="#1d3557")
    b.geomark(HOME[0], HOME[1], "HAIL", sym=0, stroke="#c1121f", fill="#c1121f", size=10, tcolor="#c1121f")
    doc = b.build()
    doc.append(FM.chunk(FM.Record(10, SKYWARN, (356, 8, 356, 404))))
    return doc


def welfare_message():
    b = Builder(560, 380, bg="#fffdf8")
    doc = b.build()
    doc.append(FM.chunk(FM.Record(9, WELFARE, (0, 0, 560, 380))))
    return doc
