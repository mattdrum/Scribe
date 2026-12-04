"""Starter-pack QSL templates (SPEC section 31).

A *template* is data: a layout tree of blocks (``blocks.py``) with named slots (call, name, QTH, grid, date, UTC, band, mode,
RST, park ref ...). A *theme* (``themes.py``) is a separate layer: any template with any theme. The reference code fills it:

    from scribe import templates
    templates.list()                                         # the palette
    doc = templates.fill("classic-l", theme="nautical", call="K4XYZ", name="Alex", qth="Riverbend, TN", grid="EM86qe",
                         their_call="W1AW", their_grid="FN31pr", date="2026-12-02", utc="1432", band="20 m", mode="FT8",
                         rst_s="-06", equip=[...])           # a plain filled-in message: any receiver draws it
    ref = templates.fill_ref("classic-l", theme="nautical", ...)   # by reference: only the slot values travel (ext 67)

``fill`` output is ordinary SCRIBE (no capability beyond text). ``fill_ref`` output relies on the receiver having the
starter pack and shows a plain-list fallback otherwise.
"""
from __future__ import annotations

import json
import re

from . import blocks as BL
from . import slots as SL
from . import themes as TH
from . import tplref as TR
from .format import Chunk, Doc

PACK_ID = 1
PACK_VERSION = 1
L, P = (640, 408), (408, 640)


# ------------------------------------------------------------------ layout tree
def B(_n, /, **p):
    return {"b": _n, "p": p}


def Rw(*items, gap=6):
    return {"row": [[s, n] for s, n in items], "gap": gap}


def Cl(*items, gap=6):
    return {"col": [[s, n] for s, n in items], "gap": gap}


def _sizes(items, total, gap):
    fixed = sum(s for s, _ in items if isinstance(s, (int, float)) and not isinstance(s, bool) and not isinstance(s, str))
    frs = [(float(s[:-2]) if isinstance(s, str) else None) for s, _ in items]
    avail = total - gap * (len(items) - 1) - fixed
    tf = sum(f for f in frs if f)
    out = []
    for (s, _n), f in zip(items, frs):
        out.append(avail * f / tf if f else float(s))
    if min(out) < 8:
        raise ValueError(f"layout does not fit: sizes {[round(v) for v in out]} in {round(total)} px")
    return out


def lay(cx, node, rect):
    x, y, w, h = rect
    if "b" in node:
        cx.place(node["b"], (x, y, w, h), **node["p"])
        return
    horiz = "row" in node
    items = node["row" if horiz else "col"]
    gap = node["gap"]
    sizes = _sizes(items, w if horiz else h, gap)
    pos = x if horiz else y
    for (s, n), sz in zip(items, sizes):
        lay(cx, n, (pos, y, sz, h) if horiz else (x, pos, w, sz))
        pos += sz + gap


class _Rec:
    def __init__(self, body):
        self.body, self.boxes = body, []

    def place(self, _n, rect, /, **p):
        self.boxes.append({"block": _n, "params": p, "rect": [round(v, 1) for v in rect]})


def boxes(t):
    """The layout resolved to absolute rectangles: [{block, params, rect: [x, y, w, h]}] in card pixels, the order they are
    drawn in. What an editor shows as the template's drop zones."""
    W, H = t["size"]
    rec = _Rec((24, 22, W - 48, H - 22 - 32))
    lay(rec, t["layout"], rec.body)
    return rec.boxes


def _walk(node, out):
    if "b" in node:
        out.append(node)
    else:
        for _s, n in node["row" if "row" in node else "col"]:
            _walk(n, out)
    return out


# ------------------------------------------------------------------ the catalogue
RH = 20     # QSO table row height


def tab(rows):
    return RH * (rows + 1)


def _classic_l(rows=1, mapped=True):
    mid = Rw(("5fr", B("map_pin")), ("3fr", Cl(("1fr", B("to_radio")), (50, B("signal_report"))))) if mapped else \
        Rw(("1fr", B("to_radio")), (180, B("signal_report")), (72, B("badge", kind="dx")))
    return Cl((60, B("header")), ("1fr", mid), (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (54, Rw(("5fr", B("equip_block")), ("4fr", B("greeting")), (54, B("qr")))))


def _classic_p(rows=1):
    return Cl((84, B("header", variant="center")), ("1fr", B("map_pin")),
              (66, Rw(("1fr", B("to_radio")), ("1fr", B("signal_report")))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (78, B("equip_block", lines=4)), (44, B("greeting")),
              (60, Rw(("1fr", B("station_info")), (60, B("qr")))))


def _minimal_l():
    return Cl((78, B("header", variant="center")), (10, B("separator", style="line")),
              ("1fr", Rw(("1fr", B("to_radio")), (200, B("signal_report")))),
              (tab(1), B("qso_table", rows=1, src="slot")), (44, B("greeting")))


def _minimal_p():
    return Cl((90, B("header", variant="center")), (10, B("separator", style="dots")),
              (70, B("to_radio")), (56, B("signal_report")), ("1fr", B("greeting")),
              (tab(1), B("qso_table", rows=1, src="slot")), (30, B("text_line", fmt="{qth}{? - {grid}?}", align="c", size=10)))


def _contest_l(rows=6):
    return Cl((52, B("header")), (24, B("banner", text="{contest|CONTEST QSO LOG}")),
              (46, Rw(("1fr", B("kv", label="OUR EXCHANGE", fmt="{exch_s}")), ("1fr", B("kv", label="SCORE", fmt="{score}")),
                      ("1fr", B("kv", label="DATE", fmt="{date}")), (46, B("icon", name="trophy")))),
              (tab(rows), B("qso_table", rows=rows, src="list")),
              ("1fr", Rw(("4fr", B("equip_block")), ("3fr", B("greeting")), (50, B("qr")))))


def _contest_p(rows=7):
    return Cl((70, B("header", variant="center")), (24, B("banner", text="{contest|CONTEST QSO LOG}")),
              (42, Rw(("1fr", B("kv", label="OUR EXCHANGE", fmt="{exch_s}")), ("1fr", B("kv", label="SCORE", fmt="{score}")))),
              (tab(rows), B("qso_table", rows=rows, src="list")),
              ("1fr", B("equip_block")), (40, B("greeting")))


def _pota_l(rows=1):
    return Cl((56, B("header")), (22, B("banner", text="POTA ACTIVATION")),
              ("1fr", Rw((86, B("badge", kind="pota")), ("4fr", B("map_pin")),
                         ("3fr", Cl(("1fr", B("to_radio")), (50, B("signal_report")))))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (50, Rw(("4fr", B("equip_block")), ("4fr", Cl((18, B("text_line", fmt="{venue}", style="head", size=10, color="accent")),
                                                          ("1fr", B("greeting")))), (50, B("qr")))))


def _pota_p(rows=1):
    return Cl((78, B("header", variant="center")), (22, B("banner", text="POTA ACTIVATION")),
              (96, Rw((76, B("badge", kind="pota")), ("1fr", Cl((20, B("text_line", fmt="{venue}", style="head", size=11, color="accent")),
                                                                ("1fr", B("to_radio")))))),
              ("1fr", B("map_pin")), (50, B("signal_report")),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (66, B("equip_block")), (36, B("greeting")))


def _sota_l(rows=1):
    return Cl((56, B("header")), (22, B("banner", text="SUMMITS ON THE AIR")),
              ("1fr", Rw((86, B("badge", kind="sota")),
                         ("3fr", Cl((38, Rw(("1fr", B("kv", label="ELEVATION", fmt="{elev_m} m")),
                                          ("1fr", B("kv", label="POINTS", fmt="{sota_pts} pts")))),
                                    ("1fr", B("map_pin")))),
                         ("3fr", Cl(("1fr", B("to_radio")), (50, B("signal_report")))))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (50, Rw(("4fr", B("equip_block")), ("4fr", B("greeting")), (50, B("qr")))))


def _sota_p(rows=1):
    return Cl((78, B("header", variant="center")), (22, B("banner", text="SUMMITS ON THE AIR")),
              (86, Rw((70, B("badge", kind="sota")), ("1fr", Cl((38, Rw(("1fr", B("kv", label="ELEVATION", fmt="{elev_m} m")),
                                                                         ("1fr", B("kv", label="POINTS", fmt="{sota_pts} pts")))),
                                                                ("1fr", B("signal_report")))))),
              ("1fr", B("map_pin")), (60, B("to_radio")),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (62, B("equip_block")), (34, B("greeting")))


def _dx_l(rows=1):
    return Cl((56, B("header")), (22, B("banner", text="DX CONFIRMATION")),
              ("1fr", Rw(("5fr", B("map_pin")),
                         ("3fr", Cl(("1fr", B("to_radio")), (32, Rw(("1fr", B("kv", label="COUNTRY", fmt="{dxcc}")),
                                                                  ("1fr", B("kv", label="IOTA", fmt="{iota_ref}")))),
                                    (46, B("signal_report")))))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (40, Rw(("1fr", B("text_line", fmt="{qsl_req}{? via {qsl_via}?}", style="head", size=12, color="accent")),
                      ("1fr", B("greeting")), (40, B("qr")))))


def _dx_p(rows=1):
    return Cl((78, B("header", variant="center")), (22, B("banner", text="DX CONFIRMATION")),
              ("1fr", B("map_pin")), (62, Rw(("1fr", B("to_radio")), ("1fr", B("signal_report")))),
              (34, Rw(("1fr", B("kv", label="COUNTRY", fmt="{dxcc}")), ("1fr", B("kv", label="IOTA", fmt="{iota_ref}")))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (30, B("text_line", fmt="{qsl_req}{? via {qsl_via}?}", style="head", size=12, color="accent", align="c")),
              (40, B("greeting")))


def _sat_l(rows=1):
    return Cl((56, B("header")), (22, B("banner", text="{satellite|SATELLITE} SATELLITE QSO")),
              ("1fr", Rw((110, B("icon", name="satellite")),
                         ("3fr", Cl((36, Rw(("1fr", B("kv", label="SAT MODE", fmt="{sat_mode}")), ("1fr", B("kv", label="MAX EL", fmt="{max_el} deg")),
                                           ("1fr", B("kv", label="PASS UTC", fmt="{pass_utc}")))),
                                    (36, Rw(("1fr", B("kv", label="UPLINK MHz", fmt="{uplink}")), ("1fr", B("kv", label="DOWNLINK MHz", fmt="{downlink}")))),
                                    ("1fr", B("signal_report")))),
                         ("2fr", B("to_radio")))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              (54, Rw(("4fr", B("equip_block")), ("4fr", B("greeting")), (54, B("qr")))))


def _sat_p(rows=1):
    return Cl((78, B("header", variant="center")), (22, B("banner", text="{satellite|SATELLITE} SATELLITE QSO")),
              (96, B("icon", name="satellite")),
              (38, Rw(("1fr", B("kv", label="SAT MODE", fmt="{sat_mode}")), ("1fr", B("kv", label="MAX EL", fmt="{max_el} deg")),
                      ("1fr", B("kv", label="PASS UTC", fmt="{pass_utc}")))),
              (38, Rw(("1fr", B("kv", label="UPLINK MHz", fmt="{uplink}")), ("1fr", B("kv", label="DOWNLINK MHz", fmt="{downlink}")))),
              (64, Rw(("1fr", B("to_radio")), ("1fr", B("signal_report")))),
              (tab(rows), B("qso_table", rows=rows, src="slot" if rows == 1 else "list")),
              ("1fr", B("equip_block")), (36, B("greeting")))


def _holiday_l():
    return Cl((70, B("header", variant="center")), (14, B("separator", style="stars")),
              ("1fr", Rw((70, B("icon", name="snowflake")), ("1fr", Cl((30, B("greeting", size=30, fmt="{greeting|Season's Greetings}")),
                                                                      (22, B("text_line", fmt="{year}", style="head", size=16, align="c", color="accent")),
                                                                      ("1fr", B("text_line", fmt="{message|Thanks for a great year on the air}",
                                                                                style="body", size=12, align="c")))),
                         (70, B("icon", name="gift")))),
              (14, B("separator", style="diamonds")),
              (30, Rw(("1fr", B("text_line", fmt="{name}{? - {qth}?}", style="head", size=11, align="c")), (30, B("icon", name="heart")))))


def _holiday_p():
    return Cl((80, B("header", variant="center")), (14, B("separator", style="stars")),
              (60, B("icon", name="snowflake")), (46, B("greeting", size=32, fmt="{greeting|Season's Greetings}")),
              (26, B("text_line", fmt="{year}", style="head", size=18, align="c", color="accent")),
              ("1fr", B("text_line", fmt="{message|Thanks for a great year on the air}", style="body", size=12, align="c")),
              (60, B("icon", name="gift")), (14, B("separator", style="diamonds")),
              (40, B("text_line", fmt="{name}{? - {qth}?}", style="head", size=12, align="c")))


def _swl_l(rows=1):
    cols = [("heard", "STATION HEARD", .26), ("date", "DATE", .18), ("utc", "UTC", .1), ("freq", "MHz", .14),
            ("mode", "MODE", .14), ("rst", "SINPO / RST", .18)]
    return Cl((56, B("header")), (22, B("banner", text="RECEPTION REPORT (SWL)")),
              ("1fr", Rw((90, B("icon", name="headphones")), ("3fr", B("to_radio", label="STATION HEARD", slot="heard", maxchars=14)),
                         ("2fr", B("signal_report", single=True, label_s="HEARD")))),
              (tab(rows), B("qso_table", rows=rows, src="slot", cols=cols)),
              (54, Rw(("4fr", B("equip_block", title="RECEIVER")), ("4fr", Cl((20, B("text_line", fmt="{qsl_req}", style="head", size=12, color="accent", align="c")),
                                                                                ("1fr", B("greeting")))), (54, B("qr")))))


def _swl_p(rows=1):
    cols = [("heard", "STATION HEARD", .30), ("utc", "UTC", .12), ("freq", "MHz", .16), ("mode", "MODE", .18), ("rst", "RST", .12)]
    return Cl((78, B("header", variant="center")), (22, B("banner", text="RECEPTION REPORT (SWL)")),
              (90, B("icon", name="headphones")), (70, B("to_radio", label="STATION HEARD", slot="heard", maxchars=14)),
              (52, Rw(("1fr", B("kv", label="DATE", fmt="{date}")), ("1fr", B("signal_report", single=True, label_s="HEARD")))),
              (tab(rows), B("qso_table", rows=rows, src="slot", cols=cols)),
              ("1fr", B("equip_block", title="RECEIVER")), (28, B("text_line", fmt="{qsl_req}", style="head", size=12, color="accent", align="c")),
              (36, B("greeting")))


def _ft8_l(rows=5):
    cols = [("call", "TO RADIO", .26), ("utc", "UTC", .13), ("band", "BAND", .15), ("mode", "MODE", .15), ("rst", "SNR dB", .15)]
    return Cl((56, B("header")), (22, B("banner", text="FT8  {freq} MHz")),
              ("1fr", Rw(("2fr", B("chart_stub", title="SNR OF STATIONS WORKED", kind="line", values=(-12, -6, -9, -3, -8, -2, -5, 0))),
                         ("3fr", B("qso_table", rows=rows, src="list", cols=cols)))),
              (54, Rw(("4fr", B("equip_block")), ("4fr", B("greeting")), (54, B("qr")))))


def _ft8_p(rows=6):
    cols = [("call", "TO RADIO", .28), ("utc", "UTC", .14), ("band", "BAND", .16), ("rst", "SNR", .14)]
    return Cl((78, B("header", variant="center")), (22, B("banner", text="FT8  {freq} MHz")),
              (96, B("chart_stub", title="SNR OF STATIONS WORKED", kind="line", values=(-12, -6, -9, -3, -8, -2, -5, 0))),
              (tab(rows), B("qso_table", rows=rows, src="list", cols=cols)),
              ("1fr", B("equip_block")), (40, B("greeting")), (56, Rw(("1fr", B("station_info")), (56, B("qr")))))


def _eye_l():
    return Cl((56, B("header")), (22, B("banner", text="{event|EYEBALL QSO}")),
              ("1fr", Rw((150, B("logo_placeholder", label="PHOTO")),
                         ("1fr", Cl((40, Rw(("1fr", B("kv", label="WITH", fmt="{their_name}")), ("1fr", B("kv", label="CALL", fmt="{their_call}")))),
                                    (40, Rw(("1fr", B("kv", label="WHERE", fmt="{venue}", maxchars=24, style="body")), ("1fr", B("kv", label="DATE", fmt="{date}")))),
                                    ("1fr", B("greeting", fmt="{message|Great to finally meet in person!}", size=20)))),
                         (70, Cl(("1fr", B("icon", name="people")), (70, B("qr")))))),
              (16, B("separator", style="wave")), (30, B("text_line", fmt="{tagline}", style="script", size=14, align="c", color="accent")))


def _eye_p():
    return Cl((78, B("header", variant="center")), (22, B("banner", text="{event|EYEBALL QSO}")),
              (150, B("logo_placeholder", label="PHOTO")),
              (42, Rw(("1fr", B("kv", label="WITH", fmt="{their_name}")), ("1fr", B("kv", label="CALL", fmt="{their_call}")))),
              (42, Rw(("1fr", B("kv", label="WHERE", fmt="{venue}", maxchars=24, style="body")), ("1fr", B("kv", label="DATE", fmt="{date}")))),
              ("1fr", B("greeting", fmt="{message|Great to finally meet in person!}", size=20)),
              (16, B("separator", style="wave")), (26, B("text_line", fmt="{tagline}", style="script", size=14, align="c", color="accent")),
              (60, Rw(("1fr", B("icon", name="people")), (60, B("qr")))))


# id, key, label, description, size, layout, default theme, example slots key
_DEFS = [
    (1, "classic-l", "Classic QSL (landscape)", "Header, map with grid pin and path, to-radio, RST, QSO line, equipment, greeting, QR.", L, _classic_l(), 1),
    (2, "classic-p", "Classic QSL (portrait)", "Portrait classic: header, big map, RST, QSO line, equipment, station.", P, _classic_p(), 1),
    (3, "classic-l-multi", "Classic QSL, several QSOs (landscape)", "Classic with a four-row QSO table.", L, _classic_l(rows=4), 1),
    (4, "classic-l-nomap", "Classic QSL, no map (landscape)", "Classic without the map: a lean card.", L, _classic_l(mapped=False), 1),
    (5, "minimal-l", "Minimal QSL (landscape)", "Call, one QSO line and a greeting; almost nothing else.", L, _minimal_l(), 2),
    (6, "minimal-p", "Minimal QSL (portrait)", "Portrait minimal.", P, _minimal_p(), 2),
    (7, "contest-l", "Contest log card (landscape)", "Six-QSO log with exchange and score.", L, _contest_l(), 3),
    (8, "contest-p", "Contest log card (portrait)", "Seven-QSO log, portrait.", P, _contest_p(), 3),
    (9, "pota-l", "POTA activation (landscape)", "Park badge and reference, map, RST, QSO line.", L, _pota_l(), 14),
    (10, "pota-p", "POTA activation (portrait)", "Portrait POTA card.", P, _pota_p(), 14),
    (11, "pota-l-multi", "POTA activation, several QSOs (landscape)", "POTA with a four-row table.", L, _pota_l(rows=4), 14),
    (12, "sota-l", "SOTA activation (landscape)", "Summit badge, elevation and points, map, QSO line.", L, _sota_l(), 14),
    (13, "sota-p", "SOTA activation (portrait)", "Portrait SOTA card.", P, _sota_p(), 14),
    (14, "dx-l", "DX / IOTA (landscape)", "Long path on the map, country, IOTA reference, QSL route.", L, _dx_l(), 7),
    (15, "dx-p", "DX / IOTA (portrait)", "Portrait DX card.", P, _dx_p(), 7),
    (16, "dx-l-multi", "DX / IOTA, several QSOs (landscape)", "DX with a three-row table.", L, _dx_l(rows=3), 7),
    (17, "sat-l", "Satellite QSO (landscape)", "Satellite, mode, uplink/downlink, max elevation, pass time.", L, _sat_l(), 12),
    (18, "sat-p", "Satellite QSO (portrait)", "Portrait satellite card.", P, _sat_p(), 12),
    (19, "holiday-l", "Holiday greeting (landscape)", "Greeting, year, message, signature.", L, _holiday_l(), 8),
    (20, "holiday-p", "Holiday greeting (portrait)", "Portrait holiday card.", P, _holiday_p(), 8),
    (21, "swl-l", "SWL / reception report (landscape)", "Station heard, SINPO/RST, receiver details, QSL request.", L, _swl_l(), 4),
    (22, "swl-p", "SWL / reception report (portrait)", "Portrait reception report.", P, _swl_p(), 4),
    (23, "ft8-l", "Digital mode FT8 (landscape)", "Five-QSO log with SNR, SNR chart stub, frequency banner.", L, _ft8_l(), 12),
    (24, "ft8-p", "Digital mode FT8 (portrait)", "Portrait digital card.", P, _ft8_p(), 12),
    (25, "eyeball-l", "Eyeball / meetup (landscape)", "Event, who, where, when, photo placeholder.", L, _eye_l(), 5),
    (26, "eyeball-p", "Eyeball / meetup (portrait)", "Portrait meetup card.", P, _eye_p(), 5),
]
TEMPLATES = {d[1]: {"id": d[0], "key": d[1], "label": d[2], "desc": d[3], "size": d[4], "layout": d[5],
                    "default_theme": d[6], "orient": "landscape" if d[4] == L else "portrait"} for d in _DEFS}
BY_ID = {t["id"]: t for t in TEMPLATES.values()}
FAMILIES = ["classic", "minimal", "contest", "pota", "sota", "dx", "sat", "holiday", "swl", "ft8", "eyeball"]


def get(name):
    t = TEMPLATES.get(name) if isinstance(name, str) else BY_ID.get(name)
    if t is None and isinstance(name, str):
        from .style_library import additional_styles
        candidate = additional_styles().get(name)
        if candidate and "schema" in candidate:
            t = candidate
    if t is None:
        raise KeyError(f"unknown template {name!r}; known: {sorted(TEMPLATES)}")
    return t


def _regions_and_fields(t):
    """(fields, regions) of a template, from a compile pass"""
    th = TH.get(t["default_theme"])
    cx = Ctx_compile(t, th)
    return cx.fields, cx.regions


def Ctx_compile(t, th):
    W, H = t["size"]
    cx = BL.Ctx(W, H, th, "compile", {})
    cx.place("page", (0, 0, W, H))
    lay(cx, t["layout"], cx.body)
    return cx


def _slots_of(t, fields, regions):
    names = set()
    for f in fields:
        for n in SL._FMT.findall(f):
            n = n.split("|")[0]
            if re.match(r"q\d+\.", n):
                names.add("qsos")
            else:
                names.add(n)
    if "map" in regions:
        names |= {"grid", "their_grid", "call", "their_call"}
    if "qr" in regions:
        names |= {"url", "call"}
    if "equip" in regions:
        names.add("equip")
    return sorted(names, key=lambda n: (SL.BY_NAME[n][0] if n in SL.BY_NAME else 999))


def list():       # noqa: A001
    """The template palette: [{id, key, label, desc, family, orientation, size, default_theme, slots, fields, regions}]"""
    out = []
    for t in TEMPLATES.values():
        fields, regions = _regions_and_fields(t)
        out.append({"id": t["id"], "key": t["key"], "label": t["label"], "desc": t["desc"], "family": t["key"].split("-")[0],
                    "orientation": t["orient"], "size": [*t["size"]], "default_theme": t["default_theme"],
                    "slots": _slots_of(t, fields, regions), "fields": fields, "regions": regions})
    return out


def _resolve(name, theme, overrides, accent):
    t = get(name)
    ov = dict(overrides or {})
    if accent:
        ov["accent"] = accent
    th = TH.get(t["default_theme"] if theme is None else theme, ov)
    return t, th


def _prep_slots(slots):
    out = {}
    for k, v in slots.items():
        if v is None:
            continue
        if k == "equip":
            out[k] = v
        elif k in SL.KEYED_NAMES:
            out[k] = SL.norm(k, v)
        else:
            raise KeyError(f"unknown slot {k!r}; slots: {sorted(SL.BY_NAME)}")
    return out


def fill(template, /, theme=None, overrides=None, accent=None, **slots) -> Doc:
    """A filled-in card: ordinary SCRIBE ops (plus an equipment chunk and a map/QR where given). `theme` is an id or key;
    `accent` / `overrides` replace palette roles. The returned Doc has `.starter_warnings` (text that did not fit)."""
    t, th = _resolve(template, theme, overrides, accent)
    W, H = t["size"]
    cx = BL.Ctx(W, H, th, "fill", _prep_slots(slots))
    cx.place("page", (0, 0, W, H))
    lay(cx, t["layout"], cx.body)
    doc = cx.b.build()
    for c in cx.chunks:
        doc.append(c)
    doc.starter_warnings = cx.warnings
    return doc


def fill_ref(template, /, theme=None, overrides=None, accent=None, pack_id=PACK_ID, **slots) -> Doc:
    """The same card by reference: H (canvas size, overlay palette), the ext-67 chunk (template, theme, overrides, slot
    values), then only the dynamic parts (map, QR, equipment list) as ordinary chunks."""
    t, th = _resolve(template, theme, overrides, accent)
    W, H = t["size"]
    sl = _prep_slots(slots)
    cx = BL.Ctx(W, H, th, "overlay", sl)
    lay(cx, t["layout"], cx.body)
    doc = cx.b.build()
    ov = dict(overrides or {})
    if accent:
        ov["accent"] = accent
    ref = TR.TplRef(t.get("schema", t["id"]), th["id"] if th["id"] != t["default_theme"] else None, ov,
                    {k: v for k, v in sl.items() if k != "equip"}, pack_id, style=t.get("style"))
    doc.insert(1, TR.chunk(ref))
    for c in cx.chunks:
        doc.append(c)
    doc.starter_warnings = cx.warnings
    return doc


def compile_template(name, theme):
    """-> (T chunk, fields, regions) of a template under a theme (palette roles as slots 16..27), for the pack."""
    t = get(name)
    th = TH.get(theme)
    cx = Ctx_compile(t, th)
    assert cx.b.pal.next <= TH.OVERLAY_SLOT0, "compiled template palette collides with the overlay slots"
    tc = Chunk("T", ops=[*cx.b.pal.ops] + cx.b.passes[0].ops, tid=t["id"], w=t["size"][0], h=t["size"][1], bg=cx.b.bg)
    return tc, cx.fields, cx.regions


def layout_json(name):
    return get(name)["layout"]


# ------------------------------------------------------------------ example data (the gallery's K4XYZ stand-in)
def _example_equip():
    from . import equip as E
    d = E.load()

    def ref(c, n, **a):
        return E.ref(c, d.find(c, n), a)
    return [ref("rig", "Icom IC-7300", power_w=100), ref("antenna", "Hy-Gain TH-3JRS", height_dm=180),
            ref("software", "WSJT-X")]


EX_QSOS = [
    dict(call="W1AW", utc="1432", band="20 m", mode="FT8", rst_s="-06", rst_r="-11"),
    dict(call="K2QRP", utc="1440", band="40 m", mode="CW", rst_s="599", rst_r="579"),
    dict(call="VE3XYZ", utc="1502", band="20 m", mode="SSB", rst_s="59", rst_r="57"),
    dict(call="DL1ABC", utc="1511", band="17 m", mode="FT8", rst_s="-12", rst_r="-04"),
    dict(call="JA1YXP", utc="1540", band="15 m", mode="CW", rst_s="599", rst_r="559"),
    dict(call="PY2XB", utc="1602", band="10 m", mode="SSB", rst_s="59", rst_r="59"),
    dict(call="ZL1BYZ", utc="1700", band="20 m", mode="FT8", rst_s="-15", rst_r="-09"),
]
EX_BASE = dict(call="K4XYZ", name="Alex", qth="Riverbend, TN", grid="EM86qe", their_call="W1AW", their_name="Hiram",
               their_grid="FN31pr", date="2026-12-02", utc="1432", band="20 m", mode="FT8", rst_s="599", rst_r="579",
               power_w=100, greeting="73 and thanks")
EX_FAMILY = {
    "classic": {},
    "minimal": {},
    "contest": dict(contest="ARRL SS CW", exch_s="001 A 72 TN", score=184200, mode="CW"),
    "pota": dict(park_ref="K-4571", venue="Great Smoky Mountains NP", their_grid="EM85", mode="SSB", band="40 m"),
    "sota": dict(summit_ref="W4T/SU-001", elev_m=1830, sota_pts=10, their_grid="EM75", band="2 m", mode="FM"),
    "dx": dict(their_call="VP9KF", their_name="Phil", their_grid="FM72", dxcc="Bermuda", iota_ref="NA-005", qsl_req="TNX QSL",
               qsl_via="LoTW", mode="CW", rst_s="599", rst_r="599"),
    "sat": dict(satellite="AO-91", sat_mode="V/U FM", uplink="145.960", downlink="435.250", max_el=62, pass_utc="1844",
                their_grid="EM73", band="70 cm", mode="FM"),
    "holiday": dict(greeting="Merry Christmas and 73", message="Wishing you and yours a joyful season", year=2026),
    "swl": dict(heard="Radio Romania", freq="9.7", mode="AM", rst_s="55", qsl_req="PSE QSL"),
    "ft8": dict(freq="14.074", mode="FT8"),
    "eyeball": dict(event="Hamvention 2027", venue="Greene Co. Fairgrounds", their_name="Hiram", tagline="Chasing photons since 1999",
                    message="Great to finally meet in person!"),
}


def example(key, **over):
    """The example slot values the gallery uses for a template (K4XYZ stand-in, illustrative data)."""
    t = get(key)
    fam = t["key"].split("-")[0]
    s = {**EX_BASE, **EX_FAMILY.get(fam, {}), "equip": _example_equip()}
    nrows = 1
    lay_nodes = _walk(t["layout"], [])
    for n in lay_nodes:
        if n["b"] == "qso_table":
            nrows = max(nrows, n["p"].get("rows", 1))
    if nrows > 1 or fam in ("contest", "ft8"):
        s["qsos"] = EX_QSOS[:nrows]
        if fam == "contest":
            s["qsos"] = [dict(q, mode="CW", rst_s="599") for q in EX_QSOS[:nrows]]
    if fam == "swl":
        s.pop("their_call", None)
        s.pop("their_name", None)
        s.pop("rst_r", None)
        s["rst_s"] = "55"
    if fam == "ft8":
        s["rst_s"] = "-06"
    s.update(over)
    return s


# ------------------------------------------------------------------ the pack
def build_pack():
    """Compile every template under every theme. -> (manifest dict, {(template_id, theme_id): T chunk})"""
    compiled, tmeta = {}, []
    for t in TEMPLATES.values():
        ref_fields = ref_regions = None
        for thid in TH.THEMES:
            tc, fields, regions = compile_template(t["key"], thid)
            compiled[(t["id"], thid)] = tc
            if ref_fields is None:
                ref_fields, ref_regions = fields, regions
            assert (fields, regions) == (ref_fields, ref_regions), "fields and regions must not depend on the theme"
        tmeta.append({"id": t["id"], "key": t["key"], "label": t["label"], "desc": t["desc"], "family": t["key"].split("-")[0],
                      "orientation": t["orient"], "size": [*t["size"]], "default_theme": t["default_theme"],
                      "slots": _slots_of(t, ref_fields, ref_regions), "fields": ref_fields, "regions": ref_regions,
                      "layout": t["layout"], "boxes": boxes(t)})
    manifest = {
        "format": "scribe-starter-pack", "id": 7, "pack_id": PACK_ID, "companions": [TR.SBTP_NAME], "version": PACK_VERSION, "ext_id": TR.EXT_ID,
        "capability_bit": TR.CAP_TPLREF,
        "roles": TH.ROLES, "role_slot0": TH.ROLE_SLOT0,
        "slots": {str(k): {"name": v[0], "type": v[1], "label": v[2], "example": v[3]} for k, v in SL.SLOTS.items()},
        "enums": {"bands": SL.BANDS, "modes": SL.STARTER_V1_MODES, "qsl_req": SL.QSL_REQ},
        "themes": [{k: v for k, v in t.items()} for t in TH.THEMES.values()],
        "templates": tmeta,
        "blocks": BL.list(),
    }
    return manifest, compiled


def manifest() -> dict:
    """The palette manifest the viewer/editor loads (templates, themes, blocks, slot registry): the committed
    ``spec/starter/starter-pack-v1.json`` when present, else built from the code."""
    mfs = sorted(TR._find_dir().glob("starter-pack-v*.json"))
    return json.loads(mfs[-1].read_text()) if mfs else build_pack()[0]


def _main(argv):
    import argparse
    from .format import encode
    ap = argparse.ArgumentParser(prog="python -m scribe.templates",
                                 description="List starter-pack templates/themes or fill one: "
                                             "fill KEY OUT.sbrd [--theme N|key] [--ref] [--accent #rrggbb] [--example] slot=value ...")
    ap.add_argument("cmd", choices=["list", "themes", "blocks", "fill"])
    ap.add_argument("key", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("slot", nargs="*")
    ap.add_argument("--theme")
    ap.add_argument("--ref", action="store_true", help="by reference (needs the starter pack at the receiver)")
    ap.add_argument("--accent")
    ap.add_argument("--example", action="store_true", help="start from the example slot values")
    a = ap.parse_args(argv)
    if a.cmd == "list":
        for t in list():
            print(f"{t['id']:3d}  {t['key']:16s} {t['size'][0]}x{t['size'][1]}  slots: {', '.join(t['slots'])}")
    elif a.cmd == "themes":
        for t in TH.list_themes():
            print(f"{t['id']:3d}  {t['key']:10s} {t['label']}")
    elif a.cmd == "blocks":
        for b in BL.list():
            print(f"{b['name']:18s} {b['label']}")
    else:
        slots = T_example_or_empty(a.key) if a.example else {}
        for kv in a.slot:
            k, _, v = kv.partition("=")
            slots[k] = int(v) if SL.BY_NAME[k][1] in ("uint",) else v
        theme = a.theme
        if theme is not None and theme.isdigit():
            theme = int(theme)
        doc = (fill_ref if a.ref else fill)(a.key, theme=theme, accent=a.accent, **slots)
        raw = encode(doc, file=True)
        open(a.out, "wb").write(raw)
        print(f"{a.out}: {len(raw)} bytes" + (" (by reference)" if a.ref else ""))


def T_example_or_empty(key):
    return example(key)


if __name__ == "__main__":
    import sys
    _main(sys.argv[1:])

from .blocks import suggest_greeting  # noqa: E402,F401  (lexicon holiday table -> a greeting for a QSO date)
