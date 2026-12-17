"""Float geometry for the first four built-in line-style families (v02-12).

A Piece is a single paint operation in local grid coordinates. Both receivers
of this module (raster and SVG) use the same flattened vertices. The distances
on the source spine also locate the width profile and path-gradient stops.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass
from functools import lru_cache
import json
from math import ceil, exp, floor, log1p, sqrt, tau

from . import hershey, linegeom as g
from .lstyle import StyleLimit, resolve
from .lstyle_colour import Slot
from .resources import RESOURCE_ROOT

GROUPS = ("General", "Drafting and engineering", "Electrical and RF", "Waveforms")
KINDS = {r["id"]: r for r in json.loads((RESOURCE_ROOT / "spec/v02/linekinds.json").read_bytes())}
BUILTINS = {i: r for i, r in KINDS.items() if r["tier"] == "builtin"}
CATALOGUE = {i: r for i, r in BUILTINS.items() if r["group"] in GROUPS and i < 160}
WAVES = {7, 8, 9, 40, 46, 47, 48, *range(50, 59), *range(79, 90)}
ECG = ((0, 0), (.12, 0), (.17, .18), (.22, 0), (.30, 0), (.33, -.15),
       (.37, 1), (.41, -.35), (.45, 0), (.55, 0), (.62, .3), (.72, 0), (1, 0))


@dataclass
class Piece:
    points: list
    start: float
    end: float
    width: float
    index: int = 0
    gap: bool = False
    filled: bool = False
    closed: bool = False
    opacity: float = 1.0
    continues: bool = False
    ring: bool = False
    colour: int | Slot | tuple[Slot, Slot] | None = None
    start_tangent: tuple | None = None
    end_tangent: tuple | None = None


def paint_chains(pieces):
    """Only paint-stop subdivisions share joins. Distinct units keep their caps."""
    chain = []
    for piece in pieces:
        if chain and not piece.continues:
            yield chain
            chain = []
        chain.append(piece)
    if chain:
        yield chain


def _arc_normals(a, b, radius, tolerance):
    """Circular join from two unit normals (short arc, below a half turn)."""
    mid = g.unit(g.add(a, b))
    if radius * (1 - g.dot(a, mid)) <= tolerance or mid in (a, b, (0, 0)):
        return [a, b]
    return (_arc_normals(a, mid, radius, tolerance)[:-1]
            + _arc_normals(mid, b, radius, tolerance))


def stroke_sections(chain, widths, extra, capjoin, zoom):
    """Joined taper polygons sharing an exact cross-section at each paint stop.

    Return a polygon per paint interval. Same-paint intervals (including glow)
    can be filled together in one operation without antialiasing internal edges.
    """
    points, radii, ends = [], [], []
    for piece, (w0, w1) in zip(chain, widths):
        source = piece.points
        lengths = [g.length(g.sub(q, p)) for p, q in zip(source, source[1:])]
        length = sum(lengths)
        walked = 0.
        for i, p in enumerate(source):
            if i:
                walked += lengths[i-1]
            if not points or g.length(g.sub(p, points[-1])) > 1e-9:
                points.append(p)
                w = w0 + (w1-w0)*(walked/length) if length else w0
                radii.append((w+extra)/2)
        ends.append(len(points)-1)
    if len(points) < 2:
        return [[] for _ in chain]
    ring = chain[0].ring
    cap, join = g.capjoin(capjoin)
    tol = g.tolerance(zoom)/2
    normals = [g.right(g.unit(g.sub(q, p))) for p, q in zip(points, points[1:])]
    first, last = normals[0], normals[-1]
    left, right = [], []
    for i, (p, radius) in enumerate(zip(points, radii)):
        a = normals[i-1] if i else last if ring else first
        b = normals[i] if i < len(normals) else first if ring else last
        axis = g.unit(g.add(a, b))
        cosine = g.dot(axis, b)
        miter = g.mul(axis, 1 / max(1/3, cosine))
        for sign, edge in ((-1, left), (1, right)):
            directions = [miter]
            if sign * g.cross(a, b) < 0 and (join != 0 or cosine < 1/3):
                directions = _arc_normals(a, b, radius, tol) if join == 1 else [a, b]
            edge.append([g.add(p, g.mul(n, sign*radius)) for n in directions])
    def cap_points(i, normal, direction):
        p, r = points[i], radii[i]
        # Trace right to left at the end, left to right at the start.
        a = g.mul(normal, direction)
        b = g.mul(g.right(a), -1)
        c = g.mul(a, -1)
        if ring or cap == 0:
            return []
        if cap == 1:
            arc = _arc_normals(a, b, r, tol)[:-1] + _arc_normals(b, c, r, tol)
            return [g.add(p, g.mul(n, r)) for n in arc]
        return [g.add(p, g.mul(g.add(n, b), r)) for n in (a, c)]

    # Split on the same side of each bevel so its entire join belongs to one
    # interval. Ring caps meet at the travel seam.
    start = 0
    polygons = []
    for j, end in enumerate(ends):
        r = [right[start][-1], *(v for edge in right[start+1:end+1] for v in edge)]
        l = [left[start][-1], *(v for edge in left[start+1:end+1] for v in edge)]
        end_cap = cap_points(-1, last, 1) if j == len(ends)-1 else []
        start_cap = cap_points(0, first, -1) if j == 0 else []
        polygons.append(r + end_cap + l[::-1] + start_cap)
        start = end
    return polygons


def parameters(kind, wire):
    p = {v["code"]: v["default"] for v in BUILTINS[kind]["params"]}
    for key, n in wire.items():
        if key not in p and key not in ("CY", "PH", "BT"):
            continue
        p[key] = n / 2 if key in ("PS", "PP", "GAP", "WD", "DS") else n
    p["PH"] = p.get("PH", 0) / 256
    return p


def outline(segs, shape, zoom):
    if shape:
        name, *args = shape
        if name == "arc":
            cx, cy, r, start, sweep = args
            return [g.Spine(g._arc(cx, cy, r, r, start, sweep, zoom))]
        make = {"circle": g.circle, "ellipse": g.ellipse, "rect": g.rect, "pie": g.pie}.get(name)
        if make:
            return [make(*args, zoom=zoom)]
    return g.path_spines(segs)


def travel(spine, fields):
    flags, *start = fields.get("closed", (0,))
    return spine.travel(flags & 1, start[0] if start else 0)


def _section(sp, a, b):
    """Restrict by true arc length, keeping the original cubic controls."""
    if a <= 0 and b >= sp.length:
        return sp
    i, t = sp._locate(a)
    j, u = sp._locate(b) if b < sp.length else (len(sp.cubics) - 1, 1)
    cs = sp.cubics[i:j+1]
    if u < 1:
        cs[-1] = g.split(cs[-1], u)[0]
    if t:
        cs[0] = g.split(cs[0], t / u if i == j else t)[1]
    return g.Spine(cs)


def _bit(p, kind, k):
    bits = p.get("BT")
    if bits and bits != "seed" and bits[0]:
        i = k % bits[0]
        return (int(bits[1][2*(i//8):2*(i//8)+2], 16) >> (7 - i % 8)) & 1
    return next(g.unit_stream(p.get("SD", 1), kind, k)) >> 31


def _vertices(kind, p, k, ring_cycles):
    """Exact kink and jump positions in one normalised cycle."""
    if kind in (8, 51):
        return ((0, 0), (.25, 1), (.75, -1), (1, 0))
    if kind == 46:
        d = .25 / 1.7
        return ((0, 0), (d, 1), (.5-d, 1), (.5+d, -1), (1-d, -1), (1, 0))
    if kind in (52, 79):
        sign = 1 if kind == 52 else -1
        return ((0, -sign), (1, sign))
    if kind == 58:
        def knot(j):
            if ring_cycles:
                j %= 2 * ring_cycles
            return next(g.unit_stream(p["SD"], kind, j)) / 2147483648.0 - 1
        return ((0, knot(2*k)), (.5, knot(2*k+1)), (1, knot(2*k+2)))
    if kind == 82:
        steps = max(1, p["ST"])
        g.waveform_samples(1, 2 * steps)
        return [(x / steps, 2*i / max(steps-1, 1) - 1)
                for i in range(steps) for x in (i, i+1)]
    if kind == 87:
        return ECG
    if kind in (88, 89):
        v = 1 if _bit(p, kind, k) else -1
        if kind == 88:
            return ((0, v), (1, v))
        return ((0, v), (.5, v), (.5, -v), (1, -v))
    if kind in (50, 53, 85):
        duty = p["DU"] / 255
        if kind == 85:
            if p.get("BT"):
                modulation = _bit(p, kind, k) - .5
            else:
                modulation = next(g.unit_stream(p["SD"], kind, k)) / 4294967296.0 - .5
            duty += modulation * min(duty, 1-duty)
        low = -1 if kind == 50 else 0
        return ((0, 1), (duty, 1), (duty, low), (1, low))
    return ()


def _sine(t):
    """Value and slope of the interpolated normative Q15 sine (turns)."""
    i = floor(t * 1024)
    return g.sin_turn(t), (g.sin_turn((i+1)/1024) - g.sin_turn(i/1024)) * 1024


def _smooth(kind, p, s, u, period, length, mv):
    """Normalised displacement and its derivative with respect to distance."""
    v, d = _sine(u)
    d /= period
    if kind == 54:
        rate = p["DA"] / (16 * period)
        envelope = exp(-rate * s)
        return v * envelope, (d - rate*v) * envelope
    if kind in (55, 56):
        rate = p["MC"] / (8 * length)
        if kind == 55:
            mod, dm = _sine(rate*s + .25)
            depth = p["DP"] / 510
            env = 1 - depth * (1 + mod)
            return v * env, d * env - v * depth * dm * rate
        mod, dm = _sine(rate*s)
        index = p["DP"] / (16 * tau)
        v, d = _sine(u + index*mod)
        return v, d * (1/period + index*dm*rate)
    if kind == 57:
        ratio = max(1, p["RT"]) / 16
        slope = (ratio - 1) / length
        phase = log1p(slope*s) / (period*slope) if slope else s/period
        v, d = _sine(phase + p["PH"] - (mv % period)/period)
        return v, d / (period * (1 + slope*s))
    if kind == 80:
        return (v, d) if u < .5 else (0, 0)
    if kind == 81:
        v, d = _sine(u * .5)
        return v, d / (2*period)
    if kind in (83, 84):
        rate = p["DA"] / 16
        v = exp(-rate * u)
        return (v, -rate*v/period) if kind == 83 else (1-v, rate*v/period)
    if kind == 86:
        sigma = max(1, p["DU"]) / 255
        z = (u - .5) / sigma
        v = exp(-.5*z*z)
        return v, -z*v/(sigma*period)
    if kind == 47:
        v = sqrt(max(0, 4*u*(1-u)))
        return v, 2*(1-2*u)/(v*period) if v else 0
    return v, d


def _curve_frame(c, t):
    """Position, tangent, normal and their arc-length derivatives."""
    v = g.derivative(c, t)
    speed = g.length(v)
    tangent = g.tangent(c, t)
    normal = g.right(tangent)
    e0, e1, e2 = (g.sub(q, p) for p, q in zip(c, c[1:]))
    acc = g.mul(g.lerp(g.sub(e1, e0), g.sub(e2, e1), t), 6)
    curvature = g.cross(tangent, acc) / (speed*speed) if speed else 0
    return g.bezier(c, t), tangent, normal, g.mul(tangent, -curvature), g.mul(normal, curvature)


class _Wave:
    def __init__(self, draw, period, amplitude):
        self.draw = draw
        self.sp = sp = draw.sp
        self.period = period
        self.amp = amplitude
        self.points = []
        self.start = 0.
        self.frame = lru_cache(maxsize=256)(self.frame)
        # Each side of a vertex ends at the same miter. The correction
        # tapers to zero at the next analytic boundary or vertical jump.
        self.joins = []
        for i, c in enumerate(sp.cubics):
            a = sp.ends[i-1] if i else 0
            b = sp.ends[i]
            n0, n1 = g.right(g.tangent(c, 0)), g.right(g.tangent(c, 1))
            self.joins.append((g.sub(sp.miter_normal(a), n0), g.sub(sp.miter_normal(b), n1)))

    def frame(self, i, s):
        sp = self.sp
        c = sp.cubics[i]
        a = sp.ends[i-1] if i else 0
        b = sp.ends[i]
        t = 0 if s <= a else 1 if s >= b else sp._locate(s)[1]
        return _curve_frame(c, t)

    def interval(self, origin, lo, hi, fn):
        sp, kind = self.sp, self.draw.kind
        pp = self.period
        cuts = [lo, *sp.ends[bisect_right(sp.ends, lo):bisect_left(sp.ends, hi)], hi]
        cuts.extend(s for j in range(1, 8) if lo < (s := origin + pp*(j/8)) < hi)
        cuts.sort()
        profile = self.draw.fields.get("profile", ())
        if self.draw.breaks:
            cuts = sorted(set(cuts + self.draw.interior_breaks(lo, hi)))
        for a, b in zip(cuts, cuts[1:]):
            if b <= a:
                continue
            i = min(bisect_right(sp.ends, a), len(sp.ends)-1)
            edge_start = sp.ends[i-1] if i else 0.
            edge_end = sp.ends[i]
            begin = max(lo, edge_start)
            end = min(hi, edge_end)
            n0 = self.joins[i][0] if begin == edge_start else (0., 0.)
            n1 = self.joins[i][1] if end == edge_end else (0., 0.)
            correction_slope = g.mul(g.sub(n1, n0), 1/(end-begin))
            scale = self.amp
            end_scale = scale
            if profile:
                width = self.draw.width
                scale *= g.width_profile(profile, a, sp.length, width) / max(.5, width)
                end_scale *= g.width_profile(profile, b, sp.length, width) / max(.5, width)

            @lru_cache(maxsize=32)
            def sample(t):
                # Regularise the infinite dy/ds at either end of a coil hump.
                f, df = (t*t*(3-2*t), 6*t*(1-t)) if kind == 47 else (t, 1)
                s = a if t == 0 else b if t == 1 else a + (b-a)*f
                u = min(1., max(0., (s-origin)/pp))
                v, dv = fn(s, u)
                amp = scale + (end_scale-scale)*f
                pos, tangent, n, dn, dt = self.frame(i, s)
                n = g.add(n, g.lerp(n0, n1, (s-begin)/(end-begin)))
                dn = g.add(dn, correction_slope)
                offset = -amp*v
                point = g.add(pos, g.mul(n, offset))
                slope = g.add(g.add(tangent, g.mul(dn, offset)),
                              g.mul(n, -amp*dv - v*(end_scale-scale)/(b-a)))
                if kind == 48:
                    sn, ds = _sine(u)
                    point = g.add(point, g.mul(tangent, -amp*sn))
                    slope = g.sub(slope, g.add(g.mul(tangent, amp*ds/pp),
                                               g.mul(dt, amp*sn)))
                deriv = g.mul(slope, (b-a)*df)
                if kind == 47 and t in (0, 1) and (u < 1e-12 or u > 1-1e-12):
                    deriv = g.mul(n, (-1 if t == 0 else 1)*amp*sqrt(12*(b-a)/pp))
                return point, deriv

            curves = g.fit_curve(lambda t: sample(t)[0], lambda t: sample(t)[1],
                                 (0., 1.), self.draw.zoom)
            if self.start_tangent is None:
                self.start_tangent = g.tangent(curves[0], 0)
            self.last_curve = curves[-1]
            pts = g.flatten(curves, self.draw.zoom)
            # Adjacent levels at the same s explicitly draw the normal edge.
            if self.points and pts and g.length(g.sub(self.points[-1], pts[0])) < 1e-10:
                pts = pts[1:]
            self.points.extend(pts)
            g.waveform_samples(0, len(self.points) + self.draw.count)
            if b in self.draw.break_set:
                self.draw.emit(self.points, self.start, b, index=self.index, continues=self.start > 0, ring=sp.closed)
                self.start, self.points = b, [self.points[-1]]

    def build(self, phase, index):
        d, pp, sp = self.draw, self.period, self.sp
        kind, p = d.kind, d.p
        ring_cycles = max(1, floor(sp.length/pp + .5)) if sp.closed and not d.nofit else 0
        self.index = index
        first_piece = len(d.pieces)
        self.start_tangent = None
        for k, origin, lo, hi in g.cycle_spans(sp.length, pp, phase, d.mv):
            verts = _vertices(kind, p, k % ring_cycles if ring_cycles else k, ring_cycles)
            if verts:
                for (a, v), (b, w) in zip(verts, verts[1:]):
                    start, end = max(lo, origin+a*pp), min(hi, origin+b*pp)
                    if start < end and a < b:
                        slope = (w-v)/(b-a)
                        self.interval(origin, start, end, lambda s, u: (v + (u-a)*slope, slope/pp))
            else:
                def fn(s, u):
                    if kind == 48:
                        v, dv = _sine(u+.25)
                        return -v, -dv/pp
                    return _smooth(kind, p, s, u, pp, sp.length, d.mv)
                # Seed the fit at extrema as well as cycle boundaries. FM
                # and short-wavelength chirps can have several per cycle.
                n = 4
                if kind in (55, 56):
                    rate = p["MC"]/8 * pp/sp.length
                    n += ceil(4*rate*(1+p["DP"]/16 if kind == 56 else 1))
                if kind == 57:
                    n = ceil(4/min(1, max(1, p["RT"])/16))
                g.waveform_samples(0, n)
                for j in range(n):
                    a = max(lo, origin + pp*(j/n))
                    b = min(hi, origin + pp*((j+1)/n))
                    if a < b:
                        self.interval(origin, a, b, fn)
        d.emit(self.points, self.start, sp.length, index=index, closed=sp.closed and not d.breaks,
               continues=self.start > 0, ring=sp.closed)
        if len(d.pieces) > first_piece:
            d.pieces[first_piece].start_tangent = self.start_tangent
            d.pieces[-1].end_tangent = g.tangent(self.last_curve, 1)
        self.frame.cache_clear()


_GLYPHS = {
    17: (((0, 0), (0, -1)),),
    18: (((-.35, 0), (.35, -1)),),
    19: (((-.5, 0), (.5, 0)), ((0, -.5), (0, .5))),
    42: (((-1/3, .5), (1/3, -.5)),),
    43: (((0, -.5), (0, .5)),),
    45: (((0, -.5), (0, .5)),),
    73: (((-1/3, .5), (1/3, -.5)),),
    74: (((-.5, .15), (.5, .15)), ((-.32, .42), (.32, .42)), ((-.15, .68), (.15, .68))),
    75: (((.06, -.55), (-.27, .04), (-.05, .04), (-.13, .55), (.28, -.12), (.06, -.12)),),
}
DRAIN = Slot("drain.base", 0x9a6a3a)
HIGH_VOLTAGE = Slot("high_voltage.base", 0xd02a2a)
DATA_LINK = Slot("data_link.base", 0x1f5fd0)
CONDUIT = Slot("conduit.base", 0x1b1f2a)
_DASH_KINDS = {1, 2, 4, 5, 10, 11, 49, 61, 65, 77, 78}


class _Drawing:
    cycle_kinds = WAVES

    def __init__(self, kind, sp, fields, width, zoom, budget, seconds, track, dashoff, charge):
        self.kind, self.sp, self.fields = kind, sp, fields
        self.width, self.zoom, self.budget = width, zoom, budget
        self.charge = charge
        wire = dict(fields.get("params", {}))
        if "geometry" in fields:
            for key, value in zip(("GAP", "PP"), fields["geometry"]):
                wire.setdefault(key, value)
        self.p = parameters(kind, wire)
        self.ps = self.p.get("PS", 0)
        self.pp = self.p.get("PP", 0)
        self.gap = self.p.get("GAP", 0)
        self.nofit = bool(fields.get("closed", (0,))[0] & 2)
        if kind in self.cycle_kinds and self.p.get("CY"):
            self.pp = sp.length / self.p["CY"]
        # Integrate the changing wavelength of a chirp over the path.
        # On a ring, or with CY, fit the integrated cycle count exactly.
        if kind == 57 and self.pp and (self.p.get("CY") or sp.closed and not self.nofit):
            ratio = max(1, self.p["RT"]) / 16
            effective_length = sp.length if ratio == 1 else sp.length * log1p(ratio-1)/(ratio-1)
            count = self.p.get("CY") or max(1, floor(effective_length/self.pp + .5))
            self.pp = effective_length / count
            self.nofit = True
        period = g.fitted_period(sp.length, self.pp, sp.closed, self.nofit)
        self.mv = g.motion(fields.get("motion", 0), g.frame_time(seconds), animate=bool(seconds),
                           period=period, cycles=kind in self.cycle_kinds, ac=fields.get("ac", 0),
                           track=track).mv
        self.dashoff = dashoff
        self.pieces = []
        self.count = 0
        # Split continuous paint at its authored stops in centreline space.
        # Shorter spans approximate a curved gradient by its local tangent.
        cuts = set()
        for key in ("pathgrad", "profile"):
            stops = sorted(fields.get(key, ()))
            for (a, v), (b, w) in zip(stops, stops[1:]):
                n = max(1, ceil((b-a)/4)) if key == "pathgrad" else max(1, ceil(abs(w-v)*4))
                if n > g.MAX_SAMPLES:
                    raise StyleLimit("Line style width profile exceeds the sample budget.")
                cuts.update((a+(b-a)*i/n)*sp.length/255 for i in range(n+1))
        self.breaks = sorted(s for s in cuts if 0 < s < sp.length)
        self.break_set = set(self.breaks)

    def interior_breaks(self, a, b):
        return self.breaks[bisect_right(self.breaks, a):bisect_left(self.breaks, b)]

    def emit(self, points, a, b, *, weight=1, stroke_width=None, **kw):
        if len(points) >= 2:
            if self.charge:
                self.charge(len(points)+1)
            self.count += len(points)
            w = self.width*weight if stroke_width is None else stroke_width
            self.pieces.append(Piece(points, a, b, w, **kw))

    def rail(self, distance=0, a=0., b=None, **kw):
        sp = self.sp
        b = sp.length if b is None else b
        if a >= b:
            return
        sub = _section(sp, a, b)
        rail = g.offset_curve(sub, distance, self.zoom) if distance else None
        cuts = self.interior_breaks(a, b)
        if cuts:
            for lo, hi in zip([a, *cuts], [*cuts, b]):
                if rail:
                    points = rail.section(lo-a, hi-a)
                else:
                    points = g.flatten(_section(sp, lo, hi).cubics, self.zoom)
                self.emit(points, lo, hi, continues=lo > a, ring=sub.closed, **kw)
        else:
            self.emit(rail.points if rail else g.flatten(sub.cubics, self.zoom),
                      a, b, closed=sub.closed, **kw)
        return rail

    def glyph(self, s, shapes, size, index=0, filled=False, **kw):
        x, y, tx, ty = self.sp.at(s)
        for shape in shapes:
            pts = [(x + size*(tx*a - ty*b), y + size*(ty*a + tx*b)) for a, b in shape]
            self.emit(pts, s, s, index=index, closed=filled, filled=filled, **kw)

    def dot(self, s, diameter, k, **kw):
        if diameter > 0:
            ring = g.circle(*self.sp.point(s), diameter/2, self.zoom)
            self.emit(g.flatten(ring.cubics, self.zoom), s, s, index=k, filled=True, closed=True, **kw)

    def dash(self, lengths, distance=0, weight=1, **kw):
        lengths = self.fields.get("dash", lengths)
        if len(lengths) % 2:
            lengths = (*lengths, *lengths)
        total = sum(lengths)
        if not total:
            self.rail(distance, weight=weight, **kw)
            return
        sp = self.sp
        pp = g.fitted_period(sp.length, total, sp.closed, self.nofit)
        count = 0
        first_piece = len(self.pieces)
        for k, origin, lo, hi in g.cycle_spans(sp.length, pp, self.p["PH"], self.mv-self.dashoff):
            pos = 0
            for i, n in enumerate(lengths):
                a = origin + pp*(pos/total)
                pos += n
                b = origin + pp*(pos/total)
                gap = bool(i % 2)
                if not gap and max(a, lo) < min(b, hi):
                    count += 1
                    if count > g.MAX_UNITS:
                        raise StyleLimit("Line style units per path exceeds 1000.")
                if not gap or self.fields.get("tones"):
                    start, end = max(a, lo), min(b, hi)
                    if not gap and a == b and start == end:
                        # A zero-length on dash is a dot when the caps are round or square.
                        point = sp.point(start, distance)
                        self.emit([point, point], start, end, weight=weight,
                                  index=k*len(lengths)+i, gap=gap, **kw)
                    else:
                        self.rail(distance, start, end, weight=weight,
                                  index=k*len(lengths)+i, gap=gap, **kw)
                if gap and self.kind in (77, 78) and lo <= (a+b)/2 < hi:
                    if self.kind == 77:
                        self.glyph((a+b)/2, _GLYPHS[75], self.p["DS"], k, filled=True, colour=DATA_LINK)
                    else:
                        self.dot((a+b)/2, 3, k, colour=CONDUIT)

        if self.budget:
            self.budget.add_units(count)
        if sp.closed and not self.breaks and not self.nofit:
            # A dash crossing the authored seam is one stroke, including the
            # miter at the original corner. Unit glyphs keep their own paths.
            runs = [r for r in self.pieces[first_piece:] if r.start < r.end]
            if len(runs) > 1:
                head, tail = runs[0], runs[-1]
                tones = self.fields.get("tones", ())
                same_slot = head.index % len(lengths) == tail.index % len(lengths)
                same_paint = g.tone(tones, head.index, 0, head.gap) == g.tone(tones, tail.index, 0, tail.gap)
                if head.start == 0 and abs(tail.end-sp.length) < 1e-10 and same_slot and same_paint:
                    join = g.Spine(_section(sp, tail.start, sp.length).cubics
                                   + _section(sp, 0, head.end).cubics)
                    head.points = (g.offset_curve(join, distance, self.zoom).points if distance
                                   else g.flatten(join.cubics, self.zoom))
                    head.start = tail.start
                    self.pieces.remove(tail)

    def units(self, size):
        return g.placements(self.sp, self.pp, self.p["PH"], self.mv, size=size,
                            nofit=self.nofit, snap=True, budget=self.budget)

    def arrows(self):
        if self.sp.closed:
            return
        # Built-in drafting arrowheads. PS controls their breadth and PP
        # their axial length on dimension and leader lines.
        w = self.ps if self.kind != 61 else 7
        h = self.pp if self.kind != 61 else 7
        for s, sign in ((0, 1), (self.sp.length, -1)):
            if self.kind != 64 or sign == -1:
                self.glyph(s, (((0, 0), (sign*h, .38*w), (sign*h, -.38*w)),), 1, filled=True)

    def pipe(self):
        colour = DRAIN if self.kind == 70 else None
        tag = ("HWS", "CWS", "G", "ST", "D")[self.kind-66]
        strokes, width = hershey.place(0, tag, 0, 0, self.ps, 5)
        half = width/2 + self.width
        anchors = self.units(2*half)
        # Cut real gaps in both rails so the underlying fill shows through.
        gaps = [(s-half, s+half) for _, s in anchors]
        L = self.sp.length
        if self.sp.closed:
            gaps += [(a+L, b+L) for a, b in gaps if a < 0]
            gaps += [(a-L, b-L) for a, b in gaps if b > L]
        cursor = 0
        for a, b in sorted(gaps) + [(L, L)]:
            for d in (-self.gap/2, self.gap/2):
                self.rail(d, cursor, min(a, L), colour=colour)
            cursor = max(cursor, b)
        for k, s in anchors:
            self.glyph(s, strokes, 1, k, weight=.8, colour=colour)

    def build(self):
        kind, sp = self.kind, self.sp
        if kind in WAVES:
            pp = g.fitted_period(sp.length, self.pp, sp.closed, self.nofit)
            if pp == 0:
                self.rail()
                return
            cycles = sp.length/pp
            g.waveform_samples(cycles, 0)
            if kind == 58 and ceil(cycles*2)+1 > g.MAX_KNOTS:
                raise StyleLimit("Line style noise knots exceed 4096.")
            amp = self.ps/2 if kind in (40, 46, 47, 48) else self.ps
            for index in range(2 if kind == 40 else 1):
                wave = _Wave(self, pp, amp)
                wave.build(self.p["PH"] + index*.5, index)
            return
        if kind in _DASH_KINDS or kind == 0 and "dash" in self.fields:
            _, base = resolve(kind, {})
            pattern = [self.pp if i % 2 else self.ps*(n/base[0]) for i, n in enumerate(base)]
            self.dash(pattern, weight={61: 1.7, 65: .7}.get(kind, 1),
                      colour={77: DATA_LINK, 78: CONDUIT}.get(kind))
            if kind == 61:
                self.arrows()
            return
        if kind == 3:
            for k, s in self.units(self.ps):
                self.dot(s, self.ps, k)
            return
        if 66 <= kind <= 70:
            self.pipe()
            return
        if kind in (62, 63, 64):
            self.rail(a=self.ps if kind == 63 and not sp.closed else 0)
            if kind != 63:
                self.arrows()
            return
        if kind == 60:
            mid = sp.length/2
            half = min(mid, self.pp/2)
            self.rail(b=mid-half)
            # End exactly on the curved carrier on both sides of the break.
            pts = [sp.point(mid+x*half, y*self.ps) for x, y in
                   ((-1, 0), (-.5, -.16), (-.16, .5), (.16, -.5), (.5, .16), (1, 0))]
            self.emit(pts, mid-half, mid+half)
            self.rail(a=mid+half)
            return
        rails = []
        if kind in (6, 39, 43, 44, 45, 59, 71, 72, 73):
            if kind == 72 and self.gap:
                self.rail(weight=self.gap/max(.5, self.width), opacity=.25)
            for i, d in enumerate((-self.gap/2, self.gap/2)):
                rails.append(self.rail(d, index=i, weight=.8 if kind == 44 else 1))
        if kind == 41:
            for d in (-self.gap/2, self.gap/2):
                self.dash((self.pp*5/8, self.pp*3/8), d, .8)
        if kind == 44:
            self.dash((self.pp*3/7, self.pp*4/7))
        if kind == 71:
            self.dash((10, 4, 1, 4), weight=.7)
        if kind in (0, 17, 18, 19, 39, 41, 42, 43, 59, 74, 75, 76):
            weight = {39: .75, 42: 2., 76: self.p.get("WD", 1)/max(.5, self.width)}.get(kind, 1)
            self.rail(weight=weight, index=2 if kind in (39, 43, 59) else 0,
                      colour=HIGH_VOLTAGE if kind == 75 else None)
        if kind in _GLYPHS:
            size = self.gap if kind == 73 else self.ps
            for k, s in self.units(size):
                if all(r is None or r.allows_rung(s) for r in rails):
                    shapes = _GLYPHS[kind]
                    if kind in (17, 18) and sp.closed and not sp.clockwise:
                        shapes = [[(a, -b) for a, b in line] for line in shapes]
                    self.glyph(s, shapes, size, k, filled=kind == 75,
                               colour=HIGH_VOLTAGE if kind == 75 else None)

    @classmethod
    def geometry(cls, kind, spine, fields=None, width=1., zoom=1., *, seconds=0., track=None,
                 dashoff=0., budget=None, charge=None):
        """Build one selected subpath, before transforms. Fields use SSTYLE wire units."""
        fields = fields or {}
        return cls.travelled_geometry(kind, travel(spine, fields), fields, width, zoom,
                                      seconds=seconds, track=track, dashoff=dashoff, budget=budget, charge=charge)

    @classmethod
    def travelled_geometry(cls, kind, sp, fields, width, zoom, *, seconds, track, dashoff, budget, charge):
        if not sp.length:
            return []
        draw = cls(kind, sp, fields, width, zoom, budget, seconds, track, dashoff, charge)
        units_before = budget.units if budget else 0
        draw.build()
        if budget:
            # placements and dashes have already charged one shape per unit.
            extra = max(0, len(draw.pieces) - (budget.units - units_before))
            if budget.shapes + extra > 100000:
                raise StyleLimit("Line style shapes per picture exceeds 100000.")
            budget.shapes += extra
        if budget and seconds and (fields.get("motion") or track is not None):
            budget.add_animation(vertices=draw.count)
        return draw.pieces


geometry = _Drawing.geometry
travelled_geometry = _Drawing.travelled_geometry
