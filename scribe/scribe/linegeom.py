"""Receiver geometry for v02-12 §6.2 and ADR 0016 §§7–10.

Coordinates use screen axes, angles and PH use turns, distances use grid units.
A cubic is (p0, c1, c2, p3). Use binary64 throughout, without FMA. Only the
final comparison of flattened vertices rounds to the 1/1024 grid.
"""
from bisect import bisect_right
from dataclasses import dataclass
import json
from math import ceil, floor, sqrt

from .lstyle import MAX_STOPS, MAX_TONES, StyleLimit
from .resources import RESOURCE_ROOT

_SIN = json.loads((RESOURCE_ROOT / "spec/v02/sin1024.json").read_bytes())
MAX_UNITS = 1000
MAX_RAIL = 1000
MAX_CYCLES = 2000
MAX_SAMPLES = 20000
MAX_KNOTS = 4096


def _limit(name, count, maximum):
    if count > maximum:
        raise StyleLimit(f"Line style {name} exceeds {maximum}.")


@dataclass
class PictureBudget:
    """Share across paths. Start a fresh frame with zero animated vertices.

    StyleLimit carries the display notice. Charges are atomic so a caller can
    discard the failing decoration and still draw its base stroke.
    """
    units: int = 0
    shapes: int = 0
    animated_styles: int = 0
    animated_vertices: int = 0
    operations: int = 0

    def add_units(self, count, symbol_ops=0):
        _limit("units per path", count, MAX_UNITS)
        _limit("units per picture", self.units + count, 20000)
        _limit("shapes per picture", self.shapes + count, 100000)
        _limit("symbol unit body", symbol_ops, 256)
        operations = count * symbol_ops
        _limit("expanded operations", self.operations + operations, 5000000)
        self.operations += operations
        self.units += count
        self.shapes += count

    def add_animation(self, styles=0, vertices=0):
        _limit("animated styles", self.animated_styles + styles, 64)
        _limit("animated vertices", self.animated_vertices + vertices, 50000)
        self.animated_styles += styles
        self.animated_vertices += vertices


def sin_turn(turn):
    index = turn * 1024.0
    i = floor(index)
    a = _SIN[i & 1023]
    return (a + (_SIN[(i + 1) & 1023] - a) * (index - i)) / 32768.0


def cos_turn(turn):
    return sin_turn(turn + 0.25)


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def mul(a, k):
    return a[0] * k, a[1] * k


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def length(v):
    return sqrt(dot(v, v))


def unit(v):
    n = length(v)
    return (v[0] / n, v[1] / n) if n else (0.0, 0.0)


def right(v):
    return -v[1], v[0]


def lerp(a, b, t):
    return add(a, mul(sub(b, a), t))


def line(a, b):
    return a, lerp(a, b, 1 / 3), lerp(b, a, 1 / 3), b


def split(c, t=0.5):
    a, b, d = (lerp(p, q, t) for p, q in zip(c, c[1:]))
    e, f = lerp(a, b, t), lerp(b, d, t)
    g = lerp(e, f, t)
    return (c[0], a, e, g), (g, f, d, c[3])


def bezier(c, t):
    if t == 0 or t == 1:
        return c[0] if t == 0 else c[3]
    return split(c, t)[0][3]


def derivative(c, t):
    if t == 0:
        return mul(sub(c[1], c[0]), 3.0)
    if t == 1:
        return mul(sub(c[3], c[2]), 3.0)
    a, b, d = (sub(q, p) for p, q in zip(c, c[1:]))
    return mul(lerp(lerp(a, b, t), lerp(b, d, t), t), 3.0)


def tangent(c, t):
    v = derivative(c, t)
    if v == (0, 0):
        # First nonzero term of the one-sided derivative at a stationary point.
        a, b, d = (sub(q, p) for p, q in zip(c, c[1:]))
        v = lerp(sub(b, a), sub(d, b), t)
        if t == 1:
            v = mul(v, -1.0)
        if v == (0, 0):
            v = sub(add(a, d), mul(b, 2.0))
    return unit(v)


def tolerance(zoom):
    return min(0.05, 0.2 / zoom)


def fit_curve(value, slope, breaks, zoom=1):
    """Hermite cubics between analytic cycle/kink boundaries, in path order.

    Fit one smooth interval at a time for kinks with distinct one-sided slopes.
    Reserve half the geometric error for subsequent flattening.
    """
    tol = tolerance(zoom) * 0.5
    cubics = []

    def visit(a, b, depth=0):
        h = b - a
        p, q = value(a), value(b)
        c = p, add(p, mul(slope(a), h / 3)), sub(q, mul(slope(b), h / 3)), q
        for t in (0.125, 0.25, 0.5, 0.75, 0.875):
            if length(sub(bezier(c, t), value(a + t * h))) > tol:
                m = a + h * 0.5
                if depth == 48 or m == a or m == b:
                    raise StyleLimit("Line style fit exhausted coordinate precision.")
                visit(a, m, depth + 1)
                visit(m, b, depth + 1)
                return
        _limit("fitted cubics", len(cubics) + 1, MAX_SAMPLES)
        cubics.append(c)

    for a, b in zip(breaks, breaks[1:]):
        if b > a:
            visit(a, b)
    return cubics


def _flatness(c):
    # Difference from the chord parameterised as a cubic. By the convex hull
    # property the maximum control-point deviation bounds the whole interval.
    return max(length(sub(c[1], lerp(c[0], c[3], 1 / 3))),
               length(sub(c[2], lerp(c[3], c[0], 1 / 3))))


def flatten(cubics, zoom=1, max_points=MAX_SAMPLES):
    """Ordered vertices, with one copy of each shared endpoint."""
    if not cubics:
        return []
    tol = tolerance(zoom) * 0.5
    points = [cubics[0][0]]
    for cubic in cubics:
        stack = [cubic]
        while stack:
            c = stack.pop()
            if _flatness(c) <= tol:
                _limit("flattened vertices", len(points) + 1, max_points)
                points.append(c[3])
            else:
                a, b = split(c)
                if a == c or b == c:
                    raise StyleLimit("Line style flattening exhausted coordinate precision.")
                stack.extend((b, a))
    return points


# Five-point Gauss-Legendre integral of speed. A table leaf uses the sum of
# the two half-interval integrals, with an absolute error test per interval.
_NODES = (0.0, -0.5384693101056831, 0.5384693101056831,
          -0.9061798459386640, 0.9061798459386640)
_WEIGHTS = (0.5688888888888889, 0.4786286704993665, 0.4786286704993665,
            0.2369268850561891, 0.2369268850561891)


def _integral(c, a, b):
    mid, half = (a + b) * 0.5, (b - a) * 0.5
    total = 0.0
    for node, weight in zip(_NODES, _WEIGHTS):
        total += weight * length(derivative(c, mid + half * node))
    return total * half


def _area(cubics):
    # Twice signed area. The integrand cross(B, B') has degree at most four.
    origin = cubics[0][0]
    total = 0.0
    for c in cubics:
        for node, weight in zip(_NODES, _WEIGHTS):
            t = (1 + node) * 0.5
            total += weight * cross(sub(bezier(c, t), origin), derivative(c, t))
    return total * 0.5


class Spine:
    """One subpath, with a cumulative arc-length table independent of zoom."""

    def __init__(self, cubics, closed=False, origin=(0, 0)):
        cubics = [tuple((float(x), float(y)) for x, y in c) for c in cubics]
        self.cubics = [c for c in cubics if any(p != c[0] for p in c[1:])]
        if cubics:
            origin = cubics[0][0]
        self.closed = closed
        self.origin = self.cubics[0][0] if self.cubics else tuple(origin)
        self.ends = []
        self._linear = []
        self._leaves = []
        self._ends = []
        self.length = 0.0
        for i, c in enumerate(self.cubics):
            straight = c == line(c[0], c[3])
            self._linear.append(straight)
            if straight:
                self._leaves.append((i, 0.0, 1.0, self.length))
                self.length += length(sub(c[3], c[0]))
                self._ends.append(self.length)
                self.ends.append(self.length)
                continue

            def visit(a, b, whole, depth):
                m = (a + b) * 0.5
                left, right_len = _integral(c, a, m), _integral(c, m, b)
                total = left + right_len
                if abs(total - whole) > max(1e-8 * (b - a), 1e-14 * total) and depth < 24:
                    visit(a, m, left, depth + 1)
                    visit(m, b, right_len, depth + 1)
                else:
                    self._leaves.append((i, a, b, self.length))
                    self.length += total
                    self._ends.append(self.length)

            visit(0.0, 1.0, _integral(c, 0, 1), 0)
            self.ends.append(self.length)
        self.clockwise = bool(closed and self.cubics and _area(self.cubics) >= 0)
        self.corners = []
        for i in range(0 if closed else 1, len(self.cubics)):
            if dot(tangent(self.cubics[i - 1], 1), tangent(self.cubics[i], 0)) < cos_turn(20 / 360):
                self.corners.append(self.ends[i - 1] if i else 0.0)

    @classmethod
    def polyline(cls, points, closed=False):
        pts = [tuple(p) for p in points]
        if not pts:
            return cls([], closed)
        if closed and pts[-1] != pts[0]:
            pts.append(pts[0])
        cubics = [line(a, b) for a, b in zip(pts, pts[1:])]
        return _outline_spine(cubics, closed, True, pts[0])

    def _locate(self, s):
        if self.closed:
            s %= self.length
        if s <= 0:
            return 0, 0.0
        if s >= self.length:
            return len(self.cubics) - 1, 1.0
        j = bisect_right(self._ends, s)
        i, a, b, start = self._leaves[j]
        if s == start:
            return i, a
        # Invert the integral, including on collinear but nonuniform cubics.
        lo, hi = a, b
        mid = a + (b - a) * ((s - start) / (self._ends[j] - start))
        if self._linear[i]:
            return i, mid
        for _ in range(48):
            delta = _integral(self.cubics[i], a, mid) - (s - start)
            if abs(delta) <= 1e-11:
                return i, mid
            if delta < 0:
                lo = mid
            else:
                hi = mid
            speed = length(derivative(self.cubics[i], mid))
            step = mid - delta / speed if speed else lo
            mid = step if lo < step < hi else (lo + hi) * 0.5
        return i, (lo + hi) * 0.5

    def at(self, s):
        """Return (x, y, tx, ty). Vertices use the outgoing derivative."""
        if not self.length:
            return *self.origin, 1.0, 0.0
        i, t = self._locate(s)
        c = self.cubics[i]
        return *bezier(c, t), *tangent(c, t)

    def point(self, s, offset=0.0):
        x, y, tx, ty = self.at(s)
        return x - ty * offset, y + tx * offset

    def side_signs(self, side, k=0):
        """Right-normal multipliers for pattern flags 0–7; centred uses zero."""
        outside = 1 if self.closed and not self.clockwise else -1
        signs = ((-1,), (1,), (-1, 1), (1 if k % 2 else -1,), (0,),
                 (outside,), (-outside,), (outside,))
        return signs[side & 7]

    def miter_normal(self, s):
        """Single right normal for wave displacement at a corner (miter 3)."""
        if not self.length:
            return (0.0, 1.0)
        i, t = self._locate(s)
        n = right(tangent(self.cubics[i], t))
        if t != 0 or (i == 0 and not self.closed):
            return n
        before = right(tangent(self.cubics[i-1], 1))
        axis = unit(add(before, n))
        return mul(axis, 1 / max(1 / 3, dot(axis, n)))

    def travel(self, reverse=False, start=0):
        """Apply closed-field reverse, then the distance to the new seam."""
        if not self.closed:
            return self
        cubics = self.cubics
        if reverse:
            cubics = [c[::-1] for c in reversed(cubics)]
        result = Spine(cubics, self.closed, self.origin) if reverse else self
        if start and result.length:
            i, t = result._locate(start)
            a, b = split(result.cubics[i], t)
            result = Spine([b] + result.cubics[i+1:] + result.cubics[:i] + [a], True)
        return result


def _outline_spine(cubics, closed, normalize, origin):
    if closed and normalize and cubics and _area(cubics) < 0:
        cubics = [c[::-1] for c in reversed(cubics)]
    return Spine(cubics, closed, origin)


def path_spines(segments, *, normalize=True):
    """Consume geom.PathState's absolute M/L/Q/C/Z, one spine per subpath."""
    result = []
    cubics = []
    start = current = None
    for op, *points in segments:
        points = [tuple(p) for p in points]
        if op == "M":
            if cubics:
                result.append(Spine(cubics))
            cubics = []
            start = current = points[0]
        elif op == "Z":
            if current != start:
                cubics.append(line(current, start))
            result.append(_outline_spine(cubics, True, normalize, start))
            cubics = []
            current = start
        else:
            end = points[-1]
            if op == "L":
                c = line(current, end)
            elif op == "Q":
                c = current, lerp(current, points[0], 2/3), lerp(end, points[0], 2/3), end
            elif op == "C":
                c = (current, *points)
            else:
                raise ValueError(op)
            cubics.append(c)
            current = end
    if cubics:
        result.append(Spine(cubics))
    return result


def _arc(cx, cy, rx, ry, start, sweep, zoom):
    # Split into at most quarter-turn arcs. Subdivide large radii further so
    # the circle-to-cubic error (<= .00028*r for a quadrant, sixth order)
    # consumes less than one quarter of the output tolerance.
    n = max(1, ceil(abs(sweep) * 4))
    _limit("arc pieces", n, MAX_SAMPLES)
    quadrant_error = max(rx, ry) * 0.00028
    pieces = 1
    while quadrant_error > min(1e-6, tolerance(zoom) * 0.25):
        pieces *= 2
        quadrant_error /= 64.0
    _limit("arc pieces", n * pieces, MAX_SAMPLES)
    cubics = []

    def point(p):
        return cx + rx * p[0], cy + ry * p[1]

    def visit(a, b, count):
        if count > 1:
            mid = unit(add(a, b))
            visit(a, mid, count // 2)
            visit(mid, b, count // 2)
            return
        # tan(theta/4) = sin(theta)/(1 + cos(theta) + sqrt(2+2*cos(theta))).
        den = 1.0 + dot(a, b)
        k = (4 / 3) * cross(a, b) / (den + sqrt(2 * den))
        cubics.append((point(a), point(add(a, mul(right(a), k))),
                       point(sub(b, mul(right(b), k))), point(b)))

    def direction(t):
        return unit((cos_turn(t), sin_turn(t)))

    a = direction(start)
    for i in range(1, n + 1):
        b = direction(start + sweep * i / n)
        visit(a, b, pieces)
        a = b
    return cubics


def ellipse(cx, cy, rx, ry, zoom=1):
    return Spine(_arc(cx, cy, rx, ry, 0, 1, zoom), True, (cx + rx, cy))


def circle(cx, cy, r, zoom=1):
    return ellipse(cx, cy, r, r, zoom)


def rect(x, y, width, height, radius=0, zoom=1):
    r = max(0, min(radius, width / 2, height / 2))
    if not r:
        return Spine.polyline([(x, y), (x + width, y), (x + width, y + height),
                               (x, y + height)], True)
    start = p = (x + r, y)
    cubics = []
    for cx, cy, angle in ((x+width-r, y+r, -0.25), (x+width-r, y+height-r, 0),
                          (x+r, y+height-r, 0.25), (x+r, y+r, 0.5)):
        arc = _arc(cx, cy, r, r, angle, 0.25, zoom)
        cubics.append(line(p, arc[0][0]))
        cubics.extend(arc)
        p = arc[-1][-1]
    return Spine(cubics, True, start)


def pie(cx, cy, r, start, sweep, zoom=1):
    """Centre to arc and back, preserving the sign of the sweep (turns)."""
    center = (cx, cy)
    arc = _arc(cx, cy, r, r, start, sweep, zoom)
    return Spine([line(center, arc[0][0]), *arc, line(arc[-1][3], center)], True, center)


@dataclass
class Rail:
    """A flattened offset and centreline intervals where crosspieces are clipped."""
    points: list
    clipped: list
    stations: list  # centreline distance at each joined vertex

    def section(self, a, b):
        """Split paint on the joined rail, keeping bevels at the preceding stop."""
        if not self.points:
            return []

        def cut(s):
            i = bisect_right(self.stations, s)
            if i == 0:
                return self.points[0], 1
            if i == len(self.points) or self.stations[i-1] == s:
                return self.points[i-1], i
            t = (s-self.stations[i-1]) / (self.stations[i]-self.stations[i-1])
            return lerp(self.points[i-1], self.points[i], t), i

        start, i = cut(a)
        end, j = cut(b)
        points = [start, *self.points[i:j]]
        if points[-1] != end:
            points.append(end)
        return points

    def allows_rung(self, s):
        return bool(self.points) and not any(a <= s <= b for a, b in self.clipped)


@dataclass
class _Edge:
    a: tuple
    b: tuple
    direction: tuple
    s0: float
    s1: float
    offset: float


def _offset_edges(spine, distance, zoom, breaks):
    edges = []
    tol = tolerance(zoom) * 0.25
    width = distance if callable(distance) else lambda s: distance

    def sample(c, s0, s1, depth=0):
        d0, d1 = width(s0), width(s1)
        chord = sub(c[3], c[0])
        axis = unit(chord)
        # The derivative is in the cone spanned by the three control edges.
        # Bound the sagitta of the normal arc as well as that of the backbone.
        vectors = [sub(q, p) for p, q in zip(c, c[1:]) if p != q]
        cos_min = min((dot(unit(v), axis) for v in vectors), default=1)
        err = _flatness(c) + max(abs(d0), abs(d1)) * (1 - cos_min)
        if callable(distance):
            err += abs(width((s0 + s1) * 0.5) - (d0 + d1) * 0.5)
        if err > tol:
            if depth == 48:
                raise StyleLimit("Line style rail exhausted coordinate precision.")
            a, b = split(c)
            mid = min(s1, s0 + _integral(a, 0, 1))
            sample(a, s0, mid, depth + 1)
            sample(b, mid, s1, depth + 1)
        elif length(chord):
            normal = right(axis)
            a, b = add(c[0], mul(normal, d0)), add(c[3], mul(normal, d1))
            _limit("rail samples", len(edges) + 1, MAX_RAIL)
            edges.append(_Edge(a, b, unit(sub(b, a)), s0, s1, d1))

    # Split at supplied width-profile stops as well as cubic boundaries.
    knots = sorted({s for s in breaks if 0 < s < spine.length})
    for i, c in enumerate(spine.cubics):
        s0 = spine.ends[i-1] if i else 0.0
        last_t = 0.0
        for s in knots[bisect_right(knots, s0):bisect_right(knots, spine.ends[i])]:
            if s < spine.ends[i]:
                _, t = spine._locate(s)
                first, c = split(c, (t - last_t) / (1 - last_t))
                sample(first, s0, s)
                last_t, s0 = t, s
        sample(c, s0, spine.ends[i])
    if edges and not spine.closed:
        for e, s, end in ((edges[0], 0, False), (edges[-1], spine.length, True)):
            if end:
                e.b = spine.point(s, width(s))
            else:
                e.a = spine.point(s, width(s))
            e.direction = unit(sub(e.b, e.a))
    return edges


def offset_curve(spine, distance, zoom=1, breaks=()):
    """Signed right-of-travel offset. Positive distances inset a clockwise ring.

    Intersect adjacent displaced edges. Bevel outer miters longer than 3d.
    An edge consumed by an inner join is removed and its neighbours rejoined
    before emitting any vertices, including at the seam of a closed ring.
    """
    edges = _offset_edges(spine, distance, zoom, breaks)
    clipped = []
    while edges:
        starts = [e.a for e in edges]
        ends = [e.b for e in edges]
        zones = []
        for j in range(0 if spine.closed else 1, len(edges)):
            i = j - 1
            p, q = edges[i], edges[j]
            delta = sub(q.a, p.b)
            turn = cross(p.direction, q.direction)
            if abs(turn) < 1e-14:
                continue
            u = cross(delta, q.direction) / turn
            v = cross(delta, p.direction) / turn
            meet = add(p.b, mul(p.direction, u))
            inner = u < 0 and v > 0
            if inner or u * u <= 8 * p.offset * p.offset:
                # For a constant offset the miter length is sqrt(d*d + u*u).
                starts[j] = ends[i] = meet
            adjacent = p.s1 == q.s0 or (p.s1 == spine.length and q.s0 == 0)
            if inner and (q.s0 in spine.corners or not adjacent):
                zones.extend(((max(p.s0, p.s1 + u), p.s1), (q.s0, min(q.s1, q.s0 + v))))
        for i, e in enumerate(edges):
            if dot(sub(ends[i], starts[i]), e.direction) <= 0:
                clipped.append((e.s0, e.s1))
                # At an open endpoint there is no further supporting line
                # with which to rejoin. Keep the trim on the surviving arm.
                if not spine.closed and len(edges) > 1:
                    if i == 0:
                        neighbor = edges[1]
                        cut = dot(sub(starts[1], neighbor.a), neighbor.direction)
                        clipped.append((neighbor.s0, min(neighbor.s0 + cut, neighbor.s1)))
                        neighbor.a = starts[1]
                        neighbor.s0 = min(neighbor.s1, neighbor.s0 + cut)
                    elif i == len(edges) - 1:
                        neighbor = edges[i-1]
                        cut = dot(sub(neighbor.b, ends[i-1]), neighbor.direction)
                        clipped.append((max(neighbor.s0, neighbor.s1 - cut), neighbor.s1))
                        neighbor.b = ends[i-1]
                        neighbor.s1 = max(neighbor.s0, neighbor.s1 - cut)
                del edges[i]
                if spine.closed and len(edges) < 3:
                    return Rail([], [(0.0, spine.length)], [])
                break
        else:
            points, stations = [], []
            for a, b, edge in zip(starts, ends, edges):
                if not points or points[-1] != a:
                    points.append(a)
                    stations.append(edge.s0)
                points.append(b)
                stations.append(edge.s1)
            if spine.closed and points[-1] != points[0]:
                points.append(points[0])
                stations.append(spine.length)
            _limit("rail samples", len(points), MAX_RAIL)
            return Rail(points, clipped + zones, stations)
    return Rail([], clipped, [])


def ribbon(spine, first, second, zoom=1, breaks=()):
    """Fill contours: two opposite-winding rings or one butt-ended strip."""
    a = offset_curve(spine, first, zoom, breaks).points
    b = offset_curve(spine, second, zoom, breaks).points[::-1]
    if spine.closed:
        return [ring for ring in (a, b) if ring]
    return [a + b + [a[0]]] if a and b else []


def fitted_period(length, period, closed, nofit=False):
    if period <= 0 or length <= 0:
        return 0.0
    if closed and not nofit:
        return length / max(1, floor(length / period + 0.5))
    return period


def cycle_spans(length, period, phase=0.0, mv=0.0):
    """Yield (absolute k, origin, clipped start, clipped end) for waves/dashes.

    Wave cycle k starts at (k - phase)*period + mv. Reduce the translation
    before stepping so the first partially visible cycle is always included.
    """
    if period <= 0 or length <= 0:
        return
    _limit("cycles per path", ceil(length / period), MAX_CYCLES)
    whole, rem = divmod(mv, period)
    local = phase - rem / period
    first = floor(local)
    origin = (first - local) * period
    for i in range(ceil((length - origin) / period)):
        s = origin + i * period
        a, b = max(0.0, s), min(length, origin + (i + 1) * period)
        if a < b:
            yield first - int(whole) + i, s, a, b


def _snap(spine, s, half):
    if half <= 0 or not spine.corners:
        return s
    # Merge forbidden footprints implicitly. Test their boundaries nearest
    # first; ties go forward. Include the two images straddling the ring seam.
    L = spine.length
    corners = spine.corners
    if spine.closed:
        if 2 * half > L:
            return None
        corners = [c + shift for shift in (-L, 0, L) for c in corners]
    lo, hi = s, s
    for c in reversed(corners):
        if c - half < lo < c + half:
            lo = c - half
    for c in corners:
        if c - half < hi < c + half:
            hi = c + half
    for candidate in sorted((hi, lo), key=lambda p: abs(p - s)):
        if spine.closed:
            candidate %= L
        if 0 <= candidate <= L and all(abs(candidate - c) >= half for c in corners):
            return candidate
    return None


def placements(spine, period, phase=0.0, mv=0.0, *, centered=None, size=0.0,
               nofit=False, snap=False, budget=None):
    """Return (absolute k, arc distance). PH is a fraction of the fitted period.

    The base lattice is (k + phase)*period + mv. Rings default to the
    half-period seam. centered=True also centres open decorations (§7.3).
    Identity is assigned on the lattice before optional corner adjustment.
    """
    L = spine.length
    pp = fitted_period(L, period, spine.closed, nofit)
    if centered is None:
        centered = spine.closed
    if not pp or (centered and not spine.closed and L < period and L < size):
        return []
    if centered:
        n = max(1, floor(L / pp))
        phase += 0.5 if spine.closed else (L - (n - 1) * pp) / (2 * pp)
    whole, rem = divmod(mv, pp)
    first = ceil(-phase - rem / pp)
    s0 = (first + phase) * pp + rem
    if spine.closed and not nofit:
        count = max(1, floor(L / period + 0.5))
    elif spine.closed:
        count = ceil((L - s0) / pp)
    else:
        count = floor((L - s0) / pp) + 1
    _limit("units per path", count, MAX_UNITS)
    out = []
    for i in range(count):
        s = s0 + i * pp
        if s < 0 or s > L or (spine.closed and s == L):
            continue
        anchor = _snap(spine, s, size * 0.5) if snap else s
        if anchor is not None:
            out.append((first - int(whole) + i, anchor))
    if budget is not None:
        budget.add_units(len(out))
    return out


def waveform_samples(cycles, count):
    """Budget for an analytic path, including the minimum 8 samples/cycle."""
    _limit("cycles per path", cycles, MAX_CYCLES)
    count = max(count, ceil(cycles * 8))
    _limit("waveform samples", count, MAX_SAMPLES)
    return count


def frame_time(seconds):
    """Presentation time for the 30 fps playback scheduler."""
    return floor(max(0.0, seconds) * 30) / 30


@dataclass(frozen=True)
class Motion:
    mv: float
    direction: int
    both_markers: bool


def motion(speed=0, seconds=0.0, *, animate=False, period=1.0, cycles=False,
           ac=0, track=None):
    """Grid displacement; speed and optional TRACK 9 are in wire eighths.

    Playback calls with a presentation time. A still, including AC, always
    keeps the authored PH and adds zero displacement. AC half-periods are 10ms.
    """
    _limit("absolute speed", abs(speed), 2047)
    if not animate or (track is None and speed == 0):
        return Motion(0.0, 0, bool(ac))
    direction = 1 if speed >= 0 else -1
    if track is not None:
        direction = 0  # A single track position carries no velocity.
        displacement = track / 8
    else:
        elapsed = max(0.0, seconds)
        if ac:
            ticks = (elapsed * 100) % (2 * ac)
            if ticks >= ac:
                direction = -direction
                ticks = 2 * ac - ticks
            elapsed = ticks / 100
        displacement = (speed / 8) * elapsed
    return Motion(displacement * period if cycles else displacement, direction, False)


def xorshift32(x):
    x = (x & 0xffffffff) or 1
    x ^= (x << 13) & 0xffffffff
    x ^= x >> 17
    return x ^ ((x << 5) & 0xffffffff)


def unit_stream(seed, kind, k):
    """Unsigned states; divide a draw by 2**32 for a fraction in [0,1)."""
    x = (seed * 0x9e3779b1 + kind * 0x85ebca6b + (k + 1) * 0xc2b2ae35) & 0xffffffff
    for _ in range(3):
        x = xorshift32(x)
    while True:
        x = xorshift32(x)
        yield x


def value_noise(seed, kind, s, wavelength):
    u = s / wavelength
    j = floor(u)
    f = u - j
    f = f * f * (3 - 2 * f)
    a = next(unit_stream(seed, kind, j)) / 2147483648.0 - 1
    b = next(unit_stream(seed, kind, j + 1)) / 2147483648.0 - 1
    return a * (1 - f) + b * f


def noise_knots(seed, count):
    """ADR 0016 linear noise lattice, one high byte per half wavelength."""
    _limit("noise knots", count, MAX_KNOTS)
    knots = []
    for _ in range(count):
        seed = xorshift32(seed)
        knots.append(((seed >> 24) - 127.5) / 127.5)
    return knots


def lattice_noise(knots, s, wavelength):
    """Interpolate a bounded linear noise lattice, clamping at either end."""
    if not knots:
        return 0.0
    u = min(max(2 * s / wavelength, 0), len(knots) - 1)
    i = floor(u)
    a, b = knots[i], knots[min(i + 1, len(knots) - 1)]
    return a + (b - a) * (u - i)


def tone(tones, index, stroke, gap=False):
    """Resolve a unit/stripe's index or a dash array element's absolute index."""
    _limit("tone paints", len(tones), MAX_TONES)
    if len(tones) == 1:
        return tones[0] if gap else stroke
    if tones:
        return tones[index % len(tones)]
    return None if gap else stroke


def _stops(stops, s, length):
    # Duplicated offsets form a hard transition. Last stop at the offset wins.
    _limit("paint/profile stops", len(stops), MAX_STOPS)
    offset = 255 * min(max(s / length, 0), 1) if length else 0.0
    ordered = sorted(stops, key=lambda pair: pair[0])
    i = bisect_right([p[0] for p in ordered], offset)
    if i == 0 or i == len(ordered):
        v = ordered[0 if i == 0 else -1][1]
        return v, v, 0.0
    (a, v), (b, w) = ordered[i-1:i+1]
    return v, w, (offset - a) / (b - a)


def pathgrad(stops, s, length, stroke):
    """Sample resolved straight RGBA8 stops along the original centreline."""
    if not stops:
        return stroke
    a, b, t = _stops(stops, s, length)
    return tuple(floor(x + (y - x) * t + 0.5) for x, y in zip(a, b))


def width_profile(stops, s, length, width):
    if not stops:
        return width
    a, b, t = _stops(stops, s, length)
    return (a + (b - a) * t) / 2


def capjoin(packed):
    """Numeric CAPJOIN selectors: butt/round/square and miter/round/bevel."""
    return min(packed & 3, 2), min((packed >> 2) & 3, 2)


def glow(width, radius, stroke, paint=None):
    """Understrokes, widest first. Radius is in wire half-units."""
    _limit("glow radius", radius, 64)
    if not radius:
        return []
    r, g, b, alpha = paint if paint is not None else (*stroke[:3], 80)
    return [(width + radius, (r, g, b, alpha // 2)),
            (width + radius * 0.5, (r, g, b, alpha))]
