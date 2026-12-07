"""Shared parts for compound library objects (original, CC0): car body without wheels, car windows,
one lattice tower section.  A compound entry only lists placements of these parts (and native primitives)."""
from __future__ import annotations
import math
from recipes import (Entry, nid, lathe, extrude, wire, group, place, repeat, rect, PAINT)


def car_body():
    e = Entry("car-body", "Car body (no wheels)", "car body", "vehicles")
    r = group(e)
    body = extrude(e, [(-450, 60), (450, 60), (450, 170), (250, 190), (170, 320), (-200, 320), (-300, 190),
                       (-450, 170)], 340)
    place(e, r, body)
    e.root = r; e.groups = {"body": "silver"}; return e


def car_windows():
    e = Entry("car-windows", "Car windows", "windows", "vehicles")
    r = group(e)
    # side windows: thin prisms on both flanks of the cabin (cabin sides at z = +-170)
    for z in (-172, 172):
        side = extrude(e, [(-185, 200), (160, 200), (150, 305), (-170, 305)], 4)
        place(e, r, side, (0, 0, z))
    # windscreen / rear window: thin slabs on the slanted front and rear faces of the cabin
    front = extrude(e, [(-300, 190), (-205, 315), (-193, 306), (-288, 182)], 296)
    place(e, r, front)
    rear = extrude(e, [(250, 190), (175, 315), (163, 306), (238, 182)], 296)
    place(e, r, rear)
    e.root = r; e.groups = {"windows": "section-glass"}; return e


def tower_section(seg_h=250, half=110, legs=3, bracing="x"):
    e = Entry("tower-section", "Lattice tower section", "tower section", "radio", {"legs": legs, "bracing": bracing})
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
    place(e, sec, w)
    e.root = sec
    e.groups = {"legs": "galvanized", "bracing": "galvanized"}
    return e


SHARED = [car_body, car_windows, tower_section]
