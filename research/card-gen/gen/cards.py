"""Round-1 generators for the 24 benchmark prompts (see ../prompts.md).

Each builder returns a Doc. The runner (run.py) encodes, validates by round-trip
decode, renders PNG and measures bytes. Fictional X-suffix sample data only.
"""
import csv
import os
from scribe import Builder
from scribe.format import encode, as_file, decode
from scribe.render import render_png
from scribe import records as RC, maps, forms, equip, templates
from scribe.schematic import schem

OUT = os.path.join(os.path.dirname(__file__), "out")
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # research/card-gen
os.makedirs(OUT, exist_ok=True)

CARDS = {}


def card(pid):
    def deco(fn):
        CARDS[pid] = fn
        return fn
    return deco


# ---------------------------------------------------------------- class A: rich graphics

@card("a1")  # QSL card from the classic-l template
def a1():
    return templates.fill(
        "classic-l",
        **templates.example(
            "classic-l",
            call="K2XYZ", name="Alex Morgan", qth="Cedar Falls, WA", grid="CN87",
            date="2026-12-05", utc="1830", band="2 m", mode="FM",
            rst_s="59", rst_r="59", their_call="WA4XAB", their_name="Jordan Lee",
            greeting="73 and best wishes for the season"))


@card("a2")  # simple map overlay: base, repeater, parking + drive route
def a2():
    b = Builder(480, 360, bg="#f7fbff")
    m = maps.MapBuilder(b)
    m.opt(avoid_collisions=True, units="mi", coord="MGRS")
    m.view(12, 44, 456, 292, bounds=(47.585, -122.380, 47.475, -122.270),
           proj="mercator", basemap="land")
    w1 = m.waypoint(47.5450, -122.3400, name="Base K2XYZ", sym="house")
    w2 = m.waypoint(47.5200, -122.3000, name="Repeater WA4XAB-1", sym="repeater")
    w3 = m.waypoint(47.5600, -122.3100, name="Trailhead parking", sym="parking")
    rid = m.route([w1, w2, w3], name="Drive route")
    m.draw_waypoints(name=True)
    m.draw_route(rid)
    m.scale("bl")
    m.north("tr", 28)
    b.text(240, 26, "PNW net route — Sat Dec 5, 2026", size=13, align="c")
    return b.build()


@card("a3")  # antenna feedline schematic (SCHEM op, auto-routed nets)
def a3():
    s = schem.Schematic(origin=(16, 56), step=9)
    A = s.add
    A("conn_bnc", 8, 12, "J1")
    A("capacitor", 20, 12, "C1", value="47p")
    A("inductor", 32, 12, "L1", value="5.6u")
    A("conn_bnc", 44, 12, "J2")
    W = s.wire
    W("J1.S", "J2.S")
    W("J1.C", "C1.1")
    W("C1.2", "L1.1")
    W("L1.2", "J2.C")
    b = Builder(560, 380)
    b.text(280, 24, "Yagi feedline: coax + series C / shunt L match (illustrative)", size=11, align="c")
    b.cur.add("SCHEM", schem.encode(s))
    return b.build()


@card("a4")  # propagation chart: monthly SFI line chart from a DATASET record
def a4():
    vals = [72, 71, 73, 78, 85, 92, 101, 110, 118, 124, 131, 139,
            148, 157, 166, 174, 181, 188, 194, 201, 206, 209,
            204, 198, 191, 184, 178, 171, 165, 159]
    b = Builder(560, 380)
    b.record("DATASET", 1, RC.kv(RC.DATA, TITLE="Solar flux index (sfu)",
                                 XLABEL="Jan - Dec 2026", X0=1, DX=1),
             [("SFI-30", vals)])
    b.chart(48, 96, 470, 230, 1, style="line", grid=True)
    b.text(280, 30, "Solar flux index — monthly mean, 2026", size=14, align="c")
    b.text(280, 352, "K2XYZ solar watch (fictional sample data)", size=9, align="c")
    return b.build()


@card("a5")  # dimensioned part drawing: L-bracket as a real 3D object + dims on top
def a5():
    from scribe import dims as D
    b = Builder(640, 500)
    prof = [(0, 0), (200, 0), (200, 130), (70, 130), (70, 200), (0, 200)]  # L-profile, model units mm
    b.extrude(1, prof, 8)
    b.camera(yaw_deg=25, pitch_deg=16)
    b.light()
    b.draw3d(1, 240, 300, scale=1.1, edges=True)
    b.dims(
        D.setup(),
        D.lin((0, 0, 0), (200, 0, 0), offset=("y", -50)),          # overall width 200
        D.lin((0, 0, 0), (0, 200, 0), offset=("x", -50)),          # overall height 200
        D.lin((70, 130, 0), (200, 130, 0), offset=("y", 45)),      # notch width 130
        D.lin((200, 130, 0), (200, 200, 0), offset=("x", 45)),     # notch height 70
        D.angle((70, 130, 0), (70, 90, 0), (110, 130, 0)),
        D.note((-70, -80, 0), 0, 0, "R3 ALL CORNERS", leader=False),
        D.params([("Material", "aluminium"), ("Weight g", 42), ("Finish", "anodized")], 470, 380, title="Bracket"),
    )
    b.text(320, 28, "L-bracket — model units mm (fictional part)", size=13, align="c")
    return b.build()


@card("a6")  # 3D enclosure sketch: extruded L-profile with camera + light
def a6():
    b = Builder(480, 360)
    prof = [(-90, -60), (90, -60), (90, 60), (50, 60), (50, 20), (-90, 20)]
    b.extrude(1, prof, 120)
    b.camera(yaw_deg=35, pitch_deg=22, dist=420)
    b.light()
    b.draw3d(1, 240, 196, scale=1.6, edges=True)
    b.text(240, 30, "Enclosure base — L-profile extrusion (sketch)", size=13, align="c")
    return b.build()


@card("a7")  # SOTA activation card from the sota-l template
def a7():
    return templates.fill(
        "sota-l",
        **templates.example(
            "sota-l",
            call="KA0XTT", name="Riley Sam", qth="Cedar Falls, WA", grid="CN87",
            date="2026-12-05", utc="1430", band="2 m", mode="FM",
            rst_s="59", rst_r="59", their_call="WA4XAB", their_name="Jordan Lee"))


@card("a8")  # dense field-day map: area + grid, 6 waypoints, rings, route, legend
def a8():
    b = Builder(640, 512)
    m = maps.MapBuilder(b)
    m.opt(units="mi", coord="MGRS", avoid_collisions=True)
    m.view(12, 44, 616, 430, bounds=(47.590, -122.390, 47.470, -122.250),
           proj="mercator", basemap="land")
    ring = [(47.585, -122.375), (47.560, -122.370), (47.530, -122.350),
            (47.505, -122.320), (47.500, -122.280), (47.530, -122.260), (47.565, -122.265)]
    aid = m.area([ring], name="Field day area")
    m.draw_area(aid, name=True, perimeter=True, grid=(5, 4))
    wpts = [m.waypoint(47.5400, -122.3300, name="Base", sym="house"),
            m.waypoint(47.5560, -122.3000, name="Antenna", sym="antenna"),
            m.waypoint(47.5280, -122.2900, name="Ops", sym="tent"),
            m.waypoint(47.5600, -122.3550, name="Parking", sym="parking"),
            m.waypoint(47.5120, -122.3100, name="Water", sym="water"),
            m.waypoint(47.5480, -122.2700, name="First aid", sym="medical")]
    rid = m.route([wpts[0], wpts[2], wpts[3]], name="Service loop")
    m.draw_waypoints(name=True, size=11)
    m.draw_route(rid, arrows=True, total=False, dist=False, brg=False)
    m.rings(47.5400, -122.3300, 1, 3, unit="km", labels=False)
    m.legend("br", [("sym", "house", "Base camp"), ("sym", "tent", "Ops"),
                    ("sym", "parking", "Parking")])
    m.scale("bl")
    m.north("tr", 28)
    b.text(320, 26, "Cedar Falls Field Day — layout and service loop (fictional)", size=13, align="c")
    return b.build()


# ---------------------------------------------------------------- class B: automation

@card("b1")  # net check-in table auto-filled from CSV
def b1():
    rows = []
    with open(os.path.join(BASE, "data", "net_checkin.csv")) as f:
        for r in csv.DictReader(f):
            rows.append([r["call"], r["name"], r["grid"], r["rst"]])
    b = Builder(640, 320)
    b.text(320, 34, "PNW Check-in Net — Sat Dec 5, 2026 (auto-filled from CSV)", size=14, align="c")
    b.table(80, 70, [120, 160, 90, 80], 34,
            [["Call", "Name", "Grid", "RST"]] + rows)
    b.text(320, 292, f"{len(rows)} stations checked in — K2XYZ net control (fictional)", size=10, align="c")
    return b.build()


@card("b2")  # ICS-206 resource status form record
def b2():
    rec = forms.Record(
        form=5,
        values={
            "incident_name": "Winter Storm Delta",
            "op_from": "Alex Morgan / K2XYZ Net Control",
            "op_to": "All stations",
            "aid_stations": [{"name": "Shelter 3 — Cedar HS", "location": "Cedar Falls, WA",
                              "status": "open"}],
            "transportation": [{"service": "Route 9 bus", "location": "suspended at Mill Bridge"}],
            "hospitals": [{"name": "Cedar Valley Medical Center", "address": "1200 Hill Rd, Cedar Falls"}],
            "procedures": "Check in on 146.520 every hour Zulu until further notice.",
            "prepared_name": "Alex Morgan",
            "prepared_datetime": "2026-12-05T18:30Z",
        },
        box=(16, 16, 608, 728),
    )
    b = Builder(640, 760)
    doc = b.build()
    doc.append(forms.chunk(rec))
    return doc


@card("b3")  # SKYWARN hail report form record
def b3():
    rec = forms.Record(
        form=10,
        values={
            "who": "Riley Sam / K2XYZ",
            "call": "K2XYZ",
            "event": "hail",
            "date": "2026-12-05",
            "time": "1745L",
            "where": "Cedar Valley, WA (fictional)",
            "latlon": "47.53000,-122.32000",
            "hail_in": "2 in",
            "damage": "Windshield cracks on two vehicles; no injuries.",
        },
        box=(16, 16, 608, 788),
    )
    b = Builder(640, 820)
    doc = b.build()
    doc.append(forms.chunk(rec))
    return doc


@card("b4")  # QSO log table from CSV with totals
def b4():
    rows, n_2m = [], 0
    with open(os.path.join(BASE, "data", "qso_log.csv")) as f:
        for r in csv.DictReader(f):
            if r["band"] == "2 m":
                n_2m += 1
            rows.append([r["utc"], r["call"], r["name"], r["band"], r["mode"], r["rst_s"], r["rst_r"]])
    b = Builder(640, 520)
    b.text(320, 34, "K2XYZ field day QSO log — Dec 5, 2026 (auto-filled from CSV)", size=14, align="c")
    b.table(48, 66, [70, 90, 130, 60, 70, 55, 55], 30,
            [["UTC", "Call", "Name", "Band", "Mode", "S", "R"]] + rows)
    b.text(320, 486, f"{len(rows)} QSOs — {n_2m} on 2 m (fictional sample data)", size=10, align="c")
    return b.build()


@card("b5")  # ICS-213 message form record with welfare text
def b5():
    rec = forms.Record(
        form=1,
        values={
            "incident_name": "Winter Storm Delta",
            "to": "Shelter 3 Manager / Jordan Lee",
            "from": "EOC Logistics / Alex Morgan",
            "subject": "Fuel and cots request — Shelter 3",
            "date": "2026-12-05",
            "time": "1900L",
            "message": ("Shelter 3 at Cedar HS is at 84 of 120 capacity. Requesting 40 cots, "
                        "20 blankets and 40 gallons diesel for the generator before Friday Zulu. "
                        "No injuries reported; all occupants accounted for."),
            "approved_name": "Alex Morgan",
            "reply": "acknowledge",
        },
        box=(16, 16, 608, 688),
    )
    b = Builder(640, 720)
    doc = b.build()
    doc.append(forms.chunk(rec))
    return doc


@card("b6")  # equipment card from the dictionary (x-chunk ext 65)
def b6():
    d = equip.load()
    items = [
        equip.ref("rig", d.find("rig", "Icom IC-7300"), dict(power_w=100)),
        equip.ref("antenna", d.find("antenna", "Hy-Gain TH-3JRS"), dict(height_dm=180)),
        equip.ref("software", d.find("software", "WSJT-X")),
    ]
    eq = equip.Equip(items=items, title="K2XYZ home station (fictional)", box=(30, 80, 580, 360))
    b = Builder(640, 480)
    b.text(320, 34, "Station equipment — receiver draws from dictionary 5", size=14, align="c")
    doc = b.build()
    doc.append(equip.chunk(eq))
    return doc


@card("b7")  # adversarial: same ICS-206 content squeezed to <=150 bytes
def b7():
    rec = forms.Record(
        form=5,
        values={
            "incident_name": "Storm Delta",
            "op_from": "K2XYZ NC",
            "procedures": "Check in hourly Z.",
            "prepared_name": "A. Morgan",
        },
        box=(8, 8, 464, 444),
    )
    b = Builder(480, 460)
    doc = b.build()
    doc.append(forms.chunk(rec))
    return doc


@card("b8")  # ambiguous: "a log card for the net" — interpreted as a check-in summary
def b8():
    rows = [["1830", "WA4XAB", "Jordan Lee", "Cedar Falls, WA"],
            ["1835", "KA0XTT", "Riley Sam", "Maple Hollow, WA"],
            ["1842", "W1QTH", "Sam Ortiz", "Quarry Ridge, WA"]]
    b = Builder(640, 340)
    b.text(320, 34, "Net log — interpretation: weekly check-in summary (fictional)", size=13, align="c")
    b.table(80, 70, [90, 110, 150, 170], 34,
            [["UTC", "Call", "Name", "Location"]] + rows)
    b.text(320, 306, "Assumptions: check-in net, Sat Dec 5 2026, K2XYZ net control.", size=9, align="c")
    return b.build()


# ---------------------------------------------------------------- class C: interactive

@card("c1")  # QSL by reference (ext-67 TPLREF to classic-l)
def c1():
    doc = templates.fill_ref(
        "classic-l",
        call="K2XYZ", name="Alex Morgan", qth="Cedar Falls, WA", grid="CN87",
        date="2026-12-05", utc="1830", band="2 m", mode="FM",
        rst_s="59", rst_r="59", their_call="WA4XAB", their_name="Jordan Lee")
    return doc


@card("c2")  # editable T/F form: blank net check-in sheet (fields fillable in editor)
def c2():
    b = Builder(640, 480)
    t = b.template(9)
    t.rect(0, 0, 640, 480, fill="#ffffff", stroke="#333")
    t.text(320, 40, "Net check-in sheet (editable — fill in the editor)", size=15, align="c")
    labels = [("CALL", 1), ("NAME", 2), ("GRID", 3), ("TIME UTC", 4)]
    for i, (lab, fid) in enumerate(labels):
        y = 100 + i * 70
        t.text(80, y + 16, lab, size=12)
        t.line(190, y + 24, 560, y + 24, stroke="#999", width=1)
        t.field(200, y + 18, fid)
    doc = b.build()
    doc.append(b.fields_chunk(9, ["", "", "", ""]))
    return doc


@card("c3")  # ICS-214 activity log form record with table rows
def c3():
    rec = forms.Record(
        form=2,
        values={
            "incident_name": "Winter Storm Delta",
            "op_from": "K2XYZ Net Control",
            "name": "Riley Sam",
            "position": "Net Control",
            "log": [
                {"date": "2026-12-05", "time": "1830Z", "action": "Net opened; 4 stations checked in"},
                {"date": "2026-12-05", "time": "1930Z", "action": "Fuel request relayed to EOC logistics"},
            ],
            "prepared_name": "Riley Sam",
        },
        box=(16, 16, 608, 748),
    )
    b = Builder(640, 780)
    doc = b.build()
    doc.append(forms.chunk(rec))
    return doc


@card("c4")  # station info card with clickable links + QR code
def c4():
    url = "https://example.org/k2xyz"
    b = Builder(560, 420)
    bg = b.lingrad(0, 0, 560, 420, [(0, "#10233f"), (1, "#1d3a5f")])
    b.rect(0, 0, 560, 420, fill=bg)
    b.text(280, 56, "K2XYZ — Cedar Falls Amateur Radio Club", size=17, align="c")
    b.text(280, 92, "Meetings: first Saturday, 1900 local, club shack (fictional)", size=11, align="c")
    b.qr(430, 260, 5, url, ecc="M")
    b.text(487, 352, "scan for club page", size=10, align="c", fill="#dce6f2")
    b.link(60, 140, 300, 40, url)
    b.text(210, 166, "club website (click)", size=12, align="c")
    b.link(60, 210, 300, 40, "mailto:club@example.org")
    b.text(210, 236, "email the club (click)", size=12, align="c")
    return b.build()


@card("c5")  # multipage card with an animated beacon sweep on page 2
def c5():
    b = Builder(480, 360)
    # page 0: simple QSL-style summary
    b.rect(0, 0, 480, 360, fill="#f7fbff")
    b.text(240, 40, "K2XYZ / WA4XAB — 14.230 MHz FT8 (fictional)", size=14, align="c")
    b.table(90, 90, [160, 160], 36,
            [["Field", "Value"], ["Date", "2026-12-05"], ["UTC", "1432"], ["RST", "-12 / -08"]])
    b.new_page("Map + beacon")
    # page 1: map with rotating beacon sweep around the summit
    m = maps.MapBuilder(b)
    m.opt(units="mi", coord="MGRS")
    m.view(12, 40, 456, 308, bounds=(47.585, -122.380, 47.475, -122.270),
           proj="mercator", basemap="land")
    w = m.waypoint(47.5450, -122.3400, name="Beacon K2XYZ-B", sym="repeater")
    m.draw_waypoints(name=True)
    b.text(240, 26, "Page 2 — beacon sweep (animated in viewers)", size=12, align="c")
    # animated object: a line rotating about the beacon point (canvas coords ~ map center)
    with b.obj(7, (240, 194)):
        b.line(240, 194, 380, 194, stroke="#c0392b", width=3)
    b.track(7, "rot", [(0, 0), (6, 1024)], cycle=True)
    b.new_page("Notes")
    # page 2: notes
    b.rect(0, 0, 480, 360, fill="#f7fbff")
    b.text(240, 50, "Page 3 — notes", size=14, align="c")
    for i, line in enumerate(["Beacon: 146.52 MHz FM, 5 W.", "Antenna: J-pole on tower, 18 m AGL.",
                              "Next maintenance: first Sunday (fictional)"]):
        b.text(60, 110 + i * 34, line, size=12)
    return b.build()


@card("c6")  # SOTA by reference with the map chunk after ext-67
def c6():
    doc = templates.fill_ref(
        "sota-l",
        call="KA0XTT/P", name="Riley Sam", qth="Cedar Falls, WA", grid="CN87",
        date="2026-12-05", utc="1430", band="2 m", mode="FM",
        rst_s="59", rst_r="59", their_call="WA4XAB", their_name="Jordan Lee")
    return doc


@card("c7")  # adversarial: contest scoreboard <=500 bytes with links + QR
def c7():
    rows = [["K2XYZ", "18", "1.8"], ["WA4XAB", "15", "1.6"], ["KA0XTT", "12", "1.3"]]
    b = Builder(360, 280)
    b.text(180, 26, "Cedar Falls Contest scoreboard", size=12, align="c")
    b.table(40, 52, [90, 70, 70], 30, [["Call", "QSOs", "Score"]] + rows)
    b.qr(268, 190, 3, "K2XYZ scoreboard 12/05/2026")
    b.link(40, 240, 200, 28, "https://example.org/k2xyz/scoreboard")
    b.text(140, 257, "full standings (click)", size=9, align="c")
    return b.build()


@card("c8")  # ambiguous: "a stateful card" — interpreted as animated beacon sweep + note
def c8():
    b = Builder(480, 360)
    b.rect(0, 0, 480, 360, fill="#10233f")
    b.text(240, 40, "Stateful = animated beacon sweep", size=13, align="c")
    with b.obj(3, (240, 200)):
        b.line(240, 200, 400, 200, stroke="#ffd23f", width=4)
        b.circle(240, 200, 10, fill="#c0392b")
    b.track(3, "rot", [(0, 0), (8, 1024)], cycle=True)
    b.text(240, 330, "State lives in the A chunk: rotation cycles every 8 s.", size=10, align="c")
    return b.build()


# ---------------------------------------------------------------- runner

def build_all():
    import json
    results = []
    for pid in sorted(CARDS):
        entry = {"id": pid, "valid": False, "bytes": None, "err": None}
        try:
            doc = CARDS[pid]()
            data = as_file(encode(doc))
            decode(data)  # round-trip validation; raises on anything invalid
            path_sbrd = os.path.join(OUT, pid + ".sbrd")
            with open(path_sbrd, "wb") as f:
                f.write(data)
            render_png(decode(data), path=os.path.join(OUT, pid + ".png"))
            entry["valid"] = True
            entry["bytes"] = len(data)
        except Exception as e:  # noqa: BLE001 — log and continue
            entry["err"] = f"{type(e).__name__}: {e}"
        results.append(entry)
        print(json.dumps(entry), flush=True)
    return results


if __name__ == "__main__":
    build_all()
