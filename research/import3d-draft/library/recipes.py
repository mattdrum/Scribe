"""Starter 3D object library: original recipe geometry built from M3_LATHE / M3_EXTRUDE / M3_WIRE / M3_PLACE /
M3_REPEAT and the proposed native primitives.  Model units, y up, base at y = 0, longest side about 1000.
Each entry: name, text fallback, parts (ops), named face groups with a default texture slug, parameters,
Lite flag.  CC0: project-authored geometry."""
from __future__ import annotations
import math

_next = [100]


def nid():
    _next[0] += 1
    return _next[0]


PAINT = 16


class Entry:
    def __init__(self, slug, name, fallback, category, params=None, lite=False):
        self.slug, self.name, self.fallback, self.category = slug, name, fallback, category
        self.params = params or {}
        self.lite = lite
        self.ops = []            # M3_* ops defining the entry
        self.groups = {}         # group name -> default texture slug / colour
        self.root = None

    def add(self, op):
        self.ops.append(op)


def P(yaw=0, pitch=0, roll=0):
    return yaw, pitch, roll


def lathe(e, prof, seg=12, caps=3, paint=PAINT):
    i = nid(); e.add(("M3_LATHE", i, seg, caps, paint, prof)); return i


def extrude(e, poly, depth, paint=PAINT):
    i = nid(); e.add(("M3_EXTRUDE", i, depth, 0, paint, poly)); return i


def wire(e, lines, width=4, paint=PAINT):
    i = nid(); e.add(("M3_WIRE", i, paint, width, lines)); return i


def group(e):
    return nid()


def place(e, gid, child, pos=(0, 0, 0), rot=(0, 0, 0), scale=256, paint=0):
    e.add(("M3_PLACE", gid, child, *pos, *rot, scale, paint, 0))


def repeat(e, gid, child, n, step=(0, 0, 0), rstep=(0, 0, 0), paint=0):
    e.add(("M3_REPEAT", gid, child, n, *step, *rstep, paint))


def rect(w, h, cx=0, cy=0):
    return [(cx - w // 2, cy - h // 2), (cx + w // 2, cy - h // 2), (cx + w // 2, cy + h // 2), (cx - w // 2, cy + h // 2)]


# ==================================================================== radio
def lattice_tower(sections=4, legs=3, bracing="x", seg_h=250, half=110):
    e = Entry("lattice-tower", "Lattice tower", "tower", "radio",
              {"sections": sections, "legs": legs, "bracing": bracing})
    sec = group(e)
    legpts = lambda y, h: [(int(round(h * math.cos(2 * math.pi * k / legs + math.pi / 2))), y,
                            int(round(h * math.sin(2 * math.pi * k / legs + math.pi / 2)))) for k in range(legs)]
    a, b = legpts(0, half), legpts(seg_h, half)
    lines = [[a[k], b[k]] for k in range(legs)]
    for k in range(legs):
        k2 = (k + 1) % legs
        lines.append([a[k], a[k2]])
        if bracing == "x":
            lines.append([a[k], b[k2]]); lines.append([a[k2], b[k]])
        else:
            lines.append([a[k], b[k2]])
    w = wire(e, lines, 3)
    root = group(e)
    repeat(e, root, w, sections, (0, seg_h, 0))
    e.root = root
    e.groups = {"legs": "galvanized", "bracing": "galvanized"}
    return e


def monopole(height=1000):
    e = Entry("monopole", "Monopole tower", "monopole", "radio", {"height": height})
    root = group(e)
    pole = lathe(e, [(0, 0), (40, 0), (22, height), (0, height)], 12)
    base = lathe(e, [(0, 0), (90, 0), (90, 40), (0, 40)], 16)
    place(e, root, pole); place(e, root, base)
    e.root = root
    e.groups = {"pole": "galvanized", "base": "concrete"}
    return e


def yagi(elements=5, boom=1000):
    e = Entry("yagi", "Yagi antenna", "Yagi", "radio", {"elements": elements})
    root = group(e)
    b = extrude(e, rect(24, 24), boom)
    place(e, root, b, (0, 0, 0), (0, 256, 0))
    # elements: reflector longest at the back, directors shorter; horizontal rods across the boom
    lengths = [int(boom * (0.52 - 0.03 * k)) for k in range(elements)]
    z0 = -boom // 2 + 40
    step = (boom - 80) // max(elements - 1, 1)
    for k in range(elements):
        L = lengths[k]
        w = wire(e, [[(-L // 2, 14, 0), (L // 2, 14, 0)]], 4)
        place(e, root, w, (0, 0, z0 + k * step))
    e.root = root
    e.groups = {"boom": "brushed", "elements": "brushed"}
    return e


def dipole():
    e = Entry("dipole", "Dipole antenna", "dipole", "radio")
    root = group(e)
    w = wire(e, [[(-500, 0, 0), (-12, 0, 0)], [(12, 0, 0), (500, 0, 0)]], 4)
    c = lathe(e, [(0, -20), (18, -20), (18, 20), (0, 20)], 8)
    place(e, root, w); place(e, root, c)
    e.root = root
    e.groups = {"wire": "brushed", "centre": "black"}
    return e


def vertical():
    e = Entry("vertical", "Vertical antenna with ground radials", "vertical", "radio")
    root = group(e)
    mast = lathe(e, [(0, 0), (8, 0), (5, 900), (0, 900)], 8)
    place(e, root, mast)
    rad = wire(e, [[(0, 10, 0), (400, -120, 0)]], 4)
    rep = group(e)
    repeat(e, rep, rad, 4, (0, 0, 0), (0, 256, 0))
    place(e, root, rep)
    e.root = root
    e.groups = {"mast": "brushed", "radials": "brushed"}
    return e


def dish():
    e = Entry("dish", "Parabolic dish antenna", "dish", "radio")
    root = group(e)
    prof = [(0, 0)] + [(int(round(r)), int(round(r * r / 900))) for r in range(50, 451, 50)] + [(450, 250)]
    d = lathe(e, prof, 20, caps=0)
    feed = lathe(e, [(0, 0), (10, 0), (10, 260), (0, 260)], 6)
    place(e, root, d, (0, 0, 0), (200, 0, 0))
    place(e, root, feed, (0, 0, 0), (200, 0, 0))
    e.root = root
    e.groups = {"dish": "silver", "feed": "gray"}
    return e


def radio():
    e = Entry("radio", "Desktop transceiver", "radio", "radio")
    root = group(e)
    case = extrude(e, rect(700, 220, 0, 110), 560)
    panel = extrude(e, rect(700, 220, 0, 110), 14)
    disp = extrude(e, rect(280, 80, -120, 150), 6)
    place(e, root, case)
    place(e, root, panel, (0, 0, 285))
    place(e, root, disp, (0, 0, 294))
    for x in (-250, -120, 10):
        k = lathe(e, [(0, 0), (36, 0), (36, 30), (0, 30)], 14)
        place(e, root, k, (x, 40, 287), (256, 0, 0))
    e.root = root
    e.groups = {"case": "gray", "panel": "black", "display": "aqua", "knobs": "black"}
    return e


# ==================================================================== outdoors
def tree_evergreen(height=1000):
    e = Entry("tree-evergreen", "Evergreen tree", "evergreen", "outdoors", {"height": height})
    root = group(e)
    trunk = lathe(e, [(0, 0), (40, 0), (30, height // 4), (0, height // 4)], 8)
    place(e, root, trunk)
    tiers = [(0.46, 0.18, 0.52), (0.36, 0.40, 0.74), (0.24, 0.62, 1.0)]
    for r, y0, y1 in tiers:
        c = lathe(e, [(0, int(y0 * height)), (int(r * height), int(y0 * height)), (0, int(y1 * height))], 12)
        place(e, root, c)
    e.root = root
    e.groups = {"trunk": "bark", "canopy": "pine-needles"}
    return e


def tree_deciduous(height=1000):
    e = Entry("tree-deciduous", "Deciduous tree", "tree", "outdoors", {"height": height})
    root = group(e)
    trunk = lathe(e, [(0, 0), (45, 0), (30, int(0.45 * height)), (0, int(0.45 * height))], 8)
    canopy = lathe(e, [(0, int(0.35 * height)), (int(0.30 * height), int(0.45 * height)), (int(0.36 * height), int(0.65 * height)),
                       (int(0.25 * height), int(0.88 * height)), (0, height)], 14)
    place(e, root, trunk); place(e, root, canopy)
    e.root = root
    e.groups = {"trunk": "bark", "canopy": "leaves"}
    return e


def mountain():
    e = Entry("mountain", "Mountain", "mountain", "outdoors")
    root = group(e)
    m = lathe(e, [(0, 0), (500, 0), (330, 250), (200, 420), (90, 620), (0, 700)], 9)
    place(e, root, m)
    e.root = root
    e.groups = {"rock": "rock", "snow_cap": "snow"}
    return e


def tent():
    e = Entry("tent", "Tent", "tent", "outdoors")
    root = group(e)
    body = extrude(e, [(-300, 0), (300, 0), (0, 380)], 500)
    door = extrude(e, [(-90, 0), (90, 0), (0, 250)], 6)
    place(e, root, body)
    place(e, root, door, (0, 0, 252))
    e.root = root
    e.groups = {"fabric": "burlap", "door": "black"}
    return e


# ==================================================================== buildings and vehicles
def house():
    e = Entry("house", "House", "house", "buildings")
    root = group(e)
    walls = extrude(e, rect(440, 300, 0, 150), 340)
    roof = extrude(e, [(-260, 300), (260, 300), (0, 480)], 380)
    door = extrude(e, rect(80, 150, 0, 75), 6)
    place(e, root, walls); place(e, root, roof); place(e, root, door, (0, 0, 172))
    e.root = root
    e.groups = {"walls": "stucco", "roof": "slate", "door": "oak"}
    return e


def shelter():
    e = Entry("shelter", "Open shelter", "shelter", "buildings")
    root = group(e)
    posts = wire(e, [], 6)
    for x in (-250, 250):
        for z in (-180, 180):
            p = lathe(e, [(0, 0), (14, 0), (14, 300), (0, 300)], 6)
            place(e, root, p, (x, 0, z))
    roof = extrude(e, [(-320, 300), (320, 300), (0, 440)], 440)
    place(e, root, roof)
    e.root = root
    e.groups = {"posts": "oak", "roof": "slate"}
    return e


def truck():
    e = Entry("truck", "Pickup truck", "truck", "vehicles")
    root = group(e)
    chassis = extrude(e, rect(800, 120, 0, 130), 340)
    cab = extrude(e, rect(260, 170, 120, 275), 320)
    bed = extrude(e, rect(380, 90, -200, 235), 340)
    place(e, root, chassis); place(e, root, cab); place(e, root, bed)
    wheel = lathe(e, [(0, -25), (80, -25), (80, 25), (0, 25)], 14)
    for x in (-250, 250):
        for z in (-180, 180):
            place(e, root, wheel, (x, 80, z), (256, 0, 0))
    e.root = root
    e.groups = {"body": "silver", "wheels": "rubber-mat", "windows": "section-glass"}
    return e


def boat():
    e = Entry("boat", "Small boat", "boat", "vehicles")
    root = group(e)
    hull = extrude(e, [(-450, 60), (-380, 0), (330, 0), (450, 90), (450, 130), (-450, 130)], 220)
    cabin = extrude(e, rect(220, 120, -60, 190), 180)
    place(e, root, hull); place(e, root, cabin)
    e.root = root
    e.groups = {"hull": "white", "cabin": "silver"}
    return e


# ==================================================================== basics
def globe():
    e = Entry("globe", "Globe", "globe", "basics")
    root = group(e)
    g = lathe(e, [(0, 0)] + [(int(round(300 * math.sin(math.pi * k / 12))), int(round(300 - 300 * math.cos(math.pi * k / 12)))) for k in range(1, 12)] + [(0, 600)], 20)
    stand = lathe(e, [(0, -80), (140, -80), (140, -50), (30, -30), (30, 0), (0, 0)], 12)
    place(e, root, g); place(e, root, stand)
    e.root = root
    e.groups = {"globe": "map-water", "stand": "oak"}
    return e


def arrow():
    e = Entry("arrow", "Arrow", "arrow", "basics")
    root = group(e)
    a = extrude(e, [(-400, -50), (100, -50), (100, -140), (400, 0), (100, 140), (100, 50), (-400, 50)], 40)
    place(e, root, a, (0, 0, 0), (256, 0, 0))
    e.root = root
    e.groups = {"body": "red"}
    return e


def pin():
    e = Entry("pin", "Map pin", "pin", "basics")
    root = group(e)
    head = lathe(e, [(0, 0), (8, 30), (60, 130), (110, 230), (120, 320), (90, 400), (0, 430)], 14)
    place(e, root, head)
    e.root = root
    e.groups = {"body": "red"}
    return e


def flag():
    e = Entry("flag", "Flag on a pole", "flag", "basics")
    root = group(e)
    pole = lathe(e, [(0, 0), (10, 0), (10, 800), (0, 800)], 8)
    cloth = extrude(e, [(10, 500), (420, 500), (420, 780), (10, 780)], 8)
    place(e, root, pole); place(e, root, cloth)
    e.root = root
    e.groups = {"pole": "galvanized", "cloth": "red"}
    return e


STARTER = [lattice_tower, monopole, yagi, dipole, vertical, dish, radio,
           tree_evergreen, tree_deciduous, mountain, tent,
           house, shelter, truck, boat,
           globe, arrow, pin, flag]
