"""Simple 3D for animation (normative geometry, reference renderer).

Meshes are built at the receiver from compact primitives (lathe, extrude, explicit
mesh, wire polylines) and composed into groups (place/repeat). M3_DRAW projects a
group with the current camera and light and paints faces back to front (painter's
algorithm, two-sided flat Lambert shading). Angles are 1/1024 turn."""
from __future__ import annotations
import math

TAU = 2 * math.pi


def rotm(rx, ry, rz):
    """rotation matrix R = Rz * Ry * Rx (angles in 1/1024 turn)"""
    ax, ay, az = (v / 1024 * TAU for v in (rx, ry, rz))
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    Rx = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    Ry = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    Rz = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    return mm(Rz, mm(Ry, Rx))


def mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def mv(a, v):
    return tuple(a[i][0] * v[0] + a[i][1] * v[1] + a[i][2] * v[2] for i in range(3))


I3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))


class Xf:
    """affine 3D transform: p' = R * s * p + t"""
    def __init__(self, R=I3, s=1.0, t=(0, 0, 0)):
        self.R, self.s, self.t = R, s, t

    def apply(self, p):
        q = mv(self.R, p)
        return (q[0] * self.s + self.t[0], q[1] * self.s + self.t[1], q[2] * self.s + self.t[2])

    def then(self, outer):
        """outer(self(p))"""
        R = mm(outer.R, self.R)
        t = outer.apply(self.t)
        return Xf(R, self.s * outer.s, t)


def _unmetered(_amount):
    pass


class Scene:
    def __init__(self):
        self.meshes = {}       # id -> list of prims ('f', pts, paint) / ('l', pts, paint, width)
        self.groups = {}       # id -> list of (child, Xf, paint, animobj, base angles, pos, scale)
        self.camera = (0, 0, 0)     # yaw, pitch, dist
        self.light = (-128, 96, 80)

    # ---------------------------------------------------------- primitives
    def op(self, n, a, *, charge=_unmetered):
        if n == "M3_LATHE":
            mid, seg, flags, paint, prof = a
            if not prof:
                raise ValueError("Lathe has no profile; object omitted.")
            charge(len(prof) * min(max(seg, 3), 720) * 4)
            self.meshes[mid] = lathe(prof, min(max(seg, 3), 720), flags, paint)   # SPEC 21, as app/core/src/r3d.rs
        elif n == "M3_EXTRUDE":
            mid, depth, flags, paint, poly = a
            charge(8 * len(poly))
            self.meshes[mid] = extrude(poly, depth, paint)
        elif n == "M3_MESH":
            mid, paint, verts, faces = a
            charge(len(verts) + len(faces) + 2 * sum(map(len, faces)))
            if any(not 0 <= i < len(verts) for face in faces for i in face):
                raise ValueError("Mesh contains an out-of-range vertex index; object omitted.")
            self.meshes[mid] = [("f", [verts[i] for i in f], paint) for f in faces]
        elif n == "M3_WIRE":
            mid, paint, width, lines = a
            charge(len(lines) + sum(map(len, lines)))
            self.meshes[mid] = [("l", pl, paint, width) for pl in lines]
        elif n == "M3_PLACE":
            gid, child, tx, ty, tz, rx, ry, rz, sc, paint, aobj = a
            self.groups.setdefault(gid, []).append((child, (rx, ry, rz), (tx, ty, tz), sc / 256, paint, aobj))
        elif n == "M3_REPEAT":
            gid, child, cnt, tx, ty, tz, rx, ry, rz, paint = a
            charge(min(cnt, 10_000))
            for i in range(min(cnt, 10_000)):                  # SPEC 21, as the Rust viewer
                self.groups.setdefault(gid, []).append(
                    (child, (rx * i, ry * i, rz * i), (tx * i, ty * i, tz * i), 1.0, paint, 0))
        elif n == "M3_CAMERA":
            self.camera = a[:3]
        elif n == "M3_LIGHT":
            self.light = a

    def flatten(self, gid, xf, paint_ovr, anim, depth=0, *, charge=_unmetered):
        """-> world-space prims"""
        out = []
        charge(1)
        if depth > 16:
            return out
        if gid in self.meshes:
            for p in self.meshes[gid]:
                charge(1 + len(p[1]))
                pts = [xf.apply(v) for v in p[1]]
                paint = paint_ovr or p[2]
                out.append((p[0], pts, paint, *p[3:]))
        for child, rot, pos, sc, paint, aobj in self.groups.get(gid, []):
            if len(out) > MAX_PRIMS:                         # SPEC 21, as app/core/src/r3d.rs
                break
            r = rot
            if aobj:
                ex = anim(aobj)
                r = (r[0] + ex[0], r[1] + ex[1], r[2] + ex[2])
            local = Xf(rotm(*r), sc, pos)
            branch = self.flatten(child, local.then(xf), paint or paint_ovr, anim, depth + 1, charge=charge)
            charge(len(branch))
            out += branch
        return out

    def view_matrix(self, root_rot):
        """model space -> view space (root rotation, then yaw/pitch); used to place annotations"""
        yaw, pitch, _dist = self.camera
        return mm(mm(rotm(pitch, 0, 0), rotm(0, -yaw, 0)), rotm(*root_rot))

    def to_screen(self, M, p, cx, cy, scale, *, distance=None):
        """one model-space point -> (screen x, screen y, view depth) with the same projection as `project`"""
        q = mv(M, p)
        dist = self.camera[2] if distance is None else distance
        if dist:
            k = dist / max(dist + q[2], 1e-3)
            return (cx + scale * q[0] * k, cy - scale * q[1] * k, q[2])
        return (cx + scale * q[0], cy - scale * q[1], q[2])

    def project(self, gid, root_rot, anim, cx, cy, scale, *, charge=_unmetered):
        """-> list of (kind, screen pts, paint, shade 0..1 or width, depth) sorted far to near"""
        prims = self.flatten(gid, Xf(rotm(*root_rot)), 0, anim, charge=charge)
        charge(sum(1 + len(p[1]) for p in prims) + len(prims) * len(prims).bit_length())
        yaw, pitch, dist = self.camera
        V = mm(rotm(pitch, 0, 0), rotm(0, -yaw, 0))
        ly, lp, amb = self.light
        L = mv(mm(rotm(lp, 0, 0), rotm(0, ly, 0)), (0, 0, -1))
        amb = amb / 255
        out = []
        for p in prims:
            vp = [mv(V, q) for q in p[1]]
            # y is up in model space; screen y is down. Camera looks along +z.
            if dist:
                scr = [(cx + scale * q[0] * dist / max(dist + q[2], 1e-3),
                        cy - scale * q[1] * dist / max(dist + q[2], 1e-3)) for q in vp]
            else:
                scr = [(cx + scale * q[0], cy - scale * q[1]) for q in vp]
            if not vp:
                continue
            z = sum(q[2] for q in vp) / len(vp)
            if p[0] == "f":
                n = normal(vp)
                if n[2] > 0:                    # two-sided: flip towards the viewer
                    n = (-n[0], -n[1], -n[2])
                lam = max(0.0, n[0] * L[0] + n[1] * L[1] + n[2] * L[2])
                out.append(("f", scr, p[2], amb + (1 - amb) * lam, z))
            else:
                out.append(("l", scr, p[2], p[3], z))
        out.sort(key=lambda e: -e[4])
        return out


def normal(pts):
    # Newell's method
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x0, y0, z0 = pts[i]
        x1, y1, z1 = pts[(i + 1) % len(pts)]
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    L = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
    return (nx / L, ny / L, nz / L)


MAX_PRIMS = 200_000


def lathe(prof, seg, flags, paint):
    """profile (r, y) revolved about the y axis in `seg` steps."""
    if not prof:
        return []
    prims = []
    ring = lambda r, y: [(r * math.cos(TAU * k / seg), y, r * math.sin(TAU * k / seg)) for k in range(seg)]
    rings = [ring(r, y) for r, y in prof]
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            k2 = (k + 1) % seg
            quad = [a[k], a[k2], b[k2], b[k]]
            # drop degenerate (r = 0) corners -> triangles
            uniq = []
            for q in quad:
                if not uniq or max(abs(q[i] - uniq[-1][i]) for i in range(3)) > 1e-9:
                    uniq.append(q)
            if len(uniq) > 1 and max(abs(uniq[0][i] - uniq[-1][i]) for i in range(3)) < 1e-9:
                uniq.pop()
            if len(uniq) >= 3:
                prims.append(("f", uniq, paint))
    if flags & 1 and prof[0][0] > 0:
        prims.append(("f", rings[0], paint))
    if flags & 2 and prof[-1][0] > 0:
        prims.append(("f", rings[-1], paint))
    return prims


def extrude(poly, depth, paint):
    z0, z1 = -depth / 2, depth / 2
    front = [(x, y, z1) for x, y in poly]
    back = [(x, y, z0) for x, y in poly]
    prims = [("f", front, paint), ("f", back, paint)]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        prims.append(("f", [front[i], front[j], back[j], back[i]], paint))
    return prims
