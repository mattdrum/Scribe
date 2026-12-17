"""Float vector canvas for the 0.2 line-style prototype (reference implementation, ADR v02-12 section 6.3).

Same drawing calls as the SCRIBE Builder (style, rect, circle, ellipse, line, polyline, polygon,
text, group, dash_offset) so the ADR 0016 recipes run unchanged, plus true-curve paths (cubic
Beziers), clipping and gradients. Nothing is quantised: coordinates, widths and radii are floats.
Rendering goes through cairo: PNG at any scale (anti-aliased) and PDF as vector paths.

Paints are colours or Grad objects. A Palette (colour or mono) resolves material ramps.
"""
import math
import cairo

KAPPA = 0.5522847498307936

def parse_color(c):
    if c is None: return None
    if isinstance(c, tuple): return (*c[:3], c[3] if len(c) > 3 else 1.0)
    c = c.strip().lstrip("#")
    if len(c) == 3: c = "".join(ch * 2 for ch in c)
    r, g, b = int(c[0:2], 16) / 255, int(c[2:4], 16) / 255, int(c[4:6], 16) / 255
    a = int(c[6:8], 16) / 255 if len(c) == 8 else 1.0
    return (r, g, b, a)

def hexc(rgba):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v * 255))) for v in rgba[:3])

def mix(a, b, t):
    a, b = parse_color(a), parse_color(b)
    return hexc(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))

class Grad:
    """kind 'lin' geom (x1,y1,x2,y2) or 'rad' geom (cx,cy,r[,fx,fy]); stops [(offset, colour)]"""
    def __init__(self, kind, geom, stops): self.kind, self.geom, self.stops = kind, geom, stops

def circle_segs(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    k = KAPPA
    return [("M", (cx + rx, cy)),
            ("C", (cx + rx, cy + k * ry), (cx + k * rx, cy + ry), (cx, cy + ry)),
            ("C", (cx - k * rx, cy + ry), (cx - rx, cy + k * ry), (cx - rx, cy)),
            ("C", (cx - rx, cy - k * ry), (cx - k * rx, cy - ry), (cx, cy - ry)),
            ("C", (cx + k * rx, cy - ry), (cx + rx, cy - k * ry), (cx + rx, cy)), ("Z",)]

def rrect_segs(x, y, w, h, r=0):
    if not r: return [("M", (x, y)), ("L", (x + w, y)), ("L", (x + w, y + h)), ("L", (x, y + h)), ("Z",)]
    r = min(r, w / 2, h / 2); k = r * (1 - KAPPA)
    return [("M", (x + r, y)), ("L", (x + w - r, y)), ("C", (x + w - k, y), (x + w, y + k), (x + w, y + r)),
            ("L", (x + w, y + h - r)), ("C", (x + w, y + h - k), (x + w - k, y + h), (x + w - r, y + h)),
            ("L", (x + r, y + h)), ("C", (x + k, y + h), (x, y + h - k), (x, y + h - r)),
            ("L", (x, y + r)), ("C", (x, y + k), (x + k, y), (x + r, y)), ("Z",)]

def poly_segs(pts, closed=False):
    s = [("M", tuple(pts[0]))] + [("L", tuple(p)) for p in pts[1:]]
    return s + [("Z",)] if closed else s

_UNSET = object()

class FCanvas:
    def __init__(self, w, h, bg=None):
        self.w, self.h, self.bg = w, h, bg
        self.ops = []
        self.st = dict(fill=None, stroke="#000000", width=1.0, dash=(), dashoff=0.0, capjoin=0, alpha=1.0,
                       font=0, tsize=20, talign=0, tcolor="#000000", miter=3.0, evenodd=False)
        self._stack = []

    # ---- state ------------------------------------------------------------
    def style(self, fill=_UNSET, stroke=_UNSET, width=None, font=None, size=None, align=None,
              tcolor=_UNSET, dash=None, capjoin=None, shift=None, alpha=None, miter=None, evenodd=None):
        s = self.st
        if fill is not _UNSET: s["fill"] = fill
        if stroke is not _UNSET: s["stroke"] = stroke
        if tcolor is not _UNSET: s["tcolor"] = tcolor
        if width is not None: s["width"] = float(width)
        if dash is not None: s["dash"] = tuple(dash)
        if capjoin is not None: s["capjoin"] = capjoin
        if size is not None: s["tsize"] = size
        if align is not None: s["talign"] = align
        if alpha is not None: s["alpha"] = alpha if alpha <= 1.0 else alpha / 255
        if miter is not None: s["miter"] = miter
        if evenodd is not None: s["evenodd"] = evenodd
        return self

    def dash_offset(self, off): self.st["dashoff"] = float(off)

    def markers(self, *a, **k): pass

    def lingrad(self, x1, y1, x2, y2, stops): return Grad("lin", (x1, y1, x2, y2), stops)
    def radgrad(self, cx, cy, r, stops, fx=None, fy=None):
        return Grad("rad", (cx, cy, r, cx if fx is None else fx, cy if fy is None else fy), stops)

    # ---- drawing ----------------------------------------------------------
    def _draw(self, segs, st):
        s = dict(self.st); s.update(st)
        self.ops.append(("draw", segs, s))

    def _tmpa(fn):
        """an alpha passed to a shape call applies to that shape only (it does not stay in the style state)"""
        def w(self, *a, **st):
            keep = self.st["alpha"] if "alpha" in st else None
            fn(self, *a, **st)
            if keep is not None: self.st["alpha"] = keep
        return w

    @_tmpa
    def path(self, segs, **st):
        self.style(**st); self._draw(segs, {})

    @_tmpa
    def rect(self, x, y, w, h, r=0, **st): self.style(**st); self._draw(rrect_segs(x, y, w, h, r), {})
    @_tmpa
    def circle(self, x, y, r, **st): self.style(**st); self._draw(circle_segs(x, y, r), {})
    @_tmpa
    def ellipse(self, x, y, rx, ry, **st): self.style(**st); self._draw(circle_segs(x, y, rx, ry), {})
    @_tmpa
    def line(self, x1, y1, x2, y2, **st): self.style(**st); self._draw([("M", (x1, y1)), ("L", (x2, y2))], {"fill": None})
    @_tmpa
    def polyline(self, pts, **st):
        self.style(**st); self._draw(poly_segs(pts), {"fill": None})
    @_tmpa
    def polygon(self, pts, **st): self.style(**st); self._draw(poly_segs(pts, True), {})

    def text(self, x, y, s, **st):
        self.style(**st); self.ops.append(("text", (x, y, s), dict(self.st)))

    def group(self, translate=None, rotate=None, scale=None, alpha=None):
        return _Group(self, translate, rotate, scale, alpha)

    def mono(self, resolver): return _Mono(self, resolver)   # colours inside resolve through resolver (mono mode)

    def clip_path(self, segs): return _Clip(self, segs)
    def clip_rect(self, x, y, w, h): return _Clip(self, rrect_segs(x, y, w, h))

    # ---- rendering --------------------------------------------------------
    def render(self, ctx, resolve=None):
        """resolve(colour_or_none) -> rgba; used for mono mode (maps every colour through the palette)."""
        base = resolve or (lambda c: parse_color(c)); mstack = [base]
        res = lambda c: mstack[-1](c)
        ctx.set_tolerance(0.01)
        ctx.set_antialias(cairo.ANTIALIAS_BEST)
        if self.bg is not None:
            ctx.set_source_rgba(*res(self.bg)); ctx.paint()
        depth = 0
        for op in self.ops:
            k = op[0]
            if k == "push": ctx.save()
            elif k == "pop": ctx.restore()
            elif k == "tr": ctx.translate(op[1], op[2])
            elif k == "rot": ctx.rotate(op[1])
            elif k == "sc": ctx.scale(op[1], op[2])
            elif k == "mono": mstack.append(op[1])
            elif k == "endmono": mstack.pop()
            elif k == "clip": _path(ctx, op[1]); ctx.clip()
            elif k == "draw": self._do_draw(ctx, op[1], op[2], res)
            elif k == "text": self._do_text(ctx, op[1], op[2], res)

    def _paint(self, ctx, p, alpha, res):
        if isinstance(p, Grad):
            if p.kind == "lin": pat = cairo.LinearGradient(*p.geom)
            else:
                cx, cy, r, fx, fy = p.geom; pat = cairo.RadialGradient(fx, fy, 0, cx, cy, r)
            for o, c in p.stops:
                rgba = res(c); pat.add_color_stop_rgba(o, rgba[0], rgba[1], rgba[2], rgba[3] * alpha)
            ctx.set_source(pat)
        else:
            rgba = res(p); ctx.set_source_rgba(rgba[0], rgba[1], rgba[2], rgba[3] * alpha)

    def _do_draw(self, ctx, segs, s, res):
        _path(ctx, segs)
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD if s["evenodd"] else cairo.FILL_RULE_WINDING)
        a = s["alpha"]
        if s["fill"] is not None:
            self._paint(ctx, s["fill"], a, res)
            if s["stroke"] is not None and s["width"] > 0: ctx.fill_preserve()
            else: ctx.fill()
        if s["stroke"] is not None and s["width"] > 0:
            self._paint(ctx, s["stroke"], a, res)
            ctx.set_line_width(s["width"])
            cj = s["capjoin"]
            ctx.set_line_cap([cairo.LINE_CAP_BUTT, cairo.LINE_CAP_ROUND, cairo.LINE_CAP_SQUARE][min(cj & 3, 2)])
            ctx.set_line_join([cairo.LINE_JOIN_MITER, cairo.LINE_JOIN_ROUND, cairo.LINE_JOIN_BEVEL][min((cj >> 2) & 3, 2)])
            ctx.set_miter_limit(s["miter"])
            if s["dash"]: ctx.set_dash([max(d, 1e-4) for d in s["dash"]], s["dashoff"])
            else: ctx.set_dash([])
            ctx.stroke()
        ctx.new_path()

    def _do_text(self, ctx, a, s, res):
        x, y, txt = a
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                             cairo.FONT_WEIGHT_BOLD if s["width"] > s["tsize"] * 0.12 else cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(s["tsize"] / 0.72)
        ext = ctx.text_extents(txt); al = s["talign"] & 3
        if al == 1: x -= ext.x_advance / 2
        elif al == 2: x -= ext.x_advance
        self._paint(ctx, s["tcolor"], s["alpha"], res)
        ctx.move_to(x, y); ctx.show_text(txt); ctx.new_path()

def _path(ctx, segs):
    ctx.new_path()
    for sg in segs:
        c = sg[0]
        if c == "M": ctx.move_to(*sg[1])
        elif c == "L": ctx.line_to(*sg[1])
        elif c == "C": ctx.curve_to(*sg[1], *sg[2], *sg[3])
        elif c == "Z": ctx.close_path()

class _Group:
    def __init__(self, c, t, r, s, a): self.c, self.t, self.r, self.s, self.a = c, t, r, s, a
    def __enter__(self):
        c = self.c; c.ops.append(("push",)); c._stack.append(dict(c.st))
        if self.t: c.ops.append(("tr", self.t[0], self.t[1]))
        if self.r: c.ops.append(("rot", math.radians(self.r)))
        if self.s:
            sx, sy = (self.s, self.s) if not isinstance(self.s, tuple) else self.s
            c.ops.append(("sc", sx, sy))
        if self.a is not None: c.st["alpha"] = self.a
        return c
    def __exit__(self, *a):
        self.c.ops.append(("pop",)); self.c.st = self.c._stack.pop()

class _Mono:
    def __init__(self, c, r): self.c, self.r = c, r
    def __enter__(self): self.c.ops.append(("mono", self.r)); return self.c
    def __exit__(self, *a): self.c.ops.append(("endmono",))

class _Clip:
    def __init__(self, c, segs): self.c, self.segs = c, segs
    def __enter__(self):
        c = self.c; c.ops.append(("push",)); c.ops.append(("clip", self.segs)); c._stack.append(dict(c.st)); return c
    def __exit__(self, *a):
        self.c.ops.append(("pop",)); self.c.st = self.c._stack.pop()

# ------------------------------------------------------------------ output
def render_png(canvas, path, scale=4.0, resolve=None):
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, int(canvas.w * scale), int(canvas.h * scale))
    ctx = cairo.Context(surf); ctx.scale(scale, scale)
    ctx.set_source_rgb(1, 1, 1); ctx.paint()
    canvas.render(ctx, resolve); surf.write_to_png(str(path))

def render_pdf(canvases, path, page_pt=(595.28, 841.89), resolve=None):
    """one vector PDF page per canvas (paths, gradients and glyph outlines; no raster)"""
    surf = cairo.PDFSurface(str(path), *page_pt)
    ctx = cairo.Context(surf)
    for cv in canvases:
        surf.set_size(*page_pt)
        ctx.save(); ctx.scale(page_pt[0] / cv.w, page_pt[1] / cv.h)
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        cv.render(ctx, resolve); ctx.restore(); ctx.show_page()
    surf.finish()
