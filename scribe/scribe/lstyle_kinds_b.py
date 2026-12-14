"""Map, weather, decorative, hand-drawn, road and wire geometry (v02-12)."""
from math import ceil, floor

from . import linegeom as g, lstyle_colour as colours
from .lstyle_kinds_a import BUILTINS, _Drawing, _curve_frame, _section, _sine

ROADS = {*range(114, 126), 159}
WIRES = set(range(160, 168))
SIZE_WIDTH_KINDS = ROADS | WIRES
MAPS = {12, 15, 16, *range(20, 32), *range(90, 101)}
WEATHER = set(range(32, 39))
DECORATIVE = {14, 102, 103, 106, 107}
HAND_DRAWN = {108, 110, 111, 112, 113}
CATALOGUE = {i: BUILTINS[i] for i in
             SIZE_WIDTH_KINDS | MAPS | WEATHER | DECORATIVE | HAND_DRAWN | {151}}

# Material ramps in paint order: outline, shade, base, light, specular.
COPPER = colours.ramp("copper", 0x5e3212, 0x99561f, 0xc47a35, 0xe6a869, 0xfde6c4)
STEEL = colours.ramp("steel", 0x2f343b, 0x5f6670, 0x8f97a2, 0xc3c9d1, 0xffffff)
ENAMEL = colours.ramp("enamel", 0x5c2208, 0x963f14, 0xc4602b, 0xe88f57, 0xffd7b4)
ALUMINIUM = colours.ramp("aluminium", 0x656d75, 0x9aa2aa, 0xc3c9cf, 0xe3e7ea, 0xffffff)
ASPHALT = colours.ramp("asphalt", 0x23262d, 0x3a3e47, 0x4f545f, 0x6b717d, 0x9097a3)
DIRT = colours.ramp("dirt", 0x5a4326, 0x8a6a3c, 0xb99461, 0xd6b987, 0xefdcb4)
STRIPE = 0xe2e5ea
YELLOW = 0xe8b800
INK = 0x1b1f2a
MAROON = 0x800000
ORANGE = 0xd9791c
WATER = colours.Slot("water.base", 0x2a6fd6)
BLUE = colours.Slot("front.cold", 0x1f5fd0)
RED = colours.Slot("front.warm", 0xd02a2a)
LANE_WHITE = colours.Slot("road.lane.white", STRIPE, accent=True)
LANE_YELLOW = colours.Slot("road.lane.yellow", YELLOW, accent=True)
LANE_ORANGE = colours.Slot("road.lane.orange", 0xe8741c, accent=True)
CARTOON_STRIPE = colours.Slot("road.cartoon.stripe", 0xf2c200, accent=True)
CARTOON_STRIPE_LIGHT = colours.Slot("road.cartoon.stripe_light", 0xf7d759, accent=True)
LIGHTNING_GLOW = colours.Slot("lightning.glow", 0xffd23a)
LIGHTNING_SHADE = colours.Slot("lightning.shade", 0xffc21a)
LIGHTNING_LIGHT = colours.Slot("lightning.light", 0xfff6c0)

CHEVRON = ((-.5,-.5), (.5,0), (-.5,.5))
ARROW = ((-.5,-1/2.2), (.5,0), (-.5,1/2.2))
TIE = ((0,-.5), (0,.5))
CROSS = (((-.5,0), (.5,0)), TIE)
X_MARK = (((-.5,-.5), (.5,.5)), ((-.5,.5), (.5,-.5)))


class _Art(_Drawing):
    cycle_kinds = {93, 103, 110, 112, 113}

    def line(self, distance, width, colour, a=0., b=None, **kw):
        self.rail(distance, a, b, stroke_width=width, colour=colour, **kw)

    def band(self, left, right, colour, *, breaks=(), opacity=1.):
        # Opposite windings joined along a single retraced seam also give
        # a hole on closed outlines, in the shared single-contour Piece format.
        edges = [g.offset_curve(self.sp, off, self.zoom, breaks).points for off in (left, right)]
        if self.breaks:
            # Path gradients paint along the centreline, so split the band at
            # the gradient stops instead of shading across its width.
            def shifted(off, a):
                return (lambda s: off(s + a)) if callable(off) else off
            bounds = [0., *self.breaks, self.sp.length]
            for a, b in zip(bounds, bounds[1:]):
                sub = _section(self.sp, a, b)
                cuts = [s - a for s in breaks if a < s < b]
                ea, eb = [g.offset_curve(sub, shifted(off, a), self.zoom, cuts).points
                          for off in (left, right)]
                self.emit(ea + eb[::-1], a, b, closed=True, filled=True,
                          colour=colour, opacity=opacity, stroke_width=0)
        else:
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
            self.stripe(0, 1.9, CARTOON_STRIPE)
            self.stripe(-.4, .5, CARTOON_STRIPE_LIGHT)
            return
        if kind == 115:
            self.casing(w, 0xc8372d, 0x541713, .6)
            self.line(-w*.22, w*.22, 0xdb7d77, opacity=.5)
            self.stripe(0, .6, LANE_WHITE)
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
                self.line(sign*1.5, .55, LANE_YELLOW)
                self.stripe(sign*(1.7+(w/2-2.5)/2), .55, LANE_WHITE, (self.pp, self.pp*.75))
        elif kind == 121:
            self.edges(.8, 1.1)
            self.stripe(0, 1.1, LANE_ORANGE)
            for _, s in g.placements(self.sp, self.pp*7, self.p["PH"], self.mv,
                                     nofit=self.nofit, budget=self.budget):
                self.mark(s, [(-1.2,.9), (1.2,.9), (1.2,1.4), (-1.2,1.4)], 1, ASPHALT[0])
                self.mark(s, [(-1,.9), (1,.9), (.25,-1.6), (-.25,-1.6)], 1, 0xe8741c)
                self.mark(s, [(-.7,0), (.7,0), (.55,-.5), (-.55,-.5)], 1, STRIPE)
        else:
            self.edges()
            if kind == 116:
                self.stripe(0, .6, LANE_YELLOW)
            elif kind == 117:
                for off in (-.6, .6):
                    self.line(off, .55, LANE_YELLOW)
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
        colours = (ramp[1], (ramp[1], ramp[2]), ramp[2],
                   (ramp[2], ramp[3]), ramp[3], (ramp[3], ramp[4]), ramp[4])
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

    def circle(self, s, size, k, *, filled=False, colour=None):
        if size > 0:
            ring = g.circle(*self.sp.point(s), size/2, self.zoom)
            self.emit(g.flatten(ring.cubics, self.zoom), s, s, index=k,
                      weight=0 if filled else 1, filled=filled, closed=True, colour=colour)

    def arc(self, radius, side, x=0):
        return g.flatten(g._arc(x, 0, radius, radius, 0, side*.5, self.zoom), self.zoom)

    def alternating_units(self, size):
        if not self.sp.closed or self.nofit or not self.pp:
            return self.units(size)
        # Fit pairs so the last and first unit on a ring alternate as well.
        pitch = g.fitted_period(self.sp.length, 2*self.pp, True)/2
        return g.placements(self.sp, pitch, self.p["PH"], self.mv, size=size,
                            snap=True, budget=self.budget)

    def map_marks(self):
        kind, size = self.kind, self.ps
        side, = self.sp.side_signs(5)
        colour = {21: INK, 22: INK, 27: INK, 30: MAROON, 31: MAROON, 94: WATER}.get(kind)
        if kind == 12:
            self.rail(colour=INK)
            if self.pp > 0:
                self.dash((size, self.pp), colour=0xf2c200)
            else:
                self.rail(colour=0xf2c200)
            return
        if kind in (24, 25, 26, 27):
            rails = []
            for d in (-self.gap/2, self.gap/2):
                if kind == 26:
                    self.dash((self.pp*.6, self.pp*.4), d)
                else:
                    rails.append(self.rail(d, colour=colour))
            if kind == 25:
                self.dash((self.pp*(4/7), self.pp*(3/7)), weight=.7, colour=colours.Slot("road.cased.centre", ORANGE, accent=True))
            if kind in (25, 26):
                return
            if kind == 27:
                size = self.gap
            shape = TIE if kind == 24 else ((-1/3,-.5), (1/3,.5))
            if size:
                for k, s in self.units(size):
                    if all(rail is None or rail.allows_rung(s) for rail in rails):
                        self.glyph(s, (shape,), size, k, colour=colour)
            return
        weight = {30: .6, 31: 1.5}.get(kind, 1)
        if kind in (30, 31) and "dash" in self.fields:
            self.dash((), weight=weight, colour=colour)
        else:
            self.rail(weight=weight, colour=colour)
        if kind == 28 and size:
            self.rail(side*size, weight=.5)
        if not size:
            return
        shapes = {
            15: (CHEVRON,), 16: (ARROW,), 20: (TIE,), 21: X_MARK,
            28: (((0,0), (0,side)),), 94: (((0,0), (0,side)),),
            97: (CHEVRON,), 100: (CHEVRON,),
        }
        anchors = self.alternating_units(size) if kind == 29 else self.units(size)
        for k, s in anchors:
            if kind in (22, 23):
                if kind == 23:
                    self.glyph(s, (TIE,), size, k)
                self.circle(s, size if kind == 22 else size*(3.4/9), k,
                            filled=kind == 23, colour=colour)
            else:
                unit = (((0,0), (0,side*(.5 if k % 2 else 1))),) if kind == 29 else shapes[kind]
                self.glyph(s, unit, size, k, filled=kind == 16,
                           colour=0x8fc0ee if kind == 94 else colour)

    def map_dashes(self):
        kind = self.kind
        colour = WATER if kind == 95 else None
        lengths = ((self.ps, self.pp, self.ps*(4/18), self.pp) if kind == 91
                   else (self.ps, self.pp))
        self.dash(lengths, weight=.6 if kind == 95 else 1, colour=colour)
        size = self.p.get("DS", 0)
        if not size:
            return
        # Locate decorations using the same clipping, fitting and phase as
        # the carrier dashes, including an authored DASH override.
        lengths = self.fields.get("dash", lengths)
        if len(lengths) % 2:
            lengths = (*lengths, *lengths)
        total = sum(lengths)
        sp = self.sp
        period = g.fitted_period(sp.length, total, sp.closed, self.nofit)
        side, = sp.side_signs(6 if sp.closed else 1)
        for k, origin, lo, hi in g.cycle_spans(sp.length, period, self.p["PH"], self.mv-self.dashoff):
            pos = 0
            for i, n in enumerate(lengths):
                a = origin + period*(pos/total)
                pos += n
                b = origin + period*(pos/total)
                s = (a+b)/2
                if not (i % 2 and n and lo <= s < hi):
                    continue
                index = k*len(lengths)+i
                if kind == 92:
                    self.circle(s, size, index)
                else:
                    shapes = {90: CROSS, 96: (ARROW,), 98: (((-.35,0), (.35,side)),),
                              99: (ARROW,)}[kind]
                    self.glyph(s, shapes, size, index, filled=kind in (96, 99))

    def weather(self):
        kind, size = self.kind, self.ps
        colour = {32: BLUE, 33: RED, 34: 0x7b2fa0, 35: RED, 36: MAROON,
                  37: ORANGE, 38: RED}[kind]
        if kind in (36, 38):
            pattern = (size, self.pp)
            if kind == 38:
                pattern += (size/7, self.pp)*2
            self.dash(pattern, colour=colour)
            return
        side, = self.sp.side_signs(5)
        if kind == 35:
            self.stationary(side)
            return
        self.rail(colour=colour)
        if not size:
            return
        triangle = ((-.5,0), (.5,0), (0,.9*side))
        semicircle = self.arc(size/2, side)
        anchors = self.alternating_units(size) if kind == 34 else self.units(size)
        for k, s in anchors:
            if kind == 32 or (kind == 34 and k % 2 == 0):
                self.glyph(s, (triangle,), size, k, filled=True, colour=colour)
            else:
                self.glyph(s, (semicircle,), 1, k, filled=True, colour=colour)

    def stationary(self, side):
        sp, size = self.sp, self.ps
        period = g.fitted_period(sp.length, 2*self.pp, sp.closed, self.nofit)
        if not period:
            self.rail(colour=RED)
            return
        triangle = ((-.5*size,0), (.5*size,0), (0,.9*side*size))
        semicircle = self.arc(size/2, -side) if size else ()
        spans = list(g.cycle_spans(sp.length, period, self.p["PH"], self.mv))
        g._limit("units per path", len(spans)*2, g.MAX_UNITS)
        if self.budget:
            self.budget.add_units(len(spans)*2)
        for k, origin, lo, hi in spans:
            for i, (colour, shape) in enumerate(((BLUE, triangle), (RED, semicircle))):
                a, b = origin+period*(i/2), origin+period*((i+1)/2)
                self.rail(a=max(a, lo), b=min(b, hi), colour=colour, index=2*k+i)
                s = (a+b)/2
                if size and lo <= s < hi:
                    self.glyph(s, (shape,), 1, 2*k+i, filled=True, colour=colour)

    def decorative(self):
        kind, size = self.kind, self.ps
        if kind == 14:
            self.rail()
        if not size:
            return
        side, = self.sp.side_signs(5)
        colour = {106: INK, 107: 0x6b7a90}.get(kind)
        if kind == 14:
            shapes = (((-.5,0), (0,-.5), (.5,0), (0,.5)),)
        elif kind == 102:
            shapes = (((-.1,-.5), (.1,.5)),)
        elif kind == 106:
            shapes = (self.arc(size/2, side),)
        else:
            shapes = (self.arc(size*.25, side, -size*.25),
                      self.arc(size*.25, side, size*.25))
        for k, s in self.units(size):
            self.glyph(s, shapes, size if kind in (14, 102) else 1, k,
                       filled=kind == 14, colour=colour)

    def variable_rail(self, period, level, *, colour=None, weight=1., opacity=1., subdivisions=4):
        length = self.sp.length
        period = g.fitted_period(length, period, self.sp.closed, self.nofit)
        if not period:
            self.rail(colour=colour, weight=weight, opacity=opacity)
            return
        g.waveform_samples(length/period, 0)
        knots = max(1, round(length/period)) if self.sp.closed and not self.nofit else 0
        phase = self.p["PH"]
        cuts = [s for _, origin, lo, hi in g.cycle_spans(length, period, phase, self.mv)
                for i in range(subdivisions) if lo <= (s := origin+period*(i/subdivisions)) < hi]

        def distance(s):
            t = (s-self.mv)/period + phase
            j = floor(t)
            return level(j % knots if knots else j, t-j, knots)

        if not self.breaks:
            points = g.offset_curve(self.sp, distance, self.zoom, cuts).points
            self.emit(points, 0, length, closed=self.sp.closed, colour=colour,
                      weight=weight, opacity=opacity)
            return
        # Along-path paint stops split the strand, keeping centreline distances.
        bounds = [0., *self.breaks, length]
        for a, b in zip(bounds, bounds[1:]):
            sub = _section(self.sp, a, b)
            local = [s - a for s in cuts if a < s < b]
            points = g.offset_curve(sub, lambda s, a=a: distance(s + a), self.zoom, local).points
            self.emit(points, a, b, continues=a > 0, colour=colour,
                      weight=weight, opacity=opacity)

    def sine(self):
        kind = self.kind
        for separation in (0,) if kind == 93 else (-1.3, 1.3):
            def level(k, u, knots):
                return self.ps*(g.sin_turn(u) + separation)
            before = len(self.pieces)
            self.variable_rail(self.pp, level, colour=WATER if kind == 93 else None)
            if self.sp.closed or not self.pp or len(self.pieces) == before:
                continue
            piece = self.pieces[-1]
            first = next(p for p in self.pieces[before:] if p.start == 0)
            # Derivative of the displaced curve P(s) + d(s) N(s).
            def tangent(c, t, s):
                u = (s-self.mv)/self.pp + self.p["PH"]
                value, slope = _sine(u)
                d = self.ps*(value + separation)
                _, axis, normal, dn, _ = _curve_frame(c, t)
                return g.unit(g.add(g.add(axis, g.mul(dn, d)), g.mul(normal, self.ps*slope/self.pp)))
            first.start_tangent = tangent(self.sp.cubics[0], 0, 0)
            piece.end_tangent = tangent(self.sp.cubics[-1], 1, self.sp.length)

    def rough_stroke(self, seed, period, amplitude, offset, colour, weight, opacity):
        def level(k, u, knots):
            a = next(g.unit_stream(seed, self.kind, k))/2147483648.-1
            b = next(g.unit_stream(seed, self.kind, (k+1) % knots if knots else k+1))/2147483648.-1
            return offset + amplitude*(a+(b-a)*u*u*(3-2*u))

        g._limit("noise knots", ceil(self.sp.length/period)+1 if period else 0, g.MAX_KNOTS)
        self.variable_rail(period, level, colour=colour, weight=weight, opacity=opacity, subdivisions=2)

    def hand_drawn(self):
        kind, size = self.kind, self.ps
        if kind == 108:
            self.rail(colour=STEEL[0])
            self.rail(weight=.4, colour=STEEL[3])
            if size:
                for k, s in self.alternating_units(size):
                    side = 1 if k % 2 else -1
                    self.glyph(s, (((-.35,-.1*side), (.35,.9*side)),), size, k, colour=STEEL[1])
            return
        if kind == 110:
            for i, (colour, weight, alpha) in enumerate(((0x2b2f3a,.85,.9), (0x4a4f5c,.5,.5),
                                                        (0x6b7080,.35,.35))):
                self.rough_stroke(self.p["SD"]+i*7, self.pp, size, 0, colour, weight, alpha)
            return
        wd = self.p["WD"]
        if not wd:
            self.rail(colour=INK if kind == 111 else 0x7f8794)
            return
        if kind == 111:
            for i, (offset, width, colour, alpha) in enumerate(((-.24,.42,INK,.75), (0,.8,INK,.95),
                                                                (.24,.34,0x4a4f5c,.65))):
                self.rough_stroke(5+i*7, 17., wd*.12, wd*offset, colour,
                                  width*wd/3.6, alpha)
            return
        for i in range(3):
            self.rough_stroke(self.p["SD"]+i, self.pp, size, (i-1)*wd*.28,
                              0x7f8794, wd*.55/2.2, .55)
        if self.pp:
            self.chalk_grain(wd)

    def chalk_grain(self, width):
        sp = self.sp
        period = g.fitted_period(sp.length, self.pp, sp.closed, self.nofit)
        knots = max(1, round(sp.length/period)) if sp.closed and not self.nofit else 0
        for k, origin, lo, hi in g.cycle_spans(sp.length, period, self.p["PH"], self.mv):
            rng = g.unit_stream(self.p["SD"], 112, k % knots if knots else k)
            for _ in range(7):
                s = origin + period*(next(rng)/2**32)
                d = (next(rng)/2**32-.5)*width*1.5
                radius = width*(.055+.055*(next(rng)/2**32))
                dark = next(rng)/2**32 > .7
                if lo <= s < hi:
                    ring = g.circle(*sp.point(s, d), radius, self.zoom)
                    self.emit(g.flatten(ring.cubics, self.zoom), s, s, index=k, closed=True,
                              filled=True, stroke_width=0, colour=0x4a4f5c if dark else 0xffffff,
                              opacity=.55)

    def lightning(self):
        sp = self.sp
        period = g.fitted_period(sp.length, self.pp, sp.closed, self.nofit)
        if not (period and self.ps):
            self.rail(colour=colours.LIGHTNING_BASE)
            return
        vertices = ((0,0), (.42,1), (.3,-.75), (.82,1.25), (1,0))
        points, forks = [], []
        for k, origin, lo, hi in g.cycle_spans(sp.length, period, self.p["PH"], self.mv):
            for i, ((x, y), (u, v)) in enumerate(zip(vertices, vertices[1:])):
                a, b = origin+x*period, origin+u*period
                start, end = (max(lo,a), min(hi,b)) if a < b else (min(hi,a), max(lo,b))
                if (end-start)*(b-a) <= 0:
                    continue
                p, q = (sp.point(s, self.ps*(y+(v-y)*((s-a)/(b-a)))) for s in (start, end))
                if not points or g.length(g.sub(p, points[-1])) > 1e-10:
                    points.append(p)
                points.append(q)
                if i == 2 and start == a and end == b:
                    dx, dy = g.sub(q, p)
                    forks.append((k, a, [p, (p[0]+dx*.8+dy*.45, p[1]+dy*.8-dx*.45)]))
        for weight, colour, alpha in ((2.8,LIGHTNING_GLOW,.2), (1.6,LIGHTNING_SHADE,.38),
                                      (1.15,colours.LIGHTNING_BASE,1), (.52,LIGHTNING_LIGHT,1)):
            self.emit(points, 0, sp.length, weight=weight, colour=colour,
                      opacity=alpha, closed=sp.closed and not self.nofit)
        for k, s, pts in forks:
            self.emit(pts, s, s, index=k, weight=.45, colour=LIGHTNING_GLOW)

    def build(self):
        kind = self.kind
        if kind in ROADS:
            self.road()
        elif kind in WIRES:
            self.wire()
        elif kind == 113:
            self.torn()
        elif kind in (93, 103):
            self.sine()
        elif kind in {90, 91, 92, 95, 96, 98, 99}:
            self.map_dashes()
        elif kind in MAPS:
            self.map_marks()
        elif kind in WEATHER:
            self.weather()
        elif kind in DECORATIVE:
            self.decorative()
        elif kind in HAND_DRAWN:
            self.hand_drawn()
        else:
            self.lightning()


geometry = _Art.geometry
