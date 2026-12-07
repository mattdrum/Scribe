"""STL / 3MF / OBJ -> SCRIBE 3D import pipeline (prototype).

read -> weld/clean -> orient y-up -> fit to model-unit box -> quadric decimation to a triangle count or a
byte budget (binary search on the encoded size) -> snap to the integer grid -> detect lathe / extrude ->
emit M3_* ops in today's encoding; also costs the proposed compact mesh encoding."""
from __future__ import annotations
import numpy as np

import meshio, mesh_tools as MT, compact
from scribe_ops import ops_bytes, zsize


# ------------------------------------------------------------------ sizes of today's encoding

def mesh_ops(v, f, paint=16, mid=1):
    return [("M3_MESH", mid, paint, [tuple(int(round(x)) for x in p) for p in v], [tuple(int(i) for i in t) for t in f])]


def today_bytes(ops):
    b = ops_bytes(ops)
    return len(b), zsize(b)


def compact_bytes(v, f):
    r = compact.measure_compact(v, [tuple(int(i) for i in t) for t in f])
    return r


# ------------------------------------------------------------------ orientation

def orient_up(m: meshio.Mesh, up):
    if up == "z":
        return meshio.zup_to_yup(m)
    return m


# ------------------------------------------------------------------ pipeline

class Model:
    def __init__(self, name, m: meshio.Mesh, up="y", license="", source=""):
        self.name = name
        self.license, self.source = license, source
        m = orient_up(m, up)
        v, f, fc = MT.clean(m.v, m.f, m.fc)
        self.v0, self.f0, self.fc0 = v, f, fc
        self._dec = None

    def fitted(self, box=255):
        return MT.fit_box(self.v0, box)

    def decimator(self):
        if self._dec is None:
            self._dec = MT.Decimator(self.fitted(), self.f0)
        return self._dec

    def at_faces(self, n):
        if n >= len(self.f0):
            v, f = self.fitted(), self.f0
        else:
            v, f, _ = self.decimator().at(n)
        return MT.quantise(v, f)

    def encoded_today(self, n):
        v, f, _ = self.at_faces(n)
        return today_bytes(mesh_ops(v, f))[0], v, f
