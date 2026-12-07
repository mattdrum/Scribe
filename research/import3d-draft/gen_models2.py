"""More generated original test models (CC0): cylinder (lathe test), box (extrude test), vase (profile lathe)."""
from __future__ import annotations
import math
import numpy as np
import gen_models as G


def cylinder():
    mb = G.MB(); G.cylinder(mb, 0, 0, 0, 300, 60, 24)
    return mb.arrays()


def box():
    mb = G.MB(); G.box(mb, 0, 50, 0, 300, 100, 160)
    return mb.arrays()


def vase(seg=32):
    prof = [(0, 0), (50, 0), (70, 40), (60, 120), (30, 200), (35, 260), (45, 300)]
    mb = G.MB()
    verts, faces = [], []
    rings = []
    for r, y in prof:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ring.append(len(verts)); verts.append((r * math.cos(a), y, r * math.sin(a)))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            faces += [(a[k], a[k2], b[k2]), (a[k], b[k2], b[k])]
    # bottom cap
    cb = len(verts); verts.append((0, 0, 0))
    for k in range(seg):
        faces.append((cb, rings[0][(k + 1) % seg], rings[0][k]))
    mb.add(verts, faces)
    return mb.arrays()
