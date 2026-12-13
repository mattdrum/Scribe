#!/usr/bin/env python3
"""Rebuild samples/gallery from the reference encoder.

Each sample is a directory with a file-form .sbrd, the assembly listing, a PNG
render, and (where the sample is a timeline or a clip) an .mp4 and/or .wav.
Run from anywhere:

    python samples/gallery/build.py

QSL cards in this gallery use K2XYZ, Michael, Newington CT, FN42. This script
does not modify the historical sample generators.
"""
from __future__ import annotations

import datetime as dt
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(ROOT / "tools"))

import brotli  # noqa: E402
from PIL import Image  # noqa: E402

from scribe import records as RC  # noqa: E402
from scribe.asm import disassemble  # noqa: E402
from scribe.audio import SR as SAMPLE_RATE, render_audio, write_wav  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.format import Chunk, Doc, as_stream, compute_caps, decode, to_grammar2  # noqa: E402
from scribe.format import encode as _encode  # noqa: E402


def encode(doc, file=None):
    """Gallery samples are 0.2 messages, robust-compressed like every tool-made card."""
    return _encode(to_grammar2(doc), compress="robust", file=file)
from scribe import maps  # noqa: E402
from scribe.maps import MapBuilder  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402
from scribe.schematic import schem_op  # noqa: E402
from scribe.schematic.examples import opamp_filter, qrp_tx, regen  # noqa: E402
from scribe.schematic.schem import Schematic  # noqa: E402
from scribe.schematic.symlib import ic_param  # noqa: E402
from scribe.stdlib import STDLIB_IDS as SYM  # noqa: E402
from scribe.svgio import to_svg  # noqa: E402

import antennas  # noqa: E402
import equipment_samples as EQS  # noqa: E402
import lexicon_samples as LXS  # noqa: E402
import dict_samples as DXS  # noqa: E402
import samples_gen as SG  # noqa: E402
import previews as PV  # noqa: E402
from hero_md import hero_markdown  # noqa: E402
import os  # noqa: E402
from scribe import tiles  # noqa: E402

OUT = Path(__file__).resolve().parent

# Raster basemaps are receiver-side (scribe/tiles.py): MAPVIEW says "basemap 1", the receiver fetches and caches
# tiles and draws the credit on the picture. Nothing from the tile service is in the .sbrd bytes.
# SCRIBE_TILES=offline rebuilds from the local tile cache only (uncached tiles fall back to placeholders).
MAP_SOURCE = {
    "map_sar": "usgs-topo", "map_ares": "usgs-topo", "map_repeater": "usgs-topo", "map_rover": "usgs-topo",
    "map_hike": "usgs-imagery", "map_fieldday": "usgs-imagery",
    "weather_map": "usgs-topo", "sat_pass": "usgs-topo",
}
tiles.configure(online=os.environ.get("SCRIBE_TILES", "").lower() != "offline")
HOME = (42.0625, -71.9583)  # fictional sample station, grid FN42ab
CALL = "K2XYZ"
RAW = "https://raw.githubusercontent.com/mattdrum/Scribe/main/samples/gallery"


def _days(y, m, d):
    return (dt.date(y, m, d) - dt.date(1970, 1, 1)).days


def _meta(b, title, desc=""):
    b.record("META", RC.kv(RC.META, TITLE=title, AUTHOR=CALL, CREATED=1764547200 // 60,
                           LICENSE="CC0", LANG="en", SOFTWARE="scribe gallery", DESC=desc or None))


def _footer(b, w, h):
    b.text(w - 8, h - 8, f"{CALL}  Newington CT  FN42", size=8, align="r", tcolor="#5c6b7a", width=1)


def _paper(w, h, title, sub=""):
    b = Builder(w, h, bg="#fffdf8")
    b.rect(0, 0, w, h, fill="#fffdf8", stroke="#1d3557")
    b.rect(0, 0, w, 28, fill="#1d3557", stroke=None)
    b.text(10, 20, title, size=13, font=1, tcolor="white", width=2)
    if sub:
        b.text(w - 8, 20, sub, size=9, align="r", tcolor="#ffd23f", width=1)
    b.style(align="l", tcolor="#1a1a1a")
    return b


def _schem_page(title, schematic, w, h, badge="SCHEM"):
    b = _paper(w, h, title, badge if len(title) < 42 else "")
    b.cur.ops.append(schem_op(schematic, nets=False, wires=True))
    _footer(b, w, h)
    return b


def _example_page(factory):
    s, title, (w, h), _notes = factory()
    return _schem_page(title, s, max(w + 40, 860), h + 44, badge="")


# ---------------------------------------------------------------- QSL
def _draw_qsl(c, b, vals, fields=False, hue=("#0b1d51", "#5b2a86", "#ffd23f", "#ff6b35", "#3ec1d3")):
    bg = b.lingrad(0, 0, 640, 400, [(0, hue[0]), (1, hue[1])])
    glow = b.radgrad(520, 80, 180, [(0, "#ffffff55"), (1, "#ffffff00")])
    callg = b.lingrad(0, 70, 0, 160, [(0, hue[2]), (1, hue[3])])
    c.rect(0, 0, 640, 400, fill=bg, stroke=None)
    c.circle(520, 80, 180, fill=glow, stroke=None)
    pts = [(x, 250) for x in range(80, 641, 40)]
    c.path(0, 250, stroke=hue[4], width=3, fill=None).quad((20, 220), (40, 250)).tquads(pts).end(fill=False)
    c.use(SYM["globe"], 590, 46, 1.1)
    c.use(SYM["tower"], 46, 200, 0.7)
    c.text(322, 128, CALL, size=72, align="c", font=1, tcolor="#00000066", width=10)
    c.text(318, 124, CALL, size=72, align="c", font=1, tcolor=callg, width=8)
    c.text(320, 168, "Michael  *  Newington, CT  *  FN42", size=16, align="c", tcolor="white", width=2)
    hdr = ["TO RADIO", "DATE", "UTC", "MHz", "MODE", "RST"]
    row = [("F", i) for i in range(6)] if fields else vals
    c.table(36, 268, [100, 120, 60, 80, 70, 50], 28, [hdr, row], header=True,
            fill="#ffffffc0", stroke="white", width=1, tcolor="white", size=11)
    c.text(320, 360, "TNX FER QSO  -  73", size=20, align="c", font=9, tcolor=hue[2], width=2)
    c.text(620, 386, "SCRIBE", size=9, align="r", tcolor="#ffffffaa", width=1)


def qsl_card():
    b = Builder(640, 400)
    _draw_qsl(b, b, ["W1AW", "2026-12-02", "1432", "14.074", "FT8", "-06"])
    _meta(b, "QSL K2XYZ", "Confirming QSO. Newington, Connecticut, grid FN42.")
    b.record("GRID", *RC.grid_pack("FN42ab"))
    b.record("VCARD", RC.kv(RC.VCARD, FN="Michael", CALL=CALL, ADR="Newington, CT",
                            GRID=RC.grid_int("FN42ab"), NOTE="QRZ"))
    return b


def qsl_plain():
    """Print-friendly variant: flat paper, no gradient."""
    b = Builder(640, 360, bg="white")
    b.rect(8, 8, 624, 344, stroke="#1d3557", width=2, fill="white")
    b.rect(8, 8, 624, 64, fill="#1d3557", stroke=None)
    b.text(320, 50, CALL, size=40, align="c", font=1, tcolor="white", width=4)
    b.text(320, 110, "Michael   Newington, Connecticut   FN42ab", size=16, align="c", tcolor="#1d3557", width=2)
    b.table(40, 150, [110, 130, 70, 90, 80, 60], 32,
            [["TO", "DATE", "UTC", "MHz", "MODE", "RST"],
             ["K2QRP", "2026-11-18", "0214", "7.074", "FT8", "-11"]],
            fill="#f4f1ea", stroke="#1d3557", tcolor="#1d3557", size=12)
    b.text(320, 280, "Rig: QRP CW/FT8    Ant: EFHW    Pwr: 5 W", size=14, align="c", tcolor="#333", width=1)
    b.text(320, 320, "73", size=28, align="c", font=9, tcolor="#b45309", width=2)
    return b


def qsl_template_and_fields():
    b = Builder(640, 400)
    t = b.template(7)
    _draw_qsl(t, b, None, fields=True)
    tmpl = b.build(include=("H", "T"))
    fields = Doc()
    fields.append(b.fields_chunk(7, ["VE3XYZ", "2026-12-02", "1905", "3.573", "CW", "599"]))
    return tmpl, fields


# ---------------------------------------------------------------- forms
def ics213():
    b = _paper(640, 520, "ICS-213  GENERAL MESSAGE", CALL)
    labels = ["1. Incident", "2. To", "3. From", "4. Subject", "5. Date", "6. Time", "7. Message", "8. Approved by", "9. Reply", "10. Replied by"]
    vals = ["Greene Co. ARES exercise", "Net Control", "Shelter 3 / Michael", "Generator fuel",
            "2026-12-02", "1515L",
            "Shelter 3 at the Newington site is on generator. Fuel remaining about 6 hours. Request 50 gal diesel before 2100. Census 40.",
            "Michael, K2XYZ, FN42", "Logistics copies. ETA 1900.", "Net Control"]
    y = 46
    for i, (lab, val) in enumerate(zip(labels, vals)):
        h = 56 if i == 6 else 32
        b.rect(16, y, 608, h, fill="#f7f1e3" if i % 2 == 0 else "white", stroke="#1d3557", width=1)
        b.text(24, y + 20, lab, size=10, font=1, tcolor="#7a2e0e", width=1)
        if i == 6:
            b.text(24, y + 36, val[:78], size=11, tcolor="#1a1a1a", width=1)
            b.text(24, y + 50, val[78:], size=11, tcolor="#1a1a1a", width=1)
        else:
            b.text(200, y + 20, val, size=12, tcolor="#1a1a1a", width=1)
        y += h
    _footer(b, 640, 520)
    _meta(b, "ICS-213", "General message, Greene County exercise.")
    return b


def ics205():
    b = _paper(720, 420, "ICS-205  INCIDENT RADIO COMMUNICATIONS PLAN", "FN42")
    b.text(16, 48, "Incident: Greene Co. ARES    Prepared by K2XYZ    2026-12-02 1600", size=11, tcolor="#1d3557", width=1)
    rows = [["Ch", "Function", "Rx", "Tx", "Mode", "Remarks"],
            ["1", "Command", "146.520", "146.520", "FM", "Simplex NCS"],
            ["2", "Tactical", "146.940", "146.340", "FM", "W1QTH -0.6 100.0"],
            ["3", "Logistics", "147.300", "147.900", "FM", "County machine"],
            ["4", "Digital", "145.070", "145.070", "VARA", "Winlink RMS"],
            ["5", "HF", "3.925", "3.925", "LSB", "ARES net 1930 local"],
            ["6", "Air", "123.100", "123.100", "AM", "SAR coordination"]]
    b.table(16, 64, [40, 110, 90, 90, 70, 270], 28, rows, header=True,
            fill="#e7eef6", stroke="#1d3557", tcolor="#1d3557", size=11)
    b.text(16, 390, "Special instructions: ID with tactical call and K2XYZ. Keep transmissions under 30 seconds.", size=11, tcolor="#333", width=1)
    return b


def ics214():
    b = _paper(680, 440, "ICS-214  ACTIVITY LOG", "K2XYZ")
    b.text(16, 50, "Name: Michael K2XYZ    Station: Newington    ICS position: net control    Date: 2026-12-02", size=11, width=1)
    rows = [["Time", "Notable activities"],
            ["1500", "Net opened on 146.520. 12 stations checked in."],
            ["1530", "Shelter 3 reports generator online. ICS-213 sent."],
            ["1600", "Repeater W1QTH linked. Tactical moved to ch 2."],
            ["1710", "SKYWARN spot: pea-size hail FN42. Relayed to NWS."],
            ["1830", "Logistics diesel delivered. Shelter 3 fuel 18 hours."],
            ["2000", "Net closed. Log filed. Operator K2XYZ."]]
    b.table(16, 68, [70, 570], 36, rows, header=True, zebra=True,
            fill="#f4f1ea", stroke="#1d3557", tcolor="#1a1a1a", size=12)
    return b


def winlink_forms():
    """A cached ICS-213-style template and a field-only message (the on-air part)."""
    b = Builder(640, 360, bg="white")
    t = b.template(1)
    t.rect(0, 0, 640, 360, fill="white", stroke="#1d3557", width=2)
    t.rect(0, 0, 640, 36, fill="#1d3557", stroke=None)
    t.text(12, 24, "WINLINK FORM  ICS-213", size=14, font=1, tcolor="white", width=2)
    labs = ["TO", "FROM", "SUBJ", "DATE", "TIME"]
    for i, lab in enumerate(labs):
        y = 56 + i * 28
        t.text(16, y, lab, size=11, font=1, tcolor="#7a2e0e", width=1)
        t.field(90, y, i, size=12, tcolor="#1a1a1a", width=1)
    t.text(16, 210, "MESSAGE", size=11, font=1, tcolor="#7a2e0e", width=1)
    t.field(16, 236, 5, size=12, width=1)
    t.field(16, 258, 6, size=12, width=1)
    t.text(16, 300, "OP", size=11, font=1, tcolor="#7a2e0e", width=1)
    t.field(90, 300, 7, size=12, width=1)
    tmpl = b.build(include=("H", "T"))
    vals = ["EOC Logistics", f"{CALL} / Shelter 3", "Diesel request", "2026-12-02", "1515L",
            "Need 50 gal diesel at the Newington shelter before 2100.",
            "Census 40. All volunteers OK. Reply on 146.520.", CALL]
    fields = Doc()
    fields.append(b.fields_chunk(1, vals))
    return tmpl, fields


# ---------------------------------------------------------------- weather / emcomm cards
def weather_map():
    b = _paper(640, 420, "SE US SURFACE  2026-12-02 18Z", "sketch")
    m = MapBuilder(b)
    b.cur.add("PUSH")
    m.view(16, 44, 440, 340, (42.0, -92.0, 28.0, -75.0), proj="mercator", basemap="osm", graticule=True)
    m.opt(units="mi", coord="DD")
    # a cold-front sketch, not a forecast product
    front = [(40.5, -88.0), (38.2, -86.5), (36.0, -84.0), (34.2, -81.5), (32.5, -79.5)]
    b.geopath(front, q=2, stroke="#1d4e89", width=2.5)
    m.text(37.2, -85.2, "COLD FRONT")
    m.waypoint(36.19, -82.70, "FN42", sym="weather")
    m.draw_waypoints(name=True, size=16)
    m.scale("bl")
    m.north("tr", 28)
    b.cur.add("POP")
    b.text(470, 70, "Illustration only.", size=12, font=1, tcolor="#1d3557", width=1)
    b.text(470, 96, "Front and the FN42", size=9, width=1)
    b.text(470, 112, "marker are authored", size=9, width=1)
    b.text(470, 128, "points, not a model.", size=9, width=1)
    b.record("APRS", RC.e5(HOME[0]), RC.e5(HOME[1]), ord("/"), ord("_"),
             RC.kv(RC.APRSX, TEMP=46, WIND_DIR=310, WIND=12, GUST=20, BARO=10092, HUM=78,
                   COMMENT="Newington", SRC=CALL))
    return b


def skywarn():
    b = _paper(560, 300, "SKYWARN SPOTTER REPORT", CALL)
    rows = [["Field", "Report"],
            ["Call", CALL],
            ["Spotter", "Michael, Newington CT"],
            ["Grid", "FN42ab"],
            ["Time", "2026-12-02 1710 local"],
            ["Event", "Hail, pea size (about 6 mm)"],
            ["Wind", "NW 25 mph, gust 35"],
            ["Remarks", "Brief. No damage seen. Relayed to NWS."]]
    b.table(16, 48, [120, 400], 26, rows, header=True, fill="#fff3e0", stroke="#7a2e0e", tcolor="#1a1a1a", size=12)
    b.record("APRS", RC.e5(HOME[0]), RC.e5(HOME[1]), ord("/"), ord("_"),
             RC.kv(RC.APRSX, COMMENT="HAIL PEA FN42", WIND_DIR=315, WIND=25, GUST=35, TEMP=44, SRC=CALL))
    return b


def net_roster():
    b = _paper(640, 380, "ARES NET CHECK-IN", "146.520")
    rows = [["#", "Call", "Name", "Grid", "Traffic", "Status"],
            ["1", CALL, "Michael", "FN42", "1", "NCS"],
            ["2", "W1QTH", "Ann", "EM85", "0", "in"],
            ["3", "KA0XTT", "Luis", "FN42", "2", "relay"],
            ["4", "K4QRP", "Sam", "EM75", "0", "mobile"],
            ["5", "WA4XAB", "Priya", "EM96", "1", "in"],
            ["6", "W1AW", "EOC", "FN42", "0", "monitoring"]]
    b.table(16, 48, [36, 90, 100, 70, 80, 200], 32, rows, header=True, zebra=True,
            fill="#e7eef6", stroke="#1d3557", tcolor="#1a1a1a", size=12)
    b.text(16, 350, "Net opened 1500 local. Directed net. Close with your call.", size=12, width=1)
    return b


def contest_log():
    b = _paper(700, 360, "CONTEST LOG  (ADIF records in the file)", "FT8")
    rows = [["UTC", "Call", "MHz", "Sent", "Rcvd", "Grid"],
            ["1432", "W1AW", "14.074", "FN42", "FN31", "-08"],
            ["1436", "VE3XYZ", "14.074", "FN42", "FN03", "-12"],
            ["1441", "K2QRP", "7.074", "FN42", "FN20", "-04"],
            ["1502", "G4ABC", "21.074", "FN42", "IO91", "+02"]]
    b.table(16, 48, [70, 100, 90, 80, 80, 80], 30, rows, header=True,
            fill="#f4f1ea", stroke="#1d3557", size=12, tcolor="#1a1a1a")
    for call, mhz, sent, rcvd, grid, minute in (
            ("W1AW", 14074000, "FN42", "-08", "FN31pr", 14 * 60 + 32),
            ("VE3XYZ", 14074000, "FN42", "-12", "FN03", 14 * 60 + 36),
            ("K2QRP", 7074000, "FN42", "-04", "FN20", 14 * 60 + 41)):
        b.record("QSO", RC.kv(RC.QSO, CALL=call, QSO_DATE=_days(2026, 12, 2), TIME_ON=minute,
                             FREQ=mhz, MODE=RC.MODES.index("FT8"), RST_SENT=sent, RST_RCVD=rcvd,
                             GRIDSQUARE=RC.grid_int(grid), STATION_CALLSIGN=CALL, OPERATOR=CALL, TX_PWR=5))
    return b


def aprs_card():
    b = _paper(520, 280, "APRS POSITION", CALL)
    b.text(24, 70, CALL, size=36, font=1, tcolor="#1d3557", width=3)
    b.text(24, 110, "Michael    Newington, CT", size=16, width=1)
    b.text(24, 150, "36.1917 N    82.7000 W", size=16, font=1, width=2)
    b.text(24, 180, "Grid FN42ab     symbol /_", size=14, width=1)
    b.text(24, 214, "Course 45 deg   0 mph   comment: at the shack", size=13, width=1)
    b.use(SYM["radio"], 440, 150, 1.4)
    b.record("APRS", RC.e5(HOME[0]), RC.e5(HOME[1]), ord("/"), ord("-"),
             RC.kv(RC.APRSX, COURSE=45, SPEED=0, ALT=450, COMMENT="at the shack",
                   SRC=CALL, DST="APRS", PATH="WIDE2-1"))
    b.record("GRID", *RC.grid_pack("FN42ab"))
    return b


def sat_pass():
    name = "ISS (ZARYA)"
    l1 = "1 25544U 98067A   26335.51782528  .00016717  00000+0  30270-3 0  9993"
    l2 = "2 25544  51.6416 247.4627 0006703 130.5360 325.0288 15.50377579487612"
    l1 = l1[:68] + str(RC._cks(l1))
    l2 = l2[:68] + str(RC._cks(l2))
    b = _paper(640, 400, "ISS PASS  ground track from FN42", "SGP4")
    m = MapBuilder(b)
    m.view(16, 44, 608, 300, (70, -130, 10, -40), proj="equirect", basemap="osm", graticule=True)
    b.record(*RC.tle_pack(name, l1, l2))
    # The TLE epoch is 2026-12-01 12:25 UTC, and at that instant the ISS is near the
    # equator, outside this map, so a track started there never appears. 29934918 is
    # the unix minute of the closest sub-satellite point to FN42 within 12 hours of
    # the epoch (SGP4); the 90-minute arc from there crosses the frame.
    start = 29934918
    b.groundtrack(25544, start, 90, 60, stroke="#d62828", width=1.5)
    m.waypoint(*HOME, CALL, sym="antenna")
    m.draw_waypoints(name=True, size=14)
    b.text(16, 370, "Track is computed at the receiver from the TLE record. The line is one 90-minute arc.", size=11, width=1)
    return b


def band_plan():
    b = _paper(640, 400, "HF DIGITAL WATERING HOLES  (sketch)", "not a band plan filing")
    rows = [["Band", "Dial", "Mode", "Notes"],
            ["80 m", "3.573", "FT8", "also JS8 nearby"],
            ["40 m", "7.074", "FT8", "region 2"],
            ["30 m", "10.136", "FT8", "CW/data only"],
            ["20 m", "14.074", "FT8", "daytime DX"],
            ["17 m", "18.100", "FT8", ""],
            ["15 m", "21.074", "FT8", ""],
            ["12 m", "24.915", "FT8", ""],
            ["10 m", "28.074", "FT8", "also 28.120 JS8"]]
    b.table(16, 48, [80, 90, 80, 330], 30, rows, header=True, zebra=True,
            fill="#e7eef6", stroke="#1d3557", size=12, tcolor="#1a1a1a")
    b.text(16, 370, "A memory aid. Follow the current band plan and your licence.", size=11, width=1)
    return b


def propagation():
    b = _paper(640, 360, "20 m MUF SKETCH  FN42 to Europe", "illustration")
    hours = list(range(0, 24, 2))
    muf = [9, 8, 8, 10, 14, 18, 21, 22, 19, 16, 13, 11]
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="MUF MHz", XLABEL="UTC hour", YLABEL="MHz",
                                X0=0, DX=2, YEXP=0, UNIT="MHz"),
             [("MUF", muf)])
    b.chart(70, 70, 520, 220, 1, style="line", grid=True, stroke="#1d3557")
    b.text(16, 330, "Invented curve for the gallery. A real product would carry a measured series.", size=11, width=1)
    return b


def antenna_polar():
    b = _paper(480, 460, "DIPOLE PATTERN  free space", "polar")
    cx, cy, R = 240, 250, 150
    b.circle(cx, cy, R, fill="#f4f7fb", stroke="#94a3b8", width=1)
    b.circle(cx, cy, R * 0.5, fill=None, stroke="#cbd5e1", width=1)
    b.line(cx - R, cy, cx + R, cy, stroke="#cbd5e1", width=1)
    b.line(cx, cy - R, cx, cy + R, stroke="#cbd5e1", width=1)
    pts = []
    for i in range(0, 361, 6):
        th = math.radians(i)
        rho = math.cos(th) ** 2  # half-wave dipole, theta from the wire axis is not this angle; a gallery sketch
        pts.append((cx + R * rho * math.cos(th), cy - R * rho * math.sin(th)))
    b.polygon(pts, fill="#1d4e8933", stroke="#1d4e89", width=2)
    b.text(cx, 78, "relative field", size=11, align="c", width=1)
    b.text(16, 430, "Sketch of a figure-8. Not a NEC run.", size=11, width=1)
    return b


def smith_chart():
    b = _paper(460, 480, "SMITH CHART  skeleton", "Z / Z0")
    cx, cy, R = 230, 270, 150
    # clip reactance arcs to the unit circle (four cubics, k = 0.5523)
    k = 0.5523 * R
    b.cur.add("PUSH")
    (b.path(cx + R, cy, fill=None, stroke=None)
     .cubic((cx + R, cy + k), (cx + k, cy + R), (cx, cy + R))
     .cubic((cx - k, cy + R), (cx - R, cy + k), (cx - R, cy))
     .cubic((cx - R, cy - k), (cx - k, cy - R), (cx, cy - R))
     .cubic((cx + k, cy - R), (cx + R, cy - k), (cx + R, cy))
     .clip())
    b.circle(cx, cy, R, fill="#f8fafc", stroke=None)

    def rcirc(r, col):
        c = r / (r + 1)
        rad = 1 / (r + 1)
        b.circle(cx + c * R, cy, rad * R, fill=None, stroke=col, width=1)

    def xcirc(x, col):
        rad = R / abs(x)
        b.arc(cx + R, cy - (R / x), rad, 0, 180 if x > 0 else -180, stroke=col, width=1)

    for r in (0.5, 1, 2):
        rcirc(r, "#64748b")
    b.line(cx - R, cy, cx + R, cy, stroke="#1d3557", width=1)
    for x in (0.5, 1, 2, -0.5, -1, -2):
        xcirc(x, "#94a3b8")
    b.circle(cx, cy, 4, fill="#d62828", stroke=None)
    b.cur.add("POP")
    b.circle(cx, cy, R, fill=None, stroke="#1d3557", width=2)
    b.text(cx, 70, "r = 0.5, 1, 2     x = +/- 0.5, 1, 2", size=11, align="c", width=1)
    b.text(16, 450, "Clipped to the unit circle.", size=11, width=1)
    return b


# ---------------------------------------------------------------- schematics
def _s(origin=(8, 48), step=6):
    return Schematic(origin=origin, step=step, rkm=True, hops=True)


def schem_dipole():
    s = _s()
    A, W = s.add, s.wire
    A("antenna_dipole", 16, 6, "ANT", value="HF")
    A("coax", 16, 12, "J1", value="50R", rot=1)
    A("ground", 8, 16, "G1")
    W("ANT.1", (8, 6), (8, 12), "J1.C")
    W("ANT.2", (24, 6), (24, 12), "J1.S")
    return _schem_page("Dipole feed", s, 420, 220)


def schem_efhw():
    s = _s()
    A, W = s.add, s.wire
    A("antenna", 6, 4, "ANT", value="EFHW")
    A("transformer", 18, 8, "T1", value="49:1")
    A("ground", 14, 16, "G1")
    A("coax", 34, 8, "J1", value="50R")
    A("ground", 34, 14, "G2")
    W("ANT.1", (6, 8), "T1.P1")
    W("T1.P2", "G1.1")
    W("T1.S1", "J1.C")
    W("T1.S2", "G2.1")
    W("J1.S", "G2.1")
    return _schem_page("EFHW with 49:1 unun", s, 520, 240)


def schem_crystal():
    s = _s()
    A, W = s.add, s.wire
    A("antenna", 4, 4, "ANT")
    A("capacitor", 14, 4, "C1", value="100p")
    A("inductor", 24, 8, "L1", rot=1, value="220u")
    A("varcap", 32, 8, "C2", rot=1, value="365p")
    A("ground", 24, 14, "G1")
    A("ground", 32, 14, "G2")
    A("diode", 42, 4, "D1", value="1N34A")
    A("earphone", 54, 4, "J1")
    A("ground", 54, 10, "G3")
    W("ANT.1", "C1.1")
    W("C1.2", (24, 4), "L1.1")
    W("L1.1", "C2.1")
    W("C2.1", "D1.A")
    W("L1.2", "G1.1")
    W("C2.2", "G2.1")
    W("D1.K", "J1.1")
    W("J1.2", "G3.1")
    return _schem_page("Crystal radio", s, 620, 240)


def schem_superhet():
    s = _s(step=8)
    A, W = s.add, s.wire
    A("antenna", 2, 6, "ANT")
    A("filter_bp", 10, 6, "FL1", value="BPF")
    A("rf_amp", 20, 6, "U1", value="RF")
    A("mixer", 32, 6, "U2")
    A("oscillator", 32, 12, "U3", value="LO")
    A("filter_bp", 44, 6, "FL2", value="IF")
    A("block", 56, 6, "U4", value="DET")
    A("block", 68, 6, "U5", value="AF")
    A("speaker", 80, 6, "LS1")
    W("ANT.1", "FL1.IN")
    W("FL1.OUT", "U1.IN")
    W("U1.OUT", "U2.RF")
    W("U3.OUT", (32, 10), "U2.LO")
    W("U2.IF", "FL2.IN")
    W("FL2.OUT", "U4.IN")
    W("U4.OUT", "U5.IN")
    W("U5.OUT", "LS1.1")
    return _schem_page("Superhet block diagram", s, 760, 240)


def schem_psu():
    s = _s()
    A, W = s.add, s.wire
    A("transformer", 8, 8, "T1", value="12V")
    A("bridge", 22, 8, "D1", value="1N4007")
    A("capacitor_pol", 32, 8, "C1", value="2200u")
    A("reg_fixed", 44, 8, "U1", value="7805")
    A("capacitor", 56, 8, "C2", value="100n")
    A("ground", 22, 16, "G1")
    A("ground", 32, 14, "G2")
    A("ground", 44, 14, "G3")
    W("T1.S1", "D1.AC1")
    W("T1.S2", "D1.AC2")
    W("D1.+", "C1.+")
    W("C1.+", "U1.IN")
    W("U1.OUT", "C2.1")
    W("D1.-", "G1.1")
    W("C1.-", "G2.1")
    W("U1.GND", "G3.1")
    W("C2.2", "G3.1")
    return _schem_page("12 V to 5 V supply", s, 640, 240)


def schem_555():
    s = _s()
    A, W = s.add, s.wire
    names = ["GND", "TRIG", "OUT", "RST", "VCC", "DIS", "THR", "CV"]
    A("ic", 20, 10, "U1", value="NE555", param=ic_param(4, 4, w=8), pinnames=names)
    A("resistor", 8, 4, "R1", value="10k")
    A("resistor", 8, 8, "R2", value="47k")
    A("capacitor", 8, 16, "C1", rot=1, value="10u")
    A("key", 36, 10, "S1")
    A("speaker", 48, 10, "LS1")
    A("rail_up", 20, 2, "VCC", value="+9V")
    A("ground", 8, 22, "G1")
    A("ground", 36, 16, "G2")
    # pins of the generic box are numbered in library order; wires use those names
    # generic IC pins are numbered; pinnames only label them (1 GND ... 5 VCC, 3 OUT)
    W("VCC.1", "U1.5")
    W("R1.1", "VCC.1")
    W("R1.2", "R2.1")
    W("R2.2", "C1.1")
    W("C1.2", "G1.1")
    W("U1.1", "G1.1")
    W("U1.3", "S1.1")
    W("S1.2", "LS1.1")
    W("LS1.2", "G2.1")
    return _schem_page("555 keyer, simplified", s, 640, 280)


def schem_esp32():
    s = _s(step=7)
    A, W = s.add, s.wire
    names = ["3V3", "GND", "EN", "IO0", "TX", "RX", "IO2", "GND"]
    A("ic", 16, 10, "U1", value="ESP32", param=ic_param(4, 4, w=8), pinnames=names)
    A("rail_up", 4, 2, "V", value="+5V")
    A("reg_fixed", 4, 8, "U2", value="AMS1117")
    A("led", 32, 6, "D1", rot=1, value="RED")
    A("resistor", 32, 12, "R1", rot=1, value="330")
    A("ground", 4, 16, "G1")
    A("ground", 32, 18, "G2")
    W("V.1", "U2.IN")
    W("U2.OUT", "U1.1")
    W("U2.GND", "G1.1")
    W("U1.2", "G1.1")
    W("U1.7", "D1.A")
    W("D1.K", "R1.1")
    W("R1.2", "G2.1")
    return _schem_page("ESP32 wiring sketch", s, 560, 280)


def schem_logic():
    s = _s()
    A, W = s.add, s.wire
    A("gate_nand", 10, 8, "U1A", value="74HC00", ref=1, unit=1)
    A("gate_nand", 28, 8, "U1B", value="74HC00", ref=1, unit=2)
    A("port", 2, 6, "A", value="S", mirror=True)
    A("port", 2, 10, "B", value="R", mirror=True)
    A("port", 40, 8, "Q", value="Q")
    W("A.1", "U1A.I1")
    W("U1B.O", (18, 6), "U1A.I2")
    W("B.1", "U1B.I2")
    W("U1A.O", (20, 10), "U1B.I1")
    W("U1A.O", "Q.1")
    return _schem_page("NAND SR latch", s, 520, 220)


def schem_pcb():
    s = _s(step=8)
    A, W = s.add, s.wire
    A("block", 8, 6, "J1", value="BNC")
    A("filter_bp", 20, 6, "FL", value="LPF")
    A("rf_amp", 32, 6, "PA", value="PA")
    A("block", 46, 6, "MCU", value="MCU")
    A("block", 46, 12, "PS", value="5V")
    A("conn_sma", 58, 6, "ANT")
    W("J1.OUT", "FL.IN")
    W("FL.OUT", "PA.IN")
    W("PA.OUT", "ANT.C")
    W("MCU.OUT", (40, 8), (40, 6))
    W("PS.OUT", "MCU.IN")
    return _schem_page("QRP board, block level", s, 640, 240)


# ---------------------------------------------------------------- maps
def _local_map(title, bounds, draw):
    b = _paper(640, 460, title, "FN42")
    m = MapBuilder(b)
    m.view(16, 44, 608, 360, bounds, proj="mercator", basemap="osm", graticule=True)
    m.opt(avoid_collisions=True, units="km", coord="DDM")
    draw(b, m)
    m.scale("bl")
    m.north("tr", 26)
    m.grid("maidenhead", step=2, labels_only=True)
    return b


def map_sar():
    def draw(b, m):
        # search box ~ 4 km around Newington
        ring = [(36.22, -82.75), (36.22, -82.65), (36.16, -82.65), (36.16, -82.75)]
        aid = m.area(ring, "sector")
        b.style(fill="#f59e0b33", stroke="#b45309", width=1.5)
        m.draw_area(aid, name=True, area=True, grid=(2, 2))
        m.waypoint(36.20, -82.72, "ICP", sym="command_post")
        m.waypoint(36.185, -82.68, "team", sym="person")
        m.waypoint(36.205, -82.66, "clue", sym="flag")
        m.draw_waypoints(name=True, size=14)
        m.rings(*HOME, 2, 2, unit="km", labels=True)
    return _local_map("SAR sector  Newington", (36.24, -82.78, 36.14, -82.62), draw)


def map_ares():
    def draw(b, m):
        sites = [("EOC", 36.20, -82.72, "eoc"), ("hospital", 36.30, -82.55, "hospital"),
                 ("shelter", 36.16, -82.55, "shelter"), ("fire", 36.25, -82.80, "fire")]
        for name, la, lo, sym in sites:
            m.waypoint(la, lo, name, sym=sym)
        m.draw_waypoints(name=True, size=16)
        m.legend("bl", [("sym", "eoc", "EOC"), ("sym", "hospital", "Hospital"),
                        ("sym", "shelter", "Shelter"), ("sym", "fire", "Fire")])
    return _local_map("ARES served agencies", (36.36, -82.90, 36.10, -82.45), draw)


def map_repeater():
    def draw(b, m):
        m.waypoint(36.35, -82.55, "W1QTH", sym="repeater")
        m.draw_waypoints(name=True, size=16)
        m.rings(36.35, -82.55, 10, 3, unit="km", labels=True)
        m.ray(36.35, -82.55, 220, length=25, unit="km", label="favored", arrow=True)
    return _local_map("Repeater coverage sketch", (36.7, -83.2, 36.0, -82.1), draw)


def map_rover():
    def draw(b, m):
        pts = [(36.19, -82.70), (36.30, -83.00), (36.55, -83.40), (36.70, -83.90), (36.40, -84.20)]
        names = ["start", "stop2", "stop3", "stop4", "finish"]
        ids = [m.waypoint(la, lo, n, sym="car" if i else "flag") for i, (n, (la, lo)) in enumerate(zip(names, pts))]
        rid = m.route(ids, "rover")
        b.style(stroke="#d62828", width=2, fill=None)
        m.draw_route(rid, dist=True, brg=False, arrows=True, total=True, geodesic=True)
        m.draw_waypoints(name=True, size=12)
    return _local_map("Rover route", (36.85, -84.5, 36.05, -82.5), draw)


def map_hike():
    b = _paper(640, 520, "HIKE  trail and elevation", "FN42")
    pts = []
    lat, lon, ele, t0 = 36.180, -82.720, 480.0, 1788256800
    for i in range(40):
        lat += 0.0011
        lon += 0.0014 * math.sin(i / 6)
        ele += 6 * math.sin(i / 5) + 1.5
        pts.append((lat, lon, round(ele, 1), t0 + i * 90))
    m = MapBuilder(b)
    la = [p[0] for p in pts]
    lo = [p[1] for p in pts]
    b.cur.add("PUSH")
    m.view(16, 44, 608, 250, (max(la) + 0.01, min(lo) - 0.01, min(la) - 0.01, max(lo) + 0.01),
           proj="mercator", basemap="osm", graticule=True)
    m.opt(units="km")
    tid = m.track(pts, "hike")
    b.style(stroke="#1d4e89", width=2, fill=None)
    m.draw_track(tid, ends=True, ramp=True, stats=True)
    m.scale("bl")
    b.cur.add("POP")
    eles = [int(round(p[2])) for p in pts]
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="Elevation m", XLABEL="fix", YEXP=0, UNIT="m", X0=0, DX=1),
             [("ele", eles)])
    b.chart(40, 340, 560, 140, 1, style="line", grid=True)
    return b


def map_fieldday():
    def draw(b, m):
        pad = [(36.205, -82.715), (36.208, -82.705), (36.198, -82.700), (36.196, -82.712)]
        aid = m.area(pad, "FD site")
        b.style(fill="#22c55e33", stroke="#166534", width=1.5)
        m.draw_area(aid, name=True, area=True)
        m.waypoint(36.202, -82.708, "tower", sym="antenna")
        m.waypoint(36.200, -82.710, "ops", sym="tent")
        m.waypoint(36.199, -82.704, "food", sym="food")
        m.draw_waypoints(name=True, size=14)
        m.north("tr", 28)
        m.declination("br", 64, date="2026-06-27")
    b = _paper(640, 460, "FIELD DAY SITE", "June")
    m = MapBuilder(b)
    m.view(16, 44, 608, 360, (36.22, -82.74, 36.18, -82.68), proj="equirect", basemap="osm", graticule=True)
    m.opt(units="km", coord="DMS", date="2026-06-27")
    draw(b, m)
    m.scale("bl")
    return b


def map_aeqd():
    b = _paper(520, 540, "AZIMUTHAL EQUIDISTANT FROM FN42", CALL)
    m = MapBuilder(b)
    m.view(20, 44, 480, 450, proj="aeqd", center=HOME, radius_deg=80, basemap="land", graticule=False)
    m.opt(units="km", coord="MAIDENHEAD")
    m.waypoint(*HOME, "FN42", sym="star")
    for name, la, lo in (("W1AW", 41.71, -72.73), ("Europe", 48.1, 11.6), ("west", 37.8, -122.4)):
        m.line(HOME, (la, lo), mode="gc", dist=True, arrow=True, label=name)
    m.draw_waypoints(name=True, size=14)
    m.rings(*HOME, 1000, 3, unit="km", labels=True)
    m.grid("maidenhead", step=1, labels=False)
    m.scale("bl")
    m.north("tr", 28)
    return b


# ---------------------------------------------------------------- 3D
def _sky(b, w, h, top, bot):
    g = b.lingrad(0, 0, 0, h, [(0, top), (1, bot)])
    b.rect(0, 0, w, h, fill=g, stroke=None)


def model_tree():
    b = Builder(320, 280)
    _sky(b, 320, 280, "#050a30", "#283c86")
    b.ellipse(160, 250, 150, 24, fill="#f4f8ff", stroke=None)
    b.lathe(10, [(0, 0), (7, 0), (7, 16), (0, 16)], 10, "#6b3e1d")
    for mid, (r0, y0, y1), col in ((11, (46, 12, 60), "#1f6b3a"), (12, (36, 42, 86), "#26804a"), (13, (25, 70, 110), "#2f9a58")):
        b.lathe(mid, [(0, y0), (r0, y0), (0, y1)], 12, col)
    b.place(1, 10)
    b.place(1, 11)
    b.place(1, 12)
    b.place(1, 13)
    b.camera(18, 12, 380)
    b.light(-40, 30, 0.35)
    with b.obj(1, (160, 230)):
        b.draw3d(1, 160, 230, 1.5, edges=True)
    b.track(1, "ry", [(0, 0), (3, 360)], "linear", cycle=True)
    b.text(160, 24, f"{CALL}  tree", size=12, align="c", tcolor="#ffd166", width=2)
    b.timeline(3, fps=8, loop=True)
    return b


def model_tower():
    """ROHN 25G, 4 x 10 ft sections, with real dimensions (antennas.py, XOP 64 dimension annotations)."""
    return antennas.tower("3d")


def model_yagi():
    """DK7ZB 3-element 50-ohm 2 m Yagi (6 mm elements), dimensioned."""
    return antennas.yagi("3d")


def model_tower_equip():
    """The ROHN 25G model with PARAM 26: the dimensions table names the model from the equipment dictionary."""
    return antennas.tower("3d", link=True)


def model_ground_plane():
    """2 m quarter-wave ground plane, dimensioned (NEC2-checked)."""
    return antennas.ground_plane("3d")


# drafting-style companion sheets: orthographic, outline only, same dimension data
DRAWINGS = {"model_yagi": lambda: antennas.yagi("drawing"),
            "model_tower": lambda: antennas.tower("drawing"),
            "model_ground_plane": lambda: antennas.ground_plane("drawing")}


def model_satellite():
    b = Builder(320, 280)
    _sky(b, 320, 280, "#020617", "#1e293b")
    b.lathe(1, [(0, -10), (7, -8), (8, 0), (7, 8), (0, 10)], 12, "#cbd5e1")
    b.extrude(2, [(-18, -4), (18, -4), (18, 4), (-18, 4)], 1, "#1d4e89")
    b.place(3, 1)
    b.place(3, 2, pos=(0, 0, 0), rot_deg=(0, 0, 90))
    b.camera(30, 16, 80)
    b.light(-50, 30, 0.25)
    with b.obj(1, (160, 150)):
        b.draw3d(3, 160, 160, 3.2, edges=True)
    b.track(1, "ry", [(0, 0), (4, 360)], "linear", cycle=True)
    b.track(1, "rx", [(0, -15), (4, -15)], "linear")
    b.text(160, 28, "satellite body", size=12, align="c", tcolor="#e2e8f0", width=1)
    b.timeline(4, fps=8, loop=True)
    return b


def model_house():
    b = Builder(320, 260)
    _sky(b, 320, 260, "#bae6fd", "#f0f9ff")
    b.rect(0, 220, 320, 40, fill="#86efac", stroke=None)
    b.extrude(1, [(-22, 0), (22, 0), (22, 18), (-22, 18)], 28, "#f5e6c8")
    b.extrude(2, [(-26, 16), (0, 30), (26, 16)], 32, "#9f1239")
    b.place(3, 1)
    b.place(3, 2)
    b.camera(24, 14, 120)
    b.light(-30, 40, 0.4)
    with b.obj(1, (160, 190)):
        b.draw3d(3, 160, 190, 3.0, edges=True)
    b.track(1, "ry", [(0, -20), (4, 340)], "linear", cycle=True)
    b.text(12, 18, f"{CALL}  shack", size=12, tcolor="#1d3557", width=1)
    b.timeline(4, fps=8, loop=True)
    return b


# ---------------------------------------------------------------- audio / animation
def audio_cw():
    b = _paper(480, 160, "CW IDENTIFICATION", "18 WPM")
    b.text(24, 80, CALL, size=42, font=1, tcolor="#1d3557", width=4)
    b.text(24, 120, "The clip is the identification. Nothing but the text is sent.", size=12, width=1)
    b.audio().cw(0, CALL, wpm=18, freq=700, vol=180)
    b.timeline(4, fps=8, loop=False)
    return b


def audio_jingle():
    b = _paper(520, 180, "GM JINGLE", "receiver synth")
    b.text(20, 80, "Jingle Bells, public domain.", size=16, width=1)
    b.text(20, 110, "Glockenspiel, bass and tambourine are General MIDI numbers.", size=12, width=1)
    b.text(20, 136, "The receiver synthesizes them. No samples are in the file.", size=12, width=1)
    a = b.audio()
    SG.jingle(a, patterns=True)
    a.start_op = None  # no animation object on this card; the clip starts at time 0
    return b


def song_sync():
    """An original eight-note phrase. The callsign scales on the first note."""
    b = _paper(480, 200, "CHANTED CALL", "original phrase")
    with b.obj(1, (240, 110)):
        b.text(240, 120, CALL, size=36, align="c", font=1, tcolor="#1d3557", width=3)
    b.track(1, "scale", [(0, 0.8), (0.4, 1.15), (0.8, 1.0)], "smooth")
    notes = [64, 67, 69, 67, 65, 64, 62, 60]
    a = b.audio()
    a.program(0, 0)  # acoustic grand, GM
    a.tempo(120)
    t = 0
    for n in notes:
        a.note(0, t, n, 100, 1)
        t += 2
    a.start_key(1, "scale", 0)
    b.timeline(4.5, fps=8, loop=False)
    return b


def anim_progress():
    b = _paper(560, 180, "MESSAGE PROGRESS", "")
    labels = ["heard", "fec", "decode", "render"]
    for i, lab in enumerate(labels):
        x = 30 + i * 130
        with b.obj(i + 1, (x + 40, 90)):
            b.rect(x, 70, 100, 48, r=6, fill="#1d3557", stroke=None)
            b.text(x + 50, 100, lab, size=12, align="c", tcolor="white", width=1)
        b.track(i + 1, "visible", [(0, 0 if i else 1), (0.6 * i, 1)], "step")
    b.timeline(2.4, fps=8, loop=False)
    return b


def anim_radar():
    b = Builder(360, 360, bg="#02140c")
    b.circle(180, 180, 150, fill="#052e16", stroke="#22c55e", width=2)
    b.circle(180, 180, 100, fill=None, stroke="#166534", width=1)
    b.circle(180, 180, 50, fill=None, stroke="#166534", width=1)
    b.line(30, 180, 330, 180, stroke="#166534", width=1)
    b.line(180, 30, 180, 330, stroke="#166534", width=1)
    with b.obj(1, (180, 180)):
        b.arc(180, 180, 148, -8, 16, pie=True, fill="#22c55e55", stroke=None)
    b.track(1, "rot", [(0, 0), (2.5, 360)], "linear", cycle=True)
    b.circle(220, 140, 4, fill="#bbf7d0", stroke=None)
    b.text(16, 22, "PPI sketch", size=12, tcolor="#bbf7d0", width=1)
    b.timeline(2.5, fps=8, loop=True)
    return b


# ---------------------------------------------------------------- charts and records
def chart_bars():
    b = _paper(560, 320, "CHECK-INS BY HOUR", "bar")
    vals = [2, 4, 7, 6, 3, 5, 8, 4]
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="stations", XLABEL="hour", YEXP=0, X0=15, DX=1),
             [("net", vals)])
    b.chart(60, 60, 460, 210, 1, style="bar", grid=True)
    return b


def chart_scatter():
    b = _paper(560, 320, "SNR VERSUS POWER", "scatter")
    snr = [-18, -14, -11, -8, -6, -4, -3, -2]
    b.record("DATASET", 2, RC.kv(RC.DATA, TITLE="dB", XLABEL="watts step", YEXP=0, X0=1, DX=1),
             [("snr", snr)])
    b.chart(60, 60, 460, 210, 2, style="scatter", grid=True)
    return b


def chart_pie():
    """Pie is composed from PIE primitives. CHART has no pie style."""
    b = _paper(480, 360, "BAND USE THIS MONTH", "composed pie")
    slices = [("FT8", 40, "#1d4e89"), ("CW", 25, "#b45309"), ("SSB", 20, "#166534"), ("FM", 15, "#7c3aed")]
    a = -90
    for name, pct, col in slices:
        b.arc(180, 200, 100, a, pct / 100 * 360, pie=True, fill=col, stroke="white", width=1)
        a += pct / 100 * 360
    y = 80
    for name, pct, col in slices:
        b.rect(320, y, 14, 14, fill=col, stroke=None)
        b.text(342, y + 12, f"{name}  {pct}%", size=12, width=1)
        y += 28
    b.text(16, 48, "Drawn with PIE. CHART itself is line, bar or scatter.", size=11, width=1)
    return b


def chart_spark():
    b = _paper(520, 160, "SPARKLINE  SWR", "")
    swr = [18, 14, 11, 9, 8, 12, 20, 28, 16, 10]
    b.record("DATASET", 3, RC.kv(RC.DATA, TITLE="", YEXP=-1, X0=0, DX=1), [("swr", swr)])
    b.chart(20, 50, 480, 70, 3, style="line", grid=False)
    return b


def vcard_card():
    b = _paper(480, 240, "CONTACT", "vCard")
    b.text(24, 80, "Michael", size=28, font=1, tcolor="#1d3557", width=2)
    b.text(24, 116, CALL, size=20, tcolor="#b45309", width=2)
    b.text(24, 150, "Newington, Connecticut", size=14, width=1)
    b.text(24, 176, "Grid FN42ab", size=14, width=1)
    b.record("VCARD", RC.kv(RC.VCARD, FN="Michael", N="Michael", CALL=CALL, ADR="Newington, CT",
                            GRID=RC.grid_int("FN42ab"), NOTE="ham radio"))
    b.record("GRID", *RC.grid_pack("FN42ab"))
    return b


def schedule_card():
    b = _paper(640, 280, "STATION SCHEDULE", "local")
    rows = [["Start", "Min", "kHz", "Mode", "Net"],
            ["+0", "60", "3925", "LSB", "ARES"],
            ["+90", "30", "146520", "FM", "simplex"],
            ["+180", "45", "14074", "FT8", "casual"]]
    b.table(16, 48, [80, 70, 100, 80, 250], 32, rows, header=True, fill="#f4f1ea", stroke="#1d3557", size=13)
    base = int(dt.datetime(2026, 12, 2, 19, 0, tzinfo=dt.timezone.utc).timestamp() // 60)
    b.record("SCHED", 1, base, [
        RC.kv(RC.SCHED, START=0, DUR=60, FREQ=3925000, MODE=RC.MODES.index("LSB"), LABEL="ARES", NET="Greene", EVERY=7 * 1440),
        RC.kv(RC.SCHED, START=90, DUR=30, FREQ=146520000, MODE=RC.MODES.index("FM"), LABEL="simplex"),
        RC.kv(RC.SCHED, START=180, DUR=45, FREQ=14074000, MODE=RC.MODES.index("FT8"), LABEL="casual"),
    ])
    return b


def links_page():
    b = _paper(520, 280, "LINKS", "")
    b.text(24, 70, "QRZ page for this station", size=16, width=1)
    b.qr(24, 90, 4, "https://www.qrz.com/db/K2XYZ", ecc="M", fill="#1d3557")
    b.link(24, 90, 140, 140, "https://www.qrz.com/db/K2XYZ")
    b.link(180, 70, 300, 24, "https://www.qrz.com/db/K2XYZ")
    b.text(180, 120, "The QR opcode asks the receiver", size=12, width=1)
    b.text(180, 140, "to draw the symbol. The LINK", size=12, width=1)
    b.text(180, 160, "opcode is a hot region.", size=12, width=1)
    return b


def newsletter():
    b = _paper(520, 360, "FN42 NOTES", "page 1")
    b.text(20, 70, "December", size=22, font=1, tcolor="#1d3557", width=2)
    b.text(20, 110, "The net meets on 146.520 at 1500 local.", size=13, width=1)
    b.text(20, 134, "Bring the ICS-205 from this gallery.", size=13, width=1)
    b.text(20, 170, "Next page: the schedule.", size=13, width=1)
    b.new_page("page 2")
    b.rect(0, 0, 520, 360, fill="#fffdf8", stroke="#1d3557")
    b.rect(0, 0, 520, 28, fill="#1d3557", stroke=None)
    b.text(10, 20, "FN42 NOTES", size=13, font=1, tcolor="white", width=2)
    b.text(500, 20, "page 2", size=9, align="r", tcolor="#ffd23f", width=1)
    b.table(20, 60, [120, 80, 250], 28,
            [["When", "Mode", "What"], ["Tue 1500", "FM", "ARES net"], ["Sat 0900", "CW", "practice"]],
            fill="#f4f1ea", stroke="#1d3557", size=12)
    return b


def astro_log():
    b = _paper(560, 300, "OBSERVING LOG", "visual")
    rows = [["UTC", "Object", "Inst.", "Notes"],
            ["02:10", "M42", "80 mm", "trapezium resolved"],
            ["03:40", "Jupiter", "80 mm", "two bands, one moon"],
            ["05:05", "Saturn", "80 mm", "ring open, steady"]]
    b.table(16, 48, [70, 90, 80, 270], 32, rows, header=True, zebra=True,
            fill="#0f172a", stroke="#334155", tcolor="#e2e8f0", size=12)
    # the header row uses the fill paint; force a readable page by painting the title band already done
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="seeing 1-5", YEXP=0, X0=2, DX=1), [("see", [3, 4, 3])])
    _meta(b, "Observing log", "Visual notes from Newington.")
    return b


def mismatch_demo():
    b = _paper(560, 300, "LIBRARY MISMATCH", "best effort")
    b.text(20, 150, "This file names symbols library version 9.", size=14, width=1)
    b.text(20, 178, "A receiver with version 1 still draws the tower", size=14, width=1)
    b.text(20, 206, "and says which library to upgrade.", size=14, width=1)
    b.style(stroke="#1d3557", fill=None, width=1.5)
    b.use(SYM["tower"], 480, 230, 1.4)
    doc = b.build()
    doc.libset = 0
    doc.libs = ((2, 9, b"\xde\xad"),)
    doc.caps = compute_caps(doc)
    return doc


def signed_message():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    b = _paper(520, 200, "SIGNED MESSAGE", "Ed25519")
    b.text(20, 80, "The bytes before the signature record are signed.", size=13, width=1)
    b.text(20, 108, "The picture stays readable. The signature is not encryption.", size=13, width=1)
    b.text(20, 146, CALL, size=22, font=1, tcolor="#1d3557", width=2)
    doc = b.build()
    doc = to_grammar2(doc)
    doc.caps = compute_caps(doc) | 1024
    blob = as_stream(_encode(doc, compress="robust", file=False))      # the signature covers everything before its chunk
    priv = Ed25519PrivateKey.from_private_bytes(bytes(range(32)))  # published demo key
    doc.append(Chunk("r", ops=[RC.sign_stream(blob, priv, CALL, full_key=True)]))
    result = _encode(doc, compress="robust", file=True)
    assert as_stream(result).startswith(blob)
    return result



# ---------------------------------------------------------------- README hero
HERO_W, HERO_H = 800, 480
HERO_SCALE = 2          # 1600 x 960 PNG


def hero_scene():
    """One scene that shows what SCRIBE encodes: gradients, splines, text, symbols, a schematic, a map with
    receiver-side contours and imagery, a chart and a table. Nothing here is raster; the map imagery is drawn
    by the receiver from its own basemap and is not in the bytes."""
    W, H = HERO_W, HERO_H
    b = Builder(W, H)
    bg = b.lingrad(0, 0, W, H, [(0, "#071a4a"), (0.55, "#3b2a7a"), (1, "#7a2f7f")])
    glow = b.radgrad(700, 60, 260, [(0, "#ffffff44"), (1, "#ffffff00")])
    callg = b.lingrad(0, 30, 0, 100, [(0, "#ffd23f"), (1, "#ff6b35")])
    b.rect(0, 0, W, H, fill=bg, stroke=None)
    b.circle(700, 60, 260, fill=glow, stroke=None)
    # flowing ribbons: Catmull-Rom splines
    for i, (col, w_, y0) in enumerate((("#3ec1d3", 3, 100), ("#3ec1d388", 2, 108), ("#ffd23f66", 2, 92))):
        pts = [(0, y0 + 6 * i), (110, y0 - 22 + 4 * i), (230, y0 + 18), (360, y0 - 14 - 3 * i),
               (500, y0 + 16), (650, y0 - 18), (800, y0 + 6)]
        b.path(pts[0][0], pts[0][1], stroke=col, width=w_, fill=None).catmull(pts[1:]).end(fill=False)
    b.use(SYM["globe"], 752, 50, 1.4)
    b.use(SYM["tower"], 770, 108, 0.7)
    b.text(22, 76, CALL, size=48, font=1, tcolor="#00000066", width=8)
    b.text(19, 73, CALL, size=48, font=1, tcolor=callg, width=6)
    b.text(256, 36, "SCRIBE", size=14, font=1, tcolor="white", width=2)
    b.text(256, 58, "Michael  *  Newington, CT  *  FN42", size=14, tcolor="white", width=2)
    b.text(256, 78, "FT8  14.074 MHz  2026-12-02 1432 UTC", size=11, tcolor="#ffd23f", width=1)

    # --- map: receiver-side imagery + contours under a route, rings and symbols
    mx, my, mw, mh = 16, 118, 392, 300
    b.rect(mx - 3, my - 3, mw + 6, mh + 6, r=6, fill="#ffffffee", stroke=None)
    m = MapBuilder(b)
    b.cur.add("PUSH")            # a MAPVIEW clips everything after it, so keep the map in its own group
    la0, lo0, la1, lo1 = maps.mercator_bounds(36.207, -82.69, 6.0, mw, mh)
    m.view(mx, my, mw, mh, bounds=(la0, lo0, la1, lo1), proj="mercator", basemap="osm")
    m.opt(units="km", coord="DDM")
    m.layer("contours", interval_m=20, labels=False)
    wp = [("FN42", HOME[0], HOME[1], "star"), ("ridge", 36.222, -82.684, "flag"), ("camp", 36.207, -82.672, "tent")]
    ids = [m.waypoint(la, lo, n, sym=s) for n, la, lo, s in wp]
    rid = m.route(ids, "hike")
    b.style(stroke="#ff3b30", width=3, fill=None, size=8, tcolor="#ffffff")
    m.draw_route(rid, dist=True, brg=False, arrows=True, total=False)
    b.style(stroke="#ffd23f", width=1, dash=(5, 4), size=8, tcolor="#ffffff", fill=0)
    m.rings(*HOME, 2, 2, unit="km", labels=True)
    b.style(dash=(), tcolor="#ffffff", size=9)
    m.draw_waypoints(0, name=True, size=14)
    m.scale("bl")
    m.north("tr", 26)
    b.cur.add("POP")

    # --- schematic: crystal radio on paper
    px, py, pw, ph = 424, 118, 360, 122
    b.rect(px, py, pw, ph, r=6, fill="#fffdf8", stroke=None)
    s = Schematic(origin=(px + 6, py + 20), step=6, rkm=True, hops=True)
    A, Wr = s.add, s.wire
    b.style(fill=0, stroke="#1a1a1a", width=1, tcolor="#1a1a1a", dash=())
    A("antenna", 4, 4, "ANT")
    A("capacitor", 14, 4, "C1", value="100p")
    A("inductor", 24, 8, "L1", rot=1, value="220u")
    A("varcap", 32, 8, "C2", rot=1, value="365p")
    A("ground", 24, 14, "G1")
    A("ground", 32, 14, "G2")
    A("diode", 42, 4, "D1", value="1N34A")
    A("earphone", 54, 4, "J1")
    A("ground", 54, 10, "G3")
    Wr("ANT.1", "C1.1")
    Wr("C1.2", (24, 4), "L1.1")
    Wr("L1.1", "C2.1")
    Wr("C2.1", "D1.A")
    Wr("L1.2", "G1.1")
    Wr("C2.2", "G2.1")
    Wr("D1.K", "J1.1")
    Wr("J1.2", "G3.1")
    b.cur.ops.append(schem_op(s, nets=False, wires=True))
    b.text(px + 10, py + 16, "CRYSTAL RADIO", size=9, font=1, tcolor="#1d3557", width=1)

    # --- chart: illustrative MUF curve
    cx, cy, cw, ch = 424, 250, 360, 92
    b.rect(cx, cy, cw, ch, r=6, fill="#fffdf8", stroke=None)
    hours = list(range(0, 24, 2))
    muf = [9, 8, 8, 10, 14, 18, 21, 22, 19, 16, 13, 11]
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="20 m MUF (illustration)", XLABEL="UTC hour", YLABEL="MHz",
                                X0=0, DX=2, YEXP=0, UNIT="MHz"), [("MUF", muf)])
    b.chart(cx + 34, cy + 20, cw - 50, ch - 46, 1, style="line", grid=True, stroke="#d62828", size=7, tcolor="#1a1a1a")

    # --- QSO table
    b.table(424, 352, [68, 90, 40, 58, 44, 36], 22,
            [["TO RADIO", "DATE", "UTC", "MHz", "MODE", "RST"],
             ["W1AW", "2026-12-02", "1432", "14.074", "FT8", "-06"]],
            header=True, fill="#1d3557cc", stroke="white", width=1, tcolor="white", size=8)
    b.text(W / 2, 458, "TNX FER QSO  -  73", size=18, align="c", font=9, tcolor="#ffd23f", width=2)
    b.text(W - 10, H - 8, "SCRIBE", size=8, align="r", tcolor="#ffffffaa", width=1)
    _meta(b, "SCRIBE hero: QSL card K2XYZ", "Schematic, contour map, splines, chart and table in one stream.")
    return b


HERO_DIR = ROOT / "samples" / "hero"


def build_hero():
    """samples/hero/hero.sbrd, hero.png (1600 px wide), hero.asm, hero.hex. Returns the measured sizes."""
    tiles.configure(source="usgs-imagery")
    HERO_DIR.mkdir(parents=True, exist_ok=True)
    doc = hero_scene().build()
    raw = encode(doc, file=True)
    decoded = decode(raw)
    (HERO_DIR / "hero.sbrd").write_bytes(raw)
    (HERO_DIR / "hero.asm").write_text(disassemble(raw))
    png = HERO_DIR / "hero.png"
    render_png(decoded, png, scale=HERO_SCALE)
    Image.open(png).convert("RGB").save(png, optimize=True)
    (HERO_DIR / "hero.hex").write_text(hexdump(raw))
    return {"sbrd": len(raw), "stream": len(raw) - 8, "png": png.stat().st_size,
            "px": Image.open(png).size}


def hexdump(data, width=16):
    out = []
    for i in range(0, len(data), width):
        chunk = data[i:i + width]
        hx = " ".join(f"{c:02x}" for c in chunk)
        out.append(f"{i:04x}  {hx:<{width * 3 - 1}}  {''.join(chr(c) if 32 <= c < 127 else '.' for c in chunk)}")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- catalogue
# name, factory, kind (still|anim|audio|both), blurb
CATALOG = [
    ("qsl_card", qsl_card, "still", "QSL card, K2XYZ, Michael, Newington, FN42"),
    ("qsl_plain", qsl_plain, "still", "Print-friendly QSL variant"),
    ("ics213", ics213, "still", "ICS-213 general message"),
    ("ics205", ics205, "still", "ICS-205 radio plan"),
    ("ics214", ics214, "still", "ICS-214 activity log"),
    ("ics213_form", DXS.ics213_form, "still", "ICS-213 as a form record (ext 68): the same message, values only; the receiver draws the form"),
    ("ics205_form", DXS.ics205_form, "still", "ICS-205 as a form record: six channel rows, frequencies typed"),
    ("ics214_form", DXS.ics214_form, "still", "ICS-214 as a form record: six activity-log rows"),
    ("skywarn_report", DXS.skywarn_report, "still", "SKYWARN report form on a map with NWS zone TNZ042 (places dictionary codes)"),
    ("welfare_message", DXS.welfare_message, "still", "ARRL radiogram, WELFARE: Safe and Well and ARL texts from the phrase book"),
    ("station_card", EQS.station_card, "still", "Station card with a 15-item equipment list (dictionary codes) and QSOs"),
    ("fieldday_setup", EQS.fieldday_setup, "still", "Field Day plan: three stations, each an equipment list from the dictionary"),
    ("pota_spot", LXS.pota_spot, "still", "POTA spot: park pin on a map plus a lexicon-coded spot line (US-2942 as a 5-byte reference)"),
    ("holiday_qsl", LXS.holiday_qsl, "still", "Holiday QSL greeting: '73 and Merry Christmas', 'Happy New Year 2027 de' as lexicon terms"),
    ("weather_map", weather_map, "still", "Southeast surface sketch and an APRS weather record"),
    ("skywarn", skywarn, "still", "SKYWARN spotter card"),
    ("net_roster", net_roster, "still", "Net check-in roster"),
    ("contest_log", contest_log, "still", "Contest lines plus ADIF QSO records"),
    ("aprs_card", aprs_card, "still", "APRS position card"),
    ("sat_pass", sat_pass, "still", "ISS TLE and a receiver-computed ground track"),
    ("band_plan", band_plan, "still", "HF digital watering-hole memory aid"),
    ("propagation", propagation, "still", "Line chart of an illustrative MUF"),
    ("antenna_polar", antenna_polar, "still", "Dipole figure-8, polar"),
    ("smith_chart", smith_chart, "still", "Smith-chart skeleton"),
    ("schem_dipole", schem_dipole, "still", "Dipole feed"),
    ("schem_efhw", schem_efhw, "still", "EFHW and 49:1 unun"),
    ("schem_qrp", lambda: _example_page(qrp_tx), "still", "QRP CW transmitter, from the reference example"),
    ("schem_crystal", schem_crystal, "still", "Crystal radio"),
    ("schem_regen", lambda: _example_page(regen), "still", "One-tube regen, from the reference example"),
    ("schem_superhet", schem_superhet, "still", "Superhet block diagram"),
    ("schem_opamp", lambda: _example_page(opamp_filter), "still", "CW audio filter, from the reference example"),
    ("schem_psu", schem_psu, "still", "Regulator supply"),
    ("schem_555", schem_555, "still", "555 keyer, simplified"),
    ("schem_esp32", schem_esp32, "still", "ESP32 wiring sketch"),
    ("schem_logic", schem_logic, "still", "NAND SR latch"),
    ("schem_pcb", schem_pcb, "still", "Board-level block diagram"),
    ("map_sar", map_sar, "still", "Search sector, rings, grid"),
    ("map_ares", map_ares, "still", "Served-agency map"),
    ("map_repeater", map_repeater, "still", "Repeater rings and a bearing"),
    ("map_rover", map_rover, "still", "Rover route with geodesic legs"),
    ("map_hike", map_hike, "still", "Track plus an elevation chart"),
    ("map_fieldday", map_fieldday, "still", "Field Day site and a declination diagram"),
    ("map_aeqd", map_aeqd, "still", "Azimuthal equidistant centred on FN42"),
    ("model_tree", model_tree, "anim", "Rotating lathed tree"),
    ("model_tower", model_tower, "anim", "ROHN 25G tower, 4 x 10 ft, dimensioned"),
    ("model_tower_equip", model_tower_equip, "anim", "ROHN 25G tower whose Model row is an equipment-dictionary code (PARAM 26)"),
    ("model_yagi", model_yagi, "anim", "DK7ZB 3-element 2 m Yagi, dimensioned"),
    ("model_ground_plane", model_ground_plane, "anim", "2 m ground-plane vertical, dimensioned"),
    ("model_satellite", model_satellite, "anim", "Satellite body and panels"),
    ("model_house", model_house, "anim", "Simple house"),
    ("audio_cw", audio_cw, "audio", "CW identification"),
    ("audio_jingle", audio_jingle, "audio", "General MIDI jingle (Jingle Bells, public domain)"),
    ("song_sync", song_sync, "both", "Original phrase, picture synced to the first note"),
    ("anim_progress", anim_progress, "anim", "Staged progress marks"),
    ("anim_radar", anim_radar, "anim", "PPI sweep"),
    ("chart_bars", chart_bars, "still", "Bar chart"),
    ("chart_scatter", chart_scatter, "still", "Scatter chart"),
    ("chart_pie", chart_pie, "still", "Pie composed from PIE primitives"),
    ("chart_spark", chart_spark, "still", "Sparkline (a small line chart)"),
    ("vcard_card", vcard_card, "still", "vCard record"),
    ("schedule_card", schedule_card, "still", "Schedule record"),
    ("links_page", links_page, "still", "QR symbol and LINK regions"),
    ("newsletter", newsletter, "still", "Two-page note"),
    ("astro_log", astro_log, "still", "Observing log"),
    ("mismatch_demo", mismatch_demo, "still", "Newer symbol-library version, still rendered"),
    ("signed_message", signed_message, "still", "Ed25519 over the picture, published demo key"),
]


def _timeline_seconds(doc):
    for c in doc:
        if c.type == "A":
            for op in c.ops:
                if op[0] == "TIMELINE":
                    return op[1] / 100.0, op[2] or 8
    return 2.0, 8


def _render_mp4(doc, path, seconds, fps):
    fps = max(4, min(8, int(fps)))
    n = max(2, int(round(seconds * fps)))
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for i in range(n):
            t = seconds * i / n
            surface = render_png(doc, t=t)
            im = surface_to_pil(surface)
            if im.size[0] % 2 or im.size[1] % 2:
                im = im.crop((0, 0, im.size[0] - im.size[0] % 2, im.size[1] - im.size[1] % 2))
            im.save(td / f"f{i:03d}.png")
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(td / "f%03d.png"),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
            check=True)


def _svg_brotli(doc):
    try:
        svg = to_svg(doc)
    except Exception:
        return None
    return len(brotli.compress(svg.encode("utf-8"), quality=11))


def _write_pair(name, doc, templates=None):
    folder = OUT / name
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    raw = encode(doc, file=True) if not isinstance(doc, (bytes, bytearray)) else bytes(doc)
    if isinstance(doc, (bytes, bytearray)):
        decoded = decode(raw)
    else:
        decoded = decode(raw)
        raw = encode(doc, file=True)
    (folder / f"{name}.sbrd").write_bytes(raw)
    (folder / f"{name}.asm").write_text(disassemble(raw))
    png = folder / f"{name}.png"
    render_png(decoded, png, templates=templates, page=0)
    im = Image.open(png)
    im.thumbnail((220, 160))
    im.save(folder / "thumb.png")
    return raw, decoded, png


def blurbs_title(name):
    for n, _f, _k, blurb in CATALOG:
        if n == name:
            return f"{name}: {blurb}"
    return name


def build_one(name, factory, kind):
    if name in MAP_SOURCE:
        tiles.configure(source=MAP_SOURCE[name])
    made = factory()
    templates = None
    extra = []
    if isinstance(made, tuple):
        tmpl_doc, field_doc = made
        # template is its own sample only when asked; here the caller handles pairs
        return None
    if isinstance(made, (bytes, bytearray)):
        raw = bytes(made)
        decoded = decode(raw)
        folder = OUT / name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        (folder / f"{name}.sbrd").write_bytes(raw)
        (folder / f"{name}.asm").write_text(disassemble(raw))
        png = folder / f"{name}.png"
        render_png(decoded, png)
        Image.open(png).resize((1, 1))  # touch
        im = Image.open(png)
        im.thumbnail((220, 160))
        im.save(folder / "thumb.png")
    else:
        doc = made if isinstance(made, Doc) else made.build()
        raw, decoded, png = _write_pair(name, doc, templates)
        folder = OUT / name
    for c in decoded:
        if c.type == "G":
            render_png(decoded, folder / f"{name}_p{c.page}.png", page=c.page)
            extra.append(f"p{c.page}")
    if kind in ("anim", "both"):
        seconds, fps = _timeline_seconds(decoded)
        _render_mp4(decoded, folder / f"{name}.mp4", min(seconds, 4.0), fps)
        extra.append("mp4")
        # looping GIF: GitHub wiki and README markdown cannot play video, but they animate GIFs
        frames, gif_bytes = PV.render_gif(
            decoded, folder / f"{name}.gif", lambda t: surface_to_pil(render_png(decoded, t=t)))
        extra.insert(0, "gif")
        print(f"  gif {frames} frames {gif_bytes} B", flush=True)
    if kind in ("audio", "both"):
        y = render_audio(decoded)
        write_wav(folder / f"{name}.wav", y)
        extra.append("wav")
        mp3_bytes = PV.write_mp3(folder / f"{name}.wav", folder / f"{name}.mp3")
        if mp3_bytes:
            PV.piano_roll(decoded, y, SAMPLE_RATE, folder / f"{name}_roll.png",
                          blurbs_title(name), f"{name}.mp3")
            extra.insert(0, "mp3")
            from scribe.midi import export_mid_expanded
            for c in decoded:
                if c.type == "u":
                    mid = export_mid_expanded(c.ops)
                    if mid:
                        (folder / f"{name}.mid").write_bytes(mid)
                        extra.insert(1, "mid")
                        break
            print(f"  mp3 {mp3_bytes} B", flush=True)
    row_extra = {}
    if name in DRAWINGS:
        ddoc = DRAWINGS[name]().build()
        draw_raw = encode(ddoc, file=True)
        (folder / f"{name}_drawing.sbrd").write_bytes(draw_raw)
        (folder / f"{name}_drawing.asm").write_text(disassemble(draw_raw))
        render_png(decode(draw_raw), folder / f"{name}_drawing.png", scale=2)
        extra.append("drawing")
        row_extra["drawing_sbrd"] = len(draw_raw)
        print(f"  drawing view {len(draw_raw)} B", flush=True)
    svg_n = _svg_brotli(decoded)
    return {
        **row_extra,
        "name": name,
        "sbrd": (folder / f"{name}.sbrd").stat().st_size,
        "png": png.stat().st_size,
        "svg_brotli": svg_n,
        "extra": extra,
    }


def build_templates():
    """Template plus field-only pairs. The PNG of the field file is rendered with the template cached."""
    out = []
    qsl_t, qsl_f = qsl_template_and_fields()
    win_t, win_f = winlink_forms()
    for name, doc in (("qsl_template", qsl_t), ("winlink_template", win_t)):
        raw, decoded, png = _write_pair(name, doc)
        out.append({"name": name, "sbrd": len(raw), "png": png.stat().st_size,
                    "svg_brotli": _svg_brotli(decoded), "extra": []})
    # field messages: render against the template chunk
    pairs = (("qsl_fields", qsl_f, qsl_t), ("winlink_fields", win_f, win_t))
    for name, fields, tmpl in pairs:
        folder = OUT / name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        tchunk = next(c for c in tmpl if c.type == "T")
        receipt = next(c for c in decode(encode(tmpl)) if c.type == "T").received_tcrc   # the checksum a 0.2 receiver computes
        for c in fields:
            if c.type == "F":
                c.tcrc = receipt
        raw = encode(fields, file=True)
        (folder / f"{name}.sbrd").write_bytes(raw)
        (folder / f"{name}.asm").write_text(disassemble(raw))
        decoded = decode(raw)
        png = folder / f"{name}.png"
        render_png(decoded, png, templates={tchunk.tid: tchunk})
        im = Image.open(png)
        im.thumbnail((220, 160))
        im.save(folder / "thumb.png")
        out.append({"name": name, "sbrd": len(raw), "png": png.stat().st_size,
                    "svg_brotli": None, "extra": ["fields"]})
    return out


ALSO_FILES = {
    "gif": "{n}.gif", "mp4": "{n}.mp4", "wav": "{n}.wav",
    "mp3": "{n}.mp3", "mid": "{n}.mid", "drawing": "{n}_drawing.png",
}


def _also_cell(row):
    if "also_raw" in row:
        return row["also_raw"]
    """Links to the extra files of a sample. MP3 links are absolute raw URLs so a browser plays them."""
    n = row["name"]
    out = []
    for e in row["extra"]:
        if e == "mp3":
            out.append(f"[mp3]({RAW}/{n}/{n}.mp3)")
        elif e in ALSO_FILES:
            out.append(f"[{e}]({n}/{ALSO_FILES[e].format(n=n)})")
        else:
            out.append(e)
    return ", ".join(out) or "—"


def media_showcase(rows, blurbs, img_prefix, names=None, heading="###", columns=2):
    """Markdown: animated GIFs in a table, then audio as piano-roll images that link to the MP3.

    GitHub wiki and README markdown cannot play <video> or <audio>, so motion is a GIF and
    sound is an image that links to the MP3's raw URL. `img_prefix` is the path from the
    markdown file to samples/gallery/ (empty inside the gallery)."""
    by = {r["name"]: r for r in rows}
    anims = [r for r in rows if "gif" in r["extra"] and (names is None or r["name"] in names)]
    audios = [r for r in rows if "mp3" in r["extra"] and (names is None or r["name"] in names)]
    lines = []
    if anims:
        lines += [f"{heading} Animation (looping GIFs, rendered frame by frame by the SCRIBE renderer)", ""]
        lines += ["| " + " | ".join([""] * columns) + " |", "|" + "---|" * columns]
        cells = [f"![{r['name']}]({img_prefix}{r['name']}/{r['name']}.gif)<br>**{r['name']}**: {blurbs.get(r['name'], '')} ({r['sbrd']} B)"
                 for r in anims]
        for i in range(0, len(cells), columns):
            chunk = cells[i:i + columns] + [""] * (columns - len(cells[i:i + columns]))
            lines.append("| " + " | ".join(chunk) + " |")
        lines.append("")
    if audios:
        lines += [f"{heading} Audio (click the picture to play the MP3)", "",
                  "The receiver synthesizes these from a few bytes of notes; the MP3s are what that synthesizer",
                  "produces. The `.mid` files are standard MIDI exports of the same notes.", ""]
        for r in audios:
            n = r["name"]
            mid = f" · [MIDI]({img_prefix}{n}/{n}.mid)" if "mid" in r["extra"] else ""
            lines += [f"[![{n}]({img_prefix}{n}/{n}_roll.png)]({RAW}/{n}/{n}.mp3)", "",
                      f"**{n}**: {blurbs.get(n, '')} ({r['sbrd']} B). [Play MP3]({RAW}/{n}/{n}.mp3){mid}", ""]
    return "\n".join(lines)


DIM_MODELS = (
    ("model_yagi", "DK7ZB 3-element 2 m Yagi (6 mm elements, 145 MHz, 50 \u03a9)"),
    ("model_tower", "ROHN 25G tower, four 10 ft sections"),
    ("model_ground_plane", "2 m quarter-wave ground plane, four radials at 45\u00b0"),
)


def dims_showcase(img_prefix, heading="##"):
    """Markdown: the dimensioned models, each as a rotating GIF and a drafting-style drawing view, with real byte counts."""
    lines = [f"{heading} Dimensioned models (real designs, real sizes)", "",
             "Each model carries its dimensions in the file (`XOP 64`, capability bit 8192 is advisory and not set by default, spec section 13.1 and 3.1.1). The receiver",
             "measures the geometry and draws the dimension lines, so the numbers cannot disagree with the picture. The GIF turns the",
             "model with its dimensions; the drawing view is the same model and the same annotations in an orthographic,",
             "drafting-style sheet (rendered at 2x). Byte counts are the whole `.sbrd` file, dimensions and parameter table included.",
             "Design sources and calculations are in [DIMENSIONS.md](" + img_prefix + "DIMENSIONS.md).", "",
             "| 3D, rotating | Drawing view |", "|---|---|"]
    for n, title in DIM_MODELS:
        a = (OUT / n / f"{n}.sbrd").stat().st_size
        d = (OUT / n / f"{n}_drawing.sbrd").stat().st_size
        lines.append(f"| ![{n}]({img_prefix}{n}/{n}.gif)<br>**{n}**: {title}. {a} B | "
                     f"![{n}_drawing]({img_prefix}{n}/{n}_drawing.png)<br>**{n}_drawing**: {d} B |")
    lines.append("")
    return "\n".join(lines)


SHOWCASE_START = "<!-- showcase:start (generated by samples/gallery/build.py) -->"
SHOWCASE_END = "<!-- showcase:end -->"
HERO_START = "<!-- hero:start (generated by samples/gallery/build.py) -->"
HERO_END = "<!-- hero:end -->"
CREDITS_START = "<!-- credits:start (from samples/gallery/CREDITS.md) -->"
CREDITS_END = "<!-- credits:end -->"


def update_top_readme(rows, blurbs):
    """Refresh the showcase block in the repository README.md (between the markers)."""
    path = ROOT / "README.md"
    text = path.read_text()
    body = media_showcase(rows, blurbs, "samples/gallery/",
                          names={"model_tree", "anim_radar", "model_yagi", "audio_jingle", "audio_cw"},
                          heading="###", columns=3)
    block = "\n".join([
        SHOWCASE_START, "## See it move, hear it", "",
        "GitHub cannot play video or audio from a repository, so the animations are GIFs and each audio picture links to an MP3.",
        "Every one is produced from a `.sbrd` file by the reference renderer and synthesizer. "
        "The whole set is in the [sample gallery](samples/gallery/README.md) and the [wiki](https://github.com/mattdrum/Scribe/wiki/Samples-Gallery).",
        "", body, SHOWCASE_END, ""])
    if SHOWCASE_START in text:
        head, rest = text.split(SHOWCASE_START, 1)
        tail = rest.split(SHOWCASE_END, 1)[1].lstrip("\n")
        text = head + block + "\n" + tail
    else:
        marker = "## Sizes (measured"
        text = text.replace(marker, block + "\n" + marker, 1)
    # hero image right under the title
    hero = hero_markdown("")
    if hero:
        hblock = HERO_START + "\n" + hero + HERO_END + "\n"
        if HERO_START in text:
            head, rest = text.split(HERO_START, 1)
            text = head + hblock + rest.split(HERO_END, 1)[1].lstrip("\n")
        else:
            text = text.replace("# SCRIBE\n\n", "# SCRIBE\n\n" + hblock + "\n", 1)
    # imagery credits
    credits = (OUT / "CREDITS.md").read_text().replace("(`scribe/tiles.py`)", "([`scribe/tiles.py`](scribe/scribe/tiles.py))")
    cblock = CREDITS_START + "\n" + credits.rstrip("\n") + "\n" + CREDITS_END + "\n"
    if CREDITS_START in text:
        head, rest = text.split(CREDITS_START, 1)
        text = head + cblock + rest.split(CREDITS_END, 1)[1].lstrip("\n")
    else:
        text = text.replace("## The mismatch policy", cblock + "\n## The mismatch policy", 1)
    path.write_text(text)


def write_readme(rows, blurbs):
    lines = [
        "# SCRIBE sample gallery",
        "",
        "Regenerated by `python samples/gallery/build.py`. Each directory holds the file-form",
        "`.sbrd`, the `.asm` listing, a PNG, and a short thumbnail. Animation samples also have",
        "a looping `.gif` (what the wiki and README show) and an `.mp4`. Audio samples also have a",
        "`.wav`, an `.mp3`, a piano-roll or waveform `_roll.png`, and a `.mid` when the clip has notes.",
        "GIFs need nothing beyond the renderer. MP3s need `ffmpeg` with libmp3lame.",
        "",
        "QSL cards use callsign **K2XYZ**, name **Michael**, Newington, Connecticut, grid **FN42**.",
        "Charts and the weather front are illustrations. The pie is drawn with `PIE` because",
        "the `CHART` opcode is line, bar or scatter. `winlink_fields` and `qsl_fields` are",
        "field-only messages; the PNG is what a receiver renders once it has cached the matching template.",
        "",
        media_showcase(rows, blurbs, "", heading="##"),
        dims_showcase("", "##"),
        "## All samples",
        "",
        "Byte sizes are the file-form `.sbrd`, the rendered PNG, and (when export succeeds) the",
        "same picture as SVG compressed with brotli at quality 11. SVG export is one frame and",
        "does not include audio.",
        "",
        "| Sample | .sbrd | PNG | SVG+brotli | Also | What it is |",
        "|---|---:|---:|---:|---|---|",
    ]
    for row in rows:
        svg = "—" if row["svg_brotli"] is None else str(row["svg_brotli"])
        also = _also_cell(row)
        thumb = f"![]({row['name']}/thumb.png)"
        lines.append(f"| {thumb} [{row['name']}]({row['name']}/{row['name']}.png) | {row['sbrd']} | {row['png']} | {svg} | {also} | {blurbs.get(row['name'], '')} |")
    lines.append("")
    lines.append(f"{len(rows)} samples. Byte counts are the `.sbrd` stream only. The map PNGs include receiver-side imagery that is not in those bytes, and the SVG+brotli column is the vectors alone.")
    lines.append("")
    lines.append((OUT / "CREDITS.md").read_text().rstrip("\n"))
    lines.append("")
    (OUT / "README.md").write_text("\n".join(lines))
    update_top_readme(rows, blurbs)


def row_from_disk(name):
    """A catalogue row for an already-built sample (sizes read from its files)."""
    f = OUT / name
    raw = (f / f"{name}.sbrd").read_bytes()
    extra = [e for e, fn in (("gif", f"{name}.gif"), ("mp4", f"{name}.mp4"), ("drawing", f"{name}_drawing.png"))
             if (f / fn).exists()]
    return {"name": name, "sbrd": len(raw), "png": (f / f"{name}.png").stat().st_size,
            "svg_brotli": _svg_brotli(decode(raw)), "extra": extra}


def rows_from_readme(refresh):
    """Rows as listed in the current gallery README, with `refresh` samples re-read from disk (ground plane
    goes after the yagi). Used to refresh the README without rebuilding every sample (and refetching map tiles)."""
    import re
    rows = []
    for line in (OUT / "README.md").read_text().splitlines():
        m = re.match(r"\| !\[\]\(([^/]+)/thumb\.png\) \[[^\]]+\]\([^)]*\) \| (\d+) \| (\d+) \| ([^|]*?) \| (.*?) \| (.*) \|$", line)
        if not m:
            continue
        name, sbrd, png, svg, also, _blurb = m.groups()
        row = {"name": name, "sbrd": int(sbrd), "png": int(png),
               "svg_brotli": None if svg.strip() == "—" else int(svg),
               "extra": [e for e in ("gif", "mp3", "mid", "mp4", "wav") if f"[{e}]" in also], "also_raw": also}
        rows.append(row)
    out = []
    for r in rows:
        out.append(row_from_disk(r["name"]) if r["name"] in refresh else r)
        if r["name"] == "model_yagi" and "model_ground_plane" in refresh:
            out.append(row_from_disk("model_ground_plane"))
    return out


def main():
    if "--readme" in sys.argv:
        names = set(a for a in sys.argv[1:] if not a.startswith("--"))
        blurbs = {n: b for n, _f, _k, b in CATALOG}
        blurbs.update({"qsl_template": "Cached QSL template (T chunk)", "qsl_fields": "Field-only QSL, 6 values",
                       "winlink_template": "Cached Winlink-style ICS-213 template",
                       "winlink_fields": "Field-only form message"})
        write_readme(rows_from_readme(names), blurbs)
        return
    only = set(sys.argv[1:])
    rows = []
    blurbs = {n: b for n, _f, _k, b in CATALOG}
    blurbs["qsl_template"] = "Cached QSL template (T chunk)"
    blurbs["qsl_fields"] = "Field-only QSL, 6 values"
    blurbs["winlink_template"] = "Cached Winlink-style ICS-213 template"
    blurbs["winlink_fields"] = "Field-only form message"
    if not only or {"qsl_template", "qsl_fields", "winlink_template", "winlink_fields"} & only:
        print("templates", flush=True)
        rows.extend(build_templates())
    for name, factory, kind, _blurb in CATALOG:
        if only and name not in only:
            continue
        print(name, flush=True)
        rows.append(build_one(name, factory, kind))
    if not only or "hero" in only:
        info = build_hero()
        print(f"hero {info}", flush=True)
    if not only:
        write_readme(rows, blurbs)
    print(f"wrote {len(rows)} samples", flush=True)


if __name__ == "__main__":
    main()
