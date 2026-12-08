"""Starter-pack drop-in blocks (SPEC section 31.2) and the drawing context they share with templates.

A *block* draws one reusable part of a card into a rectangle: callsign header, banner, QSO table, signal report,
map with grid pin and path, equipment block, station info, POTA/SOTA badge, QR, logo placeholder, separators and icons,
a chart stub, a greeting line, frames and panels. Blocks are theme-neutral: every colour is a palette *role* and every
text a *style* (title/head/body/mono/script) that the theme resolves, so any block works with any theme.

    from scribe import blocks
    blocks.list()                                    # the palette: name, label, default size, params, slots used
    b = Builder(400, 160)
    blocks.place(b, "qso_table", 8, 8, 384, 80, theme="nautical", rows=2, src="list", qsos=[...])

``place`` draws filled in (plain SCRIBE ops, readable by any receiver). Inside templates the same functions run in three
modes (``Ctx.mode``): ``fill`` (everything inline), ``compile`` (static ops with FIELD references, for a template pack)
and ``overlay`` (only the dynamic regions: map, QR and equipment list, which a sender adds as ordinary chunks).
"""
from __future__ import annotations

import contextlib
import math

from . import equip as E
from . import hershey
from . import maps as M
from . import slots as SL
from . import themes as TH
from .builder import Builder
from .format import FONTS

_FLD = SL._FLD
_OPT = SL._OPT
expand_field = SL.expand_field


class _Null:
    """Swallows drawing calls (overlay mode draws only dynamic regions)."""
    def __getattr__(self, k):
        return lambda *a, **kw: self

    def __call__(self, *a, **kw):
        return self


NULL = _Null()
CAP = hershey.CAP


def text_width(font: int, s: str, size: float) -> float:
    return hershey.advance_width(font, s, CAP) * size / CAP


class Ctx:
    """Drawing context: a Builder plus a theme, slot values and a mode (fill | compile | overlay)."""

    def __init__(self, W, H, theme, mode="fill", slots=None, *, pack_version=None):
        self.pack_version = pack_version
        self.W, self.H, self.mode = W, H, mode
        self.th = theme
        self.slots = slots or {}
        self.flat = SL.flat(self.slots)
        self.card = (10, 10, W - 20, H - 20)
        self.body = (24, 22, W - 48, H - 22 - 32)
        self.fields, self.regions, self.chunks, self.warnings = [], {}, [], []
        self.b = Builder(W, H, bg=None)
        if mode == "compile":
            self._roles()
            self.b.bg = TH.ROLE_SLOT0 + 1
        elif mode == "fill":
            self.b.bg = self.b.color(self.hexc("bg"))
        else:                       # overlay: palette slots above everything a compiled template uses (SPEC 31.5)
            self.b.pal.next = TH.OVERLAY_SLOT0
        self.c = NULL if mode == "overlay" else self.b
        self._stack = 0

    # ---- palette
    def _roles(self):
        for i, r in enumerate(TH.ROLES):
            col = self.th["colors"][r]
            if len(col) == 9:
                a = int(col[7:9], 16)
                self.b.pal.ops.append(("COLORA", TH.ROLE_SLOT0 + i, int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16), a))
            else:
                self.b.pal.ops.append(("COLOR", TH.ROLE_SLOT0 + i, int(col[1:3], 16), int(col[3:5], 16), int(col[5:7], 16)))
        self.b.pal.next = TH.ROLE_SLOT0 + len(TH.ROLES)

    def hexc(self, v):
        """role name -> '#rrggbb' (always); other values pass through"""
        if v is None or v == "none":
            return None
        if isinstance(v, str) and v in TH.ROLES:
            return self.th["colors"][v]
        return v

    def col(self, v):
        """paint for static ops: a role slot paint in compile mode, the colour itself otherwise"""
        if v is None or v == "none":
            return None
        if isinstance(v, str) and v in TH.ROLES:
            if self.mode == "compile":
                return TH.ROLE_SLOT0 + TH.ROLES.index(v) + 1
            return self.th["colors"][v]
        return v

    def grad(self, kind, geom, stops):
        st = [(o, self.col(c)) for o, c in stops]
        if self.mode == "overlay":
            return 0
        if kind == "lin":
            return self.b.lingrad(*geom, st)
        return self.b.radgrad(*geom, st)

    # ---- shapes (roles in)
    @contextlib.contextmanager
    def group(self, alpha=255):
        if alpha >= 255 or self.mode == "overlay":
            yield
            return
        with self.b.group(alpha=int(alpha)):
            yield

    def rect(self, x, y, w, h, r=0, fill=None, stroke=None, width=1, alpha=255, dash=()):
        with self.group(alpha):
            self.c.rect(x, y, w, h, r=r, fill=self.col(fill), stroke=self.col(stroke), width=width, dash=dash)

    def circle(self, x, y, r, fill=None, stroke=None, width=1, alpha=255):
        with self.group(alpha):
            self.c.circle(x, y, r, fill=self.col(fill), stroke=self.col(stroke), width=width, dash=())

    def ellipse(self, x, y, rx, ry, fill=None, stroke=None, width=1, alpha=255):
        with self.group(alpha):
            self.c.ellipse(x, y, rx, ry, fill=self.col(fill), stroke=self.col(stroke), width=width, dash=())

    def arc(self, x, y, r, a0, sweep, fill=None, stroke=None, width=1, alpha=255, pie=False):
        with self.group(alpha):
            self.c.arc(x, y, r, a0, sweep, pie=pie, fill=self.col(fill), stroke=self.col(stroke), width=width, dash=())

    def line(self, x1, y1, x2, y2, stroke="ink", width=1, fill=None, alpha=255, dash=()):
        with self.group(alpha):
            self.c.line(x1, y1, x2, y2, stroke=self.col(stroke), width=width, fill=self.col(fill), dash=dash)

    def polyline(self, pts, stroke="ink", width=1, fill=None, alpha=255, dash=()):
        with self.group(alpha):
            self.c.polyline(pts, stroke=self.col(stroke), width=width, fill=self.col(fill), dash=dash)

    def polygon(self, pts, fill=None, stroke=None, width=1, alpha=255):
        with self.group(alpha):
            self.c.polygon(pts, fill=self.col(fill), stroke=self.col(stroke), width=width, dash=())

    def path(self, x, y, fill=None, stroke=None, width=1):
        """a path builder; for translucency wrap the whole path in ``with cx.group(alpha):``"""
        return self.c.path(x, y, fill=self.col(fill), stroke=self.col(stroke), width=width, dash=())

    def repeat(self, count, dx=0, dy=0):
        if self.mode == "overlay" or count < 1:
            return _NullCtx()
        return self.b.repeat(count, dx, dy)

    def push(self, force=False):
        if self.mode != "overlay" or force:
            self.b.cur.add("PUSH")
            self._stack_states = getattr(self, "_stack_states", [])
            self._stack_states.append(dict(self.b.cur.state))

    def pop(self, force=False):
        if self.mode != "overlay" or force:
            self.b.cur.add("POP")
            self.b.cur.state = self._stack_states.pop()

    def clip_rect(self, x, y, w, h):
        self.c.clip_rect(x, y, w, h)

    # ---- text
    def measure(self, style, s, size):
        return text_width(self.th["fonts"][style], s, size)

    def fit(self, style, sample, maxchars, maxw, size):
        """largest size <= `size` at which `maxchars` characters (sample padded with '0') fit in maxw"""
        s = sample + "0" * max(0, maxchars - len(sample))
        w = self.measure(style, s, size)
        return min(size, size * maxw / w) if w > maxw else size

    def _sample(self, fmt):
        def rep(m):
            n = m.group(1)
            if n in SL.BY_NAME:
                return SL.BY_NAME[n][3] or "0"
            return "0"
        return _FLD.sub(rep, _OPT.sub(lambda m: m.group(1), fmt))

    def text(self, x, y, fmt, style="body", color="ink", size=12, align="l", wmul=1.0, maxchars=None, maxw=None,
             valign=None, sample=None):
        """Draw text. ``fmt`` with {slot} references becomes a FIELD op in compile mode (a template field), is
        expanded in fill mode (no op when it expands to nothing) and is skipped in overlay mode. With maxw (+ maxchars) the size
        is chosen so maxchars characters fit; the choice depends only on the sample, never on the actual value, so
        fill and by-reference rendering of the same template match exactly."""
        if maxw is not None:
            smp = sample if sample is not None else self._sample(fmt)
            size = self.fit(style, smp, maxchars or len(smp), maxw, size)
        size = max(3, int(size))
        weight = self.th["weights"][style] * wmul
        al = {"l": "l", "c": "c", "r": "r"}[align]
        if valign:
            al += "-" + valign
        kw = dict(font=self.th["fonts"][style], size=size, align=al, tcolor=self.col(color), width=weight,
                  fill=None, stroke=None)
        dynamic = "{" in fmt
        if self.mode == "overlay":
            return
        if dynamic and self.mode == "compile":
            self.c.field(x, y, self.field(fmt), **kw)
        elif dynamic:
            s = expand_field(fmt, self.flat)
            if s:
                if maxchars and len(s) > maxchars:
                    self.warnings.append(f"{fmt!r} expands to {len(s)} characters, the template draws {maxchars}")
                    size2 = size * maxchars / len(s)
                    kw["size"] = max(3, int(size2))
                self.c.text(x, y, s, **kw)
        else:
            self.c.text(x, y, fmt, **kw)

    def field(self, fmt):
        if fmt not in self.fields:
            self.fields.append(fmt)
        return self.fields.index(fmt)

    def cell(self, fmt):
        """a table cell: the string itself, or a field reference in compile mode"""
        if "{" not in fmt:
            return fmt
        if self.mode == "compile":
            return ("F", self.field(fmt))
        return expand_field(fmt, self.flat)

    def table(self, x, y, colw, rowh, cells, style="body", size=9, zebra=False, header=True):
        if self.mode == "overlay":
            return
        self.c.table(x, y, colw, rowh, [[self.cell(c) for c in r] for r in cells], header=header, zebra=zebra,
                     fill=self.col("panel"), stroke=self.col("line"), width=1, tcolor=self.col("ink"),
                     font=self.th["fonts"][style], size=size, align="l", dash=())

    # ---- dynamic regions
    def dyn(self, name, rect, fn, isolate=False):
        """A region the sender fills with ordinary chunks. compile: only recorded; fill/overlay: fn(self) runs on the
        real canvas (self.b) with hex colours (self.hexc)."""
        self.regions[name] = [int(round(v)) for v in rect]
        if self.mode != "compile":
            if isolate:
                self.push(force=True)
            fn(self)
            if isolate:
                self.pop(force=True)

    def place(self, block, rect, /, **params):
        fn = BLOCKS[block][0]
        fn(self, *rect, **params)

    def icon(self, name, x, y, s, color="ink", color2=None):
        ICONS[name](self, x, y, s, color, color2 or "accent2")


class _NullCtx:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


# =====================================================================  icons (square s, centre x,y)
def _ic_tree(cx, x, y, s, c, c2):
    for k, (w, yy) in enumerate(((0.42, 0.18), (0.34, 0.0), (0.26, -0.18))):
        cx.polygon([(x - w * s, y + (yy + 0.2) * s), (x, y + (yy - 0.22) * s), (x + w * s, y + (yy + 0.2) * s)], fill=c)
    cx.rect(x - 0.06 * s, y + 0.38 * s, 0.12 * s, 0.14 * s, fill=c2)


def _ic_mountain(cx, x, y, s, c, c2):
    cx.polygon([(x - 0.5 * s, y + 0.4 * s), (x - 0.12 * s, y - 0.32 * s), (x + 0.12 * s, y + 0.05 * s),
                (x + 0.28 * s, y - 0.15 * s), (x + 0.52 * s, y + 0.4 * s)], fill=c)
    cx.polygon([(x - 0.2 * s, y - 0.17 * s), (x - 0.12 * s, y - 0.32 * s), (x - 0.04 * s, y - 0.17 * s),
                (x - 0.12 * s, y - 0.12 * s)], fill=c2)


def _ic_satellite(cx, x, y, s, c, c2):
    cx.rect(x - 0.12 * s, y - 0.12 * s, 0.24 * s, 0.24 * s, fill=c)
    for sx in (-1, 1):
        cx.rect(x + sx * 0.2 * s - (0.0 if sx > 0 else 0.28 * s), y - 0.09 * s, 0.28 * s, 0.18 * s, fill=c2, stroke=c, width=1)
    cx.line(x, y - 0.12 * s, x, y - 0.32 * s, stroke=c, width=1.2)
    cx.circle(x, y - 0.34 * s, 0.04 * s, fill=c)


def _ic_yagi(cx, x, y, s, c, c2):
    cx.line(x - 0.45 * s, y, x + 0.45 * s, y, stroke=c, width=1.6)
    for k, (dx, h) in enumerate(((-0.32, 0.26), (-0.12, 0.3), (0.08, 0.2), (0.26, 0.18), (0.42, 0.14))):
        cx.line(x + dx * s, y - h * s, x + dx * s, y + h * s, stroke=c2 if k == 1 else c, width=1.6)


def _ic_globe(cx, x, y, s, c, c2):
    cx.circle(x, y, 0.42 * s, stroke=c, width=1.6)
    cx.ellipse(x, y, 0.18 * s, 0.42 * s, stroke=c, width=1)
    cx.line(x - 0.42 * s, y, x + 0.42 * s, y, stroke=c, width=1)
    cx.arc(x, y - 0.6 * s, 0.6 * s, 55, 70, stroke=c, width=1)
    cx.arc(x, y + 0.6 * s, 0.6 * s, 235, 70, stroke=c, width=1)


def _ic_sun(cx, x, y, s, c, c2):
    cx.circle(x, y, 0.2 * s, fill=c)
    for k in range(8):
        a = k * math.pi / 4
        cx.line(x + 0.3 * s * math.cos(a), y + 0.3 * s * math.sin(a), x + 0.46 * s * math.cos(a), y + 0.46 * s * math.sin(a),
                stroke=c, width=1.6)


def _ic_snowflake(cx, x, y, s, c, c2):
    for k in range(3):
        a = k * math.pi / 3
        dx, dy = 0.46 * s * math.cos(a), 0.46 * s * math.sin(a)
        cx.line(x - dx, y - dy, x + dx, y + dy, stroke=c, width=1.4)
        for sg in (-1, 1):
            bx, by = x + sg * 0.3 * s * math.cos(a), y + sg * 0.3 * s * math.sin(a)
            for sa in (-1, 1):
                a2 = a + sa * 0.9
                cx.line(bx, by, bx + sg * 0.12 * s * math.cos(a2), by + sg * 0.12 * s * math.sin(a2), stroke=c, width=1.1)


def _ic_star(cx, x, y, s, c, c2):
    TH._star(cx, x, y, 0.48 * s, c)


def _ic_anchor(cx, x, y, s, c, c2):
    cx.circle(x, y - 0.36 * s, 0.07 * s, stroke=c, width=1.6)
    cx.line(x, y - 0.29 * s, x, y + 0.38 * s, stroke=c, width=1.8)
    cx.line(x - 0.16 * s, y - 0.18 * s, x + 0.16 * s, y - 0.18 * s, stroke=c, width=1.6)
    cx.arc(x, y + 0.1 * s, 0.34 * s, 20, 140, stroke=c, width=1.8)


def _ic_tower(cx, x, y, s, c, c2):
    cx.polyline([(x - 0.3 * s, y + 0.46 * s), (x, y - 0.36 * s), (x + 0.3 * s, y + 0.46 * s)], stroke=c, width=1.6)
    for k in range(4):
        yy = y + (0.3 - 0.2 * k) * s
        w = 0.3 * (1 - (0.3 - 0.2 * k + 0.46) / 0.82 * 0.0) * (yy - (y - 0.36 * s)) / (0.82 * s) * s * 0.78
        cx.line(x - w, yy, x + w, yy, stroke=c, width=1)
    cx.arc(x, y - 0.36 * s, 0.14 * s, 210, 120, stroke=c2, width=1.4)


def _ic_heart(cx, x, y, s, c, c2):
    cx.circle(x - 0.14 * s, y - 0.12 * s, 0.17 * s, fill=c)
    cx.circle(x + 0.14 * s, y - 0.12 * s, 0.17 * s, fill=c)
    cx.polygon([(x - 0.29 * s, y - 0.04 * s), (x + 0.29 * s, y - 0.04 * s), (x, y + 0.36 * s)], fill=c)


def _ic_wave(cx, x, y, s, c, c2):
    pts = [(x - 0.5 * s + i * s / 20, y - 0.2 * s * math.sin(i * math.pi / 5)) for i in range(21)]
    cx.polyline(pts, stroke=c, width=1.8)


def _ic_people(cx, x, y, s, c, c2):
    for dx, col in ((-0.2, c), (0.2, c2)):
        cx.circle(x + dx * s, y - 0.18 * s, 0.12 * s, fill=col)
        cx.arc(x + dx * s, y + 0.38 * s, 0.24 * s, 180, 180, fill=col, pie=True)


def _ic_trophy(cx, x, y, s, c, c2):
    cx.polygon([(x - 0.24 * s, y - 0.34 * s), (x + 0.24 * s, y - 0.34 * s), (x + 0.16 * s, y + 0.06 * s),
                (x - 0.16 * s, y + 0.06 * s)], fill=c)
    cx.arc(x - 0.24 * s, y - 0.2 * s, 0.1 * s, 90, 180, stroke=c, width=1.4)
    cx.arc(x + 0.24 * s, y - 0.2 * s, 0.1 * s, 270, 180, stroke=c, width=1.4)
    cx.rect(x - 0.04 * s, y + 0.06 * s, 0.08 * s, 0.16 * s, fill=c2)
    cx.rect(x - 0.18 * s, y + 0.22 * s, 0.36 * s, 0.1 * s, fill=c2)


def _ic_palm(cx, x, y, s, c, c2):
    cx.path(x - 0.04 * s, y + 0.4 * s, stroke=c2, width=2, fill=None).quad((x + 0.06 * s, y), (x, y - 0.22 * s)).end(fill=False)
    for a in (200, 240, 270, 300, 340):
        r = math.radians(a)
        cx.path(x, y - 0.22 * s, stroke=c, width=1.8, fill=None).quad(
            (x + 0.2 * s * math.cos(r), y - 0.22 * s + 0.2 * s * math.sin(r) - 0.1 * s),
            (x + 0.34 * s * math.cos(r), y - 0.22 * s + 0.3 * s * math.sin(r) + 0.1 * s)).end(fill=False)
    cx.arc(x, y + 0.46 * s, 0.36 * s, 200, 140, stroke=c, width=1.2)


def _ic_gift(cx, x, y, s, c, c2):
    cx.rect(x - 0.34 * s, y - 0.1 * s, 0.68 * s, 0.46 * s, fill=c)
    cx.rect(x - 0.38 * s, y - 0.24 * s, 0.76 * s, 0.16 * s, fill=c)
    cx.rect(x - 0.05 * s, y - 0.24 * s, 0.1 * s, 0.6 * s, fill=c2)
    cx.arc(x - 0.1 * s, y - 0.3 * s, 0.1 * s, 0, 360, stroke=c2, width=1.4)
    cx.arc(x + 0.1 * s, y - 0.3 * s, 0.1 * s, 0, 360, stroke=c2, width=1.4)


def _ic_radio(cx, x, y, s, c, c2):
    cx.rect(x - 0.44 * s, y - 0.22 * s, 0.88 * s, 0.56 * s, r=0.06 * s, stroke=c, width=1.6)
    cx.circle(x - 0.22 * s, y + 0.06 * s, 0.14 * s, stroke=c, width=1.4)
    cx.rect(x + 0.02 * s, y - 0.12 * s, 0.34 * s, 0.1 * s, fill=c2)
    cx.line(x + 0.02 * s, y + 0.1 * s, x + 0.36 * s, y + 0.1 * s, stroke=c, width=1)
    cx.line(x + 0.2 * s, y - 0.22 * s, x + 0.36 * s, y - 0.44 * s, stroke=c, width=1.4)


def _ic_headphones(cx, x, y, s, c, c2):
    cx.arc(x, y + 0.04 * s, 0.34 * s, 180, 180, stroke=c, width=2)
    cx.rect(x - 0.42 * s, y + 0.02 * s, 0.14 * s, 0.3 * s, r=0.04 * s, fill=c2, stroke=c, width=1)
    cx.rect(x + 0.28 * s, y + 0.02 * s, 0.14 * s, 0.3 * s, r=0.04 * s, fill=c2, stroke=c, width=1)


def _ic_pin(cx, x, y, s, c, c2):
    cx.circle(x, y - 0.14 * s, 0.24 * s, fill=c)
    cx.polygon([(x - 0.2 * s, y - 0.02 * s), (x + 0.2 * s, y - 0.02 * s), (x, y + 0.44 * s)], fill=c)
    cx.circle(x, y - 0.14 * s, 0.09 * s, fill=c2)


def _ic_bolt(cx, x, y, s, c, c2):
    cx.polygon([(x + 0.1 * s, y - 0.46 * s), (x - 0.24 * s, y + 0.06 * s), (x - 0.02 * s, y + 0.06 * s),
                (x - 0.12 * s, y + 0.46 * s), (x + 0.26 * s, y - 0.1 * s), (x + 0.04 * s, y - 0.1 * s)], fill=c)


ICONS = {"tree": _ic_tree, "mountain": _ic_mountain, "satellite": _ic_satellite, "yagi": _ic_yagi, "globe": _ic_globe,
         "sun": _ic_sun, "snowflake": _ic_snowflake, "star": _ic_star, "anchor": _ic_anchor, "tower": _ic_tower,
         "heart": _ic_heart, "wave": _ic_wave, "people": _ic_people, "trophy": _ic_trophy, "palm": _ic_palm,
         "gift": _ic_gift, "radio": _ic_radio, "headphones": _ic_headphones, "pin": _ic_pin, "bolt": _ic_bolt}


# =====================================================================  blocks
def _lab(cx, x, y, s, align="l", color="muted", size=7.5):
    cx.text(x, y, s, style="head", color=color, size=size, align=align)


def panel(cx, x, y, w, h, style="plain", title=None):
    """filled inset panel; style plain | rounded | titled"""
    r = 6 if style in ("rounded", "titled") else 0
    cx.rect(x, y, w, h, r=r, fill="panel", stroke="line", width=1)
    if style == "titled" and title:
        cx.rect(x + 8, y - 6, cx.measure("head", title, 8) + 12, 12, fill="paper", stroke=None)
        cx.text(x + 14, y + 3, title, style="head", color="muted", size=8)


def frame(cx, x, y, w, h, style=None):
    """a border in the theme's frame style (or `style`) around the rectangle"""
    th = cx.th if style is None else {**cx.th, "frame": style}
    old = cx.card
    cx.card = (x, y, w, h)
    TH.frame(cx, th)
    cx.card = old


def header(cx, x, y, w, h, variant="band"):
    """callsign header: variant band (call left, QTH right), center (stacked, centred)"""
    th = cx.th
    role = TH.header_shape(cx, th, (x, y, w, h)) if variant in ("band", "center") else "ink"
    pad = max(8, h * 0.14) + (14 if variant == "band" and th["accent"] in ("ribbon", "slash") else 0)
    if variant == "band":
        cs = min(h * 0.62, 46)
        cx.text(x + pad + (8 if th["accent"] == "tab" else 0), y + h * 0.5, "{call}", style="title", color=role,
                size=cs, maxchars=8, maxw=w * 0.5, valign="mid")
        rx = x + w - pad
        cx.text(rx, y + h * 0.34, "{name}", style="head", color=role, size=min(13, h * 0.24), align="r",
                maxchars=18, maxw=w * 0.4)
        cx.text(rx, y + h * 0.58, "{qth}", style="body", color=role, size=min(10, h * 0.18), align="r",
                maxchars=26, maxw=w * 0.4)
        cx.text(rx, y + h * 0.82, "{grid}", style="mono", color="hilite" if th["accent"] in TH.FILLED_HEADS else "accent",
                size=min(10, h * 0.18), align="r", maxchars=6, maxw=w * 0.3)
    else:       # center
        cs = min(h * 0.46, 46)
        cx.text(x + w / 2, y + h * 0.38, "{call}", style="title", color=role, size=cs, align="c", maxchars=8,
                maxw=w * 0.85, valign="mid")
        cx.text(x + w / 2, y + h * 0.82, "{name}{? - {qth}?}{? - {grid}?}", style="head", color=role,
                size=min(11, h * 0.15), align="c", maxchars=44, maxw=w * 0.95, valign="mid")


def banner(cx, x, y, w, h, text="CONFIRMING OUR QSO", variant="auto", maxchars=None):
    """a title banner: a filled shape (bar / ribbon / slash) in themes that have one, a ruled line with a gap otherwise"""
    th = cx.th
    role = "ink"
    smp = cx._sample(text)
    maxc = maxchars or max(len(smp), 12)
    size = cx.fit("head", smp, maxc, w * 0.88, int(h * 0.5))
    if variant in ("auto", "ribbon") and th["accent"] in ("ribbon", "slash", "bar"):
        role = TH.header_shape(cx, th, (x, y, w, h))
    else:
        tw = min(w * 0.9, cx.measure("head", smp + "0" * max(0, maxc - len(smp)), size)) + 22
        cx.line(x, y + h / 2, x + w, y + h / 2, stroke="line", width=1)
        cx.rect(x + w / 2 - tw / 2, y + 1, tw, h - 2, fill="paper", stroke=None)
    cx.text(x + w / 2, y + h / 2, text, style="head", color=role, size=size, align="c", valign="mid")


def to_radio(cx, x, y, w, h, label="TO RADIO", slot="their_call", maxchars=8):
    cx.rect(x, y, w, h, fill="panel", stroke="line", width=1)
    _lab(cx, x + 8, y + 12, label)
    cx.text(x + w / 2, y + h * 0.5, "{%s}" % slot, style="title", color="accent", size=min(h * 0.36, 32), align="c",
            maxchars=maxchars, maxw=w - 16, valign="mid")
    cx.text(x + w / 2, y + h - 10, "{their_name}", style="body", color="muted", size=9, align="c", maxchars=18, maxw=w - 16,
            valign="mid")


def signal_report(cx, x, y, w, h, label_s="SENT", label_r="RCVD", single=False):
    """RST boxes: sent (rst_s) and received (rst_r); single=True shows only rst_s (e.g. a receive report)"""
    n = 1 if single else 2
    gap = 6
    bw = (w - gap * (n - 1)) / n
    for i in range(n):
        bx = x + i * (bw + gap)
        cx.rect(bx, y, bw, h, fill="paper", stroke="accent", width=1.5)
        _lab(cx, bx + bw / 2, y + 11, "RST " + (label_s if i == 0 else label_r), align="c")
        cx.text(bx + bw / 2, y + h * 0.66, "{rst_s}" if i == 0 else "{rst_r}", style="mono", color="ink", size=min(h * 0.4, 28),
                align="c", maxchars=3, maxw=bw - 10, valign="mid", wmul=1.4)


def _qso_cols(w):
    # name, header, fraction of width
    full = [("call", "TO RADIO", .24), ("date", "DATE", .2), ("utc", "UTC", .12), ("band", "BAND", .14), ("mode", "MODE", .16),
            ("rst", "RST", .14)]
    if w < 330:
        return [c for c in full if c[0] != "date"]
    return full


_SAMPLES = {"call": "VE3XYZ/P", "heard": "BBC World", "date": "2026-12-02", "utc": "1432", "band": "70 cm", "mode": "VARA HF",
            "rst": "599", "freq": "14.0745", "snr": "-06", "exch": "001 A 72 TN"}
_SLOT_F = {"call": "{their_call}", "heard": "{heard}", "date": "{date}", "utc": "{utc}", "band": "{band}", "mode": "{mode}",
           "rst": "{rst_s}", "freq": "{freq}", "snr": "{snr}"}


def qso_table(cx, x, y, w, h, rows=1, src="slot", cols=None):
    """QSO table. src='slot': one QSO from the their_call/date/utc/band/mode/rst_s slots; src='list': `rows` rows from the
    qsos slot (call/utc/band/mode/rst per row, one common date). Header row + rows."""
    cols = cols or _qso_cols(w)
    tot = sum(c[2] for c in cols)
    colw = [int(w * c[2] / tot) for c in cols]
    colw[-1] = int(w) - sum(colw[:-1])
    rowh = h / (rows + 1)
    size = max(5, min(10, rowh * 0.42))
    for (name, hd, _f), cw in zip(cols, colw):
        for smp, st in ((_SAMPLES.get(name, "0000"), size), (hd, size * 0.8)):
            tw = cx.measure("body", smp, 1)
            size = min(size, (cw - 6) / tw) if tw else size
    cells = [[c[1] for c in cols]]
    for r in range(1, rows + 1):
        row = []
        for name, _hd, _f in cols:
            f = _SLOT_F[name]
            if src == "list" and name in ("call", "utc", "band", "mode", "rst"):
                f = "{q%d.%s}" % (r, name)
            row.append(f)
        cells.append(row)
    cx.table(x, y, colw, int(rowh), cells, style="body", size=max(4, int(size)), zebra=True)


def map_pin(cx, x, y, w, h, path=True, basemap="land"):
    """Map with a pin at your grid and (when `their_grid` is sent) a great-circle path to theirs. The basemap is the
    receiver's own (MAPVIEW land); no tiles are in the file. Without a grid the map shows the world."""
    cx.rect(x, y, w, h, fill="#cfe3f3", stroke="line", width=1.5)

    def dyn(cx):
        _map_ops(cx, x + 1, y + 1, w - 2, h - 2, path, basemap)
    cx.dyn("map", (x, y, w, h), dyn, isolate=True)
    cx.rect(x, y, w, h, fill=None, stroke="line", width=1.5)


def _great_circle(a, b, n):
    (la1, lo1), (la2, lo2) = [(math.radians(p[0]), math.radians(p[1])) for p in (a, b)]
    d = 2 * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2))
    if d < 1e-6:
        return [a, b]
    out = []
    for i in range(n + 1):
        f = i / n
        A, B = math.sin((1 - f) * d) / math.sin(d), math.sin(f * d) / math.sin(d)
        x = A * math.cos(la1) * math.cos(lo1) + B * math.cos(la2) * math.cos(lo2)
        yv = A * math.cos(la1) * math.sin(lo1) + B * math.cos(la2) * math.sin(lo2)
        z = A * math.sin(la1) + B * math.sin(la2)
        out.append((math.degrees(math.atan2(z, math.hypot(x, yv))), math.degrees(math.atan2(yv, x))))
    return out


def _merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-80, min(80, lat))) / 2)))


def _unmerc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


def map_bounds(pts, aspect):
    """(lat0, lon0, lat1, lon1) NW..SE, Mercator, padded, to `aspect` = w/h"""
    las = [p[0] for p in pts]
    los = [p[1] for p in pts]
    if len(pts) == 1:
        c = pts[0]
        half = 2.2
        las, los = [c[0] - half, c[0] + half], [c[1] - half * 1.6, c[1] + half * 1.6]
    y0, y1 = _merc(max(las)), _merc(min(las))
    x0, x1 = min(los), max(los)
    pad = 0.28
    dy, dx = max(y0 - y1, 3.0), max(x1 - x0, 3.0)
    y0, y1, x0, x1 = y0 + dy * pad, y1 - dy * pad, x0 - dx * pad, x1 + dx * pad
    dy, dx = y0 - y1, x1 - x0
    if dx / dy < aspect:
        c = (x0 + x1) / 2
        dx = dy * aspect
        x0, x1 = c - dx / 2, c + dx / 2
    else:
        c = (y0 + y1) / 2
        dy = dx / aspect
        y0, y1 = c + dy / 2, c - dy / 2
    x0, x1 = max(-179.9, x0), min(179.9, x1)
    return _unmerc(y0), x0, _unmerc(y1), x1


def _map_ops(cx, x, y, w, h, path=True, basemap="land"):
    s = cx.slots
    pts, names = [], []
    if "grid" in s:
        pts.append(SL.grid_latlon(s["grid"]))
        names.append(s.get("call", ""))
    if "their_grid" in s:
        pts.append(SL.grid_latlon(s["their_grid"]))
        names.append(s.get("their_call", ""))
    d = cx.dc if hasattr(cx, "dc") else cx.b
    if not pts:
        d.mapview(x, y, w, h, 75, -170, -55, 170, proj="mercator", basemap=basemap, graticule=False, frame=False)
        return
    la0, lo0, la1, lo1 = map_bounds(pts, w / h)
    d.mapview(x, y, w, h, la0, lo0, la1, lo1, proj="mercator", basemap=basemap, graticule=True, frame=False)
    if path and len(pts) == 2:
        far = abs(pts[0][0] - pts[1][0]) + abs(pts[0][1] - pts[1][1])
        gc = _great_circle(pts[0], pts[1], 3 if far < 30 else 7)
        d.geopath(gc, q=5, stroke=cx.hexc("accent"), width=2, fill=None, dash=(5, 3), alpha=255)
    for i, (p, nm) in enumerate(zip(pts, names)):
        d.geomark(p[0], p[1], nm, sym=0, stroke=cx.hexc("accent" if i == 0 else "accent2"),
                  fill=cx.hexc("accent" if i == 0 else "accent2"), font=0, size=9, tcolor=cx.hexc("#1b2733"),
                  width=1, alpha=255, dash=())


def equip_block(cx, x, y, w, h, title="STATION", lines=3):
    """Station equipment from the dictionary. The list itself is an `x` chunk (ext 65) the receiver resolves; this block
    draws the plate it sits on and its title. For gear that is not in the dictionary use the rig_text / ant_text slots
    (two plain lines) instead of `equip`; sending both overprints them."""
    plate = "#f8f8f4"
    cx.rect(x, y, w, h, r=0, fill=plate, stroke="line", width=1)
    cx.rect(x, y, w, 12, fill="panel", stroke="line", width=1)
    _lab(cx, x + 6, y + 9, title)
    box = (x + 6, y + 14, w - 12, h - 16)
    cx.text(box[0], y + 24, "Rig: {rig_text}", style="body", color="#222222", size=8, maxchars=30, maxw=w - 12)
    cx.text(box[0], y + 36, "Ant: {ant_text}", style="body", color="#222222", size=8, maxchars=30, maxw=w - 12)

    def dyn(cx):
        items = cx.slots.get("equip")
        if items:
            cx.chunks.append(E.chunk(E.Equip(items, box=tuple(int(v) for v in box), title=None)))
    cx.dyn("equip", box, dyn)


def station_info(cx, x, y, w, h, items=("qth", "grid", "power_w", "operator")):
    cx.rect(x, y, w, h, fill=None, stroke="line", width=1)
    n = len(items)
    rowh = h / max(1, n)
    for i, it in enumerate(items):
        yy = y + rowh * (i + 0.5)
        lab = {"qth": "QTH", "grid": "GRID", "power_w": "PWR", "operator": "OP", "club": "CLUB", "rig_text": "RIG",
               "ant_text": "ANT", "date": "DATE", "utc": "UTC", "name": "NAME"}.get(it, it.upper())
        fmt = "{power_w} W" if it == "power_w" else "{%s}" % it
        _lab(cx, x + 6, yy, lab, size=7)
        cx.text(x + 40, yy, fmt, style="mono" if it in ("grid", "power_w") else "body", color="ink", size=min(10, rowh * 0.55),
                maxchars=18, maxw=w - 46, valign="mid")


def badge(cx, x, y, w, h, kind="pota"):
    """round award-style badge with an icon, a caption and the reference: pota {park_ref}, sota {summit_ref},
    iota {iota_ref}, sat {satellite}, contest {contest}"""
    icon, cap, fmt = {"pota": ("tree", "POTA", "{park_ref}"), "sota": ("mountain", "SOTA", "{summit_ref}"),
                      "iota": ("palm", "IOTA", "{iota_ref}"), "sat": ("satellite", "SAT", "{satellite}"),
                      "contest": ("trophy", "CONTEST", "{contest}"), "dx": ("globe", "DX", "{dxcc}"),
                      "meet": ("people", "EYEBALL", "{event}"), "swl": ("headphones", "SWL", "{heard}"),
                      "xmas": ("gift", "HAPPY", "{year}")}[kind]
    if cx.pack_version != 1:
        reference = expand_field(fmt, cx.flat)
        label_height = min(16, h / 5) if reference else 0
        r = min(w - 4, h - label_height - 4) / 2
        centre_x, centre_y = x + w / 2, y + (h - label_height) / 2
        cx.circle(centre_x, centre_y, r, fill="paper", stroke="ink", width=1.5)
        cx.icon(icon, centre_x, centre_y - r * 0.18, r * 1.10, "ink", "accent")
        cx.text(centre_x, centre_y + r * 0.57, cap, style="head", color="ink",
                size=max(3, min(9, r * 0.38)), align="c", valign="mid")
        if reference:
            cx.text(centre_x, y + h - label_height / 2, fmt, style="head", color="ink",
                    size=9, align="c", valign="mid", maxchars=12, maxw=w-6)
        return
    r = min(w, h * 0.78) / 2
    cxm, cym = x + w / 2, y + r + 1
    cx.circle(cxm, cym, r, fill="accent", stroke="hilite", width=2.5)
    cx.circle(cxm, cym, r - 4, fill=None, stroke="paper", width=1, alpha=160)
    cx.icon(icon, cxm, cym - r * 0.12, r * 1.2, "paper", "hilite")
    cx.rect(x + 2, y + 2 * r - 6, w - 4, 16, r=3, fill="paper", stroke="accent", width=1.5)
    cx.text(x + w / 2, y + 2 * r + 2, fmt, style="head", color="ink", size=9, align="c", valign="mid",
            maxchars=12, maxw=w - 10)
    cx.text(cxm, cym + r * 0.62, cap, style="head", color="paper", size=7, align="c", valign="mid")


def qr(cx, x, y, w, h, data="https://www.qrz.com/db/{call}"):
    """QR code (url slot, else a QRZ page for the call). The QR op is a dynamic region: the sender adds it."""
    side = min(w, h)

    def dyn(cx):
        s = cx.slots
        url = s.get("url") or (("https://www.qrz.com/db/" + s["call"]) if "call" in s else None)
        if not url:
            return
        import segno
        n = len(segno.make_qr(url, error="m", mode="byte", boost_error=False).matrix)
        mod = max(1, int(side // (n + 8)))
        d = cx.b
        px = x + (w - (n + 8) * mod) / 2 + 4 * mod
        py = y + (h - (n + 8) * mod) / 2 + 4 * mod
        d.qr(px, py, mod, url, "M", fill="#000000" if cx.th["key"] != "dark" else "#000000", stroke=None, alpha=255, dash=())
    cx.dyn("qr", (x, y, side, side), dyn)


def logo_placeholder(cx, x, y, w, h, shape="rect", label="LOGO"):
    if shape == "circle":
        r = min(w, h) / 2 - 1
        cx.circle(x + w / 2, y + h / 2, r, fill=None, stroke="line", width=1.2)
        cx.circle(x + w / 2, y + h / 2, r * 0.62, fill=None, stroke="line", width=1, alpha=120)
    else:
        cx.rect(x, y, w, h, r=4, fill=None, stroke="line", width=1.2, dash=(4, 3))
        cx.line(x + 4, y + 4, x + w - 4, y + h - 4, stroke="line", width=1, alpha=70)
        cx.line(x + w - 4, y + 4, x + 4, y + h - 4, stroke="line", width=1, alpha=70)
    cx.rect(x + w / 2 - 22, y + h / 2 - 7, 44, 14, fill="paper", stroke=None)
    cx.text(x + w / 2, y + h / 2, label, style="head", color="muted", size=8, align="c", valign="mid")


def separator(cx, x, y, w, h, style="line"):
    ym = y + h / 2
    if style == "line":
        cx.line(x, ym, x + w, ym, stroke="line", width=1)
    elif style == "double":
        cx.line(x, ym - 2, x + w, ym - 2, stroke="line", width=1)
        cx.line(x, ym + 2, x + w, ym + 2, stroke="line", width=1)
    elif style == "dots":
        n = max(1, int(w // 10))
        with cx.repeat(n, 10, 0):
            cx.circle(x + 5, ym, 1.5, fill="accent")
    elif style == "diamonds":
        cx.line(x, ym, x + w / 2 - 14, ym, stroke="line", width=1)
        cx.line(x + w / 2 + 14, ym, x + w, ym, stroke="line", width=1)
        for k in (-1, 0, 1):
            xx = x + w / 2 + k * 8
            cx.polygon([(xx - 3, ym), (xx, ym - 3), (xx + 3, ym), (xx, ym + 3)], fill="accent")
    elif style == "wave":
        n = max(2, int(w // 20))
        pts = [(x + i * w / (n * 8), ym + 3 * math.sin(i * math.pi / 4)) for i in range(n * 8 + 1)]
        cx.polyline(pts, stroke="accent", width=1.2)
    elif style == "stars":
        cx.line(x, ym, x + w / 2 - 16, ym, stroke="line", width=1)
        cx.line(x + w / 2 + 16, ym, x + w, ym, stroke="line", width=1)
        for k in (-1, 0, 1):
            TH._star(cx, x + w / 2 + k * 10, ym, 3.5, "hilite" if k == 0 else "accent")


def icon_block(cx, x, y, w, h, name="star"):
    cx.icon(name, x + w / 2, y + h / 2, min(w, h) * 0.9, "accent", "accent2")


def chart_stub(cx, x, y, w, h, title="BAND ACTIVITY", values=(3, 6, 9, 5, 11, 8, 4, 7), kind="bars"):
    """a small stand-in chart (static ops; replace the values or switch to a CHART/record dataset in the editor)"""
    cx.rect(x, y, w, h, fill="paper", stroke="line", width=1)
    _lab(cx, x + 6, y + 10, title, size=7.5)
    px0, py0, pw, ph = x + 8, y + 16, w - 16, h - 24
    cx.line(px0, py0 + ph, px0 + pw, py0 + ph, stroke="ink", width=1)
    cx.line(px0, py0, px0, py0 + ph, stroke="ink", width=1)
    lo = min(0, min(values))
    span = (max(values) - lo) or 1
    n = len(values)
    if kind == "bars":
        bw = pw / n
        for i, v in enumerate(values):
            bh = max(1, ph * (v - lo) / span)
            cx.rect(px0 + i * bw + 2, py0 + ph - bh, bw - 4, bh, fill="accent" if i % 2 == 0 else "accent2", stroke=None)
    else:
        pts = [(px0 + pw * i / (n - 1), py0 + ph - ph * (v - lo) / span) for i, v in enumerate(values)]
        cx.polyline(pts, stroke="accent", width=1.8)
        for p in pts:
            cx.circle(p[0], p[1], 2, fill="accent2")
    for k in (1, 2, 3):
        cx.line(px0, py0 + ph * k / 4, px0 + pw, py0 + ph * k / 4, stroke="line", width=0.5, alpha=120)


def greeting(cx, x, y, w, h, fmt="{greeting|73 and best wishes}", style="script", size=None):
    s = size or min(h * 0.55, 26)
    cx.text(x + w / 2, y + h / 2, fmt, style=style, color="accent", size=s, align="c", valign="mid", maxchars=34, maxw=w * 0.96,
            sample="Merry Christmas and 73")


def kv(cx, x, y, w, h, label, fmt, style="mono", size=11, align="l", maxchars=14):
    """label over value"""
    _lab(cx, x if align == "l" else x + w, y + 8, label, align=align)
    cx.text(x if align == "l" else x + w, y + h * 0.72, fmt, style=style, color="ink", size=size, align=align,
            maxchars=maxchars, maxw=w)


def text_line(cx, x, y, w, h, fmt, style="body", size=11, color="ink", align="l", maxchars=40):
    ax = {"l": x, "c": x + w / 2, "r": x + w}[align]
    cx.text(ax, y + h / 2, fmt, style=style, color=color, size=size, align=align, valign="mid", maxchars=maxchars, maxw=w)


def page(cx, x, y, w, h):
    """the theme's whole page: background, ornaments and frame, drawn first"""
    TH.background(cx, cx.th)
    TH.ornament(cx, cx.th)
    TH.frame(cx, cx.th)


# name -> (fn, default (w, h), label, params, slots)
BLOCKS = {
    "page": (page, (640, 408), "Page: theme background, ornaments, frame", {}, []),
    "frame": (frame, (300, 160), "Border / frame in the theme's style", {"style": "single|double|rounded|rope|..."}, []),
    "panel": (panel, (200, 80), "Inset panel", {"style": "plain|rounded|titled", "title": "text"}, []),
    "header": (header, (588, 62), "Callsign header", {"variant": "band|center"}, ["call", "name", "qth", "grid"]),
    "banner": (banner, (400, 22), "Banner", {"text": "text", "variant": "auto|ribbon|line", "maxchars": "int"}, []),
    "to_radio": (to_radio, (150, 70), "To-radio callsign box", {"label": "text", "slot": "their_call|heard", "maxchars": "int"},
                 ["their_call", "their_name"]),
    "qso_table": (qso_table, (588, 52), "QSO table (1 or several QSOs)", {"rows": "int", "src": "slot|list", "cols": "list"},
                  ["their_call", "date", "utc", "band", "mode", "rst_s", "qsos"]),
    "signal_report": (signal_report, (170, 56), "Signal report (RST sent / received)", {"single": "bool"}, ["rst_s", "rst_r"]),
    "map_pin": (map_pin, (250, 140), "Map with grid pin and path", {"path": "bool", "basemap": "land|osm (receiver-side tiles)"}, ["grid", "their_grid", "call", "their_call"]),
    "equip_block": (equip_block, (240, 60), "Equipment block (dictionary list)", {"title": "text"}, ["equip", "rig_text", "ant_text", "power_w"]),
    "station_info": (station_info, (170, 64), "Station info", {"items": "list of slots"}, ["qth", "grid", "power_w", "operator"]),
    "badge": (badge, (76, 92), "Award badge (POTA / SOTA / IOTA / SAT ...)", {"kind": "pota|sota|iota|sat|contest|dx|meet|swl|xmas"},
              ["park_ref", "summit_ref", "iota_ref", "satellite", "contest"]),
    "qr": (qr, (80, 80), "QR code", {}, ["url", "call"]),
    "logo_placeholder": (logo_placeholder, (90, 60), "Logo placeholder", {"shape": "rect|circle", "label": "text"}, []),
    "separator": (separator, (300, 10), "Separator", {"style": "line|double|dots|diamonds|wave|stars"}, []),
    "icon": (icon_block, (40, 40), "Icon", {"name": "|".join(sorted(ICONS))}, []),
    "chart_stub": (chart_stub, (180, 90), "Chart stub", {"title": "text", "values": "list", "kind": "bars|line"}, []),
    "greeting": (greeting, (300, 34), "Greeting line", {"fmt": "text with {greeting}"}, ["greeting"]),
    "kv": (kv, (100, 34), "Label over value", {"label": "text", "fmt": "field format", "maxchars": "int"}, []),
    "text_line": (text_line, (300, 18), "Text line", {"fmt": "field format"}, []),
}


def list():       # noqa: A001 - public API name
    """The block palette: [{name, label, size, params, slots}]"""
    return [{"name": k, "label": v[2], "size": [*v[1]], "params": v[3], "slots": v[4]}
            for k, v in BLOCKS.items() if k not in ("page",)]


def place(b: Builder, block: str, x, y, w, h, /, theme=None, overrides=None, **params):
    """Draw block `name` into Builder `b` at x, y, w, h, filled in (plain ops). Slot values come in via ``slots=`` or as
    keyword arguments not consumed by the block. Returns the Ctx (its .chunks hold any equipment chunk to add to the
    document, ``.warnings`` any text that did not fit)."""
    slots = params.pop("slots", None) or {}
    fn, _sz, _l, pdef, _s = BLOCKS[block]
    own = {k: params.pop(k) for k in [*params] if k in pdef}
    for k in [*params]:
        if k in SL.BY_NAME or k == "equip":
            slots[k] = params.pop(k)
    if params:
        raise TypeError(f"unknown parameters for block {block}: {sorted(params)}")
    th = TH.get(theme, overrides)
    slots = {k: (v if k == "equip" else SL.norm(k, v)) for k, v in slots.items()}
    cx = Ctx(b.w, b.h, th, "fill", slots)
    cx.b = b                         # draw into the caller's builder, colours by value
    cx.c = b
    cx.dc = b
    fn(cx, x, y, w, h, **own)
    return cx


def suggest_greeting(date, name=None, call=None, window=3, lx=None):
    """A seasonal greeting for a QSO date from the lexicon's holiday table (SPEC 30.5), or None. Fixed-date, nth-weekday
    and Easter-based holidays count when the date is within ``window`` days; lunar ones are skipped. The text is ordinary
    text, so it can go in the ``greeting`` slot of any template ("Merry Christmas de N0SIM") and still be lexicon-coded
    if sent as free text."""
    import datetime as dt
    from . import lexicon as LX
    d = dt.date.fromisoformat(str(date))
    lx = lx or LX.load()
    best = None
    for h in lx.holidays:
        if not h.get("greeting"):
            continue
        for yr in (d.year - 1, d.year, d.year + 1):
            try:
                hd = LX.holiday_date(h["name"], yr, lx=lx)
            except Exception:
                hd = None
            if hd is None:
                continue
            gap = abs((hd - d).days)
            if gap <= window and (best is None or gap < best[0]):
                best = (gap, h["greeting"], yr)
    if best is None:
        return None
    return LX.greeting_text(best[1], name=name, call=call, year=best[2] if best[1] == "Happy New Year" else None)
