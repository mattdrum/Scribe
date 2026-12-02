"""Standard waypoint / APRS-style symbol set (standard library 10, symbol ids 512-639).

Each symbol is a small SCRIBE op list drawn in a +-16 box around the point (the pin's tip is the
point). They use only the standard palette slots, so the same symbol looks the same everywhere.
`SYMS[i] = (name, aprs_code_or_None, gpx_name, ops)`; symbol id = SYM_BASE + i.
APRS codes are the primary-table ('/') symbol characters of APRS101 Appendix 2."""
from __future__ import annotations

SYM_BASE = 512
BLACK, WHITE, GRAY, SILVER, RED, MAROON, YELLOW, OLIVE, LIME, GREEN, AQUA, TEAL, BLUE, NAVY, FUCHSIA, PURPLE = range(1, 17)


def _st(fill, stroke=BLACK, width=5):
    return [("FILL", fill), ("STROKE", stroke), ("WIDTH", width)]


def _poly(pts):
    return [("MOVE", pts[0]), ("POLYGON", list(pts[1:]))]


def _line(a, b):
    return [("MOVE", a), ("LINE", b)]


def _rect(x, y, w, h):
    return [("RECT", (x, y), w, h)]


def _circ(x, y, r):
    return [("CIRCLE", (x, y), r)]


def _txt(s, x, y, size=12, color=WHITE):
    return [("TSIZE", size), ("TALIGN", 5), ("TCOLOR", color), ("TEXT", (x, y), s)]


def _star(cx, cy, ro, ri):
    import math
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        r = ro if i % 2 == 0 else ri
        pts.append((round(cx + r * math.cos(a)), round(cy + r * math.sin(a))))
    return _poly(pts)


SYMS = [
    ("pin", None, "Waypoint",
     _st(RED) + _poly([(-8, -14), (0, 0), (8, -14)]) + _circ(0, -18, 10) + _st(WHITE, WHITE, 3) + _circ(0, -18, 4)),
    ("flag", None, "Flag, Red",
     _st(RED) + _line((-8, -15), (-8, 15)) + _poly([(-8, -15), (12, -8), (-8, -1)])),
    ("flag_blue", None, "Flag, Blue",
     _st(BLUE) + _line((-8, -15), (-8, 15)) + _poly([(-8, -15), (12, -8), (-8, -1)])),
    ("triangle", "\\", "Triangle",
     _st(GREEN) + _poly([(0, -13), (13, 10), (-13, 10)])),
    ("square", None, "Square",
     _st(BLUE) + _rect(-10, -10, 20, 20)),
    ("diamond", None, "Diamond",
     _st(YELLOW) + _poly([(0, -13), (12, 0), (0, 13), (-12, 0)])),
    ("star", None, "Star",
     _st(YELLOW) + _star(0, 0, 14, 6)),
    ("dot", "/", "Dot",
     _st(RED) + _circ(0, 0, 8)),
    ("x_mark", ".", "X",
     _st(RED, RED, 9) + _line((-10, -10), (10, 10)) + _line((10, -10), (-10, 10))),
    ("house", "-", "Residence",
     _st(SILVER) + _poly([(-12, 0), (0, -12), (12, 0), (10, 0), (10, 12), (-10, 12), (-10, 0)]) + _st(MAROON) + _rect(-3, 2, 6, 10)),
    ("car", ">", "Car",
     _st(RED) + _poly([(-14, 4), (-12, -3), (-6, -9), (6, -9), (11, -3), (14, 4), (14, 8), (-14, 8)]) + _st(BLACK) + _circ(-8, 9, 4) + _circ(8, 9, 4)),
    ("truck", "k", "Truck",
     _st(OLIVE) + _rect(-15, -8, 18, 14) + _poly([(3, -4), (10, -4), (15, 2), (15, 6), (3, 6)]) + _st(BLACK) + _circ(-9, 8, 4) + _circ(9, 8, 4)),
    ("bicycle", "b", "Bike Trail",
     _st(0, BLACK, 6) + _circ(-9, 6, 7) + _circ(9, 6, 7) + _line((-9, 6), (-2, -6)) + _line((-2, -6), (9, 6)) + _line((-2, -6), (6, -6))),
    ("boat", "s", "Boat Ramp",
     _st(BLUE) + _poly([(-14, 4), (14, 4), (8, 12), (-8, 12)]) + _st(WHITE) + _poly([(0, -14), (0, 2), (11, 2)])),
    ("aircraft", "'", "Airport",
     _st(NAVY) + _poly([(0, -14), (3, -4), (14, 3), (14, 6), (3, 3), (2, 10), (6, 13), (6, 15), (0, 13), (-6, 15), (-6, 13), (-2, 10), (-3, 3), (-14, 6), (-14, 3), (-3, -4)])),
    ("helicopter", "X", "Helipad",
     _st(NAVY) + _circ(-2, 3, 7) + _line((-2, -5), (-2, -9)) + _st(NAVY, NAVY, 6) + _line((-14, -9), (10, -9)) + _line((4, 3), (14, -2))),
    ("hospital", "h", "Hospital",
     _st(WHITE) + _rect(-12, -12, 24, 24) + _st(RED, RED, 3) + _rect(-3, -9, 6, 18) + _rect(-9, -3, 18, 6)),
    ("red_cross", "+", "First Aid",
     _st(RED, WHITE, 5) + _poly([(-4, -13), (4, -13), (4, -4), (13, -4), (13, 4), (4, 4), (4, 13), (-4, 13), (-4, 4), (-13, 4), (-13, -4), (-4, -4)])),
    ("fire", ":", "Fire",
     _st(RED) + _poly([(0, -15), (6, -6), (11, 0), (9, 9), (0, 14), (-9, 9), (-11, 0), (-5, -6)]) + _st(YELLOW, YELLOW, 3) + _poly([(0, 0), (5, 8), (0, 12), (-5, 8)])),
    ("police", "P", "Police Station",
     _st(BLUE) + _poly([(-11, -12), (11, -12), (11, 2), (0, 14), (-11, 2)]) + _st(YELLOW, YELLOW, 3) + _star(0, -2, 7, 3)),
    ("school", "K", "School",
     _st(YELLOW) + _poly([(-13, -2), (0, -13), (13, -2)]) + _rect(-11, -2, 22, 14) + _st(MAROON, MAROON, 3) + _rect(-3, 3, 6, 9)),
    ("tent", ";", "Campground",
     _st(GREEN) + _poly([(0, -13), (14, 12), (-14, 12)]) + _st(BLACK, BLACK, 3) + _poly([(0, 0), (5, 12), (-5, 12)])),
    ("shelter", "z", "Shelter",
     _st(TEAL) + _poly([(-14, 0), (0, -13), (14, 0)]) + _rect(-12, 0, 24, 12) + _st(WHITE, WHITE, 3) + _rect(-6, 3, 12, 9)),
    ("water", "w", "Drinking Water",
     _st(BLUE) + _poly([(0, -14), (9, -2), (10, 4), (6, 11), (-6, 11), (-10, 4), (-9, -2)])),
    ("command_post", "c", "Command Post",
     _st(NAVY) + _rect(-13, -10, 26, 20) + _txt("ICP", 0, 0, 12)),
    ("eoc", "o", "EOC",
     _st(PURPLE) + _circ(0, 0, 12) + _txt("EOC", 0, 0, 8)),
    ("antenna", "r", "Radio Beacon",
     _st(0, BLACK, 6) + _line((0, -12), (0, 13)) + _line((0, -12), (-8, -4)) + _line((0, -12), (8, -4)) + _line((-6, 13), (6, 13))),
    ("yagi", "y", "Yagi",
     _st(0, BLACK, 6) + _line((-14, 0), (14, 0)) + _line((-8, -9), (-8, 9)) + _line((0, -7), (0, 7)) + _line((7, -5), (7, 5)) + _line((12, -3), (12, 3))),
    ("digipeater", "#", "Digipeater",
     _st(GREEN) + _star(0, 0, 14, 7) + _txt("D", 0, 1, 12, BLACK)),
    ("repeater", "n", "Repeater",
     _st(BLACK, BLACK, 6) + _line((0, -2), (0, 14)) + _circ(0, -4, 2) + _st(0, PURPLE, 6) + [("ARC", (0, -4), 8, 640, 256)] + [("ARC", (0, -4), 13, 640, 256)]),
    ("balloon", "O", "Balloon",
     _st(RED) + _circ(0, -5, 9) + _st(BLACK, BLACK, 3) + _line((0, 4), (0, 12))),
    ("weather", "_", "Weather Station",
     _st(AQUA) + _circ(0, 0, 11) + _txt("W", 0, 1, 15, BLACK)),
    ("dish", "`", "Dish",
     _st(0, BLACK, 6) + [("ARC", (0, -2), 12, 128, 384)] + _line((0, -2), (0, 12)) + _line((-5, 13), (5, 13))),
    ("person", "[", "Person",
     _st(RED) + _circ(0, -10, 4) + _st(BLACK, BLACK, 6) + _line((0, -6), (0, 4)) + _line((0, 4), (-6, 13)) + _line((0, 4), (6, 13)) + _line((-8, -2), (8, -2))),
    ("ambulance", "a", "Ambulance",
     _st(WHITE) + _rect(-14, -8, 28, 15) + _st(RED, RED, 3) + _rect(-2, -6, 4, 11) + _rect(-6, -2, 12, 4) + _st(BLACK) + _circ(-8, 9, 3) + _circ(8, 9, 3)),
    ("fire_truck", "f", "Fire Truck",
     _st(RED) + _rect(-15, -8, 30, 14) + _st(WHITE, WHITE, 5) + _line((-12, -3), (8, -3)) + _st(BLACK) + _circ(-9, 8, 4) + _circ(9, 8, 4)),
    ("hotel", "H", "Lodging",
     _st(BLUE) + _rect(-11, -11, 22, 22) + _txt("H", 0, 1, 18)),
    ("aid_station", "A", "Medical Facility",
     _st(RED, WHITE, 5) + _rect(-12, -12, 24, 24) + _st(WHITE, WHITE, 3) + _rect(-3, -8, 6, 16) + _rect(-8, -3, 16, 6)),
    ("summit", None, "Summit",
     _st(OLIVE) + _poly([(-15, 12), (-2, -12), (4, -3), (9, -9), (15, 12)]) + _st(WHITE, WHITE, 3) + _poly([(-2, -12), (-6, -5), (-2, -7), (1, -4)])),
    ("trailhead", None, "Trailhead",
     _st(MAROON) + _line((-4, -14), (-4, 15)) + _poly([(-4, -13), (10, -13), (14, -8), (10, -3), (-4, -3)]) + _txt("TH", 3, -8, 8)),
    ("parking", None, "Parking Area",
     _st(BLUE) + _rect(-11, -11, 22, 22) + _txt("P", 0, 1, 20)),
    ("danger", None, "Danger Area",
     _st(YELLOW) + _poly([(0, -14), (14, 12), (-14, 12)]) + _txt("!", 0, 5, 16, BLACK)),
    ("fuel", None, "Gas Station",
     _st(RED) + _rect(-9, -12, 14, 24) + _st(WHITE, BLACK, 3) + _rect(-6, -9, 8, 8) + _st(0, BLACK, 6) + _line((5, -4), (11, -4)) + _line((11, -4), (11, 6))),
    ("food", None, "Restaurant",
     _st(WHITE) + _circ(0, 0, 10) + _st(0, BLACK, 5) + _line((-4, -6), (-4, 6)) + _line((4, -6), (4, 6)) + _line((0, -6), (0, 6))),
    ("restroom", None, "Restroom",
     _st(BLUE) + _rect(-12, -10, 24, 20) + _txt("WC", 0, 0, 11)),
    ("eyeball", "E", "Observation",
     _st(WHITE) + [("ELLIPSE", (0, 0), 13, 8)] + _st(BLUE) + _circ(0, 0, 5) + _st(BLACK, BLACK, 3) + _circ(0, 0, 2)),
    ("grid", "G", "Grid",
     _st(0, BLACK, 5) + _rect(-11, -11, 22, 22) + _line((-4, -11), (-4, 11)) + _line((4, -11), (4, 11)) + _line((-11, -4), (11, -4)) + _line((-11, 4), (11, 4))),
    ("camera", None, "Photo",
     _st(GRAY) + _rect(-13, -7, 26, 18) + _st(WHITE) + _circ(0, 2, 6) + _st(BLACK, BLACK, 3) + _circ(0, 2, 3)),
    ("atv", "V", "ATV",
     _st(PURPLE) + _rect(-13, -9, 26, 18) + _txt("TV", 0, 0, 12)),
]
SYM_NAMES = [s[0] for s in SYMS]
SYMBOLS = {SYM_BASE + i: s[3] for i, s in enumerate(SYMS)}
BY_NAME = {s[0]: i for i, s in enumerate(SYMS)}
BY_APRS = {s[1]: i for i, s in enumerate(SYMS) if s[1]}      # primary table code -> index
GPX_TO_SYM = {s[2].lower(): i for i, s in enumerate(SYMS)}
GPX_TO_SYM.update({k: BY_NAME[v] for k, v in {
    "pin, red": "pin", "pin, green": "pin", "pin, blue": "pin", "flag": "flag", "flag, green": "triangle",
    "waypoint": "pin", "information": "pin", "parking": "parking", "campsite": "tent", "camp": "tent",
    "scenic area": "camera", "toilet": "restroom", "gas": "fuel", "restaurant": "food"}.items()})
SYM_TO_GPX = {i: s[2] for i, s in enumerate(SYMS)}


def sym_index(x) -> int:
    """name, APRS primary-table code, or index -> symbol index (0 = pin)."""
    if isinstance(x, int):
        return x if 0 <= x < len(SYMS) else 0
    if x in BY_NAME:
        return BY_NAME[x]
    if x in BY_APRS:
        return BY_APRS[x]
    return GPX_TO_SYM.get(str(x).lower(), 0)


def sym_from_gpx(name) -> int:
    """A GPX <sym> string -> symbol index. GPX names win over APRS codes ('X' is Garmin's x-mark, but
    APRS 'X' is a helicopter); unknown strings fall back to the pin."""
    k = str(name).strip().lower()
    return GPX_TO_SYM.get(k, BY_NAME.get(k.replace(" ", "_"), 0))
