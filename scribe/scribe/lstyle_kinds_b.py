"""Road, wire and torn-paper geometry (v02-12 §§6.2–6.3)."""
from math import ceil, floor

from . import linegeom as g
from .lstyle_kinds_a import BUILTINS, _Drawing, _section

ROADS = {*range(114, 126), 159}
WIRES = set(range(160, 168))
SIZE_WIDTH_KINDS = ROADS | WIRES
CATALOGUE = {i: BUILTINS[i] for i in SIZE_WIDTH_KINDS | {113}}

# Material ramps in paint order: outline, shade, base, light, specular.
COPPER = (0x5e3212, 0x99561f, 0xc47a35, 0xe6a869, 0xfde6c4)
STEEL = (0x2f343b, 0x5f6670, 0x8f97a2, 0xc3c9d1, 0xffffff)
ENAMEL = (0x5c2208, 0x963f14, 0xc4602b, 0xe88f57, 0xffd7b4)
ALUMINIUM = (0x656d75, 0x9aa2aa, 0xc3c9cf, 0xe3e7ea, 0xffffff)
ASPHALT = (0x23262d, 0x3a3e47, 0x4f545f, 0x6b717d, 0x9097a3)
DIRT = (0x5a4326, 0x8a6a3c, 0xb99461, 0xd6b987, 0xefdcb4)
STRIPE = 0xe2e5ea
YELLOW = 0xe8b800


def _rgb(colour):
    return (colour >> 16, (colour >> 8) & 255, colour & 255)


def layer_rgb(colour, stroke, kind, fields):
    rgb = _rgb(colour)
    mono = 114 <= kind <= 125
    if mono == bool(fields.get("params", {}).get("CM")):
        return rgb
    def luminance(c):
        return .2126*c[0] + .7152*c[1] + .0722*c[2]
    y, line = luminance(rgb), luminance(stroke)
    if y <= line:
        return tuple(round(c*y/line) if line else 0 for c in stroke[:3])
    return tuple(round(c + (255-c)*(y-line)/(255-line)) for c in stroke[:3])


def _mid_colour(first, second):
    r, g, b = ((a+b+1)//2 for a, b in zip(_rgb(first), _rgb(second)))
    return (r << 16) | (g << 8) | b


class _Art(_Drawing):
    cycle_kinds = {113}

    def line(self, distance, width, colour, a=0., b=None, **kw):
        self.rail(distance, a, b, stroke_width=width, colour=colour, **kw)

    def band(self, left, right, colour, *, breaks=(), opacity=1.):
        # Opposite windings joined along a single retraced seam also give
        # a hole on closed outlines, in the shared single-contour Piece format.
        edges = [g.offset_curve(self.sp, off, self.zoom, breaks).points for off in (left, right)]
        self.emit(edges[0] + edges[1][::-1], 0., self.sp.length, closed=True, filled=True,
                  colour=colour, opacity=opacity, stroke_width=0)
        return edges

    def stripe(self, distance, width, colour, lengths=None):
        self.dash((self.ps, self.pp) if lengths is None else lengths, distance,
                  stroke_width=width, colour=colour)

    def mark(self, s, points, scale, colour, *, width=0):
        self.glyph(s, (points,), scale, filled=width == 0, stroke_width=width, colour=colour)

    def casing(self, width, base, outline, rim=.55):
        self.band(-width/2-rim, width/2+rim, outline)
        self.band(-width/2, width/2, base)

    def edges(self, inset=.9, width=.5):
        for sign in (-1, 1):
            self.line(sign*(self.gap/2-inset), width, STRIPE)

    def road(self):
        kind, w = self.kind, self.gap
        if not w:
            return
        if kind == 118:
            self.dirt()
            return
        if kind in (119, 125):
            self.band(-w/2, w/2, DIRT[4], opacity=.55 if kind == 119 else .7)
            for sign in (-1, 1):
                self.stripe(sign*w/2, .8, DIRT[1])
            return
        if kind == 122:
            self.bridge()
            return
        if kind == 159:
            self.line(1.4, w+2.8, 0, opacity=.22)
            self.casing(w, 0x505665, 0x101216, 1.4)
            self.line(-w*.2, w*.3, 0xffffff, opacity=.12)
            self.edges(1.5, .9)
            self.stripe(0, 1.9, 0xf2c200)
            self.stripe(-.4, .5, 0xf7d759)
            return
        if kind == 115:
            self.casing(w, 0xc8372d, 0x541713, .6)
            self.line(-w*.22, w*.22, 0xdb7d77, opacity=.5)
            self.stripe(0, .6, STRIPE)
            return
        if kind == 124:
            self.casing(w, 0x2e9a46, 0x13411d, .45)
            self.line(-w*.2, w*.3, 0x77bd87, opacity=.45)
            for sign in (-1, 1):
                self.stripe(sign*(w/2-.5), .45, 0xffffff, (4, 3))
            self.bicycles()
            return
        self.casing(w, ASPHALT[2], ASPHALT[0])
        if kind == 114:
            self.line(0, 3, 0x6aae56)
            self.line(0, 1.2, 0x8fcb74, opacity=.6)
            self.edges(1., .55)
            for sign in (-1, 1):
                self.line(sign*1.5, .55, YELLOW)
                self.stripe(sign*(1.7+(w/2-2.5)/2), .55, STRIPE, (self.pp, self.pp*.75))
        elif kind == 121:
            self.edges(.8, 1.1)
            self.stripe(0, 1.1, 0xe8741c)
            for _, s in g.placements(self.sp, self.pp*7, self.p["PH"], self.mv,
                                     nofit=self.nofit, budget=self.budget):
                self.mark(s, [(-1.2,.9), (1.2,.9), (1.2,1.4), (-1.2,1.4)], 1, ASPHALT[0])
                self.mark(s, [(-1,.9), (1,.9), (.25,-1.6), (-.25,-1.6)], 1, 0xe8741c)
                self.mark(s, [(-.7,0), (.7,0), (.55,-.5), (-.55,-.5)], 1, STRIPE)
        else:
            self.edges()
            if kind == 116:
                self.stripe(0, .6, YELLOW)
            elif kind == 117:
                for off in (-.6, .6):
                    self.line(off, .55, YELLOW)
            elif kind == 120:
                arrow = [(-.5,-.09), (.12,-.09), (.12,-.24), (.5,0),
                         (.12,.24), (.12,.09), (-.5,.09)]
                for _, s in self.units(self.ps):
                    self.mark(s, arrow, self.ps, STRIPE)
            elif kind == 123:
                for _, s in self.units(self.ps):
                    self.mark(s, [(-.45,-.55), (.45,0), (-.45,.55)], self.ps, STRIPE, width=.8)

    def bicycles(self):
        scale = self.ps/8
        if not scale:
            return
        wheel = g.flatten(g.circle(0, 0, 1.55*scale, self.zoom).cubics, self.zoom)
        for _, s in self.units(self.ps):
            for x in (-2.6, 2.6):
                self.mark(s, [(a+x*scale, b+.6*scale) for a, b in wheel], 1, 0xffffff, width=.42)
            for frame in ([(-2.6,.6), (-.7,-.9), (1.4,-.9), (2.6,.6)],
                          [(-.7,-.9), (0,.6), (-2.6,.6)],
                          [(1.4,-.9), (1.8,-1.8), (2.5,-1.8)]):
                self.mark(s, frame, scale, 0xffffff, width=.42)

    def bridge(self):
        length, w = self.sp.length, self.gap
        a, b = length*.12, length*.88
        for lo, hi in ((0, a), (b, length)):
            self.line(0, w*.7+1.1, ASPHALT[0], lo, hi)
            self.line(0, w*.7, ASPHALT[2], lo, hi)
        self.line(0, w+2.2, ASPHALT[0], a, b)
        self.line(0, w, 0xa9aebb, a, b)
        for _, origin, lo, hi in g.cycle_spans(b-a, 11.):
            self.line(0, .5, ASPHALT[1], a+lo, a+min(hi, origin+6.))
        posts = floor((b-a)/5) + 1
        g._limit("units per path", posts, g.MAX_UNITS)
        if self.budget:
            self.budget.add_units(posts)
        for sign in (-1, 1):
            self.line(sign*(w/2-.6), .45, ASPHALT[0], a, b)
            for i in range(posts):
                self.mark(a+5*i, [(0, sign*(w/2+1)), (0, sign*(w/2-.2))],
                          1, ASPHALT[0], width=.5)
        for s, direction in ((a, -1), (b, 1)):
            half = w/2+1.4
            self.mark(s, [(0,-half), (0,half)], 1, ASPHALT[0], width=1.6)
            for sign in (-1, 1):
                self.mark(s, [(0,sign*half), (direction*self.ps*.72, sign*(half+self.ps*.56))],
                          1, ASPHALT[0], width=1)

    def dirt(self):
        seed = self.p["SD"]
        w, length = self.gap, self.sp.length

        def noisy(offset, amplitude, wavelength, sd):
            # Fit a whole number of noise lattices around a ring; reuse its
            # initial sample at the seam.
            period = g.fitted_period(length, wavelength, self.sp.closed, self.nofit)
            count = max(1, round(length/period))
            g._limit("noise knots", ceil(length/period)+1, g.MAX_KNOTS)
            def distance(s):
                t = (s-self.mv)/period
                i = floor(t)
                u = t-i
                def level(j):
                    if self.sp.closed and not self.nofit:
                        j %= count
                    return next(g.unit_stream(sd, 118, j))/2147483648.-1
                v, z = level(i), level(i+1)
                return offset + amplitude*(v+(z-v)*u*u*(3-2*u))
            # Half-lattice cuts also expose the inflection of smoothstep to
            # the adaptive rail flattener.
            cuts = [lo for _, _, lo, _ in g.cycle_spans(length, period/2, 0, self.mv)]
            return distance, cuts

        left, a = noisy(-w/2, .55, 9., seed)
        right, b = noisy(w/2, .55, 11., seed+1)
        edges = self.band(left, right, DIRT[2], breaks=sorted(set(a+b)))
        for pts in edges:
            self.emit(pts, 0, length, colour=DIRT[0], stroke_width=.5, opacity=.8, closed=self.sp.closed)
        for sign in (-1, 1):
            rut, cuts = noisy(sign*w*.24, .25, 7., seed+3+sign)
            pts = g.offset_curve(self.sp, rut, self.zoom, cuts).points
            self.emit(pts, 0, length, colour=DIRT[1], stroke_width=.7, opacity=.55, closed=self.sp.closed)
        for k, s in self.units(0):
            rng = g.unit_stream(seed, 118, k)
            for i in range(3):
                along = (next(rng)/2**32-.5)*self.pp
                across = (next(rng)/2**32-.5)*max(0, w-1.2)
                radius = .22 + next(rng)/2**32*.3
                at = s+along
                if self.sp.closed or 0 <= at <= length:
                    ring = g.circle(*self.sp.point(at, across), radius, self.zoom)
                    self.emit(g.flatten(ring.cubics, self.zoom), s, s, filled=True, closed=True,
                              colour=DIRT[3 if i == 1 else 0], opacity=.8, stroke_width=0)

    def tube(self, width, ramp, a=0., b=None, axis=None):
        """Nested strokes on displaced spines. The light stays off-centre."""
        b = self.sp.length if b is None else b
        core = max(width*.35, width-2*max(.28, width*.07))
        colours = (ramp[1], _mid_colour(ramp[1], ramp[2]), ramp[2],
                   _mid_colour(ramp[2], ramp[3]), ramp[3], _mid_colour(ramp[3], ramp[4]), ramp[4])
        section = _section(self.sp, a, b)
        def layer(offset, weight, colour):
            if axis is None:
                self.line(offset, weight, colour, a, b)
            else:
                points = g.offset_curve(section, lambda t: axis(a+t)+offset, self.zoom,
                                        (section.length/2,)).points
                self.emit(points, a, b, stroke_width=weight, colour=colour)
        layer(0, width, ramp[0])
        for i, colour in enumerate(colours):
            weight = core*(1-.84*(i/6))
            layer(-.31*(core-weight), weight, colour)

    def strands(self, n, bundle, pitch, ramp):
        pitch = g.fitted_period(self.sp.length, pitch, self.sp.closed, self.nofit)
        if not pitch:
            self.tube(bundle, ramp)
            return
        sw = bundle/(2.155 if n == 3 else 2.)
        amplitude = (bundle-sw)/2
        # Split at quarter turns where cosine changes sign. Paint every
        # back half-turn before any front half-turn across all strands.
        for front in (False, True):
            for j in range(n):
                phase = self.p["PH"] + j/n
                def axis(s):
                    return amplitude*g.sin_turn((s-self.mv)/pitch+phase)
                half_turns = g.cycle_spans(self.sp.length, pitch/2, (phase-.25)*2, self.mv)
                for k, _, a, b in half_turns:
                    if bool(k % 2) == front:
                        self.tube(sw, ramp, a, b, axis)

    def ribs(self, braided):
        w, length = self.ps, self.sp.length
        self.tube(w, STEEL)
        pitch = g.fitted_period(length, self.pp, self.sp.closed, self.nofit)
        if not pitch:
            return
        count = ceil(length/pitch)
        g._limit("units per path", count, g.MAX_UNITS)
        if self.budget:
            self.budget.add_units(count)
        run = pitch*(2.2 if braided else 2.6)
        width = min(w*.55, pitch*(.62 if braided else .8))
        across = w-width
        shift = self.mv % pitch
        def rib(origin, direction, t0=0., t1=1.):
            a, b = max(0., origin+t0*run), min(length, origin+t1*run)
            if a >= b:
                return
            section = _section(self.sp, a, b)
            for offset, thickness, colour in ((0., width, STEEL[0]), (0., width*.78, STEEL[2]),
                                              (-width*.14, width*.3, STEEL[3])):
                def axis(t):
                    return direction*across*((a+t-origin)/run-.5)+offset
                pts = g.offset_curve(section, axis, self.zoom).points
                self.emit(pts, a, b, colour=colour, stroke_width=thickness)
        origins = [(i*pitch+shift) for i in range(floor((-run-shift)/pitch), ceil((length-shift)/pitch))]
        if braided:
            for s in origins:
                rib(s, -1)
        for s in origins:
            rib(s, 1)
        if braided:
            # Crossings occur at t=.5+m*pitch/(2*run). Bring the reverse
            # lay back to the front at every odd crossing.
            half = pitch/(4*run)
            for s in origins:
                for m in (-1, 1):
                    at = .5 + m*pitch/(2*run)
                    rib(s, -1, at-half, at+half)
        self.line(w*.28, w*.16, STEEL[0], opacity=.35)
        for sign in (-1, 1):
            self.line(sign*w*.48, w*.04, STEEL[0])

    def wire(self):
        kind, w = self.kind, self.ps
        if not w:
            return
        if kind == 161:
            self.strands(3, w, self.pp, COPPER)
        elif kind in (163, 164):
            self.ribs(kind == 164)
        elif kind == 167:
            self.strands(2, w*(3.2/13), 10., STEEL)
            for _, s in self.units(w):
                for sign in (-1, 1):
                    for side in (-1, 1):
                        tip = (sign*.2, side*.5)
                        self.mark(s, [(sign*.06-.05,0), tip, (sign*.06+.05,0)], w, STEEL[1])
                        self.mark(s, [(sign*.06,0), (tip[0]*.8,tip[1]*.8)], w, STEEL[3], width=w*.018)
                wrap = g.ellipse(0, 0, w*(1.5/13), w*(2.3/13), self.zoom)
                self.mark(s, g.flatten(wrap.cubics, self.zoom), 1, STEEL[2])
                self.mark(s, [(-.08,-.09), (.08,.09)], w, STEEL[4], width=w*.025)
        else:
            ramp = {160: COPPER, 162: STEEL, 165: ENAMEL, 166: ALUMINIUM}[kind]
            self.tube(w, ramp)
            if kind == 165:
                self.line(w*.23, w*.12, ramp[0], w/2, self.sp.length-w/2, opacity=.25)
                if not self.sp.closed:
                    end = min(self.sp.length, w*1.5)
                    self.tube(w*.8, COPPER, 0, end)
                    self.mark(end, [(0,-.42), (0,.42)], w, ramp[0], width=.35)
            elif kind == 166:
                for off in (-.18, .12, .3):
                    self.line(off*w, .2, ramp[1], w/2, self.sp.length-w/2, opacity=.35)

    def torn(self):
        length = self.sp.length
        period = g.fitted_period(length, self.pp, self.sp.closed, self.nofit)
        if not period or not self.ps:
            self.line(0, self.width, 0x1b1f2a)
            return
        half = period/2
        g._limit("noise knots", ceil(length/half)+1, g.MAX_KNOTS)
        phase = self.p["PH"]*2
        cuts = [lo for _, _, lo, _ in g.cycle_spans(length, half, phase, self.mv)]
        knots = max(2, round(length/half)) if self.sp.closed and not self.nofit else 0

        def level(j):
            return next(g.unit_stream(self.p["SD"], 113, j % knots if knots else j))/2147483648.-1

        def edge(s):
            t = (s-self.mv)/half+phase
            j = floor(t)
            return self.ps*(level(j) + (level(j+1)-level(j))*(t-j))

        # The backing follows the local normal at -3*PS for the entire
        # curve. Only the opposite edge varies at the half-period knots.
        pts, _ = self.band(edge, -3*self.ps, 0xf1eee6, breaks=cuts, opacity=.8)
        self.emit(pts, 0, length, closed=self.sp.closed, colour=0x1b1f2a)
        fibres = g.offset_curve(self.sp, lambda s: .8*edge(s)-.45*self.ps, self.zoom, cuts)
        self.emit(fibres.points, 0, length, closed=self.sp.closed, colour=0x9aa0ac, weight=.4, opacity=.6)

    def build(self):
        if self.kind in ROADS:
            self.road()
        elif self.kind in WIRES:
            self.wire()
        else:
            self.torn()


geometry = _Art.geometry
