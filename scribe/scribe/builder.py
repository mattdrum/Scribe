"""Python builder API -> SCRIBE Document (list of Chunks)."""
from __future__ import annotations
from contextlib import contextmanager
import warnings
from . import format as F
from .animlint import ScribeLintWarning, lint_animation
from .format import Chunk, DEFAULT_STATE, STD_PALETTE, STD_COLOR_NAMES, PROPS, EASE

NAMED = dict(zip(STD_COLOR_NAMES, STD_PALETTE))
NAMED.update({"orange": (255, 165, 0), "gold": (255, 215, 0), "darkblue": (0, 0, 139),
              "skyblue": (135, 206, 235), "brown": (139, 69, 19), "pink": (255, 192, 203),
              "darkgreen": (0, 100, 0), "lightgray": (211, 211, 211), "grey": (128, 128, 128)})


def parse_color(c):
    """-> (r,g,b,a)"""
    if isinstance(c, tuple):
        return c if len(c) == 4 else (*c, 255)
    c = c.strip().lower()
    if c in NAMED:
        return (*NAMED[c], 255)
    if c.startswith("#"):
        h = c[1:]
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h)
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        a = int(h[6:8], 16) if len(h) == 8 else 255
        return (r, g, b, a)
    if c.startswith("rgb"):
        nums = [float(x) for x in c[c.index("(") + 1:c.index(")")].split(",")]
        a = int(round(nums[3] * 255)) if len(nums) > 3 else 255
        return (int(nums[0]), int(nums[1]), int(nums[2]), a)
    raise ValueError(f"colour {c!r}")


STATE_OPS = [("fill", "FILL"), ("stroke", "STROKE"), ("width", "WIDTH"), ("font", "FONT"),
             ("tsize", "TSIZE"), ("talign", "TALIGN"), ("tcolor", "TCOLOR"),
             ("capjoin", "CAPJOIN"), ("dash", "DASH"), ("shift", "SHIFT"), ("alpha", "ALPHA")]
STATE_FROM_OP = {op: k for k, op in STATE_OPS}
ALIGN = {"l": 0, "c": 1, "r": 2}
VALIGN = {"base": 0, "mid": 1, "top": 2}


class Palette:
    def __init__(self):
        self.slots = {}          # rgba -> slot
        self.grads = {}
        self.ops = []
        self.next = F.NUM_STD_SLOTS
        for i, rgb in enumerate(STD_PALETTE):
            self.slots[(*rgb, 255)] = i

    def color(self, c):
        if c is None or c == "none":
            return 0
        if isinstance(c, int):
            return c
        rgba = parse_color(c)
        if rgba not in self.slots:
            s = self.next
            self.next += 1
            self.slots[rgba] = s
            if rgba[3] == 255:
                self.ops.append(("COLOR", s, *rgba[:3]))
            else:
                self.ops.append(("COLORA", s, *rgba))
        return self.slots[rgba] + 1

    def hatch(self, style, spacing, width, fg, bg=None):
        styles = {"-": 0, "|": 1, "/": 2, "\\": 3, "+": 4, "x": 5, ".": 6}
        st = styles.get(style, style)
        f, b = self.color(fg), self.color(bg) if bg else 0
        key = ("hatch", st, spacing, width, f, b)
        if key in self.grads:
            return self.grads[key]
        s = self.next; self.next += 1
        self.ops.append(("HATCH", s, st, round(spacing), round(width * 2), f, b))
        self.grads[key] = s + 1
        return s + 1

    def pattern(self, w, h, ops):
        s = self.next; self.next += 1
        self.ops.append(("PATTERN", s, w, h, ops))
        return s + 1

    def gradient(self, kind, geom, stops):
        st = [(max(0, min(255, round(o * 255))), self.color(c)) for o, c in stops]
        key = (kind, tuple(round(v) for v in geom), tuple(st))
        if key in self.grads:
            return self.grads[key]
        s = self.next
        self.next += 1
        if kind == "lin":
            self.ops.append(("LINGRAD", s, *[round(v) for v in geom], st))
        else:
            cx, cy, r = geom
            self.ops.append(("RADGRAD", s, round(cx), round(cy), round(r), st))
        self.grads[key] = s + 1
        return s + 1


_U = object()   # "unchanged" sentinel; None means paint "none"


class Stream:
    """An op list with tracked drawing state (one per pass / template / symbol)."""
    def __init__(self, owner):
        self.ops = []
        self.state = dict(DEFAULT_STATE)
        self._saved_states = []
        self.owner = owner

    def set(self, **kw):
        for k, v in kw.items():
            if v is _U:
                continue
            if v is None and k not in ("fill", "stroke", "tcolor"):
                continue
            if k in ("fill", "stroke", "tcolor"):
                v = self.owner.pal.color(v)
            if k == "dash":
                v = tuple(v)
            if k == "width":
                v = int(round(v * 2))           # half units
            if k == "talign" and isinstance(v, str):
                h, _, vv = v.partition("-")
                v = ALIGN[h] | (VALIGN.get(vv or "base") << 2)
            if self.state[k] != v:
                self.state[k] = v
                self.ops.append((dict(STATE_OPS)[k], v))

    def add(self, *op):
        if op[0] == "ALPHA":
            self.state["alpha"] = op[1]
        elif op[0] == "PUSH":
            self._saved_states.append(dict(self.state))
        elif op[0] == "POP" and self._saved_states:
            self.state = self._saved_states.pop()
        self.ops.append(tuple(op))


def ipt(p):
    return (int(round(p[0])), int(round(p[1])))


class PathBuilder:
    def __init__(self, stream, x=None, y=None):
        self.s = stream
        if x is not None:
            self.s.add("P_MOVE", ipt((x, y)))

    def move(self, x, y): self.s.add("P_MOVE", ipt((x, y))); return self
    def line(self, x, y): self.s.add("P_LINE", ipt((x, y))); return self
    def lines(self, pts): self.s.add("P_LINES", [ipt(p) for p in pts]); return self
    def cubic(self, c1, c2, e): self.s.add("P_CUBIC", (ipt(c1), ipt(c2), ipt(e))); return self
    def cubics(self, segs): self.s.add("P_CUBICS", [tuple(ipt(p) for p in g) for g in segs]); return self
    def scubic(self, c2, e): self.s.add("P_SCUBIC", (ipt(c2), ipt(e))); return self
    def scubics(self, segs): self.s.add("P_SCUBICS", [tuple(ipt(p) for p in g) for g in segs]); return self
    def quad(self, c, e): self.s.add("P_QUAD", (ipt(c), ipt(e))); return self
    def quads(self, segs): self.s.add("P_QUADS", [tuple(ipt(p) for p in g) for g in segs]); return self
    def tquad(self, e): self.s.add("P_TQUAD", ipt(e)); return self
    def tquads(self, pts): self.s.add("P_TQUADS", [ipt(p) for p in pts]); return self
    def catmull(self, pts, closed=False):
        self.s.add("P_CATMULL_CL" if closed else "P_CATMULL", [ipt(p) for p in pts]); return self
    def bspline(self, pts, closed=False):
        self.s.add("P_BSPLINE_CL" if closed else "P_BSPLINE", [ipt(p) for p in pts]); return self
    def close(self): self.s.add("P_CLOSE"); return self

    def clip(self, evenodd=False):
        self.s.add("CLIP", 1 if evenodd else 0)

    def text(self, s, align=0, offset=0):
        """text along this path (consumes it)"""
        self.s.add("TEXTPATH", {"start": 0, "mid": 1, "end": 2}.get(align, align), round(offset), s)

    def end(self, fill=None, stroke=None, evenodd=False):
        st = self.s.state
        f = (st["fill"] != 0) if fill is None else fill
        k = (st["stroke"] != 0) if stroke is None else stroke
        self.s.add("P_END", (1 if f else 0) | (2 if k else 0) | (4 if evenodd else 0))


class Canvas:
    """Drawing methods shared by Builder, templates and symbol definitions."""
    def _st(self):
        return self.cur

    def style(self, fill=_U, stroke=_U, width=None, font=None, size=None, align=None,
              tcolor=_U, dash=None, capjoin=None, shift=None, alpha=None):
        self.cur.set(fill=fill, stroke=stroke, width=width, font=font, tsize=size,
                     talign=align, tcolor=tcolor, dash=dash, capjoin=capjoin, shift=shift,
                     alpha=alpha)
        return self

    def rect(self, x, y, w, h, r=0, **st):
        self.style(**st)
        if r:
            self.cur.add("RRECT", ipt((x, y)), round(w), round(h), round(r))
        else:
            self.cur.add("RECT", ipt((x, y)), round(w), round(h))

    def circle(self, x, y, r, **st):
        self.style(**st); self.cur.add("CIRCLE", ipt((x, y)), round(r))

    def ellipse(self, x, y, rx, ry, **st):
        self.style(**st); self.cur.add("ELLIPSE", ipt((x, y)), round(rx), round(ry))

    def arc(self, x, y, r, start_deg, sweep_deg, pie=False, **st):
        self.style(**st)
        self.cur.add("PIE" if pie else "ARC", ipt((x, y)), round(r),
                     round(start_deg / 360 * 1024), round(sweep_deg / 360 * 1024))

    def line(self, x1, y1, x2, y2, **st):
        self.style(**st)
        self.cur.add("MOVE", ipt((x1, y1)))
        self.cur.add("LINE", ipt((x2, y2)))

    def polyline(self, pts, **st):
        self.style(**st)
        self.cur.add("MOVE", ipt(pts[0]))
        self.cur.add("POLYLINE", [ipt(p) for p in pts[1:]])

    def polygon(self, pts, **st):
        self.style(**st)
        self.cur.add("MOVE", ipt(pts[0]))
        self.cur.add("POLYGON", [ipt(p) for p in pts[1:]])

    def path(self, x=None, y=None, **st):
        self.style(**st)
        return PathBuilder(self.cur, x, y)

    def text(self, x, y, s, **st):
        self.style(**st); self.cur.add("TEXT", ipt((x, y)), s)

    def field(self, x, y, fid, **st):
        self.style(**st); self.cur.add("FIELD", ipt((x, y)), fid)

    def table(self, x, y, colw, rowh, cells, header=True, zebra=False, **st):
        self.style(**st)
        flags = (1 if header else 0) | (2 if zebra else 0)
        self.cur.add("TABLE", ipt((x, y)), (flags, [round(c) for c in colw], round(rowh),
                                          [list(r) for r in cells]))

    def use(self, sym, x, y, scale=1.0):
        self.cur.add("USE", sym, ipt((x, y)), round(scale * 16))

    # --------------------------------------------------- phase-2 commands
    def markers(self, start=0, end=0, size=8):
        names = {"none": 0, "arrow": 1, "open": 2, "dot": 3, "bar": 4, "diamond": 5}
        self.cur.add("MARKERS", names.get(start, start), names.get(end, end), round(size))

    def dash_offset(self, off):
        self.cur.add("DASHOFF", round(off))

    def clip_rect(self, x, y, w, h):
        self.cur.add("CLIPRECT", ipt((x, y)), round(w), round(h))

    def qr(self, x, y, module, data, ecc="M", **st):
        self.style(**st)
        self.cur.add("QR", ipt((x, y)), round(module), "LMQH".index(ecc), data)

    def chart(self, x, y, w, h, did, style="line", grid=True, **st):
        self.style(**st)
        s = {"line": 0, "bar": 1, "scatter": 2}[style] | (16 if grid else 0)
        self.cur.add("CHART", ipt((x, y)), round(w), round(h), did, s)

    def mapview(self, x, y, w, h, lat0, lon0, lat1, lon1, proj="equirect", basemap="land", graticule=False, frame=True):
        from .records import e5
        bm = {"none": 0, "osm": 1, "land": 2}[basemap] | (16 if graticule else 0) | (0 if frame else 32)
        self.cur.add("MAPVIEW", ipt((x, y)), round(w), round(h), e5(lat0), e5(lon0), e5(lat1), e5(lon1),
                     {"equirect": 0, "mercator": 1}[proj], bm)

    def geopath(self, latlon, q=4, closed=False, filled=False, **st):
        self.style(**st)
        qq = 1 << q
        pts = [(round(la * 1e5 / qq) * qq, round(lo * 1e5 / qq) * qq) for la, lo in latlon]
        self.cur.add("GEOPATH", (1 if closed else 0) | (2 if filled else 0), (q, pts))

    def geomark(self, lat, lon, label="", sym=0, *, marker_theme=None, marker_size=13, marker_role=None, underlay=None, boxed=False, **st):
        from .records import e5
        self.style(**st)
        if marker_theme is not None:
            from . import mapmarkers
            return mapmarkers.place(self, sym, lat, lon, marker_size, marker_theme, marker_role,
                                    geographic=True, label=label, width=st.get("width"), underlay=underlay, boxed=boxed)
        self.cur.add("GEOMARK", e5(lat), e5(lon), sym, label)

    def groundtrack(self, oid, start_unix_min, dur_min, step_s=60, **st):
        self.style(**st)
        self.cur.add("GROUNDTRACK", oid, start_unix_min, dur_min, step_s)

    @contextmanager
    def repeat(self, count, dx=0, dy=0, drot_deg=0):
        outer = self.cur
        body = Stream(self.cur.owner)
        body.state = dict(outer.state)
        self.cur = body
        try:
            yield self
        finally:
            self.cur = outer
            outer.add("REPEAT", count, round(dx), round(dy), round(drot_deg / 360 * 1024), body.ops)

    def link(self, x, y, w, h, target, action="uri"):
        self.cur.add("LINK", ipt((x, y)), round(w), round(h),
                     {"uri": 0, "page": 1, "audio": 2, "layer": 3}[action], str(target))

    def image(self, x, y, w, h, data, codec="avif"):
        self.cur.add("IMAGE", ipt((x, y)), round(w), round(h),
                     {"png": 1, "jpeg": 2, "webp": 3, "avif": 4}[codec], bytes(data))

    def xop(self, ext_id, data=b"", must=False):
        self.cur.add("XOPM" if must else "XOP", ext_id, bytes(data))

    def dims(self, *items):
        """Dimension annotations (XOP 64, see dims.py) for the 3D view drawn by the preceding draw3d."""
        from . import dims as _d
        self.xop(_d.EXT_ID, _d.encode_items(items))

    def lbox(self, shape="pill", **kw):
        """Label box style (XOP 70, see lbox.py): the following label-bearing ops are drawn in a box."""
        from . import lbox as _l
        self.xop(_l.EXT_ID, _l.encode(shape, **kw))

    # 3D
    def lathe(self, mid, profile, segments=12, paint=None, caps=3):
        self.cur.add("M3_LATHE", mid, segments, caps, self.pal.color(paint), [ipt(p) for p in profile])

    def extrude(self, mid, poly, depth, paint=None):
        self.cur.add("M3_EXTRUDE", mid, round(depth), 0, self.pal.color(paint), [ipt(p) for p in poly])

    def mesh(self, mid, verts, faces, paint=None):
        self.cur.add("M3_MESH", mid, self.pal.color(paint), [tuple(round(v) for v in p) for p in verts],
                     [list(f) for f in faces])

    def wire(self, mid, polylines, paint=None, width=1):
        self.cur.add("M3_WIRE", mid, self.pal.color(paint), round(width * 2),
                     [[tuple(round(v) for v in p) for p in pl] for pl in polylines])

    def place(self, gid, child, pos=(0, 0, 0), rot_deg=(0, 0, 0), scale=1.0, paint=None, anim_obj=0):
        r = [round(v / 360 * 1024) for v in rot_deg]
        self.cur.add("M3_PLACE", gid, child, *[round(v) for v in pos], *r, round(scale * 256),
                     self.pal.color(paint) if paint else 0, anim_obj)

    def repeat3(self, gid, child, count, step=(0, 0, 0), rot_deg=(0, 0, 0), paint=None):
        r = [round(v / 360 * 1024) for v in rot_deg]
        self.cur.add("M3_REPEAT", gid, child, count, *[round(v) for v in step], *r,
                     self.pal.color(paint) if paint else 0)

    def camera(self, yaw_deg=0, pitch_deg=0, dist=0):
        self.cur.add("M3_CAMERA", round(yaw_deg / 360 * 1024), round(pitch_deg / 360 * 1024), round(dist), 0)

    def light(self, yaw_deg=-45, pitch_deg=35, ambient=0.3):
        self.cur.add("M3_LIGHT", round(yaw_deg / 360 * 1024), round(pitch_deg / 360 * 1024), round(ambient * 255))

    def draw3d(self, gid, x, y, scale=1.0, shade=True, edges=False):
        self.cur.add("M3_DRAW", gid, ipt((x, y)), round(scale * 16), (1 if shade else 0) | (2 if edges else 0))

    @contextmanager
    def group(self, translate=None, rotate=None, scale=None, alpha=None):
        self.cur.add("PUSH")
        if translate:
            self.cur.add("TRANSLATE", round(translate[0]), round(translate[1]))
        if rotate:
            self.cur.add("ROTATE", round(rotate / 360 * 1024))
        if scale:
            sx, sy = (scale, scale) if not isinstance(scale, tuple) else scale
            self.cur.add("SCALE", round(sx * 256), round(sy * 256))
        if alpha is not None:
            self.style(alpha=alpha)
        yield self
        self.cur.add("POP")

    @contextmanager
    def obj(self, oid, pivot):
        self.cur.add("PUSH")
        self.cur.add("OBJ", oid, ipt(pivot))
        yield self
        self.cur.add("OBJ_END")
        self.cur.add("POP")


class _Sub(Canvas):
    def __init__(self, owner):
        self.pal = owner.pal
        self.cur = Stream(self)


class Builder(Canvas):
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.pal = Palette()
        self.bg = self.pal.color(bg) if bg is not None and not isinstance(bg, int) else (bg or 0)
        self.passes = {}
        self.cur = self._pass(0)
        self.symbols = []
        self.templates = {}
        self.anim = []
        self.hdr_ops = []
        self.records = []
        self.pages = [(0, "", self.passes)]

    # --------------------------------------------------- header / records / pages
    def profile(self, *names):
        """force stream-header capability flags (normally computed by the encoder)"""
        self.caps = sum(F.PROFILE_BITS[n] for n in names)

    def reqlib(self, *ids):
        from .libs import REGISTRY, lib_hash
        for i in ids:
            self.hdr_ops.append(("REQLIB", i, REGISTRY[i][1], lib_hash(i)))

    def layer_def(self, n, name, hidden=False, locked=False, nonprint=False):
        self.hdr_ops.append(("LAYER", n, (1 if hidden else 0) | (2 if locked else 0) | (4 if nonprint else 0), name))

    def record(self, *op):
        self.records.append(tuple(op))

    def new_page(self, title=""):
        n = len(self.pages)
        self.passes = {}
        self.pages.append((n, title, self.passes))
        self.cur = self._pass(0)
        return n

    def color(self, c):
        return self.pal.color(c)

    def lingrad(self, x1, y1, x2, y2, stops):
        return self.pal.gradient("lin", (x1, y1, x2, y2), stops)

    def radgrad(self, cx, cy, r, stops):
        return self.pal.gradient("rad", (cx, cy, r), stops)

    def set_bg(self, paint):
        self.bg = paint if isinstance(paint, int) else self.pal.color(paint)

    def _pass(self, n):
        if n not in self.passes:
            self.passes[n] = Stream(self)
        return self.passes[n]

    @contextmanager
    def layer(self, n):
        prev = self.cur
        self.cur = self._pass(n)
        yield self
        self.cur = prev

    def symbol(self, sid):
        """returns a sub-canvas; its ops become a SYMDEF"""
        sub = _Sub(self)
        # USE inherits the caller's opacity, including when the symbol requests 255.
        sub.cur.state["alpha"] = _U
        self.symbols.append((sid, sub))
        return sub

    def template(self, tid):
        sub = _Sub(self)
        self.templates[tid] = sub
        return sub

    def timeline(self, dur_s, fps=10, loop=True):
        self.anim.append(("TIMELINE", round(dur_s * 100), fps, 1 if loop else 0))

    def track(self, oid, prop, keys, ease="linear", cycle=False):
        """keys: [(t_seconds, value)]; value units: tx/ty grid units, rot degrees,
        scale factor, opacity 0..1, visible 0/1, morph target index, scale_x/y
        factors, skew degrees, stroke width in grid units, dash-phase in 1/8 unit,
        fill_morph/stroke_morph target index."""
        conv = {"tx": lambda v: round(v), "ty": lambda v: round(v),
                "rot": lambda v: round(v / 360 * 1024), "scale": lambda v: round(v * 256),
                "opacity": lambda v: round(v * 255), "visible": lambda v: int(v),
                "dash_phase": lambda v: round(v), "dash-phase": lambda v: round(v),
                "reveal": lambda v: round(v * 255),
                "morph": lambda v: round(v * 256),
                "scale_x": lambda v: round(v * 256), "scale_y": lambda v: round(v * 256),
                "skew_x": lambda v: round(v / 360 * 1024), "skew_y": lambda v: round(v / 360 * 1024),
                "stroke_width": lambda v: round(v * 2),
                "fill_morph": lambda v: round(v * 256), "stroke_morph": lambda v: round(v * 256),
                **{k: (lambda v: round(v / 360 * 1024)) for k in ("rx", "ry", "rz")}}[prop]
        self.anim.append(("TRACK", oid, PROPS[prop], EASE[ease] | (0x80 if cycle else 0),
                          [(round(t * 100), conv(v)) for t, v in keys]))

    def morph(self, oid, targets, kind=None):
        """Attach absolute morph targets for *oid*. *targets* is a list of geometries."""
        from .morph import extract_base, KIND_NAME
        if kind is None:
            found = None
            for passes in (self.passes,):
                for stream in passes.values():
                    found = extract_base(stream.ops)
                    if found:
                        break
            if not found:
                raise ValueError("no morphable shape is available to infer the morph kind")
            kind = found[0]
        if isinstance(kind, str):
            kind = {v: k for k, v in KIND_NAME.items()}[kind]
        self.anim.append(("MORPH", oid, kind, list(targets)))

    def pmorph(self, oid, paints, channel="fill"):
        """Attach fill or stroke paint-ref targets for *oid*."""
        ch = 0 if channel in (0, "fill") else 1
        refs = [p if isinstance(p, int) else self.pal.color(p) for p in paints]
        self.anim.append(("PMORPH", oid, ch, refs))

    # ------------------------------------------------------------ audio
    def audio(self):
        if not hasattr(self, "_audio"):
            from .audio import AudioBuilder
            self._audio = AudioBuilder()
        return self._audio

    # ------------------------------------------------------------ build
    def header(self):
        return Chunk("H", ops=list(self.hdr_ops) + list(self.pal.ops), w=self.w, h=self.h, bg=self.bg)

    def build(self, max_chunk=None, include=("H", "S", "T", "D", "A", "u", "r")):
        doc = F.Doc()
        doc.caps = getattr(self, "caps", None)
        if "H" in include:
            doc.append(self.header())
        if self.symbols and "S" in include:
            doc.append(Chunk("S", ops=[("SYMDEF", sid, sub.cur.ops) for sid, sub in self.symbols]))
        if "T" in include:
            for tid, sub in self.templates.items():
                doc.append(self.template_chunk(tid))
        if "D" in include:
            for pg, title, passes in self.pages:
                if pg:
                    doc.append(Chunk("G", page=pg, title=title))
                for n in sorted(passes):
                    ops = passes[n].ops
                    if not ops:
                        continue
                    for part in split_ops(ops, max_chunk):
                        doc.append(Chunk("D", ops=part, pass_=n))
        if self.anim and "A" in include:
            doc.append(Chunk("A", ops=list(self.anim)))
        if hasattr(self, "_audio") and "u" in include:
            doc.append(Chunk("u", ops=self._audio.ops()))
        if self.records and "r" in include:
            doc.append(Chunk("r", ops=list(self.records)))
        notes = lint_animation(doc)
        doc.authoring_warnings = tuple(notes)
        for text in notes:
            warnings.warn(text, ScribeLintWarning, stacklevel=2)
        return doc

    def template_chunk(self, tid):
        sub = self.templates[tid]
        return Chunk("T", ops=list(self.pal.ops) + sub.cur.ops, tid=tid, w=self.w, h=self.h,
                     bg=self.bg)

    def fields_chunk(self, tid, values):
        t = self.template_chunk(tid)
        return Chunk("F", tid=tid, tcrc=F.template_crc(t), values=list(values))


def _prelude(state):
    out = []
    for k, op in STATE_OPS:
        if state[k] != DEFAULT_STATE[k]:
            out.append((op, state[k]))
    return out


def split_ops(ops, max_chunk):
    """Split an op list into independently decodable pieces (each starts from the
    default state + an explicit prelude). Splits only at nesting depth 0 and
    outside paths."""
    if not max_chunk:
        return [ops]
    parts = []
    cur = []
    state = dict(DEFAULT_STATE)
    depth = 0
    in_path = False
    start_state = dict(state)

    def size(o):
        w = F.W(); F.encode_ops(o, w); return len(w.b) + 1
    for op in ops:
        boundary = depth == 0 and not in_path
        if boundary and cur and size(_prelude(start_state) + cur + [op]) > max_chunk:
            parts.append(_prelude(start_state) + cur)
            cur = []
            start_state = dict(state)
        cur.append(op)
        n = op[0]
        if n in STATE_FROM_OP and depth == 0:
            state[STATE_FROM_OP[n]] = op[1]
        if n == "PUSH":
            depth += 1
        elif n == "POP":
            depth -= 1
        elif n.startswith("P_") and n != "P_END":
            in_path = True
        elif n == "P_END":
            in_path = False
    if cur:
        parts.append(_prelude(start_state) + cur)
    return parts
