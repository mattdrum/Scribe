"""Generated original test models (CC0, project-authored): antenna (ground-plane vertical), radio (transceiver box),
tower (lattice).  Each returns vertices, faces, optional per-face colour.  Also writes binary STL / 3MF for the
importer round-trip."""
from __future__ import annotations
import math, struct, zipfile
import numpy as np


class MB:
    def __init__(self):
        self.v, self.f, self.c, self.g = [], [], [], []

    def add(self, verts, faces, color=None, group=None):
        b = len(self.v)
        self.v.extend([tuple(map(float, p)) for p in verts])
        for f in faces:
            self.f.append(tuple(i + b for i in f))
            self.c.append(color)
            self.g.append(group)

    def arrays(self):
        v = np.array(self.v, float)
        f = np.array(self.f, np.int64)
        c = None
        if any(x is not None for x in self.c):
            c = np.array([x if x is not None else (190, 190, 190) for x in self.c], np.uint8)
        return v, f, c, self.g


def box(mb, cx, cy, cz, sx, sy, sz, color=None, group=None, rot_y=0.0):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    pts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz),
           (-hx, hy, -hz), (hx, hy, -hz), (hx, hy, hz), (-hx, hy, hz)]
    ca, sa = math.cos(rot_y), math.sin(rot_y)
    pts = [(cx + x * ca + z * sa, cy + y, cz - x * sa + z * ca) for x, y, z in pts]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    faces = []
    for q in quads:
        faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    mb.add(pts, faces, color, group)


def cylinder(mb, cx, cz, y0, y1, r, seg=16, color=None, group=None, r_top=None, caps=True):
    rt = r if r_top is None else r_top
    verts, faces = [], []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        verts.append((cx + r * math.cos(a), y0, cz + r * math.sin(a)))
    for k in range(seg):
        a = 2 * math.pi * k / seg
        verts.append((cx + rt * math.cos(a), y1, cz + rt * math.sin(a)))
    for k in range(seg):
        k2 = (k + 1) % seg
        faces += [(k, k2, seg + k2), (k, seg + k2, seg + k)]
    if caps:
        cb = len(verts); verts.append((cx, y0, cz))
        ct = len(verts); verts.append((cx, y1, cz))
        for k in range(seg):
            k2 = (k + 1) % seg
            faces.append((cb, k2, k))
            faces.append((ct, seg + k, seg + k2))
    mb.add(verts, faces, color, group)


def beam(mb, p0, p1, w, color=None, group=None):
    """square-section beam from p0 to p1"""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    d /= L
    up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(d, up); u /= np.linalg.norm(u)
    vv = np.cross(d, u)
    h = w / 2
    pts = []
    for base in (p0, p1):
        for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            pts.append(tuple(base + su * h * u + sv * h * vv))
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    faces = []
    for q in quads:
        faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    mb.add(pts, faces, color, group)


METAL = (170, 175, 180)
DARK = (40, 42, 48)
GALV = (150, 160, 165)


def antenna():
    """ground-plane vertical: mast, 4 drooping radials, base"""
    mb = MB()
    cylinder(mb, 0, 0, 0, 30, 30, 24, DARK, "base")
    cylinder(mb, 0, 0, 30, 600, 6, 12, METAL, "mast")
    for k in range(4):
        a = math.pi / 2 * k
        p0 = (0, 40, 0)
        p1 = (330 * math.cos(a), -120, 330 * math.sin(a))
        beam(mb, p0, p1, 8, METAL, "radials")
    return mb.arrays()


def radio():
    """desktop transceiver: case, front panel, display, knobs, buttons, meter"""
    mb = MB()
    box(mb, 0, 110, 0, 700, 220, 600, (60, 62, 68), "case")
    box(mb, 0, 110, 305, 700, 220, 12, (25, 25, 28), "front_panel")
    box(mb, -120, 150, 313, 300, 90, 4, (20, 90, 110), "display")
    box(mb, 200, 150, 313, 180, 90, 4, (230, 230, 220), "meter")
    for i, x in enumerate((-250, -120, 10)):
        cylinder_z(mb, x, 40, 311, 345, 38, 20, (30, 30, 34), "knobs")
    for i in range(6):
        box(mb, 120 + (i % 3) * 60, 60 - (i // 3) * 40, 313, 44, 26, 6, (90, 90, 96), "buttons")
    return mb.arrays()


def cylinder_z(mb, cx, cy, z0, z1, r, seg=16, color=None, group=None):
    verts, faces = [], []
    for z in (z0, z1):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    for k in range(seg):
        k2 = (k + 1) % seg
        faces += [(k, k2, seg + k2), (k, seg + k2, seg + k)]
    cb = len(verts); verts.append((cx, cy, z0))
    ct = len(verts); verts.append((cx, cy, z1))
    for k in range(seg):
        k2 = (k + 1) % seg
        faces.append((cb, k, k2))
        faces.append((ct, seg + k2, seg + k))
    mb.add(verts, faces, color, group)


def tower(sections=4, seg_h=300, half=120, taper=0.0):
    """three-leg lattice tower, X bracing, solid members (a mesh, not wire)"""
    mb = MB()
    for s in range(sections):
        y0, y1 = s * seg_h, (s + 1) * seg_h
        h0 = half * (1 - taper * s / max(sections, 1))
        h1 = half * (1 - taper * (s + 1) / max(sections, 1))
        legs0 = [(h0 * math.cos(2 * math.pi * k / 3 + math.pi / 2), y0, h0 * math.sin(2 * math.pi * k / 3 + math.pi / 2)) for k in range(3)]
        legs1 = [(h1 * math.cos(2 * math.pi * k / 3 + math.pi / 2), y1, h1 * math.sin(2 * math.pi * k / 3 + math.pi / 2)) for k in range(3)]
        for k in range(3):
            beam(mb, legs0[k], legs1[k], 14, GALV, "legs")
        for k in range(3):
            k2 = (k + 1) % 3
            beam(mb, legs0[k], legs0[k2], 8, GALV, "bracing")
            beam(mb, legs0[k], legs1[k2], 8, GALV, "bracing")
            beam(mb, legs0[k2], legs1[k], 8, GALV, "bracing")
    # top mast
    cylinder(mb, 0, 0, sections * seg_h, sections * seg_h + 250, 8, 8, GALV, "mast")
    return mb.arrays()


def write_stl_binary(path, v, f):
    with open(path, "wb") as fh:
        fh.write(b"SCRIBE prototype generated".ljust(80, b"\0"))
        fh.write(struct.pack("<I", len(f)))
        for t in f:
            p = v[list(t)]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            L = np.linalg.norm(n) or 1
            fh.write(struct.pack("<3f", *(n / L)))
            for q in p:
                fh.write(struct.pack("<3f", *q))
            fh.write(struct.pack("<H", 0))


def write_stl_ascii(path, v, f):
    with open(path, "w") as fh:
        fh.write("solid gen\n")
        for t in f:
            fh.write("facet normal 0 0 0\nouter loop\n")
            for i in t:
                fh.write("vertex %.6f %.6f %.6f\n" % tuple(v[i]))
            fh.write("endloop\nendfacet\n")
        fh.write("endsolid gen\n")
