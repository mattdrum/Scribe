"""Readers for binary/ASCII STL, 3MF and OBJ.  Prototype for the SCRIBE 3D importer.

Every reader returns a `Mesh`: float vertices (N,3), triangle indices (M,3) and an optional
per-face colour (M,3) uint8 in sRGB.  3MF: z-up is kept (SCRIBE model space is y-up, so 3MF
files are rotated by the caller: (x, y, z) -> (x, z, -y))."""
from __future__ import annotations
import struct, zipfile, re
import numpy as np
from dataclasses import dataclass, field
import xml.etree.ElementTree as ET


@dataclass
class Mesh:
    v: np.ndarray                       # (N,3) float
    f: np.ndarray                       # (M,3) int
    fc: np.ndarray | None = None        # (M,3) uint8 sRGB per-face colour, or None
    meta: dict = field(default_factory=dict)


def read_stl(path) -> Mesh:
    data = open(path, "rb").read()
    if data[:5].lower() == b"solid" and b"facet" in data[:2048]:
        return _read_stl_ascii(data.decode("ascii", "replace"))
    n = struct.unpack_from("<I", data, 80)[0]
    if 84 + 50 * n != len(data):        # a binary file may start with "solid" too
        if b"facet" in data:
            return _read_stl_ascii(data.decode("ascii", "replace"))
        raise ValueError("STL size mismatch")
    rec = np.frombuffer(data, dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]), count=n, offset=84)
    tri = rec["v"].reshape(-1, 3, 3).astype(np.float64)
    v = tri.reshape(-1, 3)
    f = np.arange(len(v)).reshape(-1, 3)
    return Mesh(v, f, meta={"format": "stl-binary", "triangles": n})


def _read_stl_ascii(text) -> Mesh:
    nums = re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", text)
    v = np.array(nums, dtype=np.float64)
    f = np.arange(len(v)).reshape(-1, 3)
    return Mesh(v, f, meta={"format": "stl-ascii", "triangles": len(f)})


def _parse_color(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + ((int(s[6:8], 16),) if len(s) == 8 else (255,))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def read_3mf(path) -> Mesh:
    z = zipfile.ZipFile(path)
    model = [n for n in z.namelist() if n.lower().endswith(".model")]
    # main model part: 3D/3dmodel.model by convention
    main = "3D/3dmodel.model" if "3D/3dmodel.model" in z.namelist() else model[0]
    root = ET.fromstring(z.read(main))
    mats = {}       # (pid) -> list of (r,g,b,a)
    objs = {}
    for res in root.iter():
        t = _local(res.tag)
        if t in ("basematerials", "colorgroup"):
            cols = []
            for c in res:
                ct = _local(c.tag)
                if ct in ("base", "color"):
                    cols.append(_parse_color(c.get("displaycolor", c.get("color"))))
            mats[res.get("id")] = cols
    for o in root.iter():
        if _local(o.tag) == "object":
            objs[o.get("id")] = o
    verts_all, faces_all, cols_all = [], [], []
    base = 0
    meta = {"format": "3mf", "materials": {k: len(v) for k, v in mats.items()}}
    def visit(oid, T):
        nonlocal base
        o = objs[oid]
        opid, opindex = o.get("pid"), o.get("pindex")
        for ch in o:
            t = _local(ch.tag)
            if t == "mesh":
                vs, fs, cs = [], [], []
                for part in ch:
                    pt = _local(part.tag)
                    if pt == "vertices":
                        for vx in part:
                            vs.append((float(vx.get("x")), float(vx.get("y")), float(vx.get("z"))))
                    elif pt == "triangles":
                        for tr in part:
                            fs.append((int(tr.get("v1")), int(tr.get("v2")), int(tr.get("v3"))))
                            pid = tr.get("pid", opid)
                            p1 = tr.get("p1", opindex)
                            col = None
                            if pid in mats and p1 is not None:
                                col = mats[pid][int(p1)][:3]
                            elif opid in mats and opindex is not None:
                                col = mats[opid][int(opindex)][:3]
                            cs.append(col)
                vs = np.array(vs, dtype=np.float64).reshape(-1, 3)
                vs = vs @ T[:3, :3].T + T[:3, 3]
                verts_all.append(vs)
                faces_all.append(np.array(fs, dtype=np.int64).reshape(-1, 3) + base)
                cols_all.extend(cs)
                base += len(vs)
            elif t == "components":
                for comp in ch:
                    ct = _mat(comp.get("transform"))
                    visit(comp.get("objectid"), T @ ct)
    build = [b for b in root if _local(b.tag) == "build"]
    items = [i for b in build for i in b if _local(i.tag) == "item"]
    for it in items:
        visit(it.get("objectid"), _mat(it.get("transform")))
    v = np.concatenate(verts_all) if verts_all else np.zeros((0, 3))
    f = np.concatenate(faces_all) if faces_all else np.zeros((0, 3), int)
    fc = None
    if any(c is not None for c in cols_all):
        fc = np.array([c if c is not None else (200, 200, 200) for c in cols_all], dtype=np.uint8)
    return Mesh(v, f, fc, meta)


def _mat(s):
    T = np.eye(4)
    if s:
        a = [float(x) for x in s.split()]      # 3MF: row-major 4x3, row vectors: p' = p * M
        M = np.array(a).reshape(4, 3)
        T[:3, :3] = M[:3, :].T
        T[:3, 3] = M[3, :]
    return T


def read_obj(path) -> Mesh:
    vs, fs = [], []
    for line in open(path):
        if line.startswith("v "):
            vs.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("f "):
            idx = [int(p.split("/")[0]) for p in line.split()[1:]]
            idx = [i - 1 if i > 0 else len(vs) + i for i in idx]
            for k in range(1, len(idx) - 1):
                fs.append((idx[0], idx[k], idx[k + 1]))
    return Mesh(np.array(vs, float), np.array(fs, np.int64), meta={"format": "obj"})


def read_any(path) -> Mesh:
    p = str(path).lower()
    if p.endswith(".stl"):
        return read_stl(path)
    if p.endswith(".3mf"):
        return read_3mf(path)
    if p.endswith(".obj"):
        return read_obj(path)
    raise ValueError(path)


def zup_to_yup(m: Mesh) -> Mesh:
    """3MF/STL are often z-up; SCRIBE model space is y-up."""
    v = m.v[:, [0, 2, 1]].copy()
    v[:, 2] = -v[:, 2]
    return Mesh(v, m.f, m.fc, m.meta)
