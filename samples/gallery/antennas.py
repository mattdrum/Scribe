"""Dimensioned antenna models for the gallery: a 2 m Yagi, a ROHN 25G tower and a 2 m ground-plane vertical.

Each factory returns a Builder. `view="3d"` is the rotating model with dimension lines; `view="drawing"` is the same
model and the same dimension data in an orthographic, drafting-style sheet (white paper, outline only, title block).
All sizes are real. Sources and calculations are in samples/gallery/DIMENSIONS.md and tools/antenna_calcs/.
"""
from __future__ import annotations

import math

from scribe import dims as D
from scribe.builder import Builder

CALL = "N0SIM"

# --------------------------------------------------------------------------- shared
INK = "#1b1b1b"
AMBER = "#fbbf24"
RED = "#b3261e"


def _sheet(b, w, h, title, subtitle, lines, scale_note):
    """Drafting-sheet border and title block (2D SCRIBE ops)."""
    b.rect(4, 4, w - 8, h - 8, fill=None, stroke=INK, width=1.4)
    bx, bw, bh = w - 292, 284, 58
    by = h - 8 - bh
    b.rect(bx, by, bw, bh, fill="#ffffff", stroke=INK, width=1)
    b.line(bx, by + 22, bx + bw, by + 22, stroke=INK, width=0.6)
    b.text(bx + 6, by + 15, title, size=9, tcolor=INK, width=1.2)
    b.text(bx + 6, by + 35, subtitle, size=7, tcolor=INK, width=1)
    b.text(bx + 6, by + 46, lines, size=7, tcolor=INK, width=1)
    b.text(bx + bw - 6, by + 55, scale_note, size=6, align="r", tcolor="#555555", width=1)


def _begin(view, w, h, bg3d, dark=True):
    if view == "drawing":
        return Builder(w, h, bg="#fbfbf7")
    return Builder(w, h, bg=bg3d)


def _dims_style(b, view, colour3d):
    c = INK if view == "drawing" else colour3d
    b.style(stroke=c, tcolor=c, width=1)


# --------------------------------------------------------------------------- Yagi
YAGI = dict(
    freq_khz=145000,
    refl=(1034, -300), rad=(988, 50), dire=(884, 300),   # tip-to-tip length (mm), position along the boom (mm)
    rad_gap=12, rod=6, boom_sq=20, boom_len=650, y_el=23,
)


def yagi(view="3d"):
    P = YAGI
    drawing = view == "drawing"
    w, h = (860, 640) if drawing else (600, 420)
    b = _begin(view, w, h, "#0f172a")
    mat = (lambda c: INK) if drawing else (lambda c: c)
    rod_r = P["rod"] // 2
    for mid, L in ((2, P["refl"][0]), (4, P["dire"][0]), (3, (P["rad"][0] - P["rad_gap"]) // 2)):
        b.lathe(mid, [(rod_r, -L // 2), (rod_r, L // 2)], 8, mat("#f1f5f9"), caps=3)
    s = P["boom_sq"] // 2
    b.extrude(1, [(-s, -s), (s, -s), (s, s), (-s, s)], P["boom_len"], mat("#94a3b8"))
    b.extrude(5, [(-8, -5), (8, -5), (8, 5), (-8, 5)], 12, mat("#38bdf8"))
    b.lathe(6, [(16, -170), (16, -s)], 10, mat("#64748b"), caps=3)
    b.extrude(7, [(-18, -8), (18, -8), (18, 8), (-18, 8)], 16, mat("#f97316"))
    y = P["y_el"]
    zr, zd, za = P["refl"][1], P["dire"][1], P["rad"][1]
    half = (P["rad_gap"] + (P["rad"][0] - P["rad_gap"]) // 2) // 2 + (P["rad"][0] - P["rad_gap"]) // 4
    hx = P["rad_gap"] // 2 + (P["rad"][0] - P["rad_gap"]) // 4        # centre of each radiator half
    b.place(10, 1)
    b.place(10, 6)
    b.place(10, 2, pos=(0, y, zr), rot_deg=(0, 0, 90))
    b.place(10, 3, pos=(-hx, y, za), rot_deg=(0, 0, 90))
    b.place(10, 3, pos=(hx, y, za), rot_deg=(0, 0, 90))
    b.place(10, 4, pos=(0, y, zd), rot_deg=(0, 0, 90))
    for z in (zr, zd):
        b.place(10, 5, pos=(0, 15, z))
    b.place(10, 7, pos=(0, y, za))
    if drawing:
        b.camera(90, 90, 0)          # plan view, boom horizontal (see _plan_check in the tests)
        b.light(-30, 40, 0.5)
        cx, cy, sc = 450, 308, 7 / 16
    else:
        b.camera(32, 36, 3200)
        b.light(-35, 45, 0.4)
        cx, cy, sc = 300, 262, 6 / 16
    draw = lambda: b.draw3d(10, cx, cy, sc, shade=not drawing, edges=True)
    ref_l, rad_l, dir_l = P["refl"][0], P["rad"][0], P["dire"][0]
    el = lambda L, z: (( -L // 2, y, z), (L // 2, y, z))
    # model unit = 1 mm, shown in mm
    items_common = [
        D.setup(D.MM, D.MM, 0, 3, freq_khz=P["freq_khz"]),
    ]
    elem_off = (("z", -70), ("z", 150), ("z", 70)) if drawing else (("y", 70), ("y", 70), ("y", 70))
    items = items_common + [
        D.lin(*el(ref_l, zr), elem_off[0], tol=1),
        D.lin(*el(rad_l, za), elem_off[1], tol=1),
        D.lin(*el(dir_l, zd), elem_off[2], tol=1),
        D.chain("z", (0, -s, zr), (za - zr, zd - za), "y", -70 if not drawing else -70, overall=True)
        if not drawing else D.chain("z", (rad_l // 2 + 40 + 0, y, zr), (za - zr, zd - za), "x", 90, overall=True),
        D.lin((s + 0, -s, -P["boom_len"] // 2), (s + 0, -s, P["boom_len"] // 2),
              ("y", -190) if not drawing else ("x", 640)),
        D.radius((dir_l // 2, y, zd), rod_r, "x", 0, diameter=True),
    ]
    if drawing:
        items[4] = D.chain("z", (-ref_l // 2, y, zr), (za - zr, zd - za), "x", -50, overall=True)
        items[5] = D.lin((s, y, -P["boom_len"] // 2), (s, y, P["boom_len"] // 2), ("x", 555))
        items += [D.note((0, y, za), 40, -62, "feed 50 \u03a9", arrow=True)]
    else:
        items += [D.note((0, y, za), 60, 70, "feed 50 \u03a9", arrow=True)]
    table = D.params([(1, 145000), (2, 50), (4, 190), (6, 500), (7, 600), (8, 0), (17, 0), (18, "DK7ZB")],
                     w - 10 if not drawing else 10, 10, title="3-element 2 m Yagi", right=not drawing)
    items.append(table)
    with b.obj(1, (cx, cy)):
        draw()
        _dims_style(b, view, AMBER)
        b.dims(*items)
    if not drawing:
        b.track(1, "ry", [(0, -20), (4, 340)], "linear", cycle=True)
        b.text(12, h - 14, f"{CALL}  DK7ZB 3-el 50 \u03a9 Yagi, 145 MHz", size=9, tcolor="#f8fafc", width=1)
        b.timeline(4, fps=8, loop=True)
    else:
        _sheet(b, w, h, "3-ELEMENT 2 m YAGI, 50 \u03a9", "DK7ZB design, 6 mm elements, plan view, mm",
               f"{CALL}  elements insulated above the boom", "SCRIBE dimension annotations")
    return b


# --------------------------------------------------------------------------- Tower (ROHN 25G)
# model unit: 1/16 inch (62.5 mil). ROHN 25G data sheet: 10 ft section, 11 1/4 in face, 1 1/4 in legs, 5/16 in bracing.
IN16 = 16
TOWER = dict(sections=4, section=10 * 12 * IN16, face=180, leg_r=10, brace=5, mast_r=18, mast_len=18 * IN16)


def tower(view="3d", link=False):
    P = TOWER
    drawing = view == "drawing"
    w, h = (760, 640) if drawing else (560, 640)
    b = _begin(view, w, h, "#dbeafe")
    if not drawing:
        b.rect(0, 0, w, h, fill="#e3effd", stroke=None)
        b.rect(0, 590, w, 50, fill="#9bc27a", stroke=None)
    col = (lambda c: INK) if drawing else (lambda c: c)
    A = P["face"]
    zf, zb = 52, -104                       # circumradius of the 11.25 in triangle is 103.9 units
    legs = [(-A // 2, zf), (A // 2, zf), (0, zb)]
    sec = P["section"]
    for i, (x, z) in enumerate(legs):
        b.lathe(10 + i, [(P["leg_r"], 0), (P["leg_r"], sec)], 8, col("#8d99ae"), caps=3)
    zig = []
    n_zig = 6
    for i in range(3):
        ends = (legs[i], legs[(i + 1) % 3])
        zig.append([(ends[k % 2][0], sec * k // n_zig, ends[k % 2][1]) for k in range(n_zig + 1)])
    b.wire(20, zig, col("#495057"), 1)
    for i, (x, z) in enumerate(legs):
        b.place(30, 10 + i, pos=(x, 0, z))
    b.place(30, 20)
    b.repeat3(31, 30, P["sections"], step=(0, sec, 0))
    top = P["sections"] * sec
    b.lathe(40, [(P["mast_r"], top), (P["mast_r"], top + P["mast_len"])], 10, col("#495057"), caps=3)
    b.place(31, 40)
    # detail: a one-foot slice of one section (legs, bracing), drawn larger beside the tower
    slice_h = 12 * IN16
    for i in range(3):
        b.lathe(50 + i, [(P["leg_r"], 0), (P["leg_r"], slice_h)], 12, col("#8d99ae"), caps=3)
        b.place(60, 50 + i, pos=(legs[i][0], 0, legs[i][1]))
    zz = []
    for i in range(3):
        (x0, z0), (x1, z1) = legs[i], legs[(i + 1) % 3]
        zz.append([(x0, 0, z0), (x1, slice_h // 2, z1), (x0, slice_h, z0)])
    b.wire(53, zz, col("#495057"), 2)
    b.place(60, 53)
    in_ = D.IN
    red = RED
    if drawing:
        main = (330, 590, 1 / 16)
        det = (530, 330, 14 / 16)
    else:
        main = (150, 600, 1 / 16)
        det = (400, 400, 10 / 16)
    cx, cy, sc = main
    items = [
        D.setup(D.MIL, D.FT, 0, 3, multiplier=6250),
        D.chain("y", (-A // 2, 0, zf), [sec] * P["sections"], "x", -420, overall=True),
    ]
    dx_, dy_, dsc = det
    det_items = [
        D.setup(D.MIL, D.IN, 2, 3, multiplier=6250),
        D.lin((-A // 2, slice_h, zf), (A // 2, slice_h, zf), ("y", 70) if not drawing else ("z", 130)),
        D.radius((A // 2, slice_h, zf), P["leg_r"], "y", 90 if not drawing else 45, diameter=True),
        D.note((A // 4, slice_h // 2, (zf + zb) // 2 + 20), -50 if not drawing else 70, 60 if not drawing else -70, "5/16 in rod bracing"),
    ]
    if drawing:
        det_items[1] = D.lin((-A // 2, slice_h, zf), (A // 2, slice_h, zf), ("z", 130))
    rows = [(24, 4), (12, 1219), (8, 3), ("Weight", "72.7 kg (4 x 40 lb)"), ("Mast", "2.25 in OD x 18 in"),
            (18, "ROHN 25G data sheet")]
    if link:        # PARAM 26: the model is a dictionary entry (equipment dictionary, SPEC 29); the receiver names it
        from scribe import equip as _E
        _d = _E.load()
        rows.insert(0, (26, _E.code("tower", _d.find("tower", "Rohn 25G"))))
    table = D.params(rows,
                     w - 10 if not drawing else 10, 10, title="ROHN 25G, 40 ft", right=not drawing)
    with b.obj(1, (dx_, dy_)):
        if drawing:
            b.camera(0, 0, 0)
        else:
            b.camera(24, 9, 16000)
            b.light(-30, 40, 0.35)
        b.draw3d(31, cx, cy, sc, shade=not drawing, edges=True)
        _dims_style(b, view, red)
        b.dims(*items, table)
        if drawing:
            b.camera(0, 90, 0)              # plan view of the slice
        else:
            b.camera(24, 20, 2200)
        b.draw3d(60, dx_, dy_, dsc, shade=not drawing, edges=True)
        b.dims(*det_items)
    if not drawing:
        b.track(1, "ry", [(0, -20), (4, 340)], "linear", cycle=True)
        b.text(12, h - 14, f"{CALL}  ROHN 25G tower, 4 sections", size=9, tcolor="#1d3557", width=1)
        b.timeline(4, fps=8, loop=True)
    else:
        b.text(w // 2 - 60, 40, "DETAIL: plan view of one 10 ft section, leg centres 11.25 in", size=8, tcolor=INK, width=1)
        _sheet(b, w, h, "ROHN 25G TOWER, 40 ft", "front elevation + plan detail, ft and in",
               f"{CALL}  dimensions from the ROHN 25G data sheet", "SCRIBE dimension annotations")
    return b


# --------------------------------------------------------------------------- Ground plane
GP = dict(freq_khz=145000, rod=4, radiator=478, radial=502, droop=45, reach=355)


def ground_plane(view="3d"):
    P = GP
    drawing = view == "drawing"
    w, h = (640, 480) if drawing else (520, 460)
    b = _begin(view, w, h, "#f8fafc")
    col = (lambda c: INK) if drawing else (lambda c: c)
    r = P["rod"] // 2
    b.lathe(1, [(r, 0), (r, P["radiator"])], 8, col("#475569"), caps=3)
    reach = P["reach"]
    # radials along +x, -x, +z, -z, each dropping `reach` mm (45 degrees) over `reach` mm of run
    L = math.hypot(reach, reach)
    for i, (dx, dz) in enumerate(((1, 0), (-1, 0), (0, 1), (0, -1))):
        pts = [[(0, 0, 0), (dx * reach, -reach, dz * reach)]]
        b.wire(10 + i, pts, col("#475569"), 2.4)
    b.lathe(20, [(14, -30), (14, 0)], 10, col("#f97316"), caps=3)
    b.lathe(21, [(16, -140), (16, -30)], 10, col("#94a3b8"), caps=3)
    for gid in (1, 10, 11, 12, 13, 20, 21):
        b.place(30, gid)
    if drawing:
        b.camera(0, 0, 0)
        cx, cy, sc = 320, 270, 7 / 16
    else:
        b.camera(30, 14, 3600)
        cx, cy, sc = 250, 262, 7 / 16
        b.light(-35, 45, 0.4)
    ang_arm1 = (reach + 40, 0, 0)
    items = [
        D.setup(D.MM, D.MM, 0, 3, freq_khz=P["freq_khz"]),
        D.lin((0, 0, 0), (0, P["radiator"], 0), ("x", 120)),
        D.lin((0, 0, 0), (0, P["radiator"], 0), ("x", -120), unit=D.LAM, prec=3),
        D.lin((0, 0, 0), (reach, -reach, 0), (95, 95, 0) if drawing else ("z", 120),
              text="<> (x1.05)"),
        D.angle((0, 0, 0), ang_arm1, (reach, -reach, 0), 150),
        D.radius((0, P["radiator"], 0), r, "y", 90, diameter=True),
        D.params([(1, 145000), (3, 33), (6, 390), (5, 128), (7, 400), (8, 0), (13, 1), (25, 4), (18, "ARRL rule + NEC2")],
                 w - 10 if not drawing else 10, 10, title="2 m ground plane", right=not drawing),
    ]
    with b.obj(1, (cx, cy)):
        b.draw3d(30, cx, cy, sc, shade=not drawing, edges=True)
        _dims_style(b, view, "#b3261e")
        b.dims(*items)
    if not drawing:
        b.track(1, "ry", [(0, -20), (4, 340)], "linear", cycle=True)
        b.text(12, h - 14, f"{CALL}  2 m ground plane, 145 MHz", size=9, tcolor="#1d3557", width=1)
        b.timeline(4, fps=8, loop=True)
    else:
        _sheet(b, w, h, "2 m GROUND-PLANE VERTICAL", "145 MHz, 4 mm rods, 4 radials at 45\u00b0, mm",
               f"{CALL}  front elevation", "SCRIBE dimension annotations")
    return b
