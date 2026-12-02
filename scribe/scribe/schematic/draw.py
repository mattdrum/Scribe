"""Symbol drawing helper: wraps the SCRIBE builder sub-canvas, tracks the body bounding box,
pins and upright text. All coordinates are symbol units; the pin grid is 8 units."""
import math
from ..builder import _Sub, Palette

G = 8   # pin grid (symbol units per schematic grid step)


class _Owner:
    pal = Palette()


class D:
    def __init__(self, style="ieee"):
        self.style = style
        self.s = _Sub(_Owner)
        self.s.cur.ops.append(("FILL", 0))      # bodies never inherit a fill
        self.pins = []
        self.utext = []       # (x, y, text, size, align) drawn upright
        self.pts = []
        self.label_side = "n"
        self.label_off = None  # optional explicit anchor (x, y)

    # ------------------------------------------------------------ bookkeeping
    def _bb(self, *pts):
        self.pts.extend(pts)

    def pin(self, name, x, y, d):
        assert x % G == 0 and y % G == 0, (name, x, y)
        self.pins.append((name, x, y, d))

    def bbox(self):
        xs = [p[0] for p in self.pts] or [0]
        ys = [p[1] for p in self.pts] or [0]
        return (min(xs), min(ys), max(xs), max(ys))

    @property
    def ops(self):
        return self.s.cur.ops

    # ------------------------------------------------------------ primitives
    def line(self, x1, y1, x2, y2):
        self.s.line(x1, y1, x2, y2); self._bb((x1, y1), (x2, y2))

    def pl(self, pts):
        self.s.polyline(pts); self._bb(*pts)

    def pg(self, pts, fill=False):
        if fill:
            self.s.style(fill="black")
        self.s.polygon(pts)
        if fill:
            self.s.style(fill=None)
        self._bb(*pts)

    def rect(self, x, y, w, h, fill=False, r=0):
        if fill:
            self.s.style(fill="black")
        self.s.rect(x, y, w, h, r=r)
        if fill:
            self.s.style(fill=None)
        self._bb((x, y), (x + w, y + h))

    def circle(self, x, y, r, fill=False):
        if fill:
            self.s.style(fill="black")
        self.s.circle(x, y, r)
        if fill:
            self.s.style(fill=None)
        self._bb((x - r, y - r), (x + r, y + r))

    def dot(self, x, y, r=2):
        self.circle(x, y, r, fill=True)

    def ellipse(self, x, y, rx, ry):
        self.s.ellipse(x, y, rx, ry); self._bb((x - rx, y - ry), (x + rx, y + ry))

    def arc(self, x, y, r, a0, sweep):
        self.s.arc(x, y, r, a0, sweep)
        n = max(2, int(abs(sweep) / 15))
        self._bb(*[(x + r * math.cos(math.radians(a0 + sweep * i / n)),
                    y + r * math.sin(math.radians(a0 + sweep * i / n))) for i in range(n + 1)])

    def cubic(self, p0, c1, c2, e):
        self.s.path(*p0).cubic(c1, c2, e).end(fill=False, stroke=True)
        self._bb(p0, e, ((p0[0] + c1[0] + c2[0] + e[0]) / 4, (p0[1] + c1[1] + c2[1] + e[1]) / 4))

    def text(self, x, y, t, size=8, align=1):
        """upright text (talign: 1 centre/baseline; +4 middle)"""
        self.utext.append((x, y, t, size, align | 4))
        w = len(t) * size * 0.7
        self._bb((x - w / 2, y - size / 2), (x + w / 2, y + size / 2))

    # ------------------------------------------------------------ helpers
    def dashed(self, x1, y1, x2, y2, on=4, off=3):
        L = math.hypot(x2 - x1, y2 - y1)
        ux, uy = (x2 - x1) / L, (y2 - y1) / L
        t = 0
        while t < L - 0.5:
            t2 = min(L, t + on)
            self.line(x1 + ux * t, y1 + uy * t, x1 + ux * t2, y1 + uy * t2)
            t = t2 + off

    def arrowhead(self, x, y, ang, size=6, fill=True):
        a = math.radians(ang)
        ux, uy = math.cos(a), math.sin(a)
        px, py = -uy, ux
        b = (x - ux * size + px * size * .4, y - uy * size + py * size * .4)
        c = (x - ux * size - px * size * .4, y - uy * size - py * size * .4)
        if fill:
            self.pg([(x, y), b, c], fill=True)
        else:
            self.pl([b, (x, y), c])

    def arrow(self, x1, y1, x2, y2, size=6, fill=True):
        ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
        a = math.radians(ang)
        if fill:
            self.line(x1, y1, x2 - math.cos(a) * size * .8, y2 - math.sin(a) * size * .8)
        else:
            self.line(x1, y1, x2, y2)
        self.arrowhead(x2, y2, ang, size, fill)

    def zig(self, x0, x1, y=0, n=6, a=7):
        pts = [(x0, y)] + [(x0 + (x1 - x0) * (i + .5) / n, y - a if i % 2 == 0 else y + a)
                           for i in range(n)] + [(x1, y)]
        self.pl(pts)

    def coil(self, x0, x1, y=0, n=4, up=True):
        r = (x1 - x0) / (2 * n)
        for i in range(n):
            self.arc(x0 + r * (2 * i + 1), y, r, 180, 180 if up else -180)

    def vcoil(self, x, y0, y1, n=4, right=True):
        r = (y1 - y0) / (2 * n)
        for i in range(n):
            self.arc(x, y0 + r * (2 * i + 1), r, 270, 180 if right else -180)

    def wave(self, x0, x1, y, amp=3):
        """one sine period as two quadratic humps"""
        m = (x0 + x1) / 2
        self.s.path(x0, y).quad(((x0 + m) / 2, y - 2 * amp), (m, y)).quad(((m + x1) / 2, y + 2 * amp), (x1, y)).end(fill=False, stroke=True)
        self._bb((x0, y - amp), (x1, y + amp))

    def two_pin(self, body_l=-20, body_r=20, length=32, names=("1", "2")):
        if body_l > -length:
            self.line(-length, 0, body_l, 0)
        if body_r < length:
            self.line(body_r, 0, length, 0)
        self.pin(names[0], -length, 0, "L")
        self.pin(names[1], length, 0, "R")
