"""Phase-2 samples: 3D animations, typed records, maps, orbit, QR/links, charts,
schematic, multipage, extension handling and the 'features' sheet."""
from __future__ import annotations
import datetime as dt
import io
import math
import random

from scribe.builder import Builder
from scribe.stdlib import STDLIB_IDS as SYM, SCHEM_IDS as SCH
from scribe import records as RC
from scribe.format import Chunk
import samples_gen as S

ISS_TLE = ("ISS (ZARYA)",
           "1 25544U 98067A   26335.51782528  .00016717  00000+0  30270-3 0  9993",
           "2 25544  51.6416 247.4627 0006703 130.5360 325.0288 15.50377579487612")


def _fix_tle(l):
    return l[:68] + str(RC._cks(l))


TLE = (ISS_TLE[0], _fix_tle(ISS_TLE[1]), _fix_tle(ISS_TLE[2]))
EPOCH_MIN = int(dt.datetime(2026, 12, 1, 12, 0, tzinfo=dt.timezone.utc).timestamp() // 60)
QTH = (42.3601, -71.0589)       # Boston


# ===================================================================== 3D
def star_poly(r1, r2, n=5):
    return [((r1 if i % 2 == 0 else r2) * math.sin(math.pi * i / n),
             (r1 if i % 2 == 0 else r2) * math.cos(math.pi * i / n)) for i in range(2 * n)]


def tree3d(audio=True):
    b = Builder(320, 256)
    sky = b.lingrad(0, 0, 0, 256, [(0, "#050a30"), (1, "#283c86")])
    b.rect(0, 0, 320, 256, fill=sky, stroke=None)
    r = random.Random(5)
    for _ in range(18):
        b.circle(r.randint(4, 316), r.randint(4, 150), 1, fill="#dfe7ff", stroke=None)
    b.ellipse(160, 236, 170, 30, fill="#f4f8ff", stroke=None)
    b.text(160, 26, "MERRY XMAS", size=18, align="c-mid", font=1, tcolor="#ffd166", width=3)
    # --- model (y up, units ~ 1/100 of the tree height)
    b.lathe(10, [(0, 0), (7, 0), (7, 16), (0, 16)], 10, "#6b3e1d")
    for mid, (r0, y0, y1), col in zip((11, 12, 13), ((46, 12, 60), (36, 42, 86), (25, 70, 110)),
                                      ("#1f6b3a", "#26804a", "#2f9a58")):
        b.lathe(mid, [(0, y0), (r0, y0), (0, y1)], 16, col)
    b.extrude(14, star_poly(11, 4.5), 4, "#ffd60a")
    b.lathe(20, [(0, -4), (3, -3), (4, 0), (3, 3), (0, 4)], 8, "#e63946")     # ornament ball
    b.place(1, 10); b.place(1, 11); b.place(1, 12); b.place(1, 13)
    b.place(1, 14, pos=(0, 116, 0))
    for k, (rad, y, col, cnt, off) in enumerate(((40, 20, "#e63946", 7, 0), (30, 50, "#ffd166", 6, 25),
                                                  (20, 78, "#4cc9f0", 5, 10), (39, 25, "#f72585", 5, 40))):
        b.place(30 + k, 20, pos=(rad, y, 0), rot_deg=(0, off, 0), paint=col)
        b.repeat3(1, 30 + k, cnt, rot_deg=(0, 360 / cnt, 0))
    b.camera(0, 12, 420)
    b.light(-40, 30, 0.35)
    with b.obj(1, (160, 220)):
        b.draw3d(1, 160, 222, 1.65)
    b.track(1, "ry", [(0.5, 0), (6.5, 360)], "linear", cycle=True)
    b.text(160, 250, "DE K2XYZ  73", size=8, align="c", tcolor="#9fb3ff", width=1)
    b.timeline(20.5, fps=20)
    if audio:
        S.jingle(b.audio(), (1, "ry", 0), patterns=True)
    return b


def tower3d():
    b = Builder(320, 256)
    sky = b.lingrad(0, 0, 0, 256, [(0, "#8ecae6"), (1, "#e0f2fe")])
    b.rect(0, 0, 320, 256, fill=sky, stroke=None)
    b.rect(0, 226, 320, 30, fill="#9bc27a", stroke=None)
    R = 9
    legs = [(R * math.cos(a), R * math.sin(a)) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]
    sec = [[(x, 0, z), (x, 20, z)] for x, z in legs]
    for i in range(3):
        (x0, z0), (x1, z1) = legs[i], legs[(i + 1) % 3]
        sec.append([(x0, 0, z0), (x1, 10, z1), (x0, 20, z0)])
    b.wire(40, sec, "#6c757d", 1)                        # one lattice section
    b.repeat3(41, 40, 8, step=(0, 20, 0))               # 8 sections = 160
    b.lathe(42, [(2, 158), (2, 196)], 6, "#495057")      # mast
    b.extrude(43, [(-6, 150), (6, 150), (6, 160), (-6, 160)], 12, "#343a40")   # rotator
    yag = [[(-42, 0, 0), (42, 0, 0)]]
    for x, L in ((-38, 56), (-20, 52), (0, 47), (18, 45), (36, 43)):
        yag.append([(x, 0, -L / 2), (x, 0, L / 2)])
    b.wire(44, yag, "#212529", 1.5)
    b.wire(45, [[(0, 120, 0), (90 * math.cos(a), 0, 90 * math.sin(a))] for a in (0.5, 2.6, 4.7)],
           "#adb5bd", 0.5)                               # guys
    b.extrude(46, [(-16, 0), (16, 0), (16, -4), (-16, -4)], 32, "#ced4da")      # concrete pad
    for c in (41, 42, 43, 45, 46):
        b.place(50, c)
    b.place(50, 44, pos=(0, 190, 0), anim_obj=2)        # yagi turns with obj 2's ry track
    b.camera(0, 14, 520)
    b.light(-30, 40, 0.35)
    with b.obj(1, (160, 128)):
        b.draw3d(50, 160, 228, 1.0, edges=True)
    b.track(1, "ry", [(0, 0), (12, 360)], "linear", cycle=True)
    b.track(2, "ry", [(0, 0), (2, 90), (5, -60), (8, 0)], "smooth", cycle=True)
    b.text(12, 20, "K2XYZ  Rohn-25 + 5-el 20m yagi", size=9, tcolor="#1d3557", width=1)
    b.timeline(12, fps=20)
    return b


# ===================================================================== records / geo
def station_records(b):
    """Adds one of every record type to the builder (r chunk)."""
    b.record("META", RC.kv(RC.META, TITLE="K2XYZ station pack", AUTHOR="K2XYZ", CREATED=EPOCH_MIN,
                           LICENSE="CC0", SOFTWARE="scribe 0.2"))
    b.record("GEO", 1, RC.e5(QTH[0]), RC.e5(QTH[1]), RC.kv(RC.GEOX, NAME="Home QTH", ALT=12))
    b.record("GRID", *RC.grid_pack("FN42li"))
    b.record("VCARD", RC.kv(RC.VCARD, FN="Op A", CALL="K2XYZ", EMAIL="demo-operator@example.org",
                            GRID=RC.grid_int("FN42li"), NOTE="EE, SDR, SCRIBE"))
    b.record("APRS", RC.e5(QTH[0]), RC.e5(QTH[1]), ord("/"), ord("_"),
             RC.kv(RC.APRSX, WIND_DIR=220, WIND=4, GUST=5, TEMP=41, RAIN_1H=0, RAIN_24H=12, RAIN_MID=8,
                   HUM=63, BARO=10132))
    b.record("QSO", RC.kv(RC.QSO, CALL="W1AW", QSO_DATE=(dt.date(2026, 12, 1) - dt.date(1970, 1, 1)).days,
                          TIME_ON=15 * 60 + 15, FREQ=14074000, MODE=RC.MODES.index("FT8"), RST_SENT="-08",
                          RST_RCVD="-12", GRIDSQUARE=RC.grid_int("FN31pr"), TX_PWR=50))
    b.record("SCHED", 1, EPOCH_MIN, [
        RC.kv(RC.SCHED, START=0, DUR=60, FREQ=3940000, MODE=RC.MODES.index("LSB"), LABEL="ARES net", EVERY=7 * 1440),
        RC.kv(RC.SCHED, START=150, DUR=30, FREQ=146520000, MODE=RC.MODES.index("FM"), LABEL="Simplex check"),
        RC.kv(RC.SCHED, START=1440, DUR=120, FREQ=14100000, MODE=RC.MODES.index("SCRIBE"), LABEL="SCRIBE test")])
    swr = [round(100 * (1 + 0.6 * abs(f - 14.15) / 0.2 + 0.4 * ((f - 14.15) / 0.2) ** 2)) for f in
           [14.0 + 0.02 * i for i in range(18)]]
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="SWR 20 m", XLABEL="14.00 - 14.35 MHz", YEXP=-2, X0=14000, DX=20),
             [("yagi", swr), ("dipole", [round(v * 1.15 + 15) for v in swr])])
    b.record(*RC.tle_pack(*TLE))


def map_overlay():
    """Offline map reference: OSM tile frame (placeholders when no tile cache) + vector overlay in lat/lon."""
    b = Builder(320, 256, bg="white")
    b.mapview(8, 22, 304, 226, 42.372, -71.075, 42.346, -71.034, proj="mercator", basemap="osm")
    route = [(42.3601, -71.0589), (42.3588, -71.0566), (42.3570, -71.0538), (42.3553, -71.0507),
             (42.3530, -71.0478), (42.3512, -71.0445)]
    b.geopath(route, q=3, stroke="#d62828", width=2)
    area = [(42.3665, -71.0640), (42.3680, -71.0560), (42.3625, -71.0545), (42.3610, -71.0630)]
    b.geopath(area, q=3, closed=True, filled=True, stroke="#1d3557", width=1, fill="#1d355740")
    b.geomark(42.3601, -71.0589, "NCS / EOC", sym=0, size=8, tcolor="#111111", stroke="#d62828")
    b.geomark(42.3512, -71.0445, "Shelter 3", sym=0)
    b.geomark(42.3650, -71.0590, "Staging", sym=0)
    b.text(8, 14, "Field route - map frame: OSM z16 (receiver tiles), overlay: SCRIBE lat/lon", size=8, width=1)
    return b


def orbit_page():
    b = Builder(320, 192, bg="white")
    b.record(*RC.tle_pack(*TLE))
    b.mapview(6, 18, 308, 154, 76, -80, -60, 140, basemap="land", graticule=True)
    b.groundtrack(25544, EPOCH_MIN, 140, 60, stroke="#d62828", width=1.5, size=8, tcolor="#d62828")
    b.geomark(*QTH, "K2XYZ", size=7, tcolor="#1d3557", stroke="#1d3557")
    b.text(6, 12, "ISS ground track, 140 min from 2026-12-01 12:00Z (SGP4 at receiver)", size=8, width=1)
    b.text(6, 186, "elements: illustrative ISS-like TLE", size=6, tcolor="#666666", width=1)
    return b


def chart_page():
    b = Builder(320, 200, bg="white")
    station_records(b)
    b.chart(36, 26, 270, 140, 1, "line", size=8)
    return b


def qr_card():
    b = Builder(320, 200, bg="white")
    b.record("VCARD", RC.kv(RC.VCARD, FN="Op A", CALL="K2XYZ", URL="https://example.org/station/K2XYZ"))
    b.rect(4, 4, 312, 192, r=8, fill="#f1faee", stroke="#1d3557", width=1.5)
    b.text(20, 46, "K2XYZ", size=30, font=1, tcolor="#1d3557", width=3)
    b.text(20, 70, "Op A - Demo Cay FN42li", size=10, width=1)
    b.text(20, 92, "Scan or click for QRZ page", size=8, tcolor="#457b9d", width=1)
    b.qr(214, 78, 3, "https://example.org/station/K2XYZ", ecc="M", fill="#1d3557")
    b.link(214, 78, 75, 75, "https://example.org/station/K2XYZ")
    b.link(20, 80, 150, 16, "https://example.org/station/K2XYZ")
    return b


# ===================================================================== features sheet
def features():
    b = Builder(480, 360, bg="white")
    b.layer_def(0, "drawing")
    b.layer_def(3, "construction grid", hidden=True)
    hat = b.pal.hatch("/", 6, 0.6, "#457b9d")
    hatx = b.pal.hatch("x", 8, 0.5, "#e63946", "#fff1f2")
    dots = b.pal.hatch(".", 5, 1.2, "#2a9d8f")
    from scribe.builder import _Sub
    tile = _Sub(b)
    tile.rect(0, 0, 6, 6, fill="#ffe8a3", stroke=None); tile.circle(6, 6, 2, fill="#e76f51", stroke=None)
    tpat = b.pal.pattern(12, 12, tile.cur.ops)
    T = lambda x, y, s: b.text(x, y, s, size=8, width=1, tcolor="#333333", font=0, align="l")
    # 1 hatch / pattern fills
    T(10, 14, "hatch / pattern fills")
    for i, p in enumerate((hat, hatx, dots, tpat)):
        b.rect(10 + i * 38, 20, 32, 32, fill=p, stroke="#222222", width=1)
    # 2 clipping
    T(170, 14, "clip (circle clips stripes)")
    with b.group():
        ring = [(225 + 20 * math.cos(a * math.pi / 4), 38 + 20 * math.sin(a * math.pi / 4)) for a in range(8)]
        b.path(*ring[0]).move(*ring[0]).catmull(ring[1:], closed=True).clip()
        for i in range(8):
            b.rect(190 + i * 9, 18, 5, 40, fill="#f4a261" if i % 2 else "#264653", stroke=None)
    # 3 dashes + markers
    T(330, 14, "dashes, arrow markers")
    b.markers("none", "arrow", 8)
    b.style(stroke="#1d3557", width=1.5, dash=(6, 3), fill=None)
    b.line(330, 30, 460, 30)
    b.markers("dot", "open", 8)
    b.style(dash=(2, 2))
    b.path(330, 52).move(330, 52).quad((395, 30), (460, 52)).end(False, True)
    b.markers("bar", "diamond", 8)
    b.style(dash=())
    b.line(330, 64, 460, 64)
    b.markers(0, 0, 0)
    # 4 text on path
    T(10, 90, "text on path")
    b.style(stroke="#bbbbbb", width=0.5, dash=(2, 2), fill=None)
    b.path(20, 150).move(20, 150).cubic((60, 90), (120, 170), (160, 110)).end(False, True)
    b.style(dash=())
    b.path(20, 150, size=9, tcolor="#9d0208", width=1.2).move(20, 150).cubic((60, 90), (120, 170), (160, 110))\
        .text("CQ CQ de K2XYZ", "mid", -2)
    # 5 repeat / instancing (dial ticks + fence)
    T(170, 90, "REPEAT (instancing)")
    with b.group(translate=(225, 135)):
        b.style(stroke="#222222", width=1)
        with b.repeat(36, 0, 0, 10):
            b.line(0, -38, 0, -32)
        with b.repeat(12, 0, 0, 30):
            b.line(0, -38, 0, -28, width=2)
        b.line(0, 0, 22, -22, width=1.5)
    with b.repeat(9, 12, 0):
        b.rect(330, 120, 4, 30, fill="#bc6c25", stroke=None)
    b.rect(326, 126, 110, 3, fill="#bc6c25", stroke=None)
    b.rect(326, 140, 110, 3, fill="#bc6c25", stroke=None)
    T(330, 90, "opacity")
    for i, a in enumerate((1.0, 0.6, 0.3)):
        with b.group(alpha=round(a * 255)):
            b.circle(350 + i * 26, 108, 13, fill="#7209b7", stroke=None)
    # 6 unicode text
    T(10, 190, "Unicode: Hershey, else receiver font")
    b.text(10, 210, "Hershey: 73 de K2XYZ", size=12, width=1, tcolor="#000000")
    b.text(10, 230, "Grüße · Привет · こんにちは · 73!", size=12, width=1, tcolor="#000000")
    b.style(font=0)
    # 7 raster escape hatch
    T(340, 190, "raster blob (AVIF 40x30)")
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (40, 30), "#87ceeb")
    d = ImageDraw.Draw(im)
    d.ellipse((24, 3, 34, 13), fill="#ffd166"); d.polygon([(0, 30), (14, 12), (26, 30)], fill="#2d6a4f")
    d.polygon([(14, 30), (30, 16), (40, 30)], fill="#40916c")
    buf = io.BytesIO(); im.save(buf, "AVIF", quality=45)
    b.image(350, 196, 80, 60, buf.getvalue(), "avif")
    # 8 schematic symbols
    T(10, 260, "schematic library (ids 256+)")
    b.style(stroke="#000000", width=1, fill=None)
    for i, name in enumerate(("resistor", "capacitor", "inductor", "diode", "led", "npn", "ground", "antenna",
                              "battery", "switch", "opamp", "crystal")):
        x = 22 + (i % 12) * 38
        b.use(SCH[name], x, 300, 0.5)
        b.text(x, 330, name[:7], size=5, align="c", width=0.5, tcolor="#555555")
    # hidden construction layer (pass 3): not drawn unless show_hidden
    with b.layer(3):
        b.style(stroke="#ff00ff", width=0.5)
        with b.repeat(12, 40, 0):
            b.line(0, 0, 0, 360)
    # extension ops: one ignorable (drawn fine), none must-understand here
    b.xop(77, b"editor-hint:snap=4")
    return b


def schematic():
    b = Builder(360, 200, bg="white")
    b.style(stroke="#000000", width=1, fill=None)
    U = lambda n, x, y, s=1.0: b.use(SCH[n], x, y, s)
    b.text(10, 16, "Simple 1-transistor 20 m RF preamp (illustrative)", size=9, width=1)
    U("antenna", 30, 72)
    b.polyline([(30, 104), (30, 120), (50, 120)])
    U("capacitor", 82, 120)                      # input coupling  (pins 50..114)
    b.line(114, 120, 150, 120)
    with b.group(translate=(150, 80), rotate=90):
        U("resistor", 0, 0)                      # bias R from rail (y 48) to base (y 112)
    b.line(150, 48, 150, 40)
    U("npn", 182, 120)                           # base pin at 150,120
    b.line(198, 88, 198, 70)
    with b.group(translate=(198, 56), rotate=90):
        U("inductor", 0, 0, 0.45)                # collector load
    b.line(198, 42, 198, 40)
    b.line(198, 152, 198, 166)
    U("ground", 198, 182)
    b.line(198, 80, 208, 80)
    U("capacitor", 240, 80)                      # C2 pins 208..272
    b.line(272, 80, 276, 80)
    U("coax", 292, 80, 0.5)
    with b.group(translate=(330, 72), rotate=90):
        U("battery", 0, 0)                       # pins at y 40 and 104
    U("ground", 330, 120)
    b.line(150, 40, 330, 40)
    b.style(fill="#000000")
    for x, y in ((150, 120), (198, 80), (150, 40), (198, 40)):
        b.circle(x, y, 2)
    b.style(fill=None)
    for x, y, t in ((66, 145, "C1 100p"), (112, 82, "R1 47k"), (210, 60, "L1 1uH"), (222, 104, "C2 100p"),
                    (338, 96, "+9V"), (212, 142, "Q1 2N3904"), (276, 66, "RF out")):
        b.text(x, y, t, size=7, width=0.8)
    return b


def multipage():
    b = Builder(320, 200, bg="white")
    pages = ["Net report", "Map", "Contacts"]

    def nav(cur):
        for i, t in enumerate(pages):
            x = 10 + i * 100
            b.rect(x, 172, 92, 20, r=4, fill="#1d3557" if i == cur else "#a8dadc", stroke=None)
            b.text(x + 46, 186, t, size=8, align="c", width=1, tcolor="#ffffff" if i == cur else "#1d3557")
            if i != cur:
                b.link(x, 172, 92, 20, i, action="page")
    b.text(10, 24, "ARES net report - page 1/3", size=12, width=1.5)
    b.table(10, 36, [100, 60, 140], 18, [["Station", "Time", "Status"], ["K2XYZ", "1500", "NCS"],
                                          ["W1AW", "1502", "Shelter 3 OK"], ["WA4XAB", "1504", "Fuel request"]],
            size=8, fill="#dfe7fd", stroke="#555555", width=0.5)
    nav(0)
    b.new_page(pages[1])
    b.mapview(10, 10, 300, 150, 42.6, -71.6, 42.1, -70.6, basemap="osm")
    b.geomark(*QTH, "EOC", size=8)
    nav(1)
    b.new_page(pages[2])
    b.text(10, 24, "Contacts", size=12, width=1.5)
    for i, (c, u) in enumerate((("K2XYZ", "https://example.org/station/K2XYZ"), ("W1AW", "https://qrz.com/db/W1AW"))):
        b.text(20, 50 + i * 20, c + "  (QRZ)", size=10, width=1, tcolor="#1d4ed8")
        b.link(20, 38 + i * 20, 120, 16, u)
    nav(2)
    return b


def ext_demo():
    """Shows forward-compatibility: an ignorable ext op, a must-understand ext op and
    an unknown critical chunk type. The picture still renders and is flagged."""
    b = Builder(240, 120, bg="#f8f9fa")
    b.text(10, 40, "Known content renders normally", size=9, width=1)
    b.xop(900, b"\x01\x02")
    b.xopm = None
    b.cur.add("XOPM", 901, b"future-gradient-mesh")
    b.circle(200, 80, 20, fill="#2a9d8f", stroke=None)
    doc = b.build()
    doc.append(Chunk("Q", data=b"\x00future critical chunk"))
    doc.append(Chunk("q", data=b"future ancillary chunk"))
    return doc


PHASE2 = {"tree3d": tree3d, "tower3d": tower3d, "map_overlay": map_overlay, "orbit": orbit_page,
          "chart": chart_page, "qr_card": qr_card, "features": features, "schematic": schematic,
          "multipage": multipage}
