"""SVG <-> SCRIBE.

* SvgBackend: render a Document to a plain, compact SVG (used both as a decoder
  output and as the "plain SVG" size baseline in the measurements).
* compile_svg: compile a strict SVG subset (what Inkscape / Illustrator emit
  for simple artwork) into a SCRIBE Document."""
from __future__ import annotations
import math
import re
from functools import wraps
from lxml import etree
from .builder import Builder, parse_color, ipt
from .render import Interpreter, IDENT
from .geom import catmull_to_cubics
from .format import FONTS, ReceiveWorkLimit


def fmt(v):
    r = round(v, 1)
    return str(int(r)) if r == int(r) else f"{r:.1f}"


def _style_number(v):
    return f"{v:.8f}".rstrip("0").rstrip(".")


def hexc(rgba):
    r, g, b, a = rgba
    h = f"#{r:02x}{g:02x}{b:02x}"
    if h[1] == h[2] and h[3] == h[4] and h[5] == h[6]:
        h = "#" + h[1] + h[3] + h[5]
    return h


def _svg_element(method):
    """Commit one element and its definitions, or emit a local omission notice."""
    @wraps(method)
    def run(self, *args, **kwargs):
        checkpoint = self._checkpoint()
        try:
            return method(self, *args, **kwargs)
        except (MemoryError, ReceiveWorkLimit):
            self._restore(checkpoint)
            raise
        except Exception:
            self._restore(checkpoint)
            if self._object_depth:
                # An earlier element in this object may have succeeded. Let
                # the interpreter abort the whole object, not just this element.
                raise
            self.out.append("<desc>Invalid drawing element omitted.</desc>")
    return run


_XML_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


class SvgBackend:
    supports_pattern_tiles = False

    def __init__(self, hershey_paths=False, scribe_attrs=False):
        self.scribe_attrs = scribe_attrs
        self.out = []
        self.defs = []
        self.grads = {}
        self.hp = hershey_paths
        self.w = self.h = 0
        self._object_depth = 0

    clips = ()

    def _checkpoint(self):
        # Output and definitions are append-only. A checkpoint need not copy
        # any generated SVG or walk the existing gradient table.
        return (len(self.out), len(self.defs), len(self.grads), self.clips, self.w, self.h)

    def _restore(self, checkpoint):
        out, defs, gradients, self.clips, self.w, self.h = checkpoint
        del self.out[out:]
        del self.defs[defs:]
        # _paint only adds entries, in insertion order.
        while len(self.grads) > gradients:
            self.grads.popitem()

    def begin_object(self):
        checkpoint = self._checkpoint()
        self._object_depth += 1
        return checkpoint

    def commit_object(self, _checkpoint):
        self._object_depth -= 1

    def abort_object(self, checkpoint):
        self._restore(checkpoint)
        self._object_depth -= 1

    def begin(self, w, h, transparent=False):
        self.w, self.h = w, h

    def _sampled(self, paint, prop, box=None):
        import base64
        import io
        import numpy as np
        from PIL import Image

        _, sample, fallback, renderer = paint
        x0, y0, x1, y1 = 0, 0, self.w, self.h
        if box is not None:
            # Only the shape's pixel bounds (clipped to the canvas) are sampled and charged.
            x0, y0 = max(0, math.floor(box[0])), max(0, math.floor(box[1]))
            x1, y1 = min(self.w, math.ceil(box[2])), min(self.h, math.ceil(box[3]))
        w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0 or not renderer.admit_offscreen(w * h):
            return self._paint(fallback, prop)
        rgba = np.empty((h, w, 4), dtype=np.uint8)
        x = ((np.arange(w)[None, :] + x0) << 16) + 32768
        rows = max(1, 32768 // w)
        for top in range(0, h, rows):
            strip = rgba[top:top + rows]
            y = ((np.arange(len(strip))[:, None] + top + y0) << 16) + 32768
            strip[:] = sample(*np.broadcast_arrays(x, y))
        stream = io.BytesIO()
        Image.fromarray(rgba).save(stream, format="PNG")
        data = base64.b64encode(stream.getvalue()).decode("ascii")
        ident = f"paint{len(self.defs)}"
        at = f' x="{x0}" y="{y0}"' if x0 or y0 else ""
        self.defs.append(f'<pattern id="{ident}"{at} width="{w}" height="{h}" patternUnits="userSpaceOnUse">'
                         f'<image{at} width="{w}" height="{h}" href="data:image/png;base64,{data}"/></pattern>')
        return f'{prop}="url(#{ident})"'

    @staticmethod
    def _bounds(segs, pad=0.0):
        pts = [q for seg in segs for q in seg[1:] if isinstance(q, (tuple, list)) and len(q) >= 2]
        if not pts:
            return None
        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
        return (min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    def _paint(self, p, prop, box=None):
        if p is None:
            return f'{prop}="none"' if prop == "fill" else ""
        if p[0] == "sections":
            ident = f"linepaint{len(self.defs)}"
            bands = "".join(f'<path d="{self.d(path, _style_number)}" {self._paint(ink, "fill")}/>'
                            for path, ink in p[1])
            self.defs.append(f'<pattern id="{ident}" width="{self.w}" height="{self.h}" '
                             f'patternUnits="userSpaceOnUse" shape-rendering="crispEdges">{bands}</pattern>')
            return f'{prop}="url(#{ident})"'
        if p[0] == "sampled":
            return self._sampled(p, prop, box)
        if p[0] in ("hatch", "surf"):        # patterns: flat fallback colour in SVG export
            p = ("solid", p[4] if p[0] == "hatch" else (128, 128, 128, 255))
        if p[0] == "solid":
            s = f'{prop}="{hexc(p[1])}"'
            if p[1][3] != 255:
                s += f' {prop}-opacity="{p[1][3] / 255:.2f}"'
            return s
        key = repr(p)
        if key not in self.grads:
            transform = ""
            if p[0] == "affine":
                matrix = " ".join(str(n) for n in p[2])
                transform = f'gradientTransform="matrix({matrix})" '
                p = p[1]
            gid = f"g{len(self.grads)}"
            self.grads[key] = gid
            stops = "".join(
                f'<stop offset="{o:.2f}" stop-color="{hexc(c)}"'
                + (f' stop-opacity="{c[3] / 255:.2f}"' if c[3] != 255 else "") + "/>"
                for o, c in p[-1])
            if p[0] == "lin":
                (x1, y1), (x2, y2) = p[1], p[2]
                self.defs.append(f'<linearGradient id="{gid}" {transform}gradientUnits="userSpaceOnUse" '
                                 f'x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}">{stops}</linearGradient>')
            else:
                (cx, cy), r = p[1], p[2]
                focus = f'fx="{fmt(p[3][0])}" fy="{fmt(p[3][1])}" ' if p[0] == "focal" else ""
                self.defs.append(f'<radialGradient id="{gid}" {focus}{transform}gradientUnits="userSpaceOnUse" '
                                 f'cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(r)}">{stops}</radialGradient>')
        return f'{prop}="url(#{self.grads[key]})"'

    @staticmethod
    def d(segs, number=fmt):
        out = []
        for s in segs:
            out.append(s[0] + " ".join(f"{number(p[0])} {number(p[1])}" for p in s[1:]))
        return "".join(out)

    def _attrs(self, fp, sp, width, st, evenodd, box=None):
        a = [self._paint(fp, "fill", box)]
        if sp:
            a.append(self._paint(sp, "stroke", box))
            if st.get("styled_path"):
                w = max(width, st.get("min_stroke_width", .5))
                a.append(f'stroke-width="{_style_number(w)}"')
                a.append('stroke-miterlimit="3"')
            elif abs(width - 1) > 0.01:
                a.append(f'stroke-width="{fmt(width)}"')
            cap = st["capjoin"] & 3
            join = (st["capjoin"] >> 2) & 3
            if cap:
                a.append(f'stroke-linecap="{["butt", "round", "square"][min(cap, 2)]}"')
            if join:
                a.append(f'stroke-linejoin="{["miter", "round", "bevel"][min(join, 2)]}"')
            if st["dash"]:
                a.append(f'stroke-dasharray="{",".join(map(str, st["dash"]))}"')
        if evenodd:
            a.append('fill-rule="evenodd"')
        return " ".join(x for x in a if x)

    @_svg_element
    def draw(self, segs, fp, sp, width, st, evenodd, kind=None):
        at = self._attrs(fp, sp, width, st, evenodd, self._bounds(segs, 4 * abs(width) if sp else 0.0))
        if kind and kind[0] == "rect":
            _, x, y, w, h, r = kind
            rr = f' rx="{fmt(r)}"' if r else ""
            self.out.append(f'<rect x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}"{rr} {at}/>')
        elif kind and kind[0] == "circle":
            _, x, y, r = kind
            self.out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}" {at}/>')
        elif kind and kind[0] == "ellipse":
            _, x, y, rx, ry = kind
            self.out.append(f'<ellipse cx="{fmt(x)}" cy="{fmt(y)}" rx="{fmt(rx)}" ry="{fmt(ry)}" {at}/>')
        elif kind and kind[0] == "line":
            _, p, q = kind
            self.out.append(f'<line x1="{fmt(p[0])}" y1="{fmt(p[1])}" x2="{fmt(q[0])}" y2="{fmt(q[1])}" {at}/>')
        elif kind and kind[0] in ("polyline", "polygon"):
            pts = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in kind[1])
            self.out.append(f'<{kind[0]} points="{pts}" {at}/>')
        else:
            # Keep fitted line-style vertices precise at high export zoom.
            precise = st.get("styled_path") or st.get("precise_path")
            data = self.d(segs, _style_number if precise else fmt)
            self.out.append(f'<path d="{data}" {at}/>')

    @_svg_element
    def text(self, segs, sp, width, st, info=None, m=None):
        if sp is None:
            return
        if info and not self.hp:
            s, x, y, size, ta, font, w = info
            font = font if 0 <= font < len(FONTS) else 0
            fam = "serif" if FONTS[font].startswith(("times", "rowman")) else (
                "cursive" if FONTS[font].startswith(("script", "cursive")) else "sans-serif")
            anchor = ("", ' text-anchor="middle"', ' text-anchor="end"', "")[ta & 3]
            va = (ta >> 2) & 3
            yy = y + (size / 2 if va == 1 else size if va == 2 else 0)
            fw = ' font-weight="bold"' if width > size * 0.12 else ""
            esc = _XML_INVALID.sub("", s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            vr = f' data-scribe-font="{font}" data-scribe-width="{fmt(width)}" data-scribe-size="{size}"' if self.scribe_attrs else ""
            self.out.append(f'<text x="{fmt(x)}" y="{fmt(yy)}" font-family="{fam}" '
                            f'font-size="{fmt(size / 0.72)}"{anchor}{fw}{vr} {self._paint(sp, "fill", (x - w - size, yy - 2 * size, x + w + size, yy + size))}>{esc}</text>')
        else:
            at = self._attrs(None, sp, width, dict(st, capjoin=5), False, self._bounds(segs, 4 * abs(width)))
            self.out.append(f'<path d="{self.d(segs)}" {at}/>')

    def finish(self):
        pass

    def svg(self):
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                f'width="{self.w}" height="{self.h}">{defs}{"".join(self.out)}</svg>')


def to_svg(doc, templates=None, hershey_paths=False, t=0.0, scribe_attrs=False, *, line_palette=None):
    """scribe_attrs=True adds data-scribe-* attributes so compile_svg() restores the exact
    Hershey font/weight (lossless round trip for SCRIBE-originated SVG).
    line_palette maps material slot names to RGB8 triples.
    """
    be = SvgBackend(hershey_paths, scribe_attrs)
    Interpreter(be, templates, t=t, line_palette=line_palette).run(doc)
    return be.svg()


# ======================================================================= compiler
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def parse_transform(s):
    m = (1, 0, 0, 1, 0, 0)
    out = []
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", s or ""):
        v = [float(x) for x in re.findall(NUM, args)]
        out.append((name, v))
    return out


def arc_to_cubics(p0, rx, ry, phi, fa, fs, p1):
    """SVG endpoint arc -> list of cubic (c1,c2,e). (SVG spec F.6)"""
    x1, y1 = p0
    x2, y2 = p1
    if rx == 0 or ry == 0:
        return [((x1, y1), (x2, y2), (x2, y2))]
    phi = math.radians(phi)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    rx, ry = abs(rx), abs(ry)
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx *= math.sqrt(lam); ry *= math.sqrt(lam)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0, num / den)) if den else 0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(u, v):
        a = math.atan2(u[0] * v[1] - u[1] * v[0], u[0] * v[0] + u[1] * v[1])
        return a
    t1 = ang((1, 0), ((x1p - cxp) / rx, (y1p - cyp) / ry))
    dt = ang(((x1p - cxp) / rx, (y1p - cyp) / ry), ((-x1p - cxp) / rx, (-y1p - cyp) / ry))
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    n = max(1, math.ceil(abs(dt) / (math.pi / 2)))
    d = dt / n
    k = 4 / 3 * math.tan(d / 4)
    out = []

    def pt(t):
        return (cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp,
                cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp)

    def der(t):
        return (-rx * math.sin(t) * cp - ry * math.cos(t) * sp,
                -rx * math.sin(t) * sp + ry * math.cos(t) * cp)
    for i in range(n):
        a, b = t1 + i * d, t1 + (i + 1) * d
        pa, pb, da, db = pt(a), pt(b), der(a), der(b)
        out.append(((pa[0] + k * da[0], pa[1] + k * da[1]), (pb[0] - k * db[0], pb[1] - k * db[1]), pb))
    return out


def parse_path(d):
    """-> list of absolute segments ('M',p) ('L',p) ('C',c1,c2,e) ('Q',c,e) ('Z',)
    S/T are kept as ('S',c2,e) / ('T',e) so we can re-emit the compact forms."""
    toks = re.findall(r"[MmLlHhVvCcSsQqTtAaZz]|" + NUM, d)
    i = 0
    cur = (0.0, 0.0)
    start = cur
    segs = []
    cmd = None

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v
    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]; i += 1
        rel = cmd.islower()
        C = cmd.upper()

        def P(x, y):
            return (cur[0] + x, cur[1] + y) if rel else (x, y)
        if C == "M":
            cur = P(num(), num()); start = cur; segs.append(("M", cur))
            cmd = "l" if rel else "L"
        elif C == "L":
            cur = P(num(), num()); segs.append(("L", cur))
        elif C == "H":
            x = num(); cur = (cur[0] + x if rel else x, cur[1]); segs.append(("L", cur))
        elif C == "V":
            y = num(); cur = (cur[0], cur[1] + y if rel else y); segs.append(("L", cur))
        elif C == "C":
            c1 = P(num(), num()); c2 = P(num(), num()); e = P(num(), num())
            segs.append(("C", c1, c2, e)); cur = e
        elif C == "S":
            c2 = P(num(), num()); e = P(num(), num()); segs.append(("S", c2, e)); cur = e
        elif C == "Q":
            c = P(num(), num()); e = P(num(), num()); segs.append(("Q", c, e)); cur = e
        elif C == "T":
            e = P(num(), num()); segs.append(("T", e)); cur = e
        elif C == "A":
            rx, ry, phi, fa, fs = num(), num(), num(), num(), num()
            e = P(num(), num())
            for c1, c2, ee in arc_to_cubics(cur, rx, ry, phi, int(fa), int(fs), e):
                segs.append(("C", c1, c2, ee))
            cur = e
        elif C == "Z":
            segs.append(("Z",)); cur = start
        else:
            raise ValueError(cmd)
    return segs


def _is_catmull(pts, cubics, tol=1.01):
    exp = catmull_to_cubics(pts, False)
    for (p0, c1, c2, p3), (a1, a2, _e) in zip(exp, cubics):
        if (abs(c1[0] - a1[0]) > tol or abs(c1[1] - a1[1]) > tol or
                abs(c2[0] - a2[0]) > tol or abs(c2[1] - a2[1]) > tol):
            return False
    return True


def optimize_path(segs, q, detect_splines=True):
    """absolute float segments -> list of IR path ops (quantised with q())."""
    ops = []
    i = 0
    cur = None
    last_c2 = None   # quantised previous cubic c2 (for S detection)
    last_qc = None
    # first normalise: expand S/T into explicit and remember reflection
    norm = []
    pc = None
    pq = None
    curf = (0, 0)
    startf = (0, 0)
    for s in segs:
        k = s[0]
        if k == "M":
            curf = startf = s[1]; norm.append(("M", q(s[1]))); pc = pq = None
        elif k == "L":
            curf = s[1]; norm.append(("L", q(s[1]))); pc = pq = None
        elif k in ("C", "S"):
            if k == "S":
                c1 = (2 * curf[0] - pc[0], 2 * curf[1] - pc[1]) if pc else curf
                c2, e = s[1], s[2]
            else:
                c1, c2, e = s[1:]
            norm.append(("C", q(c1), q(c2), q(e))); pc = c2; pq = None; curf = e
        elif k in ("Q", "T"):
            if k == "T":
                c = (2 * curf[0] - pq[0], 2 * curf[1] - pq[1]) if pq else curf
                e = s[1]
            else:
                c, e = s[1:]
            norm.append(("Q", q(c), q(e))); pq = c; pc = None; curf = e
        elif k == "Z":
            norm.append(("Z",)); curf = startf; pc = pq = None
    # now group into compact ops
    cur = (0, 0)
    i = 0
    first = True
    while i < len(norm):
        s = norm[i]
        k = s[0]
        if k == "M":
            ops.append(("P_MOVE", s[1])); cur = s[1]; last_c2 = last_qc = None; i += 1
        elif k == "Z":
            ops.append(("P_CLOSE",)); last_c2 = last_qc = None; i += 1
            # current point returns to subpath start
            for o in reversed(ops):
                if o[0] == "P_MOVE":
                    cur = o[1]; break
        elif k == "L":
            j = i
            pts = []
            while j < len(norm) and norm[j][0] == "L":
                pts.append(norm[j][1]); j += 1
            ops.append(("P_LINE", pts[0]) if len(pts) == 1 else ("P_LINES", pts))
            cur = pts[-1]; i = j; last_c2 = last_qc = None
        elif k == "C":
            j = i
            run = []
            while j < len(norm) and norm[j][0] == "C":
                run.append(norm[j][1:]); j += 1
            pts = [cur] + [c[2] for c in run]
            if detect_splines and len(run) >= 2 and _is_catmull(pts, run):
                ops.append(("P_CATMULL", pts[1:]))
            else:
                # split into explicit and smooth runs
                buf_c, buf_s = [], []

                def flush():
                    if buf_c:
                        ops.append(("P_CUBIC", buf_c[0]) if len(buf_c) == 1 else ("P_CUBICS", list(buf_c)))
                        buf_c.clear()
                    if buf_s:
                        ops.append(("P_SCUBIC", buf_s[0]) if len(buf_s) == 1 else ("P_SCUBICS", list(buf_s)))
                        buf_s.clear()
                p = cur
                for c1, c2, e in run:
                    refl = (2 * p[0] - last_c2[0], 2 * p[1] - last_c2[1]) if last_c2 else p
                    if last_c2 is not None and refl == c1:
                        if buf_c:
                            flush()
                        buf_s.append((c2, e))
                    else:
                        if buf_s:
                            flush()
                        buf_c.append((c1, c2, e))
                    last_c2 = c2
                    p = e
                flush()
            last_c2 = run[-1][1]
            cur = run[-1][2]; i = j; last_qc = None
        elif k == "Q":
            j = i
            run = []
            while j < len(norm) and norm[j][0] == "Q":
                run.append(norm[j][1:]); j += 1
            p = cur
            bq, bt = [], []

            def flushq():
                if bq:
                    ops.append(("P_QUAD", bq[0]) if len(bq) == 1 else ("P_QUADS", list(bq))); bq.clear()
                if bt:
                    ops.append(("P_TQUAD", bt[0]) if len(bt) == 1 else ("P_TQUADS", list(bt))); bt.clear()
            for c, e in run:
                refl = (2 * p[0] - last_qc[0], 2 * p[1] - last_qc[1]) if last_qc else p
                if last_qc is not None and refl == c:
                    if bq:
                        flushq()
                    bt.append(e)
                else:
                    if bt:
                        flushq()
                    bq.append((c, e))
                last_qc = c
                p = e
            flushq()
            cur = run[-1][1]; i = j; last_c2 = None
    return ops


SVGNS = "{http://www.w3.org/2000/svg}"
INHERIT = ("fill", "stroke", "stroke-width", "font-size", "font-family", "font-weight",
           "text-anchor", "fill-opacity", "stroke-opacity", "fill-rule", "stroke-linecap",
           "stroke-linejoin", "stroke-dasharray", "dominant-baseline")


class SvgCompiler:
    def __init__(self, svg_text, scale=None, max_chunk=None, detect_splines=True):
        self.root = etree.fromstring(svg_text.encode() if isinstance(svg_text, str) else svg_text)
        vb = self.root.get("viewBox")
        if vb:
            x, y, w, h = [float(v) for v in re.findall(NUM, vb)]
        else:
            x = y = 0
            w = float(re.findall(NUM, self.root.get("width"))[0])
            h = float(re.findall(NUM, self.root.get("height"))[0])
        self.ox, self.oy = x, y
        self.k = scale or 1.0
        self.b = Builder(round(w * self.k), round(h * self.k))
        self.grad_defs = {}
        self.grad_cache = {}
        self.detect = detect_splines
        self.max_chunk = max_chunk
        for el in self.root.iter():
            tag = etree.QName(el).localname if isinstance(el.tag, str) else ""
            if tag in ("linearGradient", "radialGradient"):
                self.grad_defs[el.get("id")] = el

    def q(self, p):
        return (int(round((p[0] - self.ox) * self.k)), int(round((p[1] - self.oy) * self.k)))

    def L(self, v):
        return v * self.k

    def style_of(self, el, parent):
        st = dict(parent)
        for k in INHERIT:
            if el.get(k) is not None:
                st[k] = el.get(k)
        if el.get("style"):
            for kv in el.get("style").split(";"):
                if ":" in kv:
                    k, v = kv.split(":", 1)
                    st[k.strip()] = v.strip()
        if el.get("opacity") is not None:
            st["_op"] = float(parent.get("_op", 1)) * float(el.get("opacity"))
        return st

    def paint(self, val, opacity, bbox):
        if val is None or val == "none" or val == "transparent":
            return 0
        if val.startswith("url("):
            gid = val[val.index("#") + 1:val.index(")")]
            return self.gradient(gid, bbox)
        r, g, b_, a = parse_color(val)
        a = round(a * opacity)
        return self.b.color((r, g, b_, a) if a < 255 else (r, g, b_))

    def gradient(self, gid, bbox):
        el = self.grad_defs[gid]
        units = el.get("gradientUnits", "objectBoundingBox")
        key = (gid, bbox if units != "userSpaceOnUse" else None)
        if key in self.grad_cache:
            return self.grad_cache[key]
        stops = []
        for s in el:
            if not isinstance(s.tag, str) or etree.QName(s).localname != "stop":
                continue
            st = dict(s.attrib)
            st.update(self.style_of(s, {}))
            off = s.get("offset", "0")
            o = float(off[:-1]) / 100 if off.endswith("%") else float(off)
            c = parse_color(st.get("stop-color", "black"))
            a = round(c[3] * float(st.get("stop-opacity", 1)))
            stops.append((o, (c[0], c[1], c[2], a) if a < 255 else c[:3]))

        def val(name, d):
            v = el.get(name, d)
            return float(v[:-1]) / 100 if v.endswith("%") else float(v)
        tag = etree.QName(el).localname
        if units == "userSpaceOnUse":
            def P(x, y):
                return self.q((x, y))
            R = self.k
        else:
            bx, by, bw, bh = bbox

            def P(x, y):
                return (bx + x * bw, by + y * bh)
            R = (bw + bh) / 2
        if tag == "linearGradient":
            p1 = P(val("x1", "0"), val("y1", "0"))
            p2 = P(val("x2", "1" if units != "userSpaceOnUse" else "0"), val("y2", "0"))
            ref = self.b.lingrad(*p1, *p2, stops)
        else:
            c = P(val("cx", "0.5"), val("cy", "0.5"))
            ref = self.b.radgrad(*c, val("r", "0.5") * R, stops)
        self.grad_cache[key] = ref
        return ref

    def apply_style(self, st, bbox, has_fill=True):
        op = float(st.get("_op", 1))
        fill = self.paint(st.get("fill", "black"), op * float(st.get("fill-opacity", 1)), bbox) if has_fill else 0
        stroke = self.paint(st.get("stroke", "none"), op * float(st.get("stroke-opacity", 1)), bbox)
        sw = float(re.findall(NUM, st.get("stroke-width", "1"))[0]) * self.k
        cap = {"butt": 0, "round": 1, "square": 2}.get(st.get("stroke-linecap", "butt"), 0)
        join = {"miter": 0, "round": 1, "bevel": 2}.get(st.get("stroke-linejoin", "miter"), 0)
        dash = st.get("stroke-dasharray", "none")
        dash = () if dash == "none" else tuple(max(1, round(float(v) * self.k)) for v in re.findall(NUM, dash))
        self.b.style(fill=fill, stroke=stroke, width=sw, capjoin=cap | join << 2, dash=dash)
        return fill, stroke

    def compile(self):
        base = {"fill": "black"}
        top = [c for c in self.root if isinstance(c.tag, str)]
        layers = [c for c in top if etree.QName(c).localname == "g" and
                  (c.get("{http://www.inkscape.org/namespaces/inkscape}groupmode") == "layer"
                   or c.get("data-scribe-pass") is not None)]
        if layers:
            npass = 0
            for c in top:
                if c in layers:
                    n = int(c.get("data-scribe-pass", npass))
                    with self.b.layer(n):
                        self.walk(c, base)
                    npass = n + 1
                else:
                    self.walk(c, base)
        else:
            self.walk(self.root, base, root=True)
        return self.b.build(max_chunk=self.max_chunk)

    def transform(self, el):
        tfs = parse_transform(el.get("transform"))
        for name, v in tfs:
            if name == "translate":
                self.b.cur.add("TRANSLATE", round(v[0] * self.k), round((v[1] if len(v) > 1 else 0) * self.k))
            elif name == "scale":
                sx = v[0]; sy = v[1] if len(v) > 1 else v[0]
                self.b.cur.add("SCALE", round(sx * 256), round(sy * 256))
            elif name == "rotate":
                if len(v) == 3:
                    self.b.cur.add("TRANSLATE", round(v[1] * self.k), round(v[2] * self.k))
                self.b.cur.add("ROTATE", round(v[0] / 360 * 1024))
                if len(v) == 3:
                    self.b.cur.add("TRANSLATE", -round(v[1] * self.k), -round(v[2] * self.k))
            elif name == "matrix":
                a, b_, c, d, e, f = v
                self.b.cur.add("MATRIX", round(a * 1024), round(b_ * 1024), round(c * 1024),
                               round(d * 1024), round(e * self.k), round(f * self.k))
        return bool(tfs)

    def walk(self, el, pst, root=False):
        if not isinstance(el.tag, str):
            return
        tag = etree.QName(el).localname
        if tag in ("defs", "linearGradient", "radialGradient", "title", "desc", "metadata", "style"):
            return
        st = self.style_of(el, pst)
        if st.get("display") == "none":
            return
        pushed = False
        if not root and el.get("transform"):
            self.b.cur.add("PUSH")
            saved = dict(self.b.cur.state)
            self.transform(el)
            pushed = True
        g = lambda n, d=0: float(re.findall(NUM, el.get(n, str(d)))[0])  # noqa
        b = self.b
        if tag in ("svg", "g"):
            for c in el:
                self.walk(c, st)
        elif tag == "rect":
            x, y, w, h = g("x"), g("y"), g("width"), g("height")
            rx = g("rx", el.get("ry", 0))
            p = self.q((x, y))
            bbox = (p[0], p[1], w * self.k, h * self.k)
            self.apply_style(st, bbox)
            b.rect(p[0], p[1], w * self.k, h * self.k, r=rx * self.k)
        elif tag == "circle":
            cx, cy, r = g("cx"), g("cy"), g("r")
            p = self.q((cx, cy))
            self.apply_style(st, (p[0] - r * self.k, p[1] - r * self.k, 2 * r * self.k, 2 * r * self.k))
            b.circle(*p, r * self.k)
        elif tag == "ellipse":
            cx, cy, rx, ry = g("cx"), g("cy"), g("rx"), g("ry")
            p = self.q((cx, cy))
            self.apply_style(st, (p[0] - rx * self.k, p[1] - ry * self.k, 2 * rx * self.k, 2 * ry * self.k))
            b.ellipse(*p, rx * self.k, ry * self.k)
        elif tag == "line":
            p1, p2 = self.q((g("x1"), g("y1"))), self.q((g("x2"), g("y2")))
            self.apply_style(st, (0, 0, 1, 1), has_fill=False)
            b.line(*p1, *p2)
        elif tag in ("polyline", "polygon"):
            nums = [float(v) for v in re.findall(NUM, el.get("points", ""))]
            pts = [self.q((nums[i], nums[i + 1])) for i in range(0, len(nums) - 1, 2)]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            bbox = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
            self.apply_style(st, bbox, has_fill=(tag == "polygon"))
            (b.polygon if tag == "polygon" else b.polyline)(pts)
        elif tag == "path":
            segs = parse_path(el.get("d", ""))
            allp = [self.q(p) for s in segs for p in s[1:]]
            if allp:
                xs, ys = [p[0] for p in allp], [p[1] for p in allp]
                bbox = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
                fill, stroke = self.apply_style(st, bbox)
                ops = optimize_path(segs, self.q, self.detect)
                for o in ops:
                    b.cur.add(*o)
                b.cur.add("P_END", (1 if fill else 0) | (2 if stroke else 0) |
                          (4 if st.get("fill-rule") == "evenodd" else 0))
        elif tag == "text":
            txt = "".join(el.itertext()).strip()
            x, y = g("x"), g("y")
            fs = float(re.findall(NUM, st.get("font-size", "16"))[0]) * self.k
            fam = st.get("font-family", "sans-serif").lower()
            bold = st.get("font-weight", "normal") in ("bold", "700", "800", "900")
            font = 5 if "serif" in fam and "sans" not in fam else (9 if "cursive" in fam or "script" in fam else 0)
            if bold and font == 0:
                font = 1
            anchor = {"start": 0, "middle": 1, "end": 2}.get(st.get("text-anchor", "start"), 0)
            va = 1 if st.get("dominant-baseline") in ("middle", "central") else 0
            op = float(st.get("_op", 1))
            col = self.paint(st.get("fill", "black"), op * float(st.get("fill-opacity", 1)), (0, 0, 1, 1))
            size = max(1, round(fs * 0.72))
            width = max(0.5, size * (0.14 if bold else 0.08))
            if el.get("data-scribe-font") is not None:
                font = int(el.get("data-scribe-font"))
                width = float(el.get("data-scribe-width"))
                size = int(el.get("data-scribe-size"))
            b.style(tcolor=col, size=size, font=font, align=anchor | va << 2, width=round(width * 2) / 2)
            b.text(*self.q((x, y)), txt)
        if pushed:
            self.b.cur.add("POP")
            self.b.cur.state = saved


def compile_svg(svg_text, **kw):
    return SvgCompiler(svg_text, **kw).compile()
