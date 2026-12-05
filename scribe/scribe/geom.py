"""Shared path geometry: converts SCRIBE path ops to absolute M/L/C/Q/Z segments.
Used by both the raster renderer and the SVG writer so they agree exactly."""
from __future__ import annotations
import math


def catmull_to_cubics(pts, closed=False):
    """Uniform Catmull-Rom (tension 0.5). pts: list of points the curve passes through.
    Open: end tangents use duplicated end points. Returns list of (p0,c1,c2,p3)."""
    n = len(pts)
    out = []
    if n < 2:
        return out
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        if closed:
            p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        else:
            p0 = pts[i - 1] if i > 0 else pts[i]
            p1, p2 = pts[i], pts[i + 1]
            p3 = pts[i + 2] if i + 2 < n else pts[i + 1]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append((p1, c1, c2, p2))
    return out


def bspline_to_cubics(ctrl, closed=False):
    """Uniform cubic B-spline. Open = clamped by tripling end control points."""
    if closed:
        q = list(ctrl) + list(ctrl[:3])
    else:
        q = [ctrl[0], ctrl[0]] + list(ctrl) + [ctrl[-1], ctrl[-1]]
    out = []
    for i in range(len(q) - 3):
        b0, b1, b2, b3 = q[i:i + 4]
        p0 = ((b0[0] + 4 * b1[0] + b2[0]) / 6, (b0[1] + 4 * b1[1] + b2[1]) / 6)
        c1 = ((2 * b1[0] + b2[0]) / 3, (2 * b1[1] + b2[1]) / 3)
        c2 = ((b1[0] + 2 * b2[0]) / 3, (b1[1] + 2 * b2[1]) / 3)
        p3 = ((b1[0] + 4 * b2[0] + b3[0]) / 6, (b1[1] + 4 * b2[1] + b3[1]) / 6)
        out.append((p0, c1, c2, p3))
    if closed:
        out = out[:len(ctrl)]
    return out


class PathState:
    """Accumulates segments for a path from path ops."""
    def __init__(self, start):
        self.segs = [("M", start)]
        self.cp = start
        self.start = start
        self.last_c = None       # last cubic c2 (for S)
        self.last_q = None       # last quad control (for T)

    def _reset_ctl(self):
        self.last_c = self.last_q = None

    def op(self, name, a):
        cp = self.cp
        if name == "P_MOVE":
            if self.segs and self.segs[-1][0] == "M":
                self.segs.pop()
            self.segs.append(("M", a)); self.cp = self.start = a; self._reset_ctl()
        elif name == "P_LINE":
            self.segs.append(("L", a)); self.cp = a; self._reset_ctl()
        elif name == "P_LINES":
            for p in a:
                self.segs.append(("L", p))
            if a:
                self.cp = a[-1]
            self._reset_ctl()
        elif name in ("P_CUBIC", "P_CUBICS"):
            for c1, c2, e in ([a] if name == "P_CUBIC" else a):
                self.segs.append(("C", c1, c2, e)); self.cp = e; self.last_c = c2
            self.last_q = None
        elif name in ("P_SCUBIC", "P_SCUBICS"):
            for c2, e in ([a] if name == "P_SCUBIC" else a):
                cp = self.cp
                c1 = (2 * cp[0] - self.last_c[0], 2 * cp[1] - self.last_c[1]) if self.last_c else cp
                self.segs.append(("C", c1, c2, e)); self.cp = e; self.last_c = c2
            self.last_q = None
        elif name in ("P_QUAD", "P_QUADS"):
            for c, e in ([a] if name == "P_QUAD" else a):
                self.segs.append(("Q", c, e)); self.cp = e; self.last_q = c
            self.last_c = None
        elif name in ("P_TQUAD", "P_TQUADS"):
            for e in ([a] if name == "P_TQUAD" else a):
                cp = self.cp
                c = (2 * cp[0] - self.last_q[0], 2 * cp[1] - self.last_q[1]) if self.last_q else cp
                self.segs.append(("Q", c, e)); self.cp = e; self.last_q = c
            self.last_c = None
        elif name in ("P_CATMULL", "P_CATMULL_CL"):
            closed = name.endswith("_CL")
            pts = [cp] + list(a)
            cubs = catmull_to_cubics(pts, closed)
            for p0, c1, c2, p3 in cubs:
                self.segs.append(("C", c1, c2, p3))
            if closed:
                self.segs.append(("Z",)); self.cp = cp
            else:
                self.cp = pts[-1]
            self.last_c = cubs[-1][2] if cubs else None; self.last_q = None
        elif name in ("P_BSPLINE", "P_BSPLINE_CL"):
            closed = name.endswith("_CL")
            pts = [cp] + list(a)
            cubs = bspline_to_cubics(pts, closed)
            if not cubs:
                # A degenerate spline contributes nothing; keep the live path.
                self._reset_ctl()
                return
            if closed:
                if self.segs and self.segs[-1][0] == "M":
                    self.segs.pop()
                self.segs.append(("M", cubs[0][0]))
            for p0, c1, c2, p3 in cubs:
                self.segs.append(("C", c1, c2, p3))
            if closed:
                self.segs.append(("Z",)); self.cp = cubs[0][0]
            else:
                self.cp = pts[-1]
            self.last_c = cubs[-1][2] if cubs else None; self.last_q = None
        elif name == "P_CLOSE":
            self.segs.append(("Z",)); self.cp = self.start; self._reset_ctl()
        else:
            raise ValueError(name)


def arc_points(cx, cy, r, start, sweep):
    """start/sweep in 1/1024 turn -> radians"""
    return cx, cy, r, start / 1024 * 2 * math.pi, (start + sweep) / 1024 * 2 * math.pi
