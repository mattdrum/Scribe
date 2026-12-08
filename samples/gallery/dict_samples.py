"""Gallery samples for the SPEC section 32 dictionaries: forms, places, weather and the phrase book.

The ICS forms carry the same content as the drawn gallery samples (ics213, ics205, ics214) so the byte counts compare
like with like: the drawn sample sends every rule, label and cell as drawing ops; the form record sends the filled
values against the forms dictionary and the receiver draws the form. Callsigns and people are the gallery's usual
stand-ins. The NWS zone outline (TNZ042 Northwest Greene) is simplified from the NWS public forecast zone shapefile
(public domain, z_16ap26); the zone code, county FIPS and coordinates are in the places dictionary.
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

ICS213 = {"incident_name": "Greene Co. ARES exercise", "to": "Net Control", "from": "Shelter 3 / Michael",
          "subject": "Generator fuel", "date": "2026-12-02", "time": "1515L",
          "message": "Shelter 3 at the Newington site is on generator. Fuel remaining about 6 hours. Request 50 gal diesel "
                     "before 2100. Census 40.",
          "approved_name": "Michael, K2XYZ, FN42", "reply": "Logistics copies. ETA 1900.", "replied_name": "Net Control"}
ICS205 = {"incident_name": "Greene Co. ARES", "prepared_name": "K2XYZ", "date_prepared": "2026-12-02", "time_prepared": "1600",
          "channels": [{"ch": "1", "function": "Command", "rx": "146.520", "tx": "146.520", "mode": "FM", "remarks": "Simplex NCS"},
                       {"ch": "2", "function": "Tactical", "rx": "146.940", "tx": "146.340", "mode": "FM", "remarks": "W1QTH -0.6 100.0"},
                       {"ch": "3", "function": "Logistics", "rx": "147.300", "tx": "147.900", "mode": "FM", "remarks": "County machine"},
                       {"ch": "4", "function": "Digital", "rx": "145.070", "tx": "145.070", "mode": "VARA", "remarks": "Winlink RMS"},
                       {"ch": "5", "function": "HF", "rx": "3.925", "tx": "3.925", "mode": "LSB", "remarks": "ARES net 1930 local"},
                       {"ch": "6", "function": "Air", "rx": "123.100", "tx": "123.100", "mode": "AM", "remarks": "SAR coordination"}],
          "special_instructions": "ID with tactical call and K2XYZ. Keep transmissions under 30 seconds."}
ICS214 = {"name": "Michael K2XYZ", "station": "Newington", "position": "net control", "date": "2026-12-02",
          "log": [{"time": "1500", "activity": "Net opened on 146.520. 12 stations checked in."},
                  {"time": "1530", "activity": "Shelter 3 reports generator online. ICS-213 sent."},
                  {"time": "1600", "activity": "Repeater W1QTH linked. Tactical moved to ch 2."},
                  {"time": "1710", "activity": "SKYWARN spot: pea-size hail FN42. Relayed to NWS."},
                  {"time": "1830", "activity": "Logistics diesel delivered. Shelter 3 fuel 18 hours."},
                  {"time": "2000", "activity": "Net closed. Log filed. Operator K2XYZ."}]}
SKYWARN = {"who": "Michael, trained spotter", "call": CALL, "event": "Hail", "date": "2026-12-02", "time": "1710L",
           "where": "Newington, 1 mi W of the sample crossroads", "latlon": "42.06250, -71.95830", "zone": "TNZ042",
           "county": "47059", "hail": "Pea", "hail_in": "1/4", "wind_mph": "25", "wind_basis": "estimated", "gust_mph": "35",
           "wind_dir": "NW", "damage": "No damage seen.", "relayed": "NWS Morristown (MRX) via SKYWARN net"}
WELFARE = {"number": "12", "precedence": "WELFARE", "station": CALL, "check": "32", "place": "Newington CT",
           "time_filed": "1745L", "date": "DEC 2", "to": "Mary Smith", "city": "Knoxville TN 37902",
           "text": "I am safe and well. I am at a shelter: Newington Elementary School. Only slight property damage here. "
                   "Do not be concerned about disaster reports. Will contact you as soon as possible.",
           "signature": "Michael"}
# TNZ042 Northwest Greene (NWS public forecast zone, z_16ap26 shapefile, simplified to 28 points)
TNZ042 = [(36.096, -82.595), (36.026, -82.926), (36.002, -82.959), (36.09, -83.057), (36.094, -83.073), (36.119, -83.099),
          (36.112, -83.118), (36.123, -83.118), (36.124, -83.131), (36.159, -83.172), (36.181, -83.166), (36.188, -83.141),
          (36.233, -83.097), (36.248, -83.062), (36.277, -83.032), (36.27, -83.021), (36.284, -82.998), (36.333, -82.94),
          (36.33, -82.912), (36.365, -82.858), (36.364, -82.813), (36.387, -82.782), (36.383, -82.757), (36.404, -82.727),
          (36.418, -82.634), (36.36, -82.629), (36.179, -82.652), (36.146, -82.648)]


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
    return form_doc(1, ICS213, 640, 520, ("ICS-213", "General message, Greene County exercise."))


def ics205_form():
    return form_doc(3, ICS205, 720, 420)


def ics214_form():
    return form_doc(2, ICS214, 680, 440)


def skywarn_report():
    b = Builder(720, 420, bg="#eef3ea")
    b.mapview(8, 8, 340, 404, 36.62, -83.40, 35.82, -82.10, basemap="land", graticule=True)
    b.geopath(TNZ042, q=2, closed=True, filled=True, stroke="#b45309", fill="#fde68a99", width=2)
    b.geomark(36.27, -83.03, "TNZ042", sym=0, stroke=None, fill=None, size=9, tcolor="#7a2e0e")
    b.geomark(36.1631, -82.8310, "Greeneville", sym=0, stroke="#1d3557", fill="#1d3557", size=5, tcolor="#1d3557")
    b.geomark(36.3134, -82.3535, "Johnson City", sym=0, stroke="#1d3557", fill="#1d3557", size=5, tcolor="#1d3557")
    b.geomark(HOME[0], HOME[1], "HAIL", sym=0, stroke="#c1121f", fill="#c1121f", size=10, tcolor="#c1121f")
    doc = b.build()
    doc.append(FM.chunk(FM.Record(10, SKYWARN, (356, 8, 356, 404))))
    return doc


def welfare_message():
    b = Builder(560, 380, bg="#fffdf8")
    doc = b.build()
    doc.append(FM.chunk(FM.Record(9, WELFARE, (0, 0, 560, 380))))
    return doc
