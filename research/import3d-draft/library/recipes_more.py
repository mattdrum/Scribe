"""More starter-library recipes (original, CC0) to reach about 64 entries.  Built from the same helpers."""
from __future__ import annotations
import math
from recipes import (Entry, nid, lathe, extrude, wire, group, place, repeat, rect, PAINT)


def _e(slug, name, fb, cat, params=None):
    return Entry(slug, name, fb, cat, params)


# ------------------------------------------------------------------ radio / antennas
def j_pole():
    e = _e("j-pole", "J-pole antenna", "J-pole", "radio")
    r = group(e)
    w = wire(e, [[(-40, 0, 0), (-40, 750, 0)], [(40, 250, 0), (40, 1000, 0)], [(-40, 0, 0), (40, 0, 0)]], 5)
    place(e, r, w); e.root = r; e.groups = {"metal": "brushed"}; return e


def discone():
    e = _e("discone", "Discone antenna", "discone", "radio")
    r = group(e)
    cone = lathe(e, [(0, 0), (300, 400), (300, 400)], 12, caps=0)
    disc = lathe(e, [(0, 420), (220, 420)], 16, caps=3)
    place(e, r, cone); place(e, r, disc); e.root = r; e.groups = {"metal": "brushed"}; return e


def loop_antenna():
    e = _e("magnetic-loop", "Magnetic loop antenna", "loop", "radio")
    r = group(e)
    pts = [(int(300 * math.cos(2 * math.pi * k / 8)), int(380 + 300 * math.sin(2 * math.pi * k / 8)), 0) for k in range(9)]
    w = wire(e, [pts], 8)
    place(e, r, w); e.root = r; e.groups = {"metal": "brushed"}; return e


def quad():
    e = _e("quad-antenna", "Quad antenna", "quad", "radio")
    r = group(e)
    boom = extrude(e, rect(20, 20), 600)
    place(e, r, boom, (0, 0, 0), (0, 256, 0))
    for z, s in ((-250, 300), (250, 280)):
        sq = [(s, s, z), (s, -s, z), (-s, -s, z), (-s, s, z), (s, s, z)]
        w = wire(e, [sq], 5)
        place(e, r, w)
    e.root = r; e.groups = {"boom": "brushed", "loops": "brushed"}; return e


def helical():
    e = _e("helical-antenna", "Helical antenna", "helix", "radio")
    r = group(e)
    pts = []
    for k in range(121):
        a = 2 * math.pi * 5 * k / 120
        pts.append((int(120 * math.cos(a)), int(900 * k / 120), int(120 * math.sin(a))))
    w = wire(e, [pts], 5)
    g = lathe(e, [(0, -10), (300, -10), (300, 0), (0, 0)], 20)
    place(e, r, w); place(e, r, g); e.root = r; e.groups = {"helix": "brushed", "ground": "silver"}; return e


def crank_up(sections=3):
    e = _e("crank-up-tower", "Crank-up tower", "tower", "radio", {"sections": sections})
    from recipes import lattice_tower
    base = lattice_tower(1)
    r = group(e)
    sec_wire = base.ops[0][1]
    e.ops += base.ops[:1]
    repeat(e, r, sec_wire, sections, (0, 220, 0))
    e.root = r; e.groups = base.groups; return e


def guyed_tower(sections=6):
    e = _e("guyed-tower", "Guyed lattice tower", "guyed tower", "radio", {"sections": sections})
    from recipes import lattice_tower
    base = lattice_tower(sections, half=60)
    r = group(e)
    e.ops += base.ops
    place(e, r, base.root)
    top = sections * 250
    guys = []
    for lvl in (top // 2, top):
        for k in range(3):
            a = 2 * math.pi * k / 3
            guys.append([(0, lvl, 0), (int(700 * math.cos(a)), 0, int(700 * math.sin(a)))])
    w = wire(e, guys, 2)
    place(e, r, w)
    e.root = r; e.groups = {"legs": "galvanized", "guys": "silver"}; return e


def handheld():
    e = _e("handheld-radio", "Handheld radio", "HT", "radio")
    r = group(e)
    body = extrude(e, rect(180, 420, 0, 210), 110)
    ant = lathe(e, [(0, 420), (12, 420), (8, 900), (0, 900)], 8)
    disp = extrude(e, rect(130, 80, 0, 330), 6)
    place(e, r, body); place(e, r, ant, (-50, 0, 0)); place(e, r, disp, (0, 0, 57))
    e.root = r; e.groups = {"body": "black", "antenna": "black", "display": "aqua"}; return e


def mobile_radio():
    e = _e("mobile-radio", "Mobile radio", "mobile radio", "radio")
    r = group(e)
    body = extrude(e, rect(500, 140, 0, 70), 420)
    panel = extrude(e, rect(500, 140, 0, 70), 10)
    place(e, r, body); place(e, r, panel, (0, 0, 214))
    k = lathe(e, [(0, 0), (30, 0), (30, 24), (0, 24)], 12)
    place(e, r, k, (-170, 70, 216), (256, 0, 0))
    e.root = r; e.groups = {"body": "black", "panel": "black", "knobs": "silver"}; return e


def amplifier():
    e = _e("amplifier", "RF amplifier", "amplifier", "radio")
    r = group(e)
    body = extrude(e, rect(600, 260, 0, 130), 500)
    place(e, r, body)
    fins = group(e)
    fin = extrude(e, rect(16, 200, 0, 360), 480)
    repeat(e, fins, fin, 8, (70, 0, 0))
    place(e, r, fins, (-245, 0, 0))
    e.root = r; e.groups = {"body": "gray", "fins": "brushed"}; return e


def power_supply():
    e = _e("power-supply", "Power supply", "power supply", "radio")
    r = group(e)
    body = extrude(e, rect(500, 220, 0, 110), 400)
    place(e, r, body)
    m = extrude(e, rect(150, 110, -120, 120), 6)
    place(e, r, m, (0, 0, 202))
    e.root = r; e.groups = {"body": "gray", "meter": "white"}; return e


def tuner():
    e = _e("antenna-tuner", "Antenna tuner", "tuner", "radio")
    r = group(e)
    body = extrude(e, rect(560, 200, 0, 100), 380)
    place(e, r, body)
    for x in (-150, 0, 150):
        k = lathe(e, [(0, 0), (40, 0), (40, 26), (0, 26)], 14)
        place(e, r, k, (x, 90, 192), (256, 0, 0))
    e.root = r; e.groups = {"body": "gray", "knobs": "black"}; return e


def microphone():
    e = _e("microphone", "Desk microphone", "mic", "radio")
    r = group(e)
    base = lathe(e, [(0, 0), (160, 0), (160, 40), (0, 40)], 16)
    stem = lathe(e, [(0, 40), (14, 40), (14, 300), (0, 300)], 8)
    head = lathe(e, [(0, 300), (70, 330), (80, 420), (50, 480), (0, 490)], 14)
    for c in (base, stem, head):
        place(e, r, c)
    e.root = r; e.groups = {"body": "black", "grille": "mesh"}; return e


def key_cw():
    e = _e("cw-key", "CW straight key", "key", "radio")
    r = group(e)
    base = extrude(e, rect(400, 30, 0, 15), 160)
    knob = lathe(e, [(0, 60), (45, 70), (50, 100), (30, 120), (0, 122)], 12)
    arm = extrude(e, rect(300, 16, 0, 50), 20)
    place(e, r, base); place(e, r, arm); place(e, r, knob, (120, 0, 0))
    e.root = r; e.groups = {"base": "black", "knob": "black", "arm": "brushed"}; return e


def headphones():
    e = _e("headphones", "Headphones", "headphones", "radio")
    r = group(e)
    band = [(int(220 * math.cos(math.pi * k / 16)), int(200 + 220 * math.sin(math.pi * k / 16)), 0) for k in range(17)]
    w = wire(e, [band], 14)
    place(e, r, w)
    for x in (-220, 220):
        c = lathe(e, [(0, -30), (90, -30), (90, 30), (0, 30)], 14)
        place(e, r, c, (x, 200, 0), (0, 0, 256))
    e.root = r; e.groups = {"band": "black", "cups": "black"}; return e


def satellite_dish_small():
    e = _e("satellite", "Satellite", "satellite", "space")
    r = group(e)
    body = lathe(e, [(0, -100), (70, -80), (80, 0), (70, 80), (0, 100)], 12)
    panel = extrude(e, rect(360, 80), 10)
    place(e, r, body)
    place(e, r, panel, (-260, 0, 0), (256, 0, 0)); place(e, r, panel, (260, 0, 0), (256, 0, 0))
    e.root = r; e.groups = {"body": "silver", "panels": "navy"}; return e


# ------------------------------------------------------------------ outdoors
def palm():
    e = _e("palm-tree", "Palm tree", "palm", "outdoors")
    r = group(e)
    trunk = lathe(e, [(0, 0), (40, 0), (30, 600), (0, 600)], 8)
    place(e, r, trunk)
    frond = extrude(e, [(0, 0), (380, 40), (420, 0), (380, -40)], 8)
    rep = group(e)
    repeat(e, rep, frond, 7, (0, 0, 0), (0, 146, 0))
    place(e, r, rep, (0, 600, 0), (80, 0, 0))
    e.root = r; e.groups = {"trunk": "bark", "fronds": "leaves"}; return e


def bush():
    e = _e("bush", "Bush", "bush", "outdoors")
    r = group(e)
    b = lathe(e, [(0, 0), (200, 40), (260, 160), (180, 280), (0, 320)], 12)
    place(e, r, b); e.root = r; e.groups = {"foliage": "leaves"}; return e


def rock():
    e = _e("rock", "Rock", "rock", "outdoors")
    r = group(e)
    b = lathe(e, [(0, 0), (260, 0), (300, 90), (220, 200), (80, 240), (0, 250)], 7)
    place(e, r, b); e.root = r; e.groups = {"rock": "rock"}; return e


def cactus():
    e = _e("cactus", "Saguaro cactus", "cactus", "outdoors")
    r = group(e)
    body = lathe(e, [(0, 0), (70, 0), (70, 800), (40, 880), (0, 900)], 12)
    place(e, r, body)
    for s, y in ((1, 400), (-1, 520)):
        arm = lathe(e, [(0, 0), (40, 0), (40, 260), (0, 280)], 8)
        place(e, r, arm, (s * 170, y, 0))
        link = lathe(e, [(0, -20), (36, -20), (36, 20), (0, 20)], 8)
        place(e, r, link, (s * 90, y, 0), (0, 0, 256))
    e.root = r; e.groups = {"body": "green"}; return e


def picnic_table():
    e = _e("picnic-table", "Picnic table", "picnic table", "outdoors")
    r = group(e)
    top = extrude(e, rect(700, 30, 0, 330), 300)
    place(e, r, top)
    for z in (-260, 260):
        b = extrude(e, rect(700, 24, 0, 200), 90)
        place(e, r, b, (0, 0, z))
    for x in (-250, 250):
        leg = extrude(e, [(-20, 0), (20, 0), (140, 320), (100, 320)], 20)
        place(e, r, leg, (x, 0, 0), (0, 0, 0))
    e.root = r; e.groups = {"wood": "oak"}; return e


def campfire():
    e = _e("campfire", "Campfire", "campfire", "outdoors")
    r = group(e)
    logs = extrude(e, rect(300, 40, 0, 20), 40)
    rep = group(e)
    repeat(e, rep, logs, 3, (0, 0, 0), (0, 341, 0))
    place(e, r, rep)
    fl = lathe(e, [(0, 30), (90, 60), (50, 180), (0, 300)], 10)
    place(e, r, fl)
    e.root = r; e.groups = {"logs": "oak", "flame": "yellow"}; return e


def lighthouse():
    e = _e("lighthouse", "Lighthouse", "lighthouse", "outdoors")
    r = group(e)
    t = lathe(e, [(0, 0), (160, 0), (120, 600), (100, 700), (0, 700)], 16)
    lamp = lathe(e, [(0, 700), (110, 700), (110, 820), (0, 900)], 12)
    place(e, r, t); place(e, r, lamp)
    e.root = r; e.groups = {"tower": "white", "lamp": "section-glass"}; return e


def windmill():
    e = _e("wind-turbine", "Wind turbine", "wind turbine", "outdoors")
    r = group(e)
    t = lathe(e, [(0, 0), (40, 0), (18, 900), (0, 900)], 10)
    place(e, r, t)
    blade = extrude(e, [(0, -20), (420, -8), (420, 8), (0, 30)], 10)
    rep = group(e)
    repeat(e, rep, blade, 3, (0, 0, 0), (0, 0, 341))
    place(e, r, rep, (0, 900, 30))
    e.root = r; e.groups = {"tower": "white", "blades": "white"}; return e


# ------------------------------------------------------------------ buildings & vehicles
def barn():
    e = _e("barn", "Barn", "barn", "buildings")
    r = group(e)
    walls = extrude(e, rect(600, 320, 0, 160), 420)
    roof = extrude(e, [(-340, 320), (340, 320), (220, 440), (0, 520), (-220, 440)], 460)
    place(e, r, walls); place(e, r, roof)
    e.root = r; e.groups = {"walls": "red", "roof": "gray"}; return e


def hut():
    e = _e("repeater-hut", "Repeater hut", "hut", "buildings")
    r = group(e)
    walls = extrude(e, rect(500, 300, 0, 150), 400)
    roof = extrude(e, rect(560, 30, 0, 315), 460)
    door = extrude(e, rect(90, 200, 0, 100), 6)
    place(e, r, walls); place(e, r, roof); place(e, r, door, (0, 0, 202))
    e.root = r; e.groups = {"walls": "concrete", "roof": "gray", "door": "gray"}; return e


def cabin():
    e = _e("log-cabin", "Log cabin", "cabin", "buildings")
    r = group(e)
    walls = extrude(e, rect(520, 260, 0, 130), 400)
    roof = extrude(e, [(-300, 260), (300, 260), (0, 440)], 440)
    place(e, r, walls); place(e, r, roof)
    e.root = r; e.groups = {"walls": "oak", "roof": "slate"}; return e


def garage():
    e = _e("garage", "Garage", "garage", "buildings")
    r = group(e)
    walls = extrude(e, rect(600, 300, 0, 150), 500)
    door = extrude(e, rect(400, 240, 0, 120), 6)
    place(e, r, walls); place(e, r, door, (0, 0, 252))
    e.root = r; e.groups = {"walls": "stucco", "door": "gray"}; return e


def fence(posts=6):
    e = _e("fence", "Fence", "fence", "buildings", {"posts": posts})
    r = group(e)
    post = extrude(e, rect(20, 300, 0, 150), 20)
    rep = group(e)
    repeat(e, rep, post, posts, (160, 0, 0))
    place(e, r, rep, (-(posts - 1) * 80, 0, 0))
    for y in (100, 220):
        rail = extrude(e, rect((posts - 1) * 160 + 20, 20, 0, y), 10)
        place(e, r, rail)
    e.root = r; e.groups = {"wood": "oak"}; return e


def water_tower():
    e = _e("water-tower", "Water tower", "water tower", "buildings")
    r = group(e)
    tank = lathe(e, [(0, 600), (220, 640), (240, 800), (180, 900), (0, 940)], 16)
    place(e, r, tank)
    legs = []
    for k in range(4):
        a = math.pi / 2 * k + math.pi / 4
        legs.append([(int(180 * math.cos(a)), 620, int(180 * math.sin(a))), (int(260 * math.cos(a)), 0, int(260 * math.sin(a)))])
    w = wire(e, legs, 8)
    place(e, r, w)
    e.root = r; e.groups = {"tank": "silver", "legs": "galvanized"}; return e


def car():
    e = _e("car-sedan", "Sedan car", "car", "vehicles")
    r = group(e)
    body = extrude(e, [(-450, 60), (450, 60), (450, 170), (250, 190), (170, 320), (-200, 320), (-300, 190), (-450, 170)], 340)
    place(e, r, body)
    wheel = lathe(e, [(0, -30), (85, -30), (85, 30), (0, 30)], 14)
    for x in (-270, 270):
        for z in (-180, 180):
            place(e, r, wheel, (x, 85, z), (256, 0, 0))
    e.root = r; e.groups = {"body": "silver", "wheels": "rubber-mat", "windows": "section-glass"}; return e


def van():
    e = _e("van", "Van", "van", "vehicles")
    r = group(e)
    body = extrude(e, [(-460, 70), (460, 70), (460, 420), (-300, 420), (-460, 260)], 360)
    place(e, r, body)
    wheel = lathe(e, [(0, -30), (90, -30), (90, 30), (0, 30)], 14)
    for x in (-280, 280):
        for z in (-190, 190):
            place(e, r, wheel, (x, 90, z), (256, 0, 0))
    e.root = r; e.groups = {"body": "white", "wheels": "rubber-mat"}; return e


def trailer():
    e = _e("trailer", "Equipment trailer", "trailer", "vehicles")
    r = group(e)
    box_ = extrude(e, rect(700, 300, 0, 260), 340)
    tongue = extrude(e, rect(260, 20, 480, 120), 20)
    place(e, r, box_); place(e, r, tongue)
    wheel = lathe(e, [(0, -30), (90, -30), (90, 30), (0, 30)], 14)
    for z in (-190, 190):
        place(e, r, wheel, (0, 90, z), (256, 0, 0))
    e.root = r; e.groups = {"body": "silver", "wheels": "rubber-mat"}; return e


def helicopter():
    e = _e("helicopter", "Helicopter", "helicopter", "vehicles")
    r = group(e)
    body = lathe(e, [(0, -250), (120, -200), (150, 0), (120, 200), (0, 260)], 14)
    place(e, r, body, (0, 250, 0), (256, 0, 0))
    tail = extrude(e, rect(60, 40, 500, 250), 40)
    place(e, r, tail)
    rot = wire(e, [[(-600, 560, 0), (600, 560, 0)], [(0, 560, -600), (0, 560, 600)]], 6)
    place(e, r, rot)
    e.root = r; e.groups = {"body": "silver", "rotor": "black"}; return e


def sailboat():
    e = _e("sailboat", "Sailboat", "sailboat", "vehicles")
    r = group(e)
    hull = extrude(e, [(-400, 60), (-340, 0), (300, 0), (420, 80), (420, 120), (-400, 120)], 180)
    mast = lathe(e, [(0, 120), (10, 120), (10, 900), (0, 900)], 6)
    sail = extrude(e, [(14, 180), (14, 860), (360, 200)], 6)
    place(e, r, hull); place(e, r, mast); place(e, r, sail)
    e.root = r; e.groups = {"hull": "white", "sail": "white"}; return e


# ------------------------------------------------------------------ basics / signs
def cone_traffic():
    e = _e("traffic-cone", "Traffic cone", "cone", "basics")
    r = group(e)
    c = lathe(e, [(0, 30), (120, 30), (40, 480), (0, 500)], 14)
    b = extrude(e, rect(360, 30, 0, 15), 360)
    place(e, r, c); place(e, r, b)
    e.root = r; e.groups = {"cone": "red", "base": "black"}; return e


def sign_post():
    e = _e("sign-post", "Sign on a post", "sign", "basics")
    r = group(e)
    post = lathe(e, [(0, 0), (12, 0), (12, 600), (0, 600)], 6)
    sign = extrude(e, rect(400, 260, 0, 640), 12)
    place(e, r, post); place(e, r, sign, (0, 0, 10))
    e.root = r; e.groups = {"post": "galvanized", "sign": "yellow"}; return e


def barrel():
    e = _e("barrel", "Barrel", "barrel", "basics")
    r = group(e)
    b = lathe(e, [(0, 0), (180, 0), (210, 120), (220, 250), (210, 380), (180, 500), (0, 500)], 16)
    place(e, r, b); e.root = r; e.groups = {"body": "blue"}; return e


def crate():
    e = _e("crate", "Crate", "crate", "basics")
    r = group(e)
    b = extrude(e, rect(400, 400, 0, 200), 400)
    place(e, r, b); e.root = r; e.groups = {"wood": "oak"}; return e


def generator():
    e = _e("generator", "Portable generator", "generator", "basics")
    r = group(e)
    b = extrude(e, rect(600, 360, 0, 200), 380)
    place(e, r, b)
    e.root = r; e.groups = {"body": "red", "panel": "black"}; return e


def solar_panel():
    e = _e("solar-panel", "Solar panel", "solar panel", "basics")
    r = group(e)
    p = extrude(e, rect(700, 16, 0, 8), 400)
    place(e, r, p, (0, 200, 0), (120, 0, 0))
    for x in (-250, 250):
        leg = lathe(e, [(0, 0), (12, 0), (12, 200), (0, 200)], 6)
        place(e, r, leg, (x, 0, 80))
    e.root = r; e.groups = {"cells": "navy", "frame": "brushed"}; return e


def battery_bank():
    e = _e("battery", "Battery", "battery", "basics")
    r = group(e)
    b = lathe(e, [(0, 0), (90, 0), (90, 380), (0, 380)], 14)
    t = lathe(e, [(0, 380), (30, 380), (30, 410), (0, 410)], 10)
    place(e, r, b); place(e, r, t)
    e.root = r; e.groups = {"body": "silver", "terminal_pos": "silver"}; return e


def bench():
    e = _e("bench", "Bench", "bench", "basics")
    r = group(e)
    seat = extrude(e, rect(700, 24, 0, 220), 200)
    back = extrude(e, rect(700, 180, 0, 380), 20)
    place(e, r, seat); place(e, r, back, (0, 0, -90))
    for x in (-300, 300):
        leg = extrude(e, rect(24, 220, x, 110), 180)
        place(e, r, leg)
    e.root = r; e.groups = {"wood": "oak"}; return e


MORE = [j_pole, discone, loop_antenna, quad, helical, crank_up, guyed_tower, handheld, mobile_radio, amplifier,
        power_supply, tuner, microphone, key_cw, headphones, satellite_dish_small,
        palm, bush, rock, cactus, picnic_table, campfire, lighthouse, windmill,
        barn, hut, cabin, garage, fence, water_tower, car, van, trailer, helicopter, sailboat,
        cone_traffic, sign_post, barrel, crate, generator, solar_panel, battery_bank, bench]
