"""Electronic-component recipes and compound examples (original geometry, CC0)."""
from __future__ import annotations
import math
from recipes import (Entry, nid, lathe, extrude, wire, group, place, repeat, rect, PAINT)


def pcb(w=1000, d=600, holes=4):
    e = Entry("pcb", "Printed circuit board", "PCB", "components", {"holes": holes})
    r = group(e)
    b = extrude(e, rect(w, d), 16)
    place(e, r, b, (0, 8, 0), (256, 0, 0))          # board lies flat: extrude axis z -> y
    e.root = r; e.groups = {"board": "green", "pads": "silver"}; return e


def resistor(bands=4):
    e = Entry("resistor-axial", "Axial resistor", "resistor", "components", {"bands": bands})
    r = group(e)
    body = lathe(e, [(0, -110), (40, -110), (45, -90), (45, 90), (40, 110), (0, 110)], 12)
    place(e, r, body, (0, 0, 0), (0, 0, 256))
    lead = wire(e, [[(-260, 0, 0), (-110, 0, 0)], [(110, 0, 0), (260, 0, 0)]], 5)
    place(e, r, lead)
    # colour bands as thin lathe rings
    cols = ["maroon", "black", "red", "gold", "silver"]
    for k in range(bands):
        x = -70 + k * 35
        bd = lathe(e, [(44, -8), (47, -8), (47, 8), (44, 8)], 12, caps=0)
        place(e, r, bd, (x, 0, 0), (0, 0, 256))
    e.root = r
    e.groups = {"body": "silver", "leads": "silver"}
    for k in range(bands):
        e.groups[f"band{k + 1}"] = cols[k]
    return e


def capacitor_elec():
    e = Entry("capacitor-electrolytic-radial", "Radial electrolytic capacitor", "electrolytic cap", "components")
    r = group(e)
    can = lathe(e, [(0, 30), (70, 30), (70, 230), (0, 230)], 14)
    leads = wire(e, [[(-25, 30, 0), (-25, -60, 0)], [(25, 30, 0), (25, -60, 0)]], 5)
    place(e, r, can); place(e, r, leads)
    e.root = r; e.groups = {"can": "blue", "leads": "silver"}; return e


def capacitor_disc():
    e = Entry("capacitor-ceramic-disc", "Ceramic disc capacitor", "disc cap", "components")
    r = group(e)
    d = lathe(e, [(0, -8), (80, -8), (80, 8), (0, 8)], 16)
    place(e, r, d, (0, 110, 0), (256, 0, 0))
    leads = wire(e, [[(-25, 80, 0), (-25, -40, 0)], [(25, 80, 0), (25, -40, 0)]], 5)
    place(e, r, leads)
    e.root = r; e.groups = {"body": "orange", "leads": "silver"}; return e


def diode():
    e = Entry("diode-axial", "Axial diode", "diode", "components")
    r = group(e)
    body = lathe(e, [(0, -70), (35, -70), (35, 70), (0, 70)], 12)
    place(e, r, body, (0, 0, 0), (0, 0, 256))
    band = lathe(e, [(35, 35), (37, 35), (37, 55), (35, 55)], 12, caps=0)
    place(e, r, band, (0, 0, 0), (0, 0, 256))
    leads = wire(e, [[(-220, 0, 0), (-70, 0, 0)], [(70, 0, 0), (220, 0, 0)]], 5)
    place(e, r, leads)
    e.root = r; e.groups = {"body": "black", "band": "silver", "leads": "silver"}; return e


def led(color="red"):
    e = Entry("led-5mm", "LED 5 mm", "LED", "components", {"color": color})
    r = group(e)
    lens = lathe(e, [(0, 60), (50, 60), (50, 170), (35, 210), (0, 225)], 14)
    rim = lathe(e, [(0, 50), (60, 50), (60, 65), (0, 65)], 14)
    leads = wire(e, [[(-25, 50, 0), (-25, -80, 0)], [(25, 50, 0), (25, -80, 0)]], 5)
    for c in (lens, rim, leads):
        place(e, r, c)
    e.root = r; e.groups = {"lens": color, "rim": color, "leads": "silver"}; return e


def transistor():
    e = Entry("transistor-to92", "Transistor TO-92", "transistor", "components")
    r = group(e)
    body = extrude(e, [(-60, 50), (60, 50), (60, 200), (-60, 200)], 70)
    place(e, r, body)
    leads = wire(e, [[(-40, 50, 0), (-40, -60, 0)], [(0, 50, 0), (0, -60, 0)], [(40, 50, 0), (40, -60, 0)]], 5)
    place(e, r, leads)
    e.root = r; e.groups = {"body": "black", "leads": "silver"}; return e


def ic_dip(pins=8):
    e = Entry("ic-dip", "DIP integrated circuit", "IC", "components", {"pins": pins})
    r = group(e)
    n = pins // 2
    L = n * 50
    body = extrude(e, rect(L, 150, 0, 110), 70)
    place(e, r, body)
    pin = extrude(e, rect(14, 40, 0, 20), 8)
    for s in (-1, 1):
        rep = group(e)
        repeat(e, rep, pin, n, (50, 0, 0))
        place(e, r, rep, (-(n - 1) * 25, 0, s * 80))
    e.root = r; e.groups = {"body": "black", "pins": "silver", "mark": "white"}; return e


def crystal():
    e = Entry("crystal", "Crystal (HC-49)", "crystal", "components")
    r = group(e)
    body = extrude(e, [(-55, 30), (55, 30), (55, 200), (30, 230), (-30, 230), (-55, 200)], 40)
    place(e, r, body)
    leads = wire(e, [[(-25, 30, 0), (-25, -60, 0)], [(25, 30, 0), (25, -60, 0)]], 5)
    place(e, r, leads)
    e.root = r; e.groups = {"body": "silver", "leads": "silver"}; return e


def connector():
    e = Entry("connector-bnc", "BNC connector", "BNC", "components")
    r = group(e)
    b = lathe(e, [(0, 0), (60, 0), (60, 120), (45, 140), (45, 180), (0, 180)], 14)
    place(e, r, b)
    e.root = r; e.groups = {"body": "silver"}; return e


def battery_coin():
    e = Entry("battery-coin", "Coin cell battery", "coin cell", "components")
    r = group(e)
    b = lathe(e, [(0, 16), (100, 16), (100, 50), (0, 50)], 18)
    place(e, r, b)
    e.root = r; e.groups = {"body": "silver", "label": "black"}; return e


def switch_slide():
    e = Entry("switch-slide", "Slide switch", "switch", "components")
    r = group(e)
    b = extrude(e, rect(160, 60, 0, 46), 90)
    k = extrude(e, rect(30, 50, 0, 100), 30)
    place(e, r, b); place(e, r, k)
    e.root = r; e.groups = {"body": "black", "knob": "white"}; return e


def tube_octal():
    e = Entry("tube-octal", "Octal vacuum tube", "tube", "components")
    r = group(e)
    base = lathe(e, [(0, 0), (110, 0), (110, 90), (0, 90)], 16)
    glass = lathe(e, [(0, 90), (120, 90), (125, 500), (100, 600), (0, 640)], 18)
    # plate: open-front channel (C profile extruded vertically) so the glowing heater inside is visible
    import math as _m
    Ro, Ri = 70, 62
    ang = [_m.radians(190 + (160 * k / 8)) for k in range(9)]      # back, around to the sides; open at the front
    outer = [(int(round(Ro * _m.cos(t))), -int(round(Ro * _m.sin(t)))) for t in ang]
    inner = [(int(round(Ri * _m.cos(t))), -int(round(Ri * _m.sin(t)))) for t in reversed(ang)]
    plate = extrude(e, outer + inner, 300)
    getter = lathe(e, [(0, 560), (60, 560), (60, 575), (0, 575)], 12)
    heater = lathe(e, [(0, 160), (12, 160), (12, 420), (0, 420)], 6)
    for c in (base, glass, getter, heater):
        place(e, r, c)
    place(e, r, plate, (0, 290, 0), (-256, 0, 0))
    e.root = r
    e.groups = {"base": "black", "glass": "section-glass", "plate": "gray", "getter": "silver", "heater": "yellow"}
    return e


COMPONENTS = [pcb, resistor, capacitor_elec, capacitor_disc, diode, led, transistor, ic_dip, crystal, connector,
              battery_coin, switch_slide, tube_octal]
