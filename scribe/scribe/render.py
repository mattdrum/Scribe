"""Reference renderer: interprets a SCRIBE Document and drives a backend
(Cairo raster or SVG). All geometry is converted to device-space path
segments by the interpreter so every backend draws the same thing."""
from __future__ import annotations
import math
from contextlib import contextmanager
from dataclasses import replace
from itertools import chain, pairwise
from . import format as F, hdr02
from .format import DEFAULT_STATE, STD_PALETTE
from .geom import PathState
from . import linegeom, lstyle_colour, lstyle_kinds_a, lstyle_kinds_b, lstyle_markers
from . import hershey, lstyle, morph, notice, outline, paintfx, raster, recipes, textlayout, textures
from .r3d import Scene

_KIND_GEOMETRY = {kind: family.travelled_geometry for family in (lstyle_kinds_a, lstyle_kinds_b)
                  for kind in family.CATALOGUE}

K = 0.5522847498  # circle cubic constant


# ------------------------------------------------------------- affine helpers
def mul(a, b):  # a then b?  we use column vectors: M = a*b means apply b first
    return (a[0] * b[0] + a[2] * b[1], a[1] * b[0] + a[3] * b[1],
            a[0] * b[2] + a[2] * b[3], a[1] * b[2] + a[3] * b[3],
            a[0] * b[4] + a[2] * b[5] + a[4], a[1] * b[4] + a[3] * b[5] + a[5])


IDENT = (1, 0, 0, 1, 0, 0)


def concat_state(st, matrix, *, angle=None, parent=None):
    parent = st if parent is None else parent
    m = parent["m"]
    if angle is not None or "paint_matrix" in parent:
        paint = matrix
        if angle is not None:
            s, c = paintfx.sincos(angle)
            paint = (c / 32768, s / 32768, -s / 32768, c / 32768, *matrix[4:])
        st["paint_matrix"] = mul(parent.get("paint_matrix", m), paint)
    st["m"] = mul(m, matrix)


def apply(m, p):
    return (m[0] * p[0] + m[2] * p[1] + m[4], m[1] * p[0] + m[3] * p[1] + m[5])


def mscale(m):
    return math.sqrt(abs(m[0] * m[3] - m[1] * m[2]))


def tf_segs(m, segs):
    out = []
    for s in segs:
        out.append((s[0], *[apply(m, p) for p in s[1:]]))
    return out


def ellipse_segs(cx, cy, rx, ry):
    kx, ky = rx * K, ry * K
    return [("M", (cx + rx, cy)),
            ("C", (cx + rx, cy + ky), (cx + kx, cy + ry), (cx, cy + ry)),
            ("C", (cx - kx, cy + ry), (cx - rx, cy + ky), (cx - rx, cy)),
            ("C", (cx - rx, cy - ky), (cx - kx, cy - ry), (cx, cy - ry)),
            ("C", (cx + kx, cy - ry), (cx + rx, cy - ky), (cx + rx, cy)), ("Z",)]


MAX_ARC_SEGMENTS = 64  # Same receive ceiling as the Rust viewer.


def arc_subdivisions(a0, a1):
    return max(1, math.ceil(min(MAX_ARC_SEGMENTS, abs(a1 - a0) / (math.pi / 2))))


def arc_segs(cx, cy, r, a0, a1, move=True, *, segments=None):
    segs = []
    n = arc_subdivisions(a0, a1) if segments is None else segments
    d = (a1 - a0) / n
    k = 4 / 3 * math.tan(d / 4)
    p = (cx + r * math.cos(a0), cy + r * math.sin(a0))
    segs.append(("M" if move else "L", p))
    for i in range(n):
        t0, t1 = a0 + i * d, a0 + (i + 1) * d
        p0 = (cx + r * math.cos(t0), cy + r * math.sin(t0))
        p3 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        c1 = (p0[0] - k * r * math.sin(t0), p0[1] + k * r * math.cos(t0))
        c2 = (p3[0] + k * r * math.sin(t1), p3[1] - k * r * math.cos(t1))
        segs.append(("C", c1, c2, p3))
    return segs


def rrect_segs(x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return [("M", (x, y)), ("L", (x + w, y)), ("L", (x + w, y + h)), ("L", (x, y + h)), ("Z",)]
    s = []
    s += arc_segs(x + w - r, y + r, r, -math.pi / 2, 0, True)
    s += arc_segs(x + w - r, y + h - r, r, 0, math.pi / 2, False)
    s += arc_segs(x + r, y + h - r, r, math.pi / 2, math.pi, False)
    s += arc_segs(x + r, y + r, r, math.pi, 1.5 * math.pi, False)
    s.append(("Z",))
    return s


# ------------------------------------------------------------- paints
class Paint:
    """Resolved paint in device space: ('solid', rgba) / ('lin', p1, p2, stops) / ('rad', c, r, stops)
    stops = [(offset 0..1, rgba)]"""


def _interp(keys, t, ease):
    if ease & 0x80 and len(keys) > 1 and t > keys[-1][0]:      # cyclic track
        span = keys[-1][0] - keys[0][0]
        if span > 0:
            t = keys[0][0] + (t - keys[0][0]) % span
    ease &= 0x7F
    if not keys:
        return 0.0
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in pairwise(keys):
        if t <= t1:
            if ease == 1 or t1 == t0:
                return v0
            u = (t - t0) / (t1 - t0)
            if ease == 2:
                u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def flatten_segs(segs, n=12):
    """segs -> list of polylines (points)"""
    lines, cur = [], None
    for s in segs:
        k = s[0]
        if k == "M":
            cur = [s[1]]; lines.append(cur)
        elif k == "L":
            cur.append(s[1])
        elif k == "C":
            p0 = cur[-1]
            for i in range(1, n + 1):
                t = i / n; u = 1 - t
                cur.append(tuple(u ** 3 * p0[j] + 3 * u * u * t * s[1][j] + 3 * u * t * t * s[2][j] + t ** 3 * s[3][j]
                                 for j in range(2)))
        elif k == "Q":
            p0 = cur[-1]
            for i in range(1, n + 1):
                t = i / n; u = 1 - t
                cur.append(tuple(u * u * p0[j] + 2 * u * t * s[1][j] + t * t * s[2][j] for j in range(2)))
        elif k == "Z" and cur:
            cur.append(cur[0])
    return lines


_LAND = None


def land_ops():
    """standard library 8 (Natural Earth 110m land) as GEOPATH ops"""
    global _LAND
    if _LAND is None:
        from .libs import ROOT
        doc = F.decode((ROOT / "lib/ne110_land.sbrd").read_bytes())
        _LAND = [op for c in doc for op in c.ops if op[0] == "GEOPATH"]
        if not _LAND:
            raise RuntimeError("standard library 8 (lib/ne110_land.sbrd) decoded to nothing; rebuild with tools/build_basemap.py")
    return _LAND


from .maps import DRAW_OPS as _MAP_OPS  # noqa: E402  (registered length-prefixed map ops)

SERIES_COLORS = [(31, 119, 180), (214, 39, 40), (44, 160, 44), (255, 127, 14), (148, 103, 189), (140, 86, 75)]


# SPEC 21 render limits (docs/adr/0009); the Rust viewer (app/core/src/view.rs) uses the same numbers.
MAX_STEPS = 5_000_000       # ops executed per render, counting every REPEAT turn and symbol call
MAX_CMDS = 100_000          # shapes and text runs drawn per render (shape() and text())
MAX_CALL_DEPTH = 32         # nested op bodies being executed: USE, REPEAT, PATTERN tiles
MAX_REPEAT = 100_000        # turns of one REPEAT
MAX_TRACK_POINTS = 50_000   # satellite ground-track points per render (20 000 per track)
FORM_FIELD_SCOPE_NOTE = "Form field outside a matched template; field not drawn."
LIMIT_NOTE = "this picture is larger than the viewer's safety limit; the rest is not drawn"


def _repeat_cost(ops, cap, depth=0):
    """Upper bound on the steps `ops` will spend: one per op, and for each REPEAT its turns times
    (one step per turn plus its body's steps). Saturating at `cap`, so pricing a hostile card costs
    no more than reading it. USE bodies count as one op here; the runtime step budget covers them."""
    total = 0
    for op in ops:
        total += 1
        if (depth < MAX_CALL_DEPTH and isinstance(op, (list, tuple)) and len(op) > 5
                and op[0] == "REPEAT" and isinstance(op[5], (list, tuple))):
            turns = min(int(op[1]), MAX_REPEAT)
            total += turns * (_repeat_cost(op[5], cap, depth + 1) + 1)
        if total > cap:
            return total
    return total


OFFSCREEN_PIXEL_LIMIT = 4 * 1024 * 1024
_STATE_OPS = frozenset({
    "SSTYLE", "LSTYLE", "MARKERS", "DASHOFF", "FILL", "STROKE", "WIDTH", "FONT", "TSIZE", "TALIGN",
    "TCOLOR", "CAPJOIN", "DASH", "SHIFT", "ALPHA", "COLOR", "COLORA", "LINGRAD",
    "RADGRAD", "CONIC", "PFX", "HATCH", "PATTERN", "TEXTURE", "MOVE", "CLIP", "CLIPRECT", "PUSH", "POP",
    "TRANSLATE", "SCALE", "ROTATE", "MATRIX", "OBJ", "OBJ_END", "NOP", "END",
    "SYMDEF", "TIMELINE", "TRACK", "LINK", "M3_LATHE", "M3_EXTRUDE", "M3_MESH",
    "M3_WIRE", "M3_PLACE", "M3_REPEAT", "M3_CAMERA", "M3_LIGHT", "MOPT",
})
_ABSENT = object()
OFFSCREEN_NOTE = "pattern or hatch omitted: offscreen pixel budget exceeded"
FORM_TEMPLATE_MISMATCH = "Form template is missing or does not match; this form is not drawn."


_timeline_ms = F._timeline_ms


class Budget:
    """One per render, shared with the interpreters that draw pattern tiles, so a tile cannot reset it."""
    __slots__ = ("steps", "cmds", "depth", "track_points", "resonance_work", "fuel",
                 "offscreen_pixels_left", "texture_evals_left", "texture_slots", "texture_ops",
                 "moving_texture_slots", "pfx_ops", "line_budget", "moving_styles")

    def __init__(self):
        self.texture_evals_left = textures.EVAL_LIMIT
        self.texture_slots = set()
        self.texture_ops = set()
        self.pfx_ops = set()
        self.moving_texture_slots = set()
        self.line_budget = linegeom.PictureBudget()
        self.moving_styles = set()
        self.fuel = F.ReceiveFuel()
        self.offscreen_pixels_left = OFFSCREEN_PIXEL_LIMIT
        self.steps = self.cmds = self.depth = self.track_points = self.resonance_work = 0


class Interpreter:
    def __init__(self, backend, templates=None, stdlib=True, t=0.0, page=0, show_hidden=False, budget=None, *, line_palette=None):
        self.budget = budget if budget is not None else Budget()
        self.be = backend
        self.line_palette = line_palette if line_palette is not None else {}
        self.page = page
        self.show_hidden = show_hidden
        self.scene = Scene()
        self.datasets = {}
        self.orbits = {}
        self.links = []
        self.incomplete = []
        self._object_failures = set()
        self._journals = []
        self._render_active = False
        if hasattr(self.be, "set_offscreen_admission"):
            self.be.set_offscreen_admission(self.admit_offscreen)
        if hasattr(self.be, "set_transaction_admission"):
            self.be.set_transaction_admission(self.spend)
        if hasattr(self.be, "set_object_failure"):
            self.be.set_object_failure(self._object_failure)
        self.warnings = []
        self.extra_fields = []
        self.geo = {"WPT": {}, "ROUTE": {}, "GTRACK": {}, "AREA": {}}   # map records (maps.py)
        self.notices = []
        self.attributions = []     # raster basemap credits, painted last so no overlay hides them
        self.unsupported = 0
        self.layer_flags = {}
        self.pages = {0: ""}
        self.templates = templates if templates is not None else {}
        self._received_templates = {}
        self._form_template_mismatch = False
        self.symbols = {}
        self._lbox_on = False
        self._lbox_group = None
        if stdlib:
            from .stdlib import STDLIB
            self.symbols.update(STDLIB)
            from .mapsyms import SYMBOLS as _MAPSYMS
            self.symbols.update(_MAPSYMS)
        self.slots = {i: ("c", (*rgb, 255)) for i, rgb in enumerate(STD_PALETTE)}
        self.canvas_pfx = {}
        self.style_rows = {}
        self.style_definitions = set()
        self.tracks = {}
        self.morphs = {}
        self.pmorphs = {}
        self._track3d_cache = {}
        self.timeline = None
        self.t = t
        self.w = self.h = 0

    # paint resolution ------------------------------------------------------
    def color_of(self, ref):
        s = self.slots.get(ref - 1)
        if s and s[0] == "c":
            return s[1]
        return (0, 0, 0, 255)

    def paint(self, ref, m, alpha, state=None, *, colour=None):
        if ref == 0:
            return None
        s = self.slots.get(ref - 1)
        if s is None:
            missing = (255, 0, 255, 255)
            return ("solid", colour(missing) if colour else missing)
        a = alpha / 255

        def ca(c):
            rgba = (*c[:3], round(c[3] * a))
            return colour(rgba) if colour else rgba
        if s[0] == "c":
            return ("solid", ca(s[1]))
        if s[0] in ("lin", "rad") and s[-1] and isinstance(s[-1], tuple) and s[-1][0] == "mix":
            mixed = [(o, ca(c)) for o, c in morph.blend_stop_colors(self.slots, s[-1], self.color_of)]
            pm = state.get("paint_matrix", m) if state else m
            if s[0] == "lin":
                return ("lin", apply(pm, (s[1], s[2])), apply(pm, (s[3], s[4])), mixed)
            return ("rad", apply(pm, (s[1], s[2])), s[3] * mscale(m), mixed)
        pfx = (state.get("pfx", self.canvas_pfx) if state else self.canvas_pfx).get(ref - 1)
        pm = state.get("paint_matrix", m) if state else m
        # An explicitly encoded identity uses the ordinary paint too.
        if pfx and pfx[:5] == (0, 0, 0, 256, 256) and (not pfx[5] or pm == IDENT):
            pfx = None
        transform = paintfx.coordinates(pfx, pm) if pfx else None
        if s[0] == "conic":
            _, cx, cy, start, stops = s
            colors = [(o, ca(self.color_of(p))) for o, p in stops]
            def sample(x, y):
                return paintfx.conic(cx, cy, start, colors, *(transform(x, y) if transform else (x, y)))
            return ("sampled", sample, ("solid", colors[0][1] if colors else (0, 0, 0, 0)), self)
        if s[0] == "texture":
            return textures.paint(self, s, m, alpha, ref - 1, pfx, pm, state)
        if s[0] == "hatch":
            _, style, sp, wd, fg, bg, *tail = s
            if style > 8 or (style >= 7 and not tail):
                return ("solid", ca(self.color_of(bg)) if bg else (0, 0, 0, 0))
            if tail or transform:
                ink = ca(self.color_of(fg))
                paper = ca(self.color_of(bg)) if bg else (0, 0, 0, 0)
                def sample(x, y):
                    return paintfx.hatch(style, sp, wd, tail[0] if tail else 0, ink, paper,
                                         *(transform(x, y) if transform else (x, y)))
                return ("sampled", sample, ("solid", paper), self)
            return ("hatch", style, sp, wd, ca(self.color_of(fg)), ca(self.color_of(bg)) if bg else None)
        if s[0] == "pat":
            if not getattr(self.be, "supports_pattern_tiles", True):
                # The SVG backend's documented fallback for raster patterns.
                return ("solid", (128, 128, 128, round(alpha)))
            tile = self.tile(s)
            if tile is None:
                return None
            result = ("surf", tile, s[1], s[2])
            return ("affine", result, paintfx.forward(pfx, pm)) if pfx else result
        stops = [(o / 255, ca(self.color_of(p))) for o, p in s[-1]]
        if s[0] == "lin":
            _, x1, y1, x2, y2, _st = s
            if pfx:
                return ("affine", ("lin", (x1, y1), (x2, y2), stops), paintfx.forward(pfx, pm))
            return ("lin", apply(m, (x1, y1)), apply(m, (x2, y2)), stops)
        _, cx, cy, r, _st = s
        if pfx:
            return ("affine", ("rad", (cx, cy), r, stops), paintfx.forward(pfx, pm))
        return ("rad", apply(m, (cx, cy)), r * mscale(m), stops)

    def tile(self, s):
        _, tw, th, ops = s
        key = id(s)
        if not hasattr(self, "_tiles"):
            self._tiles = {}
        if key not in self._tiles:
            if self.budget.depth >= MAX_CALL_DEPTH:
                self._limit()
                return None
            sub_be = self.be.__class__(scale=getattr(self.be, "sx", 1.0))
            sub = Interpreter(sub_be, stdlib=False, budget=self.budget, t=self.t,
                              line_palette=self.line_palette)
            sub.incomplete = self.incomplete
            if sub_be.begin(tw, th, transparent=True) is False:
                sub.offscreen_limit()
                return None
            sub.slots, sub.symbols = self.slots, self.symbols
            sub.style_rows, sub.style_definitions = self.style_rows, self.style_definitions
            sub.exec_ops(ops, sub.fresh_state())
            self._tiles[key] = sub_be.surface
        return self._tiles[key]

    def offscreen_limit(self):
        if OFFSCREEN_NOTE not in self.incomplete:
            self.incomplete.append(OFFSCREEN_NOTE)

    def admit_offscreen(self, pixels):
        # Monotonic across nested interpreters and across transient hatches.
        # Declining a fill must not drain receive fuel needed by good siblings.
        budget = self.budget
        if not 0 < pixels <= min(budget.offscreen_pixels_left, budget.fuel.remaining):
            self.offscreen_limit()
            return False
        if not self.spend(pixels):
            self.offscreen_limit()
            return False
        budget.offscreen_pixels_left -= pixels
        return True

    def _object_failure(self, kind):
        # Do not copy arbitrary exception text or retain unbounded diagnostics.
        kind = kind if isinstance(kind, str) and len(kind) <= 40 and kind.isascii() else "object"
        if kind not in self._object_failures and len(self._object_failures) < 32:
            self._object_failures.add(kind)
            self.incomplete.append(f"{kind}: a drawing object could not be rendered; omitted.")

    def _handle_object_error(self, kind, error):
        recover = getattr(self.be, "recover_object", None)
        if recover is not None:
            recover(error)
        self._object_failure(kind)

    def _record_change(self, mapping, key, *, appended=False):
        if not self._journals:
            return
        changes = self._journals[-1]
        identity = (id(mapping), key)
        if identity not in changes:
            self.budget.fuel.charge(1)
            value = mapping.get(key, _ABSENT)
            changes[identity] = mapping, key, value, len(value) if appended and value is not _ABSENT else None

    @contextmanager
    def _object_transaction(self, paint=False):
        be = self.be
        begin = getattr(be, "begin_object", None)
        changes = {}
        self._journals.append(changes)
        marks = (len(self.links), len(self.attributions),
                 self.scene.camera, self.scene.light)
        from . import maps
        earth = maps.current_earth()
        token = None
        try:
            if paint and begin is not None:
                token = begin()
            yield
            if self.budget.fuel.exhausted:
                raise F.ReceiveWorkLimit(F.RECEIVE_WORK_NOTE)
            if len(self._journals) > 1:
                self.budget.fuel.charge(len(changes))
            if token is not None and be.commit_object(token) is False:
                raise F.ReceiveWorkLimit(F.RECEIVE_WORK_NOTE)
        except BaseException:
            if token is not None:
                be.abort_object(token)
            for mapping, key, value, length in reversed(changes.values()):
                if value is _ABSENT:
                    mapping.pop(key, None)
                else:
                    if length is not None:
                        del value[length:]
                    mapping[key] = value
            nl, na, self.scene.camera, self.scene.light = marks
            del self.links[nl:]
            del self.attributions[na:]
            maps._EARTH[0] = earth
            raise
        else:
            if len(self._journals) > 1:
                parent = self._journals[-2]
                for key, old in changes.items():
                    parent.setdefault(key, old)
        finally:
            self._journals.pop()

    @contextmanager
    def _object_boundary(self, kind, *, paint=False):
        try:
            with self._object_transaction(paint=paint and bool(self.w)):
                yield
        except (F.ReceiveWorkLimit, MemoryError):
            raise
        except Exception as error:
            self._handle_object_error(kind, error)

    def _form_template_crc(self, tid, template):
        if template.received_tcrc is not None:
            return template.received_tcrc
        prior = self._render_template_crcs.get(tid)
        if prior is not None and prior[0] is template:
            return prior[1]
        try:
            if getattr(self, "_grammar", None) == hdr02.GRAMMAR:
                crc = F.template_crc(template, fuel=self.budget.fuel, version=hdr02.GRAMMAR)
            else:
                crc = F.template_crc(template, fuel=self.budget.fuel)
        except (ValueError, TypeError, IndexError, ArithmeticError, KeyError, AssertionError) as error:
            if isinstance(error, F.ReceiveWorkLimit):
                raise
            crc = None
        # Keep one stable identity per installed template key, not one per F.
        # A new installation of the same ID invalidates the previous CRC.
        self._render_template_crcs[tid] = (template, crc)
        return crc

    def _form_binding_matches(self, c, t):
        crc = self._form_template_crc(c.tid, t)
        if crc == c.tcrc:
            return True
        # An authored grammar-2 document still carries alpha bindings until it is serialized.
        if crc is None or getattr(self, "_grammar", None) != hdr02.GRAMMAR or t.received_tcrc is not None:
            return False
        try:
            return F.template_crc(t, fuel=self.budget.fuel) == c.tcrc
        except (ValueError, TypeError, IndexError, ArithmeticError, KeyError, AssertionError) as error:
            if isinstance(error, F.ReceiveWorkLimit):
                raise
            return False

    # document --------------------------------------------------------------
    def run(self, doc):
        self._render_active = True
        try:
            self._run_document(doc)
        except F.ReceiveWorkLimit:
            self.budget.fuel.exhausted = True
            self._limit()
        finally:
            self._render_active = False
        self._finish_document(doc)

    def _run_document(self, doc):
        self._grammar = getattr(doc, "grammar", None)
        self._render_template_crcs = {}
        self._track3d_cache.clear()
        from .lbox import EXT_ID as _lb_ext
        self._lbox_on = any(op and op[0] == "XOP" and len(op) > 1 and op[1] == _lb_ext
                            for c in doc for op in (getattr(c, "ops", None) or ()) if isinstance(op, (tuple, list)))
        # A separate preview/frame starts from the same decode remainder.
        self.budget.fuel.remaining = min(self.budget.fuel.remaining,
                                         getattr(doc, "receive_work_left", F.MAX_RECEIVE_WORK))
        self.budget.fuel.stx_remaining = min(self.budget.fuel.stx_remaining,
                                             getattr(doc, "receive_stx_left", F.MAX_STX_OUTPUT))
        page = 0
        references = {}
        msg = getattr(doc, "msg", None) if self._grammar == 2 else None
        self.unsupported = getattr(doc, "unsupported", 0)
        for index, c in enumerate(doc):
            self.budget.fuel.charge(1)
            if c.type == "A":
                self._collect_animation(c)
            elif c.type == "x" and getattr(c, "ext_id", None) == 67:
                with self._object_boundary("chunk"):
                    reference = self._prepare_tplref(c, msg)
                    if reference is not None:
                        references[index] = reference
            elif c.type == "r":
                for op in c.ops:
                    self.budget.fuel.charge(1)
                    with self._object_boundary("data record"):
                        from .mapdraw import collect as _collect_geo
                        _collect_geo(self, op)
                        if op[0] == "DATASET":
                            self.datasets[op[1]] = (op[2], op[3])
                        elif op[0] == "ORBIT":
                            self.orbits[op[1]] = op
            elif c.type == "G":
                self.pages[c.page] = c.title
        canvas = getattr(doc, "canvas", None)
        if canvas is not None and not self.w:
            # Grammar 2 folds the canvas into the stream header (doc.canvas) instead of an H chunk.
            self.begin(F.Chunk("H", ops=list(canvas.get("ops") or ()), w=canvas.get("w", 0),
                               h=canvas.get("h", 0), bg=canvas.get("bg", 0)))
        for index, c in enumerate(doc):
            self.budget.fuel.charge(1)
            if c.type == "H" and not self.w:
                # The initial canvas is a document resource, not a drawing
                # object: preserve its hard failure and original diagnostic.
                self.begin(c)
                continue
            self.budget.texture_ops.clear()
            self.budget.pfx_ops.clear()
            with self._object_boundary("chunk"):
                if c.type == "G":
                    page = c.page
                    continue
                if index in references:
                    self._draw_tplref(*references.pop(index), page)
                    continue
                if not F.is_critical(c.type) or c.type in ("A",):
                    continue
                if c.type not in F.CHUNK_TYPES or c.type == "X":
                    self.incomplete.append(f"chunk {c.type!r}" + (f" ext {c.ext_id}" if c.type == "X" else ""))
                    continue
                if c.type in ("H", "S", "D"):
                    self._draw_chunk(c, page)
                elif c.type == "T":
                    self.templates[c.tid] = c
                    if c.received_tcrc is not None:
                        self._received_templates[c.tid, c.received_tcrc] = c
                elif c.type == "F":
                    t = self._received_templates.get((c.tid, c.tcrc))
                    if t is None:
                        t = self.templates.get(c.tid)
                    if t is not None:
                        self.budget.fuel.charge(1)
                    if t is None or t.tid != c.tid or not self._form_binding_matches(c, t):
                        self._form_template_mismatch = True
                        if FORM_TEMPLATE_MISMATCH not in self.incomplete:
                            self.incomplete.append(FORM_TEMPLATE_MISMATCH)
                        continue
                    self.begin(t)
                    self.exec_ops(t.ops, self.fresh_state(), fields=c.values)
        self.draw_equipment_chunks(doc)
        self.draw_lexicon_chunks(doc)
        self.draw_form_chunks(doc)
        self.paint_attributions()

    def _finish_document(self, doc):
        # Committed output and the fixed truncation diagnostic are presentation,
        # not additional dispatch of sender objects.
        if self.budget.fuel.exhausted:
            notices = [LIMIT_NOTE]
        else:
            notices = notice.bounded_messages(chain(
                getattr(doc, "warnings", ()) or (), self.warnings,
                (reason for _, reason in getattr(doc, "undecodable", ()) or ()),
            ))
            # Keep the small on-card badge when no other warnings need a
            # banner. A form mismatch still has priority and gets metadata.
            if self._form_template_mismatch and notices:
                notices = notice.bounded_messages(chain((FORM_TEMPLATE_MISMATCH,), notices))
            if self.incomplete:
                if self._form_template_mismatch and not notices:
                    items = [FORM_TEMPLATE_MISMATCH]
                else:
                    items = notice.bounded_messages(n for n in self.incomplete if n != FORM_TEMPLATE_MISMATCH)
                if items:
                    summary = notice.clip_message("INCOMPLETE: " + ", ".join(items))
                    if notices or not self.w:
                        notices = notice.bounded_messages(chain((summary,), notices))
                    else:
                        try:
                            badge = summary[:72]
                            self.budget.fuel.charge(8 * len(badge))
                            self.budget.fuel.charge(4 * hershey.stroke_work(0, badge))
                            self.badge(badge)
                        except F.ReceiveWorkLimit:
                            notices = [LIMIT_NOTE]
        if notices:
            if not self.w:
                self.w, self.h = 640, 96
                self.be.begin(self.w, self.h)
                bg = ("solid", (32, 32, 32, 255))
                self.be.draw(rrect_segs(0, 0, self.w, self.h, 0), bg, None, 0, self.fresh_state(), False)
            if not self.notices_banner(notices):
                notices = [LIMIT_NOTE]
                if self._form_template_mismatch:
                    notices.append(FORM_TEMPLATE_MISMATCH)
        if self._form_template_mismatch and FORM_TEMPLATE_MISMATCH not in notices:
            notices.append(FORM_TEMPLATE_MISMATCH)
        self.notices = notices
        self.be.finish()

    def _decode_extension(self, read, chunk, invalid_note):
        try:
            value = read(chunk, fuel=self.budget.fuel)
        except F.ReceiveWorkLimit:
            raise
        except (F.DecodeTextLimit, F.DecodeTextArithmetic) as exc:
            self.warnings.append(str(exc))
            return None
        if value is None:
            self.warnings.append(invalid_note)
        return value

    def draw_lexicon_chunks(self, doc):
        """Lexicon-coded text (x chunk, ext 66, SPEC 30): expanded with the receiver's lexicon. With a box the text is
        drawn there; the exact text is always exposed as self.lexicon_texts."""
        from . import lexicon as LX
        self.lexicon_texts = []
        for c in doc:
            if c.type != "x" or getattr(c, "ext_id", None) != LX.EXT_ID:
                continue
            with self._object_boundary("lexicon record", paint=True):
                t = self._decode_extension(LX.from_chunk, c,
                                           "Lexicon text damaged or from a newer format: skipped. Upgrade recommended.")
                if t is None:
                    continue
                unknown = []
                s = LX.render(t, LX.load(), unknown)
                self.lexicon_texts.append(s)
                if unknown:
                    self.warnings.append(f"Lexicon text uses {len(unknown)} code(s) newer than this receiver's lexicon: "
                                         "shown as [term #n]. Upgrade recommended.")
                if not t.box or not self.w:
                    continue
                x, y, w, h = t.box
                st = self.fresh_state()
                st.update(fill=0, stroke=0, dash=(), tcolor=1, talign=0, width=1)
                rows = s.split("\n")
                size = max(3.5, min(18.0, h / (len(rows) * 1.45)))
                for ln in rows:
                    tw = textlayout.advance(0, ln, size, self.budget.fuel.charge)
                    if tw > w:
                        size = max(3.0, size * w / tw)
                yy = y + size * 1.2
                for ln in rows:
                    self.text(st, x, yy, ln, size=size)
                    yy += size * 1.45

    def _prepare_tplref(self, c, msg):
        """Collect bundled animation at the reference's position and keep its display copy for painting."""
        from . import tplref as TR
        ref = self._decode_extension(TR.from_chunk, c,
                                     "Template reference damaged or from a newer format: skipped. Upgrade recommended.")
        if ref is None:
            return
        bound = TR.bind_header_calls(ref, msg)
        art = TR.art_styles.expand(bound, self.budget.fuel)
        if art is not None:
            drawing, _ = art
            for chunk in drawing:
                if chunk.type == "A":
                    self._collect_animation(chunk)
        return ref, bound, art

    def _draw_tplref(self, ref, bound, art, page):
        from . import tplref as TR
        if art is not None:
            drawing, placed = art
            self.extra_fields.extend(TR.extra_fields(ref, placed, fuel=self.budget.fuel))
            self._draw_art(drawing, page)
            return
        pack = TR.get_pack(ref.pack_id)
        resolved = pack.resolve(bound) if pack else None
        alias = resolved[0] if resolved else None
        places = pack.templates.get(alias, {}).get("slots", ()) if pack else ()
        placed = set() if TR.art_styles.fallback_alias(bound) is not None else None
        visible = placed is None or self._pass_visible(page, 0)
        if resolved and resolved[3]:
            self.warnings.append(resolved[3])
        try:
            if alias is None:
                raise KeyError(ref.template)
            t, f = pack.expand(bound, resolved, placed=placed)
        except KeyError:
            rows = TR.extra_fields(ref, () if placed is not None else places, fuel=self.budget.fuel)
            self.extra_fields.extend(rows)
            title, lines, notice = TR.fallback_lines(ref, pack)
            if resolved:
                title = resolved[2]
            else:
                self.warnings.append(notice)
            if not visible:
                return
            if rows:
                lines = [f"{row['label']}: {row['value']}" for row in rows]
            if not self.w:
                self.w, self.h = 640, 400
                self.be.begin(self.w, self.h)
            st = self.fresh_state()
            st.update(fill=0, stroke=0, dash=(), tcolor=1, talign=0, width=1)
            self.be.clips = []
            self.be.draw(rrect_segs(0, 0, self.w, self.h, 0), ("solid", (250, 250, 246, 255)), None, 0, st, False,
                         kind=("rect", 0, 0, self.w, self.h, 0))
            size = 9
            yy = 40 + size
            self.text(st, 14, yy, title, size=size + 3)
            yy += 8 + size * 1.8
            for ln in lines:
                if yy > self.h - 10:
                    break
                self.text(st, 14, yy, ln, size=size)
                yy += size * 1.7
            return
        self.extra_fields.extend(TR.extra_fields(ref, placed if placed is not None else places, fuel=self.budget.fuel))
        self.begin(t, visible=visible)
        if visible:
            self.exec_ops(t.ops, self.fresh_state(), fields=f.values)

    def _collect_animation(self, c):
        for op in c.ops:
            self.budget.fuel.charge(1)
            with self._object_boundary("animation record"):
                if op[0] == "TIMELINE":
                    if _timeline_ms(op[1]) is not None:
                        self.timeline = op[1:]
                    else:
                        note = "an animation timeline has out-of-range duration; it is not used"
                        if note not in self.incomplete:
                            self.incomplete.append(note)
                elif op[0] == "TRACK":
                    _, oid, prop, ease, keys = op
                    self.tracks.setdefault(oid, {})[prop] = (ease, keys)
                elif op[0] == "MORPH":
                    _, oid, kind, targets = op
                    self.morphs[oid] = (kind, targets)
                elif op[0] == "PMORPH":
                    _, oid, channel, paints = op
                    self.pmorphs.setdefault(oid, {})[channel] = paints

    def _pass_visible(self, page, pass_):
        return page == self.page and (self.show_hidden or not self.layer_flags.get(pass_, 0) & 1)

    def _draw_chunk(self, c, page):
        if c.type == "H":
            self.begin(c)
        elif c.type == "S":
            for op in c.ops:
                if op[0] == "SYMDEF":
                    self.symbols[op[1]] = op[2]
        elif c.type == "D" and self._pass_visible(page, c.pass_):
            st0 = self.fresh_state()
            if getattr(c, "inherit_ctx", False):      # SPEC 28.5: an annotation inherits the parent's map view
                st0.update(getattr(self, "_ctx", {}))
            self.exec_ops(c.ops, st0)
            self._ctx = {**getattr(self, "_ctx", {}), **{k: st0[k] for k in ("map", "mapopt") if st0.get(k) is not None}}

    def _draw_art(self, drawing, page):
        for chunk in drawing:
            self.budget.fuel.charge(1)
            self.budget.texture_ops.clear()
            self.budget.pfx_ops.clear()
            with self._object_boundary("chunk"):
                if chunk.type == "H":
                    # The embedded paper belongs to the card's base pass.
                    self.begin(chunk, visible=self._pass_visible(page, 0))
                else:
                    self._draw_chunk(chunk, page)

    def draw_form_chunks(self, doc):
        """Form records (x chunk, ext 68, SPEC 32.6): the receiver draws the form from its forms dictionary. The
        filled values are always exposed as self.form_records (forms.Record) and self.form_lines."""
        from . import dicts as FD, forms as FM
        self.form_records, self.form_lines = [], []
        for c in doc:
            if c.type != "x" or getattr(c, "ext_id", None) != FM.EXT_ID:
                continue
            with self._object_boundary("form record", paint=True):
                rec = self._decode_extension(FM.from_chunk, c,
                                             "Form record uses a form, field or code newer than this receiver's dictionaries: "
                                             "skipped. Upgrade recommended.")
                if rec is None:
                    continue
                if isinstance(rec, FM.CustomForm):
                    self.form_records.append(rec)
                    continue
                try:
                    if any(FD.version(i) < v for i, v in rec.dict_versions):
                        raise ValueError("dictionary version not installed")
                except (KeyError, OSError, ValueError):
                    self.incomplete.append("Form body not shown: install the required dictionaries or update the viewer; "
                                           "original form bytes retained.")
                    continue
                self.form_records.append(rec)
                self.form_lines += FM.lines(rec)
                if rec.box and self.w:
                    FM.draw(self, rec)

    def draw_equipment_chunks(self, doc):
        """Equipment lists (x chunk, ext 65, SPEC 29): resolved with the receiver's own dictionary. With a box the
        list is drawn there; without one the lines are only exposed as self.equipment_lines for a side panel."""
        from . import equip as E
        self.equipment_lines = []
        for c in doc:
            if c.type != "x" or getattr(c, "ext_id", None) != E.EXT_ID:
                continue
            with self._object_boundary("equipment record", paint=True):
                eq = self._decode_extension(E.from_chunk, c,
                                            "Equipment list damaged or from a newer format: skipped. Upgrade recommended.")
                if eq is None:
                    continue
                d = E.load()
                lines = E.lines(eq, d)
                self.equipment_lines += lines
                unknown = [ln for ln in lines if "unknown " in ln and "(dict v" in ln]
                if eq.dict_id != d.dict_id:
                    self.warnings.append(f"Equipment dictionary id {eq.dict_id} is not installed: codes are shown as unknown. "
                                         f"Upgrade or install it.")
                elif unknown:
                    self.warnings.append(f"Equipment dictionary: {len(unknown)} item(s) use dictionary v{eq.dict_version} "
                                         f"(this receiver has v{d.version}) and show as unknown. Upgrade recommended.")
                if not eq.box or not self.w:
                    continue
                x, y, w, h = eq.box
                st = self.fresh_state()
                st.update(fill=0, stroke=0, dash=(), tcolor=1, talign=0, width=1)
                rows = ([eq.title] if eq.title else []) + ["- " + ln for ln in lines]
                n = max(1, len(rows))
                size = max(3.5, min(9.0, h / (n * 1.55)))
                for ln in rows:                                 # shrink to the longest line
                    tw = textlayout.advance(0, ln, size, self.budget.fuel.charge)
                    if tw > w:
                        size = max(3.0, size * w / tw)
                yy = y + size * 1.2
                for i, ln in enumerate(rows):
                    self.text(st, x, yy, ln, size=size * (1.15 if (eq.title and i == 0) else 1.0))
                    yy += size * 1.55

    def badge(self, msg):
        st = self.fresh_state()
        st.update(fill=0, stroke=0)
        orange = ("solid", (255, 140, 0, 255))
        self.be.clips = []
        self.be.draw([("M", (4, 16)), ("L", (12, 2)), ("L", (20, 16)), ("Z",)], orange, None, 1, st, False)
        st["tsize"] = 7
        self.text_raw(st, 24, 14, msg, (200, 80, 0, 255), prepaid=True)

    def text_raw(self, st, x, y, s, rgba, *, prepaid=False):
        if not prepaid:
            textlayout.charge_strokes(0, s, self.budget.fuel.charge)
        lines, w = hershey.place(0, s, x, y, st["tsize"], 0)
        segs = []
        for ln in lines:
            segs.append(("M", ln[0]))
            segs += [("L", p) for p in ln[1:]] or [("L", ln[0])]
        ts = dict(st); ts["capjoin"] = 5; ts["dash"] = ()
        self.be.text(segs, ("solid", rgba), 1.0, ts)

    def missing_symbol(self, st, x, y, sc, sid):
        """Placeholder box for an unknown symbol id (library mismatch or unset id)."""
        sub = dict(st)
        concat_state(sub, (sc / 16, 0, 0, sc / 16, x, y), parent=st)
        sub["capjoin"] = 5
        sub["dash"] = ()
        sub["clips"] = st.get("clips", [])
        mark = ("solid", (200, 80, 0, 255))
        box = [("M", (-8, -8)), ("L", (8, -8)), ("L", (8, 8)), ("L", (-8, 8)), ("Z",),
               ("M", (-8, -8)), ("L", (8, 8)), ("M", (8, -8)), ("L", (-8, 8))]
        self.be.clips = sub["clips"]
        self.be.draw(tf_segs(sub["m"], box), None, mark, 1.5 * mscale(sub["m"]), sub, False)
        sub["tsize"] = 5
        sub["tcolor"] = 0  # overwritten by explicit colour via text_raw after transform
        # label under the box, in the same symbol space
        label = str(sid)
        textlayout.charge_strokes(0, label, self.budget.fuel.charge)
        lines, _w = hershey.place(0, label, 0, 14, 5, 1)
        segs = []
        for ln in lines:
            segs.append(("M", ln[0]))
            segs += [("L", p) for p in ln[1:]] or [("L", ln[0])]
        ts = dict(sub); ts["capjoin"] = 5
        self.be.text(tf_segs(sub["m"], segs), mark, 1.0, ts)

    def notices_banner(self, lines):
        """Clear top-of-picture mismatch / version / undecodable notice, word-wrapped."""
        if not lines:
            return
        st = self.fresh_state()
        tsize, pad, gap = 9, 6, 4
        st.update(fill=0, stroke=0, dash=(), tsize=tsize)
        self.be.clips = []
        max_w = max(40, self.w - pad * 2)

        fuel = self.budget.fuel
        width = lambda word: hershey.advance_width(0, word, tsize)
        if fuel.exhausted:
            wrapped = [LIMIT_NOTE]
        else:
            try:
                wrapped = notice.wrap_banner(lines, max_w, width=width, charge=fuel.charge)
                for ln in wrapped:
                    # Debit width/geometry reads and stroke staging before drawing.
                    textlayout.charge_strokes(0, ln, fuel.charge)
            except F.ReceiveWorkLimit:
                self._limit()
                # One fixed diagnostic remains visible with no document fuel.
                wrapped = [LIMIT_NOTE]
        bar_h = pad * 2 + len(wrapped) * tsize + max(0, len(wrapped) - 1) * gap
        bg = ("solid", (140, 28, 8, 230))
        self.be.draw(rrect_segs(0, 0, self.w, bar_h, 0), bg, None, 0, st, False,
                     kind=("rect", 0, 0, self.w, bar_h, 0))
        y = pad + tsize
        for msg in wrapped:
            self.text_raw(st, pad, y, msg, (255, 245, 230, 255), prepaid=True)
            y += tsize + gap
        self._banner_h = bar_h
        return not fuel.exhausted

    def begin(self, c, *, visible=True):
        if visible or not self.w:
            self.be.begin(c.w, c.h)
            self.w, self.h = c.w, c.h
        for entry in c.ops:
            with self._object_boundary("canvas record"):
                self._canvas_record(entry)
        if not visible:
            return
        bg = self.paint(c.bg, IDENT, 255)
        self.bg_rgba = bg[1] if bg and bg[0] == "solid" else None
        if bg:
            self.be.draw(rrect_segs(0, 0, c.w, c.h, 0), bg, None, 0, DEFAULT_STATE, False,
                         kind=("rect", 0, 0, c.w, c.h, 0))

    def _canvas_record(self, op):
        if op[0] == "SSTYLE":
            self.define_style(op)
        elif op[0] == "PFX":
            self.canvas_pfx = self.update_pfx(self.canvas_pfx, op)
        elif op[0] in ("COLOR", "COLORA", "LINGRAD", "RADGRAD", "CONIC", "HATCH", "PATTERN", "TEXTURE"):
            self.palette_op(op)
        elif op[0] == "LAYER":
            self.layer_flags[op[1]] = op[2]
        elif op[0] == "REQLIB":
            from .libs import check
            self.warnings += check([op[1:]])
        elif op[0] == "XOPM":
            self.incomplete.append(f"ext op {op[1]}")


    def define_style(self, op):
        # Direct rendering of authored IR uses the same limits as wire input.
        # Replaying an op in a symbol or tile costs one definition per stream.
        try:
            if id(op) not in self.style_definitions:
                if len(self.style_definitions) >= lstyle.MAX_ROWS:
                    raise lstyle.StyleLimit(lstyle.ROW_LIMIT_NOTE)
                self.style_definitions.add(id(op))
            row, fields = op[1:]
            lstyle.check_limits(row, fields)
            self._record_change(self.style_rows, row)
            self.style_rows[row] = fields
        except lstyle.StyleLimit as exc:
            if str(exc) not in self.warnings:
                self.warnings.append(str(exc))

    def update_pfx(self, current, op):
        seen = self.budget.pfx_ops
        if len(seen) < 64:
            seen.add(id(op))
        if id(op) in seen:
            result = current.copy()
            if op[2]:
                result[op[1]] = paintfx.parameters(op)
            else:
                result.pop(op[1], None)
            return result
        if paintfx.PFX_NOTE not in self.incomplete:
            self.incomplete.append(paintfx.PFX_NOTE)
        return current

    def palette_op(self, op):
        n = op[0]
        self._record_change(self.slots, op[1])
        if n == "COLOR":
            self.slots[op[1]] = ("c", (op[2], op[3], op[4], 255))
        elif n == "COLORA":
            self.slots[op[1]] = ("c", tuple(op[2:6]))
        elif n == "LINGRAD":
            self.slots[op[1]] = ("lin", *op[2:6], op[6])
        elif n == "CONIC":
            if len(op[5]) > 16 and paintfx.CONIC_NOTE not in self.incomplete:
                self.incomplete.append(paintfx.CONIC_NOTE)
            self.slots[op[1]] = ("conic", *op[2:5], op[5][:16])
        elif n == "RADGRAD":
            self.slots[op[1]] = ("rad", *op[2:5], op[5])
        elif n == "TEXTURE":
            budget = self.budget
            # Replaying a definition in a symbol or repeat is still one wire op.
            op_key = id(op)
            if len(budget.texture_ops) < textures.CHUNK_LIMIT:
                budget.texture_ops.add(op_key)
            admitted = (op_key in budget.texture_ops and
                        (op[1] in budget.texture_slots or len(budget.texture_slots) < textures.SLOT_LIMIT))
            if admitted:
                budget.texture_slots.add(op[1])
            else:
                textures.limit_notice(self)
            self.slots[op[1]] = ("texture", op[2], op[3], admitted)
        elif n == "HATCH":
            self.slots[op[1]] = ("hatch", *op[2:])
        elif n == "PATTERN":
            self.slots[op[1]] = ("pat", op[2], op[3], op[4])

    def fresh_state(self):
        st = dict(DEFAULT_STATE)
        st["local_alpha"] = st["alpha"]
        st["object_opacity"] = 1.0
        st["m"] = IDENT
        st["hidden"] = False
        st["markers"] = (0, 0, 0)
        st["dashoff"] = 0
        st["clips"] = ()
        st["map"] = None
        st["rot3"] = (0, 0, 0)
        return st

    def _note(self, text):
        if text not in self.incomplete:
            self.incomplete.append(text)

    def _apply_object_morph(self, st, oid, val):
        rec = self.morphs.get(oid)
        if rec:
            kind, targets = rec
            value = val(11, 0)
            # Absolute targets after decode; wire deltas if the base was missing.
            st["morph_shape"] = (kind, targets, value)
        fill_targets = self.pmorphs.get(oid, {}).get(0)
        stroke_targets = self.pmorphs.get(oid, {}).get(1)
        if fill_targets:
            self._apply_paint_morph(st, "fill", fill_targets, val(17, 0), oid, 0)
        if stroke_targets:
            self._apply_paint_morph(st, "stroke", stroke_targets, val(18, 0), oid, 1)

    def _apply_paint_morph(self, st, key, targets, value, oid, channel):
        authored = st.get(key, 0)
        paints = [authored] + list(targets)
        i, j, u = morph.morph_index(targets, value)
        mixed = morph.interpolate_paint(self.slots, paints[i], paints[j], u)
        if mixed is None:
            self._note(morph.PAINT_NOTE)
            return
        if mixed[0] == "none":
            st[key] = 0
            return
        slot = 0x7000 + (oid & 0xFF) * 2 + channel
        self.slots[slot] = mixed
        st[key] = slot + 1

    def _morphed_ops_geom(self, st, ops_slice_base_kind_geom):
        kind, targets, value = st["morph_shape"]
        base_kind, base = ops_slice_base_kind_geom
        if base_kind != kind:
            self._note(morph.MISMATCH_NOTE)
            return None
        resolved = []
        for t in targets:
            if morph.topology_ok(kind, base, t):
                resolved.append(t)
            else:
                self._note(morph.MISMATCH_NOTE)
                return None
        return morph.interpolate_shape(kind, base, resolved, value)

    # ops -------------------------------------------------------------------
    def spend(self, amount=1):
        try:
            self.budget.fuel.charge(amount)
            return True
        except F.ReceiveWorkLimit:
            if self._render_active or self._journals or self.budget.depth:
                raise
            self._limit()
            return False

    def add_clip(self, st, segs, evenodd=False):
        clips = st["clips"]
        if len(clips) >= 128 or not self.spend(len(clips) + len(segs) + 1):
            # Never draw dependents outside a clip we could not admit.
            st["hidden"] = True
            self._limit()
            return False
        st["clips"] = (*clips, (tf_segs(st["m"], segs), evenodd))
        return True

    def draw_work(self, st, segments, copies=1):
        # The backend walks every active clip again on each path.
        clip_work = sum(len(segs) + 1 for segs, _ in st["clips"])
        return (not st["hidden"] and
                self.spend(copies * (segments + clip_work + len(st["dash"]) + 1)))

    def shape(self, st, segs, fill=True, stroke=True, evenodd=False, kind=None, open_=False):
        if st["hidden"] or self.over_budget() or not self.draw_work(st, len(segs)):
            return
        self.budget.cmds += 1
        m = st["m"]
        def stops(ref):
            slot = self.slots.get(ref - 1)
            return len(slot[-1]) if slot and slot[0] in ("lin", "rad") else 0
        if not self.spend((stops(st["fill"]) if fill else 0) +
                          (stops(st["stroke"]) if stroke else 0)):
            return
        fp = self.paint(st["fill"], m, st["alpha"], st) if fill else None
        sp = self.paint(st["stroke"], m, st["alpha"], st) if stroke else None
        if not fp and not sp:
            return
        self.be.clips = st["clips"]
        dsegs = tf_segs(m, segs)
        style = st.get("line_style")
        row = st.get("marker_row")
        ends = lstyle_markers.ends(*row, st["width"]/2) if row and open_ and sp else ()
        legacy = sp and open_ and not row and any(st["markers"][:2])
        if sp and style and style[0] in recipes.RECIPE_KINDS:
            if self.recipe_shape(st, segs, dsegs, fp, sp, evenodd, kind, *style, ends, legacy):
                return
            style = None
        if sp and style and self.styled_shape(st, segs, dsegs, fp, sp, evenodd, kind, *style,
                                              ends=ends, legacy=legacy):
            return
        if any(ends) and self.plain_marked_shape(st, segs, dsegs, fp, sp, evenodd, kind, ends):
            return
        self.be.draw(dsegs, fp, sp, st["width"] / 2 * mscale(m), st, evenodd,
                     kind=kind if (m == IDENT and not st["clips"] and not any(st["markers"][:2])) else None)
        if legacy:
            for spine in lstyle_kinds_a.outline(segs, kind, self.line_zoom(m)):
                if spine.length and not spine.closed:
                    self.markers(st, lstyle_markers.frames(spine), sp)

    def marker_paths(self, spine, ends, width, zoom, waves=None):
        paths = []
        for marker, frame in zip(ends, lstyle_markers.frames(spine, waves)):
            if marker:
                paths.extend(lstyle_markers.geometry(marker, frame, width, zoom))
        return paths

    def paint_markers(self, st, paths, paint):
        ink = dict(st, dash=(), capjoin=5, styled_path=True)
        for p in paths:
            segs = [("M", p.points[0]), *(("L", pt) for pt in p.points[1:])]
            if p.closed:
                segs.append(("Z",))
            if self.draw_work(ink, len(segs)):
                self.be.draw(tf_segs(st["m"], segs), paint if p.filled else None,
                             paint, p.width*mscale(st["m"]), ink, False)

    def line_zoom(self, m):
        # Largest singular value bounds the device-space error under shear.
        sx, sy = getattr(self.be, "sx", 1), getattr(self.be, "sy", 1)
        a, b, c, d = m[0]*sx, m[1]*sy, m[2]*sx, m[3]*sy
        return max(1., (math.hypot(a+d, b-c) + math.hypot(a-d, b+c)) / 2)

    def plain_marked_shape(self, st, segs, dsegs, fp, sp, evenodd, shape, ends):
        # Recipe and unknown-kind fallbacks keep their native cubic and dash.
        width, m = st["width"]/2, st["m"]
        zoom = self.line_zoom(m)
        paths, strokes = [], []
        # Native dashes on a closed sibling retain the authored travel direction.
        spines = (lstyle_kinds_a.outline(segs, shape, zoom) if shape else
                  linegeom.path_spines(segs, normalize=False))
        for spine in spines:
            if not spine.length:
                continue
            if not spine.closed:
                paths.extend(self.marker_paths(spine, ends, width, zoom))
                spine = lstyle_markers.trim_spine(spine, ends)
                if spine is None:
                    continue
            strokes.append(("M", spine.origin))
            strokes.extend(("C", *c[1:]) for c in spine.cubics)
            if spine.closed:
                strokes.append(("Z",))
        if not paths:
            return False
        if fp:
            self.be.draw(dsegs, fp, None, 0, st, evenodd)
        if strokes and self.draw_work(st, len(strokes)):
            self.be.draw(tf_segs(m, strokes), None, sp, width*mscale(m),
                         dict(st, precise_path=True), False)
        self.paint_markers(st, paths, sp)
        return True

    def recipe_shape(self, st, segs, dsegs, fp, sp, evenodd, shape, kind, fields, ends, legacy):
        from .libs import mismatch_notice
        m, width = st["m"], st["width"]/2
        zoom = self.line_zoom(m)
        ink = dict(st, dash=(), styled_path=True, min_stroke_width=0.)
        paths, markers, frames = [], [], []
        budget = replace(self.budget.line_budget)
        moving = self.t and (fields.get("motion") or st.get("line_track") is not None)
        key = (kind, id(fields) if fields else 0)
        try:
            rec = recipes.library().get(kind)
            if not isinstance(rec, dict) or rec.get("kind") != kind or rec.get("v") != 1:
                raise recipes.InvalidRecipe("entry missing or unsupported")
            if moving and key not in self.budget.moving_styles:
                budget.add_animation(styles=1)
            for spine in lstyle_kinds_a.outline(segs, shape, zoom):
                insets = (0., 0.)
                if spine.length and not spine.closed:
                    if any(ends):
                        markers.extend(self.marker_paths(spine, ends, width, zoom))
                        insets = tuple(end.inset if end else 0 for end in ends)
                    if legacy:
                        frames.append(lstyle_markers.frames(spine))
                paths.extend(recipes.draw_recipe(
                    spine, rec, fields, width, zoom, matrix=m, seconds=self.t, track=st.get("line_track"),
                    line=sp[1] if sp[0] == "solid" else (*self.color_of(st["stroke"])[:3], st["alpha"]),
                    authored=st.get("stroke_authored", False) or st["stroke"] != DEFAULT_STATE["stroke"],
                    palette=self.line_palette, budget=budget, charge=self.spend, insets=insets))
        except (recipes.InvalidRecipe, lstyle.StyleLimit) as exc:
            msg = (mismatch_notice(17, 1, extra=f"Recipe {kind} unavailable. Using plain stroke.")
                   if isinstance(exc, recipes.InvalidRecipe) else str(exc))
            if msg not in self.warnings:
                self.warnings.append(msg)
            return False
        self.budget.line_budget = budget
        if moving:
            self.budget.moving_styles.add(key)
        if fp:
            self.be.draw(dsegs, fp, None, 0, ink, evenodd)
        for path, fill, stroke, w, cap in paths:
            if self.draw_work(ink, len(path)):
                self.be.draw(path, fill, stroke, w, dict(ink, capjoin=cap), False)
        self.paint_markers(st, markers, sp)
        for frame in frames:
            self.markers(st, frame, sp)
        return True

    def styled_shape(self, st, segs, dsegs, fp, sp, evenodd, shape, kind, fields, *, ends=(), legacy=False):
        """Expand in local units, then apply the same transform as the fill."""
        m = st["m"]
        width = st["width"] / 2
        sc = mscale(m)
        zoom = self.line_zoom(m)
        ink = dict(st, dash=(), capjoin=fields.get("capjoin", st["capjoin"]), styled_path=True)
        if kind in lstyle_kinds_b.SIZE_WIDTH_KINDS:
            # Material highlights and stripes can be finer than one WIDTH step.
            ink["min_stroke_width"] = 0.
        tones = [self.paint(ref, m, st["alpha"], st) for ref in fields.get("tones", ())]
        def rgba(ref):
            col = self.color_of(ref)
            return (*col[:3], round(col[3] * st["alpha"]/255))

        stops = [(offset, rgba(ref)) for offset, ref in fields.get("pathgrad", ())]
        profile = fields.get("profile", ())
        gl = fields.get("glow", (0,))
        glow_ink = rgba(gl[1]) if len(gl) > 1 else (*self.color_of(st["stroke"])[:3], st["alpha"]*80//255)

        mode = lstyle_colour.mode(kind, fields)
        authored = st.get("stroke_authored", False) or st["stroke"] != DEFAULT_STATE["stroke"]

        def piece_paint(piece, length):
            paint = linegeom.tone(tones, piece.index, sp, piece.gap)
            if not paint:
                return None

            def layer(col):
                if mode and piece.colour is not None:
                    col = lstyle_colour.paint_rgba(piece.colour, col, kind, mode,
                                                   self.line_palette, authored or bool(stops or tones))
                return (*col[:3], round(col[3]*piece.opacity))

            if stops:
                layer_stops = [(offset, layer(col)) for offset, col in stops]
                first = linegeom.pathgrad(layer_stops, piece.start, length, ())
                last = linegeom.pathgrad(layer_stops, piece.end, length, ())
                if first != last and piece.points[0] != piece.points[-1]:
                    a, b = piece.points[0], piece.points[-1]
                    if piece.filled and piece.start != piece.end:
                        # A filled band runs out along one rail and back along
                        # the other, so its ends both sit at the interval start.
                        a, b = spine.point(piece.start), spine.point(piece.end)
                    return ("lin", apply(m, a), apply(m, b),
                            [(0., first), (1., last)])
                return ("solid", first)
            if (mode and piece.colour is not None) or piece.opacity != 1:
                if paint[0] == "solid":
                    return ("solid", layer(paint[1]))
                ref = linegeom.tone(fields.get("tones", ()), piece.index, st["stroke"], piece.gap)
                return self.paint(ref, m, st["alpha"], st, colour=layer)
            return paint

        def path(points, closed):
            if not points:
                return []
            segs = [("M", apply(m, points[0]))]
            segs.extend(("L", apply(m, p)) for p in points[1:])
            if closed:
                segs.append(("Z",))
            return segs

        # Stage across all subpaths. A limit on the last subpath must not
        # leave the first one painted on top of the fallback.
        try:
            glow = linegeom.glow(0, gl[0], glow_ink, glow_ink)
            passes = [[] for _ in range(len(glow)+1)]
            budget = replace(self.budget.line_budget)
            new_style = None
            if self.t and (fields.get("motion") or st.get("line_track") is not None):
                key = (kind, id(fields) if fields else 0)
                if key not in self.budget.moving_styles:
                    budget.add_animation(styles=1)
                    new_style = key
            markers, legacy_frames = [], []
            for spine in lstyle_kinds_a.outline(segs, shape, zoom):
                marked = any(ends) and spine.length and not spine.closed
                wave = kind in lstyle_kinds_a.WAVES or kind in (93, 103)
                fixed_heads = kind in (61, 62, 64)
                if marked and not wave:
                    markers.extend(self.marker_paths(spine, ends, width, zoom))
                    if not fixed_heads and lstyle_markers.covered(spine, ends):
                        continue
                spine = lstyle_kinds_a.travel(spine, fields)
                pieces = _KIND_GEOMETRY[kind](kind, spine, fields, width, zoom, seconds=self.t,
                                              track=st.get("line_track"), dashoff=st.get("dashoff", 0),
                                              budget=budget, charge=self.spend)
                if legacy and spine.length and not spine.closed:
                    legacy_frames.append(lstyle_markers.frames(spine, pieces if wave else None))
                if marked and wave:
                    markers.extend(self.marker_paths(spine, ends, width, zoom, pieces))
                    pieces = lstyle_markers.trim_waves(pieces, ends)
                elif marked and fixed_heads:
                    pieces = lstyle_markers.trim_drafting(spine, pieces, ends, zoom)
                elif marked:
                    pieces = lstyle_markers.trim_pieces(spine, pieces, ends)
                for paint_chain in lstyle_kinds_a.paint_chains(pieces):
                    paints = [piece_paint(p, spine.length) for p in paint_chain]
                    if not any(paints):
                        continue
                    widths = [(p.width, p.width) for p in paint_chain]
                    if profile and kind not in lstyle_kinds_b.SIZE_WIDTH_KINDS:
                        widths = [tuple(linegeom.width_profile(profile, s, spine.length, width)
                                        * p.width/max(.5, width) for s in (p.start, p.end)) for p in paint_chain]
                    if len(paint_chain) > 1:
                        # Joined boundaries keep a paint stop from creating
                        # two end caps, even on a wide translucent understroke.
                        for j, (extra, col) in enumerate(glow):
                            polygons = lstyle_kinds_a.stroke_sections(paint_chain, widths, extra, ink["capjoin"], zoom)
                            combined = [seg for polygon in polygons for seg in path(polygon, True)]
                            passes[j].append((combined, ("solid", col), None, 0))
                        polygons = lstyle_kinds_a.stroke_sections(paint_chain, widths, 0, ink["capjoin"], zoom)
                        combined = [seg for polygon in polygons for seg in path(polygon, True)]
                        paint = paints[0]
                        if any(p != paint for p in paints[1:]):
                            # Shade the antialiased silhouette once. The colour
                            # bands meet without antialiasing internal edges.
                            bands = lstyle_kinds_a.stroke_sections(paint_chain, widths, 4/zoom, ink["capjoin"], zoom)
                            paint = ("sections", [(path(poly, True), p) for poly, p in zip(bands, paints)])
                            self.spend(sum(len(seg) for seg, _ in paint[1]))
                        passes[-1].append((combined, paint, None, 0))
                        continue
                    piece = paint_chain[0]
                    seg = path(piece.points, piece.closed)
                    paint = paints[0]
                    w = sum(widths[0])/2
                    square_dot = (not piece.filled and piece.start == piece.end
                                  and ink["capjoin"] & 3 == 2 and len(piece.points) >= 2
                                  and all(q == piece.points[0] for q in piece.points))
                    if square_dot:
                        # Cairo strokes no zero-length segment with square caps, so
                        # fill the square the two caps would cover.
                        (x, y), (_, _, tx, ty) = piece.points[0], spine.at(piece.start)
                        def square(half):
                            return path([(x + (tx-ty)*half, y + (ty+tx)*half),
                                         (x + (tx+ty)*half, y + (ty-tx)*half),
                                         (x - (tx-ty)*half, y - (ty+tx)*half),
                                         (x - (tx+ty)*half, y - (ty-tx)*half)], True)
                        for j, (extra, col) in enumerate(glow):
                            passes[j].append((square((w+extra)/2), ("solid", col), None, 0))
                        passes[-1].append((square(w/2), paint, None, 0))
                        continue
                    for j, (extra, col) in enumerate(glow):
                        passes[j].append((seg, None, ("solid", col), ((0 if piece.filled else w)+extra)*sc))
                    passes[-1].append((seg, paint if piece.filled else None,
                                       None if piece.filled else paint, w*sc))
        except lstyle.StyleLimit as exc:
            if str(exc) not in self.warnings:
                self.warnings.append(str(exc))
            return False
        self.budget.line_budget = budget
        if new_style is not None:
            self.budget.moving_styles.add(new_style)
        if fp:
            self.be.draw(dsegs, fp, None, 0, ink, evenodd)
        for layer in passes:
            for seg, fill, stroke, line_width in layer:
                if self.draw_work(ink, len(seg)):
                    self.be.draw(seg, fill, stroke, line_width, ink, False)
        self.paint_markers(st, markers, sp)
        for frames in legacy_frames:
            self.markers(st, frames, sp)
        return True

    def markers(self, st, frames, sp):
        """The standalone MARKERS op keeps its original glyph sizes and silhouettes."""
        ms, me, size = st["markers"]
        m = st["m"]
        sc = mscale(m)
        size *= sc
        mst = dict(st, dash=(), capjoin=5)
        for style, (tip, inward) in zip((ms, me), frames):
            if not 1 <= style <= 5:
                continue
            if not self.draw_work(mst, 6):
                return
            tip = apply(m, tip)
            dx = -(m[0]*inward[0] + m[2]*inward[1])
            dy = -(m[1]*inward[0] + m[3]*inward[1])
            L = math.hypot(dx, dy) or 1
            ux, uy = dx / L, dy / L
            px, py = -uy, ux
            if style in (1, 2):
                a = (tip[0] - ux * size + px * size * .45, tip[1] - uy * size + py * size * .45)
                b = (tip[0] - ux * size - px * size * .45, tip[1] - uy * size - py * size * .45)
                self.be.draw([("M", tip), ("L", a), ("L", b), ("Z",)] if style == 1 else
                             [("M", a), ("L", tip), ("L", b)],
                             sp if style == 1 else None, sp, st["width"] / 2 * sc, mst, False)
            elif style == 3:
                self.be.draw(ellipse_segs(tip[0], tip[1], size / 3, size / 3), sp, None, 1, mst, False)
            elif style == 4:
                self.be.draw([("M", (tip[0] + px * size / 2, tip[1] + py * size / 2)),
                              ("L", (tip[0] - px * size / 2, tip[1] - py * size / 2))], None, sp,
                             st["width"] / 2 * sc, mst, False)
            elif style == 5:
                h = size / 2
                self.be.draw([("M", tip), ("L", (tip[0] - ux * h + px * h / 2, tip[1] - uy * h + py * h / 2)),
                              ("L", (tip[0] - 2 * ux * h, tip[1] - 2 * uy * h)),
                              ("L", (tip[0] - ux * h - px * h / 2, tip[1] - uy * h - py * h / 2)), ("Z",)],
                             sp, None, 1, mst, False)

    def text(self, st, x, y, s, width_mul=1.0, talign=None, size=None):
        if st["hidden"] or not s or self.over_budget() or not self.draw_work(st, len(s) * 8):
            return
        self.budget.cmds += 1
        size = size or st["tsize"]
        ta = st["talign"] if talign is None else talign
        fid = st["font"]
        if outline.is_outline_id(fid):
            face = outline.resolve(fid)
            if face is None:
                note = outline.fallback_notice(fid)
                if note and note not in self.warnings:
                    self.warnings.append(note)
                fid = outline.hershey_fallback_id(fid)
                st = dict(st)
                st["font"] = fid
            else:
                self._outline_text(st, face, x, y, s, ta, size)
                return
        glyphs = hershey.font(fid if isinstance(fid, int) and fid < len(F.FONTS) else 0).all_glyphs
        if any(ch not in glyphs for ch in s) and hasattr(self.be, "utext"):
            # Unicode fallback: characters outside the Hershey set use any receiver font
            sp = self.paint(st["tcolor"], st["m"], st["alpha"], st)
            self.be.clips = st["clips"]
            if self.be.utext(s, x, y, size, ta, sp, st["m"]) is False:
                note = "Text with an invalid drawing transform is not drawn."
                if note not in self.incomplete:
                    self.incomplete.append(note)
            return
        textlayout.charge_strokes(st["font"], s, self.budget.fuel.charge)
        self.be.clips = st["clips"]
        lines, w = hershey.place(st["font"], s, x, y, size, ta)
        m = st["m"]
        sp = self.paint(st["tcolor"], m, st["alpha"], st)
        segs = []
        for ln in lines:
            segs.append(("M", ln[0]))
            if len(ln) == 1:
                segs.append(("L", ln[0]))
            for p in ln[1:]:
                segs.append(("L", p))
        tstate = dict(st)
        tstate["capjoin"] = 1 | (1 << 2)   # round caps/joins for strokes fonts
        tstate["dash"] = ()
        wpx = max(st["width"] / 2, 0.5) * width_mul * mscale(m)
        self.be.text(tf_segs(m, segs), sp, wpx, tstate,
                     info=(s, x, y, size, ta, st["font"], w) if m == IDENT else None,
                     m=m)

    def _outline_text(self, st, face, x, y, s, ta, size):
        outline.charge_work(face.fid, s, self.budget.fuel.charge)
        segs, _w, hershey_chars, utext_chars = outline.layout_run(face, s, x, y, size, ta)
        m = st["m"]
        sp = self.paint(st["tcolor"], m, st["alpha"], st)
        self.be.clips = st["clips"]
        if segs:
            # Filled outlines; WIDTH does not fake bold (the Bold face does).
            self.be.draw(tf_segs(m, segs), sp, None, 0, st, False)
        for ch, gx, gy in hershey_chars:
            self._hershey_char(st, ch, gx, gy, size)
        if utext_chars and hasattr(self.be, "utext"):
            # Last resort for a code point in neither table: any receiver font,
            # same cap height, as already specified for Hershey-missing Unicode.
            for ch, gx, gy in utext_chars:
                if self.be.utext(ch, gx, gy, size, 0, sp, m) is False:
                    note = "Text with an invalid drawing transform is not drawn."
                    if note not in self.incomplete:
                        self.incomplete.append(note)
                    break

    def _hershey_char(self, st, ch, x, y, size):
        textlayout.charge_strokes(0, ch, self.budget.fuel.charge)
        lines, _w = hershey.place(0, ch, x, y, size, 0)
        m = st["m"]
        sp = self.paint(st["tcolor"], m, st["alpha"], st)
        segs = []
        for ln in lines:
            segs.append(("M", ln[0]))
            if len(ln) == 1:
                segs.append(("L", ln[0]))
            for p in ln[1:]:
                segs.append(("L", p))
        tstate = dict(st)
        tstate["capjoin"] = 1 | (1 << 2)
        tstate["dash"] = ()
        wpx = max(st["width"] / 2, 0.5) * mscale(m)
        self.be.text(tf_segs(m, segs), sp, wpx, tstate, info=None, m=m)

    def over_budget(self):
        """True once the render has drawn MAX_CMDS shapes; the caller stops drawing (SPEC 21)."""
        if self.budget.cmds >= MAX_CMDS:
            self._limit()
            return True
        return False

    def _limit(self):
        if LIMIT_NOTE not in self.incomplete:
            self.incomplete.append(LIMIT_NOTE)

    def exec_ops(self, ops, st, fields=None):
        b = self.budget
        if b.depth >= MAX_CALL_DEPTH:
            self._limit()
            return
        stand_alone = b.depth == 0 and not self._render_active and not self._journals
        b.depth += 1
        try:
            self._exec_ops(ops, st, fields)
        except F.ReceiveWorkLimit:
            if not stand_alone:
                raise
            self._limit()
        finally:
            b.depth -= 1

    def _exec_ops(self, ops, st, fields=None):
        path = None
        cp = (0, 0)
        stack = []
        b = self.budget
        _lb_saved = getattr(self, "_lbox_group", None)
        self._lbox_group = None          # a SYMDEF/PATTERN/REPEAT body or a new chunk starts with LBOX off
        if st.get("lbox") is not None:
            st = dict(st)
            st["lbox"] = None
        for _lb_i, op in enumerate(ops):
            b.steps += 1
            if b.steps > MAX_STEPS or not self.spend():
                self._limit()
                break
            n = "object"
            prior, prior_cp, prior_path = st, cp, path
            stack_len, stack_top = len(stack), stack[-1] if stack else None
            labels = st.get("maplabels")
            label_rows = labels[1] if labels else None
            label_len = len(label_rows) if label_rows is not None else 0
            path_mark = None
            if path is not None:
                path_mark = (len(path.segs), path.segs[-1] if path.segs else None,
                             path.cp, path.start, path.last_c, path.last_q)

            def restore():
                if len(stack) < stack_len:
                    stack.append(stack_top)
                else:
                    del stack[stack_len:]
                if label_rows is not None:
                    del label_rows[label_len:]
                if path_mark is not None:
                    length, last, prior_path.cp, prior_path.start, prior_path.last_c, prior_path.last_q = path_mark
                    if length:
                        prior_path.segs[length - 1:] = [last]
                    else:
                        prior_path.segs.clear()
                return prior, prior_cp, prior_path

            try:
                n = op[0]
                a = op[1:]
                # State-only ops never allocate a Cairo group. Drawing ops
                # stage their output, including nested USE and REPEAT.
                paint = n not in _STATE_OPS and not (n.startswith("P_") and n != "P_END")
                b.fuel.charge(len(st) + 1)
                st = dict(st)
                if self._lbox_on:
                    from . import lbox as _lb
                    st = _lb.before_op(self, ops, _lb_i, st, fields)
                if "mapopt" in st and st["mapopt"] is not None:
                    b.fuel.charge(len(st["mapopt"]))
                    st["mapopt"] = dict(st["mapopt"])
                with self._object_transaction(paint=paint and bool(self.w)):
                    if n == "SSTYLE":
                        self.define_style(op)
                    elif n == "LSTYLE":
                        plain, dash = lstyle.resolve(a[0], self.style_rows)
                        row = lstyle.row_number(a[0])
                        fields_used = self.style_rows.get(row, {}) if row is not None else {}
                        selected = fields_used.get("kind", 0) if row is not None else a[0]
                        st.pop("marker_row", None)
                        if "markers" in fields_used and not ({"unknown_mask", "unknown_pmask"} & fields_used.keys()):
                            st["marker_row"] = (selected, fields_used)
                        st.pop("line_style", None)
                        if a[0] and not plain and (selected in _KIND_GEOMETRY or selected in recipes.RECIPE_KINDS):
                            st["line_style"] = (selected, fields_used)
                        st["dash"] = st.pop("dash_before_style", st["dash"])
                        if a[0]:
                            st["dash_before_style"] = st["dash"]
                            st["dash"] = dash
                    elif n == "MARKERS":
                        st.pop("marker_row", None)
                        st["markers"] = a
                    elif n == "DASHOFF":
                        st["dashoff"] = a[0]
                    elif n in ("FILL", "STROKE", "WIDTH", "FONT", "TSIZE", "TALIGN", "TCOLOR",
                             "CAPJOIN", "DASH", "SHIFT"):
                        key = {"TSIZE": "tsize", "TALIGN": "talign", "TCOLOR": "tcolor",
                               "CAPJOIN": "capjoin"}.get(n, n.lower())
                        st[key] = a[0]
                        if n == "STROKE":
                            st["stroke_authored"] = True
                        if n == "WIDTH" and "stroke_width_track" in st:
                            st["width"] = st["stroke_width_track"]
                        if n in ("FILL", "STROKE") and st.get("anim_oid") is not None:
                            self._apply_object_morph(st, st["anim_oid"], st["anim_val"])
                        if n == "DASH":
                            st.pop("dash_before_style", None)
                            if "line_style" in st:
                                selected, row_fields = st["line_style"]
                                st["line_style"] = (selected, dict(row_fields, dash=a[0]))
                    elif n == "ALPHA":
                        st["local_alpha"] = a[0]
                        st["alpha"] = int(a[0] * st["object_opacity"])
                    elif n == "PFX":
                        st["pfx"] = self.update_pfx(st.get("pfx", self.canvas_pfx), op)
                    elif n in ("COLOR", "COLORA", "LINGRAD", "RADGRAD", "CONIC", "HATCH", "PATTERN", "TEXTURE"):
                        self.palette_op(op)
                    elif n == "MOVE":
                        cp = a[0]
                    elif n == "LINE":
                        geom = None
                        if st.get("morph_shape") and st["morph_shape"][0] == morph.KIND_LINE:
                            geom = self._morphed_ops_geom(st, (morph.KIND_LINE, (cp[0], cp[1], a[0][0], a[0][1])))
                        if geom:
                            cp = (geom[0], geom[1])
                            self.shape(st, [("M", cp), ("L", (geom[2], geom[3]))], fill=False,
                                       kind=("line", cp, (geom[2], geom[3])), open_=True)
                            cp = (geom[2], geom[3])
                        else:
                            self.shape(st, [("M", cp), ("L", a[0])], fill=False,
                                       kind=("line", cp, a[0]), open_=True)
                            cp = a[0]
                    elif n in ("POLYLINE", "POLYGON"):
                        kind_id = morph.KIND_POLYGON if n == "POLYGON" else morph.KIND_POLYLINE
                        pts = [cp] + list(a[0])
                        if st.get("morph_shape") and st["morph_shape"][0] == kind_id:
                            geom = self._morphed_ops_geom(st, (kind_id, pts))
                            if geom:
                                pts = list(geom)
                        segs = [("M", pts[0])] + [("L", p) for p in pts[1:]]
                        if n == "POLYGON":
                            segs.append(("Z",))
                            self.shape(st, segs, kind=("polygon", pts))
                        else:
                            self.shape(st, segs, fill=False, kind=("polyline", pts), open_=True)
                        cp = pts[-1]
                    elif n in ("RECT", "RRECT"):
                        (x, y), w, h = a[0], a[1], a[2]
                        r = a[3] if n == "RRECT" else 0
                        kind_id = morph.KIND_RRECT if n == "RRECT" else morph.KIND_RECT
                        if st.get("morph_shape") and st["morph_shape"][0] != kind_id:
                            self._note(morph.MISMATCH_NOTE)
                        elif st.get("morph_shape") and st["morph_shape"][0] == kind_id:
                            base = (x, y, w, h, r) if n == "RRECT" else (x, y, w, h)
                            geom = self._morphed_ops_geom(st, (kind_id, base))
                            if geom:
                                x, y, w, h = geom[:4]
                                r = geom[4] if n == "RRECT" else 0
                        self.shape(st, rrect_segs(x, y, w, h, r), kind=("rect", x, y, w, h, r))
                        cp = (x, y)
                    elif n == "CIRCLE":
                        (x, y), r = a
                        if st.get("morph_shape") and st["morph_shape"][0] == morph.KIND_CIRCLE:
                            geom = self._morphed_ops_geom(st, (morph.KIND_CIRCLE, (x, y, r)))
                            if geom:
                                x, y, r = geom
                        self.shape(st, ellipse_segs(x, y, r, r), kind=("circle", x, y, r))
                        cp = (x, y)
                    elif n == "ELLIPSE":
                        (x, y), rx, ry = a
                        if st.get("morph_shape") and st["morph_shape"][0] == morph.KIND_ELLIPSE:
                            geom = self._morphed_ops_geom(st, (morph.KIND_ELLIPSE, (x, y, rx, ry)))
                            if geom:
                                x, y, rx, ry = geom
                        self.shape(st, ellipse_segs(x, y, rx, ry), kind=("ellipse", x, y, rx, ry))
                        cp = (x, y)
                    elif n in ("ARC", "PIE"):
                        (x, y), r, s0, sw = a
                        kind_id = morph.KIND_ARC if n == "ARC" else morph.KIND_PIE
                        if st.get("morph_shape") and st["morph_shape"][0] == kind_id:
                            geom = self._morphed_ops_geom(st, (kind_id, (x, y, r, s0, sw)))
                            if geom:
                                x, y, r, s0, sw = geom
                        a0, a1 = s0 / 1024 * 2 * math.pi, (s0 + sw) / 1024 * 2 * math.pi
                        count = arc_subdivisions(a0, a1)
                        cp = (x, y)
                        if not st["hidden"] and self.spend(count + (1 if n == "ARC" else 3)):
                            if n == "ARC":
                                self.shape(st, arc_segs(x, y, r, a0, a1, segments=count), fill=False, open_=True,
                                           kind=("arc", x, y, r, s0/1024, sw/1024))
                            else:
                                segs = [("M", (x, y))] + arc_segs(x, y, r, a0, a1, move=False, segments=count) + [("Z",)]
                                self.shape(st, segs, kind=("pie", x, y, r, s0/1024, sw/1024))
                    elif n.startswith("P_"):
                        if n == "P_END":
                            if st.get("morph_shape") and st["morph_shape"][0] == morph.KIND_PATH and path:
                                base = getattr(path, "_morph_cmds", None)
                                if base:
                                    geom = self._morphed_ops_geom(st, (morph.KIND_PATH, base))
                                    if geom:
                                        path = PathState(path.start)
                                        for cmd in geom:
                                            path.op(cmd[0], cmd[1] if len(cmd) > 1 else None)
                            if path:
                                fl = a[0]
                                self.shape(st, path.segs, fill=bool(fl & 1), stroke=bool(fl & 2),
                                           evenodd=bool(fl & 4), open_=True)
                                cp = path.cp
                            path = None
                        else:
                            if path is None:
                                path = PathState(cp)
                                path._morph_cmds = []
                            path.op(n, a[0] if a else None)
                            if hasattr(path, "_morph_cmds"):
                                path._morph_cmds.append(morph._norm_path_op((n, *(a if a else ()))))
                            cp = path.cp
                            if n in ("P_CATMULL_CL", "P_BSPLINE_CL"):
                                pass
                    elif n == "CLIP":
                        if path:
                            self.add_clip(st, path.segs, bool(a[0] & 1))
                            cp = path.cp
                        path = None
                    elif n == "CLIPRECT":
                        (x, y), w, h = a
                        self.add_clip(st, rrect_segs(x, y, w, h, 0))
                        cp = a[0]
                    elif n == "TEXTPATH":
                        if path:
                            self.text_on_path(st, path.segs, *a)
                            cp = path.cp
                        path = None
                    elif n == "QR":
                        self.qr(st, *a)
                        cp = a[0]
                    elif n == "CHART":
                        self.chart(st, *a)
                        cp = a[0]
                    elif n == "MAPVIEW":
                        self.mapview(st, *a)
                        cp = a[0]
                    elif n in ("GEOPATH", "GEOMARK", "GROUNDTRACK"):
                        if st["map"]:
                            getattr(self, n.lower())(st, *a)
                    elif n == "REPEAT":
                        cnt, dx, dy, dr, body = a
                        cnt = min(cnt, MAX_REPEAT)
                        # Price the whole expansion first; one that cannot fit in what is left of
                        # the step budget is refused now instead of being run until it gives out.
                        left = MAX_STEPS - b.steps
                        if cnt * (_repeat_cost(body, left, b.depth + 1) + 1) > left:
                            self._limit()
                            cnt = 0
                        for i in range(cnt):
                            # Once MAX_CMDS shapes are drawn nothing more is drawn, so stop turning.
                            if self.over_budget() or b.steps > MAX_STEPS or not self.spend():
                                break
                            sub = dict(st)
                            t_ = dr * i / 1024 * 2 * math.pi
                            c_, s_ = math.cos(t_), math.sin(t_)
                            concat_state(sub, (c_, s_, -s_, c_, dx * i, dy * i), angle=dr*i, parent=st)
                            self.exec_ops(body, sub, fields)
                    elif n.startswith("M3_"):
                        if n == "M3_DRAW":
                            self.draw3d(st, *a)
                        else:
                            if n in ("M3_LATHE", "M3_EXTRUDE", "M3_MESH", "M3_WIRE"):
                                self._record_change(self.scene.meshes, a[0])
                            elif n in ("M3_PLACE", "M3_REPEAT"):
                                self._record_change(self.scene.groups, a[0], appended=True)
                            self.scene.op(n, a, charge=b.fuel.charge)
                    elif n == "LINK":
                        (x, y), w, h, act, target = a
                        p0, p1 = apply(st["m"], (x, y)), apply(st["m"], (x + w, y + h))
                        self.links.append((p0, p1, act, target))
                        cp = a[0]
                    elif n == "IMAGE":
                        if not st["hidden"]:
                            self.image(st, *a)
                        cp = a[0]
                    elif n == "XOPM":
                        self.incomplete.append(f"ext op {a[0]}")
                    elif n == "XOP":
                        from . import dims as _dims
                        if a[0] == _dims.EXT_ID and not self.unsupported & _dims.CAP_DIMS:
                            try:
                                _dims.render(self, st, a[1])
                            except F.ReceiveWorkLimit:
                                raise
                            except (F.DecodeTextLimit, F.DecodeTextArithmetic) as exc:
                                self.warnings.append(str(exc))
                    elif n in _MAP_OPS:
                        from .mapdraw import exec_op as _map_op
                        _map_op(self, st, n, a)
                    elif n == "SCHEM":
                        from .schematic import render_op as _schem_op
                        _schem_op(self, st, a[0])
                    elif n == "TEXT":
                        if self._lbox_on:
                            from . import lbox as _lb
                            _b, _g = _lb.active_box(self, ops, _lb_i, st)
                            if _b is not None:
                                _lb.draw_for_text(self, st, *a[0], a[1], _b, _g)
                                st = _lb.text_state(self, st, _b)
                        self.text(st, *a[0], a[1])
                        cp = a[0]
                    elif n == "FIELD":
                        if fields is None:
                            if FORM_FIELD_SCOPE_NOTE not in self.incomplete:
                                self.incomplete.append(FORM_FIELD_SCOPE_NOTE)
                        elif a[1] < len(fields):
                            if self._lbox_on:
                                from . import lbox as _lb
                                _b, _g = _lb.active_box(self, ops, _lb_i, st)
                                if _b is not None:
                                    _lb.draw_for_text(self, st, *a[0], fields[a[1]], _b, _g)
                                    st = _lb.text_state(self, st, _b)
                            self.text(st, *a[0], fields[a[1]])
                        cp = a[0]
                    elif n == "TABLE":
                        self.table(st, a[0], *a[1], fields)
                        cp = a[0]
                    elif n == "PUSH":
                        stack.append((dict(st), cp))
                    elif n == "POP":
                        if stack:           # a POP with nothing pushed (damaged stream) is ignored
                            st, cp = stack.pop()
                    elif n == "TRANSLATE":
                        concat_state(st, (1, 0, 0, 1, a[0], a[1]))
                    elif n == "SCALE":
                        concat_state(st, (a[0] / 256, 0, 0, a[1] / 256, 0, 0))
                    elif n == "ROTATE":
                        t = a[0] / 1024 * 2 * math.pi
                        c, s = math.cos(t), math.sin(t)
                        concat_state(st, (c, s, -s, c, 0, 0), angle=a[0])
                    elif n == "MATRIX":
                        concat_state(st, (a[0] / 1024, a[1] / 1024, a[2] / 1024, a[3] / 1024,
                                                a[4], a[5]))
                    elif n == "USE":
                        sid, (x, y), sc = a
                        body = self.symbols.get(sid)
                        if body is not None:
                            sub = dict(st)
                            concat_state(sub, (sc / 16, 0, 0, sc / 16, x, y), parent=st)
                            self.exec_ops(body, sub, fields)
                        else:
                            self.missing_symbol(st, x, y, sc, sid)
                        cp = (x, y)
                    elif n == "OBJ":
                        st.pop("dim_view", None)
                        oid, (px, py) = a
                        tr = self.tracks.get(oid, {})
                        tick = self.t * 100
                        b.fuel.charge(sum(len(keys) for _, keys in tr.values()))

                        def val(p, d):
                            if p in tr:
                                return _interp(tr[p][1], tick, tr[p][0])
                            return d
                        st["line_track"] = val(9, None)
                        tx, ty = val(0, 0), val(1, 0)
                        turn = val(2, 0)
                        rot = turn / 1024 * 2 * math.pi
                        sc = val(3, 256) / 256
                        sx = sc * (val(12, 256) / 256)
                        sy = sc * (val(13, 256) / 256)
                        skew_x = val(14, 0) / 1024 * 2 * math.pi
                        skew_y = val(15, 0) / 1024 * 2 * math.pi
                        op_ = val(4, 255)
                        vis = val(5, 1)
                        if 16 in tr:
                            st["width"] = max(0, val(16, st["width"]))
                            st["stroke_width_track"] = st["width"]
                        st["anim_oid"] = oid
                        st["anim_val"] = val
                        self._apply_object_morph(st, oid, val)
                        st["rot3"] = tuple(st["rot3"][i] + val(6 + i, 0) for i in range(3))
                        c, s = math.cos(rot), math.sin(rot)
                        m = st["m"]
                        m = mul(m, (1, 0, 0, 1, px + tx, py + ty))
                        m = mul(m, (c, s, -s, c, 0, 0))
                        if skew_x or skew_y:
                            m = mul(m, (1, math.tan(skew_y), math.tan(skew_x), 1, 0, 0))
                        m = mul(m, (sx, 0, 0, sy, 0, 0))
                        m = mul(m, (1, 0, 0, 1, -px, -py))
                        if "paint_matrix" in st or rot or sx != sy or skew_x or skew_y:
                            pm = mul(st.get("paint_matrix", st["m"]), (1, 0, 0, 1, px + tx, py + ty))
                            ps, pc = paintfx.sincos(round(turn))
                            pm = mul(pm, (pc/32768, ps/32768, -ps/32768, pc/32768, 0, 0))
                            if skew_x or skew_y:
                                pm = mul(pm, (1, math.tan(skew_y), math.tan(skew_x), 1, 0, 0))
                            pm = mul(pm, (sx, 0, 0, sy, 0, 0))
                            st["paint_matrix"] = mul(pm, (1, 0, 0, 1, -px, -py))
                        st["m"] = m
                        st["object_opacity"] *= max(0, min(255, op_)) / 255
                        st["alpha"] = int(st["local_alpha"] * st["object_opacity"])
                        if vis < 0.5:
                            st["hidden"] = True
                        cp = (px, py)
                    elif n == "OBJ_END":
                        st.pop("line_track", None)
                        st.pop("dim_view", None)
                        st.pop("morph_shape", None)
                        st.pop("anim_oid", None)
                        st.pop("anim_val", None)
                        st.pop("stroke_width_track", None)
                    elif n in ("NOP", "END", "SYMDEF", "TIMELINE", "TRACK", "MORPH", "PMORPH"):
                        if n == "SYMDEF":
                            self._record_change(self.symbols, a[0])
                            self.symbols[a[0]] = a[1]
                prior.clear()
                prior.update(st)
                st = prior
            except F.ReceiveWorkLimit:
                st, cp, path = restore()
                raise
            except MemoryError:
                st, cp, path = restore()
                raise
            except Exception as error:
                st, cp, path = restore()
                self._handle_object_error(n, error)
        self._lbox_group = _lb_saved
        return st

    # ------------------------------------------------------------ text on path
    def text_on_path(self, st, segs, align, offset, s):
        if st["hidden"] or not s or not self.spend(len(segs) * 24):
            return
        pts = [p for ln in flatten_segs(segs, 24) for p in ln]
        if len(pts) < 2 or not self.draw_work(st, len(s) * (len(pts) + 8)):
            return
        cum = [0.0]
        for p, q in zip(pts, pts[1:]):
            cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        Ltot = cum[-1]
        fid = st["font"]
        face = outline.resolve(fid) if outline.is_outline_id(fid) else None
        if outline.is_outline_id(fid) and face is None:
            note = outline.fallback_notice(fid)
            if note and note not in self.warnings:
                self.warnings.append(note)
            fid = outline.hershey_fallback_id(fid)
        if face is not None:
            outline.charge_work(face.fid, s, self.budget.fuel.charge)
            widths = [face.advance_width(ch, st["tsize"]) for ch in s]
            k = face.scale(st["tsize"])
        else:
            k = st["tsize"] / hershey.CAP
            textlayout.charge_strokes(fid, s, self.budget.fuel.charge)
            widths = [hershey.advance_width(fid, ch, st["tsize"]) for ch in s]
        W = sum(widths)
        s0 = offset + (0 if align == 0 else (Ltot - W) / 2 if align == 1 else Ltot - W)

        def at(d):
            if d < 0 or d > Ltot:                      # extrapolate along the end tangents
                p, q = (pts[0], pts[1]) if d < 0 else (pts[-2], pts[-1])
                ang = math.atan2(q[1] - p[1], q[0] - p[0])
                base, e = (pts[0], d) if d < 0 else (pts[-1], d - Ltot)
                return (base[0] + e * math.cos(ang), base[1] + e * math.sin(ang)), ang
            for i in range(1, len(cum)):
                if cum[i] >= d:
                    p, q = pts[i - 1], pts[i]
                    seg = cum[i] - cum[i - 1] or 1
                    u = (d - cum[i - 1]) / seg
                    return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u), math.atan2(q[1] - p[1], q[0] - p[0])
            return pts[-1], 0.0
        out = []
        pos = s0
        fill_segs = []
        for ch, wch in zip(s, widths):
            (cx, cy), ang = at(pos + wch / 2)
            if face is not None and face.has(ch):
                fill_segs.extend(outline.glyph_at(face, ch, cx, cy, st["tsize"], ang))
            else:
                ca, sa = math.cos(ang), math.sin(ang)
                use_fid = fid if face is None else 0
                hk = st["tsize"] / hershey.CAP
                _, strokes = hershey.text_layout(use_fid, ch)
                for stroke in strokes:
                    seg = []
                    for px, py in stroke:
                        lx, ly = px * hk - wch / 2, py * hk
                        seg.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
                    out.append(("M", seg[0]))
                    out += [("L", p) for p in seg[1:]] or [("L", seg[0])]
            pos += wch
        m = st["m"]
        self.be.clips = st["clips"]
        paint = self.paint(st["tcolor"], m, st["alpha"], st)
        if fill_segs:
            self.be.draw(tf_segs(m, fill_segs), paint, None, 0, st, False)
        if out:
            ts = dict(st); ts["capjoin"] = 5; ts["dash"] = ()
            self.be.text(tf_segs(m, out), paint, max(st["width"] / 2, 0.5) * mscale(m), ts)

    # ------------------------------------------------------------ QR
    def qr(self, st, pos, mod, ecc, data):
        import segno
        if len(data) > 7089 or not self.spend(len(data) * 16):
            return
        try:
            q = segno.make_qr(data, error="lmqh"[ecc & 3], mode="byte", boost_error=False)
        except segno.DataOverflowError:
            self.warnings.append("QR data could not be encoded")
            return
        mat = q.matrix
        n = len(mat)
        if not self.spend(n * n):
            return
        x0, y0 = pos
        qs = dict(st); qs["stroke"] = 0
        dark = st["fill"] or 1
        qs["fill"] = 2        # white quiet zone (std slot 1)
        self.shape(qs, rrect_segs(x0 - 4 * mod, y0 - 4 * mod, (n + 8) * mod, (n + 8) * mod, 0), stroke=False)
        qs["fill"] = dark
        segs = []
        for r, row in enumerate(mat):
            c = 0
            while c < n:
                if row[c]:
                    c1 = c
                    while c1 < n and row[c1]:
                        c1 += 1
                    segs += rrect_segs(x0 + c * mod, y0 + r * mod, (c1 - c) * mod, mod, 0)
                    c = c1
                else:
                    c += 1
        self.shape(qs, segs, stroke=False)

    # ------------------------------------------------------------ chart
    def chart(self, st, pos, w, h, did, style):
        ds = self.datasets.get(did)
        if not ds:
            return
        from .records import DATA, unkv
        attrs, series = ds
        if not self.spend(len(attrs) + len(series) + 3 * sum(len(v) for _, v in series)):
            return
        A = unkv(DATA, attrs)
        x, y = pos
        scale_note = "a chart has an out-of-range numeric scale; it is not drawn"
        exponent = A.get("YEXP", 0)
        if not isinstance(exponent, int) or not -308 <= exponent <= 308:
            if scale_note not in self.incomplete:
                self.incomplete.append(scale_note)
            return
        yexp = 10.0 ** exponent
        vals = [v * yexp for _, s in series for v in s]
        if not vals:
            return
        lo, hi = min(vals + [0]) if style & 15 == 1 else min(vals), max(vals)
        if hi == lo:
            hi = lo + max(1.0, math.ulp(lo))
        if not all(map(math.isfinite, vals)) or not math.isfinite(hi - lo) or hi <= lo:
            if scale_note not in self.incomplete:
                self.incomplete.append(scale_note)
            return
        n = max(len(s) for _, s in series)
        cs = dict(st)
        cs.update(fill=0, stroke=1, width=2)
        self.shape(cs, rrect_segs(x, y, w, h, 0), fill=False)
        ts = dict(st); ts["tsize"] = max(6, min(10, h // 12)); ts["tcolor"] = 1
        if style & 16:
            g = dict(cs); g["stroke"] = 4; g["width"] = 1
            for i in range(1, 4):
                gy = y + h * i / 4
                self.shape(g, [("M", (x, gy)), ("L", (x + w, gy))], fill=False)
        self.text(ts, x - 2, y + ts["tsize"], f"{hi:g}", talign=2)
        self.text(ts, x - 2, y + h, f"{lo:g}", talign=2)
        if "TITLE" in A:
            tt = dict(ts); tt["tsize"] = ts["tsize"] + 2
            self.text(tt, x + w / 2, y - 4, A["TITLE"], talign=1)
        if "XLABEL" in A:
            self.text(ts, x + w / 2, y + h + ts["tsize"] + 3, A["XLABEL"], talign=1)
        X = lambda i: x + (w * (i + 0.5) / n if style & 15 == 1 else w * i / max(n - 1, 1))
        Y = lambda v: y + h - (v - lo) / (hi - lo) * h
        for si, (name, s) in enumerate(series):
            col = SERIES_COLORS[si % len(SERIES_COLORS)]
            paint = ("solid", (*col, 255))
            m = st["m"]
            if style & 15 == 1:
                bw = w / n / (len(series) + 1)
                for i, v in enumerate(s):
                    if not self.draw_work(st, 5):
                        return
                    bx = X(i) - w / n / 2 + bw * (si + 0.5)
                    self.be.draw(tf_segs(m, rrect_segs(bx, Y(v * yexp), bw, Y(lo) - Y(v * yexp), 0)), paint, None, 1, st, False)
            else:
                pts = [(X(i), Y(v * yexp)) for i, v in enumerate(s)]
                if style & 15 == 2:
                    for p in pts:
                        if not self.draw_work(st, 6):
                            return
                        self.be.draw(tf_segs(m, ellipse_segs(p[0], p[1], 1.6, 1.6)), paint, None, 1, st, False)
                elif pts:
                    if not self.draw_work(st, len(pts)):
                        return
                    ls = dict(st); ls["capjoin"] = 5; ls["dash"] = ()
                    self.be.draw(tf_segs(m, [("M", pts[0])] + [("L", p) for p in pts[1:]]), None, paint,
                                 1.2 * mscale(m), ls, False)
            lt = dict(ts); lt["tcolor"] = 0
            if not self.draw_work(st, 5):
                return
            self.be.draw(tf_segs(m, rrect_segs(x + 4, y + 4 + si * (ts["tsize"] + 3), 8, ts["tsize"] - 2, 0)), paint, None, 1, st, False)
            self.text(dict(ts), x + 15, y + 2 + (si + 1) * (ts["tsize"] + 3) - 3, name, talign=0)

    # ------------------------------------------------------------ maps
    def mapview(self, st, pos, w, h, lat0, lon0, lat1, lon1, proj, basemap):
        x, y = pos
        mv = (x, y, w, h, lat0 / 1e5, lon0 / 1e5, lat1 / 1e5, lon1 / 1e5, proj)
        # Reject locally before projection division, tile math, or any clip.
        _, _, _, _, la0, lo0, la1, lo1, _ = mv
        valid_extent = (
            (proj == 0 and la0 != la1 and lo0 != lo1)
            or (proj == 1 and self._merc(la0) != self._merc(la1) and lo0 != lo1)
            or (proj == 2 and la1 > 0)
        )
        if w <= 0 or h <= 0 or not valid_extent:
            st["map"] = None
            note = "Map with an invalid extent is not drawn."
            if note not in self.incomplete:
                self.incomplete.append(note)
            return
        st["map"] = mv
        fsegs = ellipse_segs(x + w / 2, y + h / 2, min(w, h) / 2, min(w, h) / 2) if proj == 2 else rrect_segs(x, y, w, h, 0)
        st["map_outer"] = tuple(st["clips"])
        ms = dict(st)
        if not self.add_clip(ms, fsegs):
            st["hidden"] = True
            return
        bm = basemap & 15
        m = st["m"]
        if bm == 2 or (proj == 2 and bm == 0):
            self.be.clips = ms["clips"]
            self.be.draw(tf_segs(m, fsegs), ("solid", (214, 232, 246, 255) if bm == 2 else (246, 244, 236, 255)),
                         None, 1, st, False)
        if bm == 2:
            from . import nebasemap
            try:
                nebasemap.draw(self, ms, mv)
                self.attributions.append((m, mv, "Natural Earth (public domain)", ms["clips"]))
            except FileNotFoundError:
                land = dict(ms); land["fill"] = -1
                for op in land_ops():
                    self.geopath(land, *op[1:], paint=(("solid", (221, 234, 200, 255)), ("solid", (150, 160, 140, 255))))
        elif bm == 1:
            if not self.raster_basemap(st, ms, mv):
                self.osm_placeholders(ms, mv)
        if basemap & 16:
            g = dict(ms); g["stroke"] = 4; g["width"] = 1
            step = 30 if abs(lon1 - lon0) > 60e5 else 10 if abs(lon1 - lon0) > 15e5 else 1
            for lon in range(-180, 181, step):
                a, b = self.proj(mv, max(-85, lat1 / 1e5), lon), self.proj(mv, min(85, lat0 / 1e5), lon)
                self.shape(g, [("M", a), ("L", b)], fill=False)
            for lat in range(-90, 91, step):
                a, b = self.proj(mv, lat, lon0 / 1e5), self.proj(mv, lat, lon1 / 1e5)
                self.shape(g, [("M", a), ("L", b)], fill=False)
        if not basemap & 32:
            fr = dict(st); fr["fill"] = 0
            self.shape(fr, fsegs, fill=False)
        st["clips"] = ms["clips"]

    def raster_basemap(self, st, ms, mv):
        """Paint receiver-side raster tiles (tiles.py) under the vector overlay. False -> placeholders."""
        m = st["m"]
        if abs(m[1]) > 1e-9 or abs(m[2]) > 1e-9 or mv[8] not in (0, 1):
            return False
        from . import tiles
        x, y, w, h = mv[:4]
        width = w * m[0] * getattr(self.be, "sx", 1)
        height = h * m[3] * getattr(self.be, "sy", 1)
        if not (math.isfinite(width) and math.isfinite(height)):
            return False
        dw, dh = max(1, round(width)), max(1, round(height))
        def admit(work):
            return work <= self.budget.fuel.remaining and self.spend(work)
        got = tiles.basemap_png(mv, dw, dh, charge=admit)
        if got is None:
            return False
        png, name, z, count = got
        self.be.clips = ms["clips"]
        self.be.image((x, y), w, h, 1, png, m)
        src = tiles.SOURCES[name]
        self.attributions.append((m, mv, src["credit"], ms["clips"]))
        info = getattr(self, "layer_info", [])
        info.append(f"basemap {name} z{z}, {count} tiles, {src['license']} (receiver-side, not in the stream)")
        self.layer_info = info
        return True

    def paint_attributions(self):
        seen = set()
        for m, mv, text, clips in self.attributions:
            self.budget.fuel.charge(1)
            with self._object_boundary("map attribution", paint=True):
                x, y, w, h = mv[:4]
                size = 6.5
                tw_text = textlayout.advance(0, text, size, self.budget.fuel.charge)
                if any(ch not in hershey.font(0).all_glyphs for ch in text):
                    tw_text = len(text) * size * 0.62      # unicode fallback font
                tw = min(w - 6, tw_text + 8)
                st = self.fresh_state()
                st["m"] = m
                st["clips"] = clips
                self.be.clips = clips
                self.be.draw(rrect_segs(x + w - tw - 2, y + h - size - 6, tw, size + 5, 0),
                             ("solid", (255, 255, 255, 215)), None, 0, st, False)
                ts = dict(st)
                ts["tsize"] = size
                ts["tcolor"] = 3
                self.text(ts, x + w - tw + 2, y + h - 5, text, talign=0)

    @staticmethod
    def _merc(lat):
        lat = max(-85.05, min(85.05, lat))
        return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))

    def proj(self, mv, lat, lon):
        x, y, w, h, la0, lo0, la1, lo1, proj = mv
        if proj == 2:                       # azimuthal equidistant, centred on (la0, lo0), radius la1 degrees
            from .maps import project_aeqd
            return project_aeqd(mv, lat, lon)
        px = x + (lon - lo0) / (lo1 - lo0) * w
        if proj == 1:
            py = y + (self._merc(la0) - self._merc(lat)) / (self._merc(la0) - self._merc(la1)) * h
        else:
            py = y + (la0 - lat) / (la0 - la1) * h
        return (px, py)

    def image(self, st, pos, w, h, codec, data):
        if w <= 0 or h <= 0:
            return
        # An over-limit raster does not empty the shared budget: preserve the
        # small placeholder and leave independent TEXT/sibling ops drawable.
        header_work = 2 * len(data)
        available = self.budget.fuel.remaining
        if (hasattr(self.be, "image") and 0 < len(data) <= raster.MAX_BYTES
                and header_work + raster.FALLBACK_RESERVE <= available
                and self.spend(header_work)):
            pixels_left = min(raster.MAX_PIXELS,
                              self.budget.fuel.remaining - raster.FALLBACK_RESERVE)
            dims = raster.dimensions(codec, data, max_pixels=pixels_left)
            if dims is not None and self.spend(dims[0] * dims[1]):
                self.be.clips = st["clips"]
                if self.be.image(pos, w, h, codec, data, st["m"]) is not False:
                    return
        if raster.NOTICE not in self.incomplete:
            self.incomplete.append(raster.NOTICE)
        if not self.over_budget() and self.spend(16):
            x, y = pos
            segs = rrect_segs(x, y, w, h, 0) + [
                ("M", (x, y)), ("L", (x+w, y+h)), ("M", (x+w, y)), ("L", (x, y+h))
            ]
            placeholder = dict(st, dash=(), markers=(0, 0, 0))
            self.be.clips = st["clips"]
            self.budget.cmds += 1
            self.be.draw(tf_segs(st["m"], segs), None, ("solid", (88, 88, 88, 255)),
                         1.0, placeholder, False)

    def osm_placeholders(self, st, mv):
        x, y, w, h, la0, lo0, la1, lo1, proj = mv
        z = max(0, min(18, round(math.log2(360 * w / (max(lo1 - lo0, 1e-6) * 128)))))
        n = 2 ** z
        tx = lambda lon: (lon + 180) / 360 * n
        ty = lambda lat: (1 - self._merc(lat) / math.pi) / 2 * n
        gs = dict(st); gs["fill"] = 0; gs["stroke"] = 4; gs["width"] = 1; gs["dash"] = (3, 3)
        bg = dict(st); bg["fill"] = 0
        self.be.clips = st["clips"]
        self.be.draw(tf_segs(st["m"], rrect_segs(x, y, w, h, 0)), ("solid", (236, 236, 232, 255)), None, 1, st, False)
        ts = dict(st); ts["tsize"] = 7; ts["tcolor"] = 3
        # Bound fallback traversal just as the raster tile path does.
        from .tiles import MAX_TILES
        left, right = int(tx(lo0)), int(tx(lo1))
        top, bottom = int(ty(la0)), int(ty(la1))
        # Do not enter even the outer loop if either range is empty.
        if right < left or bottom < top:
            return
        count = (right - left + 1) * (bottom - top + 1)
        if count > MAX_TILES:
            note = "Map tile placeholders exceed the renderer limit; showing the map background."
            if note not in self.incomplete:
                self.incomplete.append(note)
            return
        if not self.spend(count):
            return
        for i in range(left, right + 1):
            if self.over_budget() or not self.spend(1):
                return
            for j in range(top, bottom + 1):
                if self.over_budget() or not self.spend(1):
                    return
                lon_a = i / n * 360 - 180
                lon_b = (i + 1) / n * 360 - 180
                lat_a = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * j / n))))
                lat_b = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (j + 1) / n))))
                p, q = self.proj(mv, lat_a, lon_a), self.proj(mv, lat_b, lon_b)
                self.shape(gs, rrect_segs(p[0], p[1], q[0] - p[0], q[1] - p[1], 0), fill=False)
                cxm, cym = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                self.text(ts, cxm, cym - 2, f"OSM {z}/{i}/{j}", talign=1)
                self.text(ts, cxm, cym + 8, "placeholder: tile not cached", talign=1)

    def geopath(self, st, flags, gl, paint=None):
        mv = st["map"]
        q, pts = gl
        dp = [self.proj(mv, la / 1e5, lo / 1e5) for la, lo in pts]
        if len(dp) < 2:
            return
        segs = [("M", dp[0])] + [("L", p) for p in dp[1:]] + ([("Z",)] if flags & 1 else [])
        if paint:
            self.be.clips = st["clips"]
            self.be.draw(tf_segs(st["m"], segs), paint[0], paint[1], 0.5, st, False)
        else:
            self.shape(st, segs, fill=bool(flags & 2), open_=not flags & 1)

    def geomark(self, st, lat, lon, sym, label):
        x, y = self.proj(st["map"], lat / 1e5, lon / 1e5)
        lbx = st.get("lbox")
        if lbx is not None and lbx.nosym:
            pass
        elif sym and sym in self.symbols:
            sub = dict(st)
            sub["m"] = mul(st["m"], (0.25, 0, 0, 0.25, x, y))
            self.exec_ops(self.symbols[sym], sub)
        else:
            ds = dict(st); ds["fill"] = st["stroke"] or 1
            self.shape(ds, ellipse_segs(x, y, 2.5, 2.5))
        if label and lbx is not None and lbx.active:
            from . import lbox as _lb
            size = st["tsize"]
            w = _lb._measure(self, st, label)
            tx, ty = x + 5, y + size / 2 - 1
            ext = _lb.text_extent(tx, ty, w, size, 0)
            g = _lb.layout([ext + (size, 0)], lbx)
            bw, bh = g["box"][2] - g["box"][0], g["box"][3] - g["box"][1]
            mL, mT = ext[0] - g["box"][0], ext[1] - g["box"][1]
            if lbx.anchor:
                dxy = {1: (0, 0), 2: (1, 0), 3: (1, -1), 4: (0, -1), 5: (-1, -1), 6: (-1, 0), 7: (-1, 1), 8: (0, 1), 9: (1, 1)}[lbx.anchor]
                gap = 0.4 * size
                bx = x + (gap if dxy[0] > 0 else -gap - bw if dxy[0] < 0 else -bw / 2)
                by = y + (gap if dxy[1] > 0 else -gap - bh if dxy[1] < 0 else -bh / 2)
            else:
                bx, by = ext[0] - mL, ext[1] - mT
            if lbx.offset:
                bx += lbx.offset[0]; by += lbx.offset[1]
            tx, ty = bx + mL, by + mT + size
            ext = _lb.text_extent(tx, ty, w, size, 0)
            moved = bool(lbx.offset) or math.hypot(bx + bw / 2 - x, by + bh / 2 - y) > bh * 1.5
            _lb.draw_box(self, st, lbx, [ext + (size, 0)], (x, y), target_abs=(x, y) if moved and lbx.pointer else None)
            self.text(_lb.text_state(self, st, lbx), tx, ty, label, talign=0)
        elif label:
            self.text(st, x + 5, y + st["tsize"] / 2 - 1, label, talign=0)

    def groundtrack(self, st, oid, start, dur, step):
        orb = self.orbits.get(oid)
        if not orb:
            return
        # SPEC 21, as the Rust viewer: SGP4 is slow, so one track gets at most 20 000 points and one
        # render 50 000; a track that asks for more is not drawn.
        want = max(dur, 0) * 60 // max(step, 1) + 1
        if want > 20_000 or want > MAX_TRACK_POINTS - self.budget.track_points:
            note = "a satellite ground track asks for more points than the viewer computes; it is not drawn"
            if note not in self.incomplete:
                self.incomplete.append(note)
            return
        from .records import ground_track, MAX_RESONANCE_WORK

        def charge_resonance(work):
            if work > MAX_RESONANCE_WORK - self.budget.resonance_work:
                return False
            self.budget.resonance_work += work
            return True

        tr = ground_track(orb, start, dur, step, charge_resonance)
        if tr is None:
            note = "a satellite ground track exceeds the viewer's resonance work limit; it is not drawn"
            if note not in self.incomplete:
                self.incomplete.append(note)
            return
        self.budget.track_points += want
        mv = st["map"]
        segs = []
        prev = None
        for la, lo in tr:
            p = self.proj(mv, la, lo)
            if prev is None or abs(lo - prev) > 180:
                segs.append(("M", p))
            else:
                segs.append(("L", p))
            prev = lo
        self.shape(st, segs, fill=False)
        if tr:
            x, y = self.proj(mv, *tr[0])
            ds = dict(st); ds["fill"] = st["stroke"] or 1
            self.shape(ds, ellipse_segs(x, y, 3.5, 3.5))
            self.text(st, x + 6, y - 4, orb[-1], talign=0)

    # ------------------------------------------------------------ 3D
    def _animation_3d(self, oid):
        fuel = self.budget.fuel
        fuel.charge(1)
        cached = self._track3d_cache.get(oid)
        if cached is not None:
            return cached
        track = self.tracks.get(oid)
        if track is None:
            return (0, 0, 0)
        # Borrow parsed lists. Admit all key scans before interpolating any.
        fuel.charge(sum(len(track[p][1]) for p in (6, 7, 8) if p in track))
        tick = self.t * 100
        value = tuple(_interp(track[p][1], tick, track[p][0]) if p in track else 0 for p in (6, 7, 8))
        if len(self._track3d_cache) < 4096:
            fuel.charge(1)
            self._track3d_cache[oid] = value
        return value

    def draw3d(self, st, gid, pos, sc16, mode):
        st.pop("dim_view", None)
        if st["hidden"]:
            return
        prims = self.scene.project(gid, st["rot3"], self._animation_3d, pos[0], pos[1], sc16 / 16,
                                   charge=self.budget.fuel.charge)
        st["dim_view"] = (self.scene.view_matrix(st["rot3"]), self.scene.camera[2], pos, sc16 / 16)
        m = st["m"]
        a = st["alpha"] / 255
        self.be.clips = st["clips"]
        ls = dict(st); ls["capjoin"] = 5; ls["dash"] = ()
        for kind, pts, paint, extra, _z in prims:
            col = self.color_of(paint) if paint else (128, 128, 128, 255)
            segs = [("M", pts[0])] + [("L", p) for p in pts[1:]]
            if kind == "f":
                segs.append(("Z",))
                sh = extra if mode & 1 else 1.0
                fc = ("solid", (int(col[0] * sh), int(col[1] * sh), int(col[2] * sh), int(col[3] * a)))
                ec = ("solid", (int(col[0] * sh * .55), int(col[1] * sh * .55), int(col[2] * sh * .55), int(255 * a)))
                if mode & 1:
                    self.be.draw(tf_segs(m, segs), fc, ec if mode & 2 else fc, 0.4 if mode & 2 else 0.3, ls, False)
                else:
                    self.be.draw(tf_segs(m, segs), None, ec, 0.6, ls, False)
            else:
                self.be.draw(tf_segs(m, segs), None, ("solid", (*col[:3], int(col[3] * a))),
                             max(0.5, extra / 2 * mscale(m)), ls, False)

    def table(self, st, pos, flags, colw, rowh, cells, fields):
        if not self.spend(len(colw) + len(cells) + sum(map(len, cells))):
            return
        if fields is None and any(isinstance(cell, tuple) for row in cells for cell in row):
            if FORM_FIELD_SCOPE_NOTE not in self.incomplete:
                self.incomplete.append(FORM_FIELD_SCOPE_NOTE)
            return
        x0, y0 = pos
        W = sum(colw)
        nrows = len(cells)
        Hh = rowh * nrows
        if flags & 1 and st["fill"]:
            self.shape(st, rrect_segs(x0, y0, W, rowh, 0), stroke=False,
                       kind=("rect", x0, y0, W, rowh, 0))
        if flags & 2 and st["fill"]:
            zs = dict(st)
            zs["alpha"] = st["alpha"] * 70 // 255
            for r in range(1 + (flags & 1), nrows, 2):
                self.shape(zs, rrect_segs(x0, y0 + r * rowh, W, rowh, 0), stroke=False,
                           kind=("rect", x0, y0 + r * rowh, W, rowh, 0))
        # grid
        segs = rrect_segs(x0, y0, W, Hh, 0)
        self.shape(st, segs, fill=False, kind=("rect", x0, y0, W, Hh, 0))
        for r in range(1, nrows):
            y = y0 + r * rowh
            self.shape(st, [("M", (x0, y)), ("L", (x0 + W, y))], fill=False,
                       kind=("line", (x0, y), (x0 + W, y)))
        x = x0
        for c in colw[:-1]:
            x += c
            self.shape(st, [("M", (x, y0)), ("L", (x, y0 + Hh))], fill=False,
                       kind=("line", (x, y0), (x, y0 + Hh)))
        pad = max(2, st["tsize"] * 0.4)
        for r, row in enumerate(cells):
            x = x0
            for c, cell in zip(colw, row):
                if isinstance(cell, tuple):
                    cell = fields[cell[1]] if fields and cell[1] < len(fields) else ""
                by = y0 + r * rowh + rowh / 2 + st["tsize"] / 2
                self.text(st, x + pad, by, cell, width_mul=1.6 if (r == 0 and flags & 1) else 1.0,
                          talign=0)
                x += c


# ---------------------------------------------------------------- backends
# A damaged H chunk can ask for a canvas of billions of pixels; refuse it with a clear error.
MAX_CANVAS_SIDE = 16384
MAX_CANVAS_PIXELS = 100_000_000


class CairoBackend:
    supports_textures = True

    def __init__(self, scale=1.0, size=None):
        import cairo
        self.cairo = cairo
        self.scale = scale
        self.size = size
        self.surface = None
        self._offscreen_admission = None
        self._offscreen_pixels_left = OFFSCREEN_PIXEL_LIMIT
        self._object_recordings = []
        self._transaction_admission = None
        self._transaction_work_left = F.MAX_RECEIVE_WORK

    def set_transaction_admission(self, spend):
        from weakref import WeakMethod
        self._transaction_admission = WeakMethod(spend)

    def _admit_transaction(self, units):
        if self._transaction_admission is not None:
            spend = self._transaction_admission()
            return spend is not None and spend(units)
        if units > self._transaction_work_left:
            return False
        self._transaction_work_left -= units
        return True

    def begin_object(self):
        if self.surface is None:
            # The initial document canvas is not an object transaction.
            return None
        if not self._admit_transaction(1):
            raise F.ReceiveWorkLimit(F.RECEIVE_WORK_NOTE)
        # Record drawing commands first, so a rejected object never paints
        # the live canvas and does not reserve a full-canvas temporary.
        cairo = self.cairo
        w, h = self.surface.get_width(), self.surface.get_height()
        recording = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, (0, 0, w, h))
        context = cairo.Context(recording)
        context.scale(self.sx, self.sy)
        token = (self.ctx, recording, self.clips)
        self._object_recordings.append(token)
        self.ctx = context
        return token

    def abort_object(self, token):
        if self._object_recordings and self._object_recordings[-1] is token:
            self._object_recordings.pop()
            self.ctx, _, self.clips = token

    def commit_object(self, token):
        if token is None:
            return True
        if not self._object_recordings or self._object_recordings[-1] is not token:
            raise RuntimeError("Cairo object transaction is out of order")
        parent, recording, _ = token
        self.abort_object(token)
        x, y, w, h = recording.ink_extents()
        if not all(map(math.isfinite, (x, y, w, h, x + w, y + h))):
            raise ValueError("non-finite Cairo group extents")
        if w <= 0 or h <= 0:
            return True
        left, top = max(0, math.floor(x)), max(0, math.floor(y))
        right = min(self.surface.get_width(), math.ceil(x + w))
        bottom = min(self.surface.get_height(), math.ceil(y + h))
        width, height = right - left, bottom - top
        if width <= 0 or height <= 0:
            return True
        # Charge replay before committing. The outermost raster group is
        # limited both by the canvas and by the receiver's offscreen ceiling;
        # nested commits only retain vector recordings.
        pixels = width * height
        if not self._object_recordings and pixels > OFFSCREEN_PIXEL_LIMIT:
            raise ValueError("Cairo drawing group exceeds the offscreen limit")
        if not self._admit_transaction(1 + (2 * pixels + 63) // 64):
            return False
        parent.save()
        try:
            parent.identity_matrix()
            parent.new_path()
            parent.rectangle(left, top, width, height)
            parent.clip()
            if self._object_recordings:
                # The parent is itself uncommitted; retain vector recording
                # only, and defer rasterization until its outermost commit.
                parent.set_source_surface(recording, 0, 0)
                parent.paint()
            else:
                parent.push_group()
                try:
                    parent.set_source_surface(recording, 0, 0)
                    parent.paint()
                finally:
                    group = parent.pop_group()
                parent.set_source(group)
                parent.paint()
        finally:
            parent.restore()
        return True


    def set_offscreen_admission(self, admit):
        from weakref import WeakMethod
        # An Interpreter already owns this backend. Avoid a cycle retaining
        # retired pattern caches and Cairo surfaces.
        self._offscreen_admission = WeakMethod(admit)

    def _admit_offscreen(self, pixels):
        if self._offscreen_admission is not None:
            admit = self._offscreen_admission()
            return admit(pixels) if admit is not None else False
        # Also protect direct backend callers that have no Interpreter.
        if not 0 < pixels <= self._offscreen_pixels_left:
            return False
        self._offscreen_pixels_left -= pixels
        return True

    clips = ()

    def begin(self, w, h, transparent=False):
        cairo = self.cairo
        if self.size:
            W, H = self.size
            sx, sy = W / w, H / h
        else:
            W, H = max(1, round(w * self.scale)), max(1, round(h * self.scale))
            sx = sy = self.scale
        if not (0 < W <= MAX_CANVAS_SIDE and 0 < H <= MAX_CANVAS_SIDE and W * H <= MAX_CANVAS_PIXELS):
            if transparent:
                return False
            raise ValueError(f"canvas {W}x{H} px is larger than this renderer draws "
                             f"(limit {MAX_CANVAS_SIDE} px a side, {MAX_CANVAS_PIXELS // 1_000_000} Mpx)")
        if self.surface is None:
            if transparent and not self._admit_offscreen(W * H):
                return False
            self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            self.ctx = cairo.Context(self.surface)
            if not transparent:
                self.ctx.set_source_rgb(1, 1, 1)
                self.ctx.paint()
        self.sx, self.sy = sx, sy
        self.ctx.identity_matrix()
        self.ctx.scale(sx, sy)

    def recover_object(self, error):
        # Cairo errors are sticky on a context, not on a healthy surface.
        if isinstance(error, self.cairo.Error) and self.surface is not None:
            target = self._object_recordings[-1][1] if self._object_recordings else self.surface
            self.ctx = self.cairo.Context(target)
            self.ctx.scale(self.sx, self.sy)

    def _apply_clips(self):
        c = self.ctx
        for segs, eo in self.clips:
            self._path(segs)
            c.set_fill_rule(self.cairo.FILL_RULE_EVEN_ODD if eo else self.cairo.FILL_RULE_WINDING)
            c.clip()

    @staticmethod
    def _valid_matrix(m):
        # Cairo records a singular transform as a sticky context error.
        if not all(map(math.isfinite, m)):
            return False
        det = m[0] * m[3] - m[1] * m[2]
        return math.isfinite(det) and det != 0.0

    def image(self, pos, w, h, codec, data, m):
        if (not self._valid_matrix(m) or not all(map(math.isfinite, (*pos, w, h)))
                or w <= 0 or h <= 0):
            return False
        import io
        from PIL import Image
        cairo = self.cairo
        # This backend is also used by locally cached tiles. Independently
        # guard direct calls before Pillow and prohibit codec auto-detection.
        dims = raster.dimensions(codec, data)
        if dims is None:
            return False
        try:
            with Image.open(io.BytesIO(data), formats=[raster.FORMATS[codec]]) as raw:
                if raw.size != dims or getattr(raw, "n_frames", 1) != 1:
                    return False
                im = raw.convert("RGBA")
        except (OSError, ValueError, Image.DecompressionBombError):
            return False
        r, g, b, a = im.split()
        buf = bytearray(Image.merge("RGBA", (b, g, r, a)).tobytes())
        surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4)
        c = self.ctx
        c.save()
        self._apply_clips()
        c.transform(cairo.Matrix(*m))
        c.translate(*pos)
        c.scale(w / im.width, h / im.height)
        c.set_source_surface(surf, 0, 0)
        c.get_source().set_filter(cairo.FILTER_BILINEAR)
        c.paint()
        c.restore()
        return True

    def utext(self, s, x, y, size, ta, paint, m):
        if not self._valid_matrix(m) or not all(map(math.isfinite, (x, y, size))) or size <= 0:
            return False
        cairo = self.cairo
        c = self.ctx
        c.save()
        self._apply_clips()
        if paint and paint[0] in ("texture", "sampled"):
            c.set_source(textures.cairo_source(self, paint, c.clip_extents()))
        c.transform(cairo.Matrix(*m))
        c.select_font_face("Noto Sans CJK JP", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        c.set_font_size(size / 0.72)
        s = s.replace("\x00", "")     # Cairo refuses strings with NUL
        ext = c.text_extents(s)
        ha, va = ta & 3, (ta >> 2) & 3
        ox = x - (ext[4] / 2 if ha == 1 else ext[4] if ha == 2 else 0)
        oy = y + (size / 2 if va == 1 else size if va == 2 else 0)
        c.move_to(ox, oy)
        if paint and paint[0] not in ("texture", "sampled"):
            c.set_source(self._src(paint))
        c.show_text(s)
        c.restore()

    def _src(self, p):
        cairo = self.cairo
        if p[0] == "affine":
            pattern = self._src(p[1])
            inv = cairo.Matrix(*p[2])
            inv.invert()
            pattern.set_matrix(inv.multiply(pattern.get_matrix()))
            return pattern
        if p[0] == "solid":
            r, g, b, a = p[1]
            return cairo.SolidPattern(r / 255, g / 255, b / 255, a / 255)
        if p[0] == "hatch":
            _, style, sp, wd, fg, bg = p
            px = min(4096, max(2, round(sp * self.sx)))
            if not self._admit_offscreen(px * px):
                color = bg if bg else (0, 0, 0, 0)
                return cairo.SolidPattern(*(v / 255 for v in color))
            t = cairo.ImageSurface(cairo.FORMAT_ARGB32, px, px)
            tc = cairo.Context(t)
            if bg:
                tc.set_source_rgba(*(v / 255 for v in bg)); tc.paint()
            tc.set_source_rgba(*(v / 255 for v in fg))
            tc.set_line_width(max(1, wd / 2 * self.sx))
            if style == 6:
                tc.arc(px / 2, px / 2, max(1, wd / 2 * self.sx), 0, 2 * math.pi); tc.fill()
            for kind in {0: "h", 1: "v", 2: "d", 3: "a", 4: "hv", 5: "da"}.get(style, ""):
                if kind == "h":
                    tc.move_to(0, px / 2); tc.line_to(px, px / 2)
                elif kind == "v":
                    tc.move_to(px / 2, 0); tc.line_to(px / 2, px)
                elif kind == "d":
                    for o in (-px, 0, px):
                        tc.move_to(o, px); tc.line_to(o + px, 0)
                elif kind == "a":
                    for o in (-px, 0, px):
                        tc.move_to(o, 0); tc.line_to(o + px, px)
                tc.stroke()
            pat = cairo.SurfacePattern(t)
            pat.set_extend(cairo.EXTEND_REPEAT)
            pat.set_matrix(cairo.Matrix(xx=self.sx, yy=self.sy))
            return pat
        if p[0] == "surf":
            pat = cairo.SurfacePattern(p[1])
            pat.set_extend(cairo.EXTEND_REPEAT)
            pat.set_matrix(cairo.Matrix(xx=self.sx, yy=self.sy))
            return pat
        if p[0] == "lin":
            pat = cairo.LinearGradient(*p[1], *p[2])
            stops = p[3]
        else:
            focus = p[3] if p[0] == "focal" else p[1]
            pat = cairo.RadialGradient(*focus, 0, *p[1], max(p[2], 0.01))
            stops = p[-1]
        for o, (r, g, b, a) in stops:
            pat.add_color_stop_rgba(o, r / 255, g / 255, b / 255, a / 255)
        return pat

    def _path(self, segs):
        c = self.ctx
        c.new_path()
        cur = None
        for s in segs:
            k = s[0]
            if k == "M":
                c.move_to(*s[1]); cur = s[1]
            elif k == "L":
                c.line_to(*s[1]); cur = s[1]
            elif k == "C":
                c.curve_to(*s[1], *s[2], *s[3]); cur = s[3]
            elif k == "Q":
                q, e = s[1], s[2]
                c1 = (cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1]))
                c2 = (e[0] + 2 / 3 * (q[0] - e[0]), e[1] + 2 / 3 * (q[1] - e[1]))
                c.curve_to(*c1, *c2, *e); cur = e
            elif k == "Z":
                c.close_path()

    def _stroke_style(self, width, st):
        c = self.ctx
        cairo = self.cairo
        c.set_line_width(max(width, st.get("min_stroke_width", .5)))
        c.set_miter_limit(3 if st.get("styled_path") else 10)
        c.set_line_cap([cairo.LINE_CAP_BUTT, cairo.LINE_CAP_ROUND, cairo.LINE_CAP_SQUARE][min(st["capjoin"] & 3, 2)])
        c.set_line_join([cairo.LINE_JOIN_MITER, cairo.LINE_JOIN_ROUND, cairo.LINE_JOIN_BEVEL][min((st["capjoin"] >> 2) & 3, 2)])
        # A nonempty all-zero dash array is a sticky Cairo error. Treat it as solid.
        dash = st["dash"]
        c.set_dash(dash if any(dash) else (), st.get("dashoff", 0))

    def draw(self, segs, fp, sp, width, st, evenodd, kind=None):
        if not math.isfinite(width) or any(
            not math.isfinite(v) for seg in segs for point in seg[1:] for v in point
        ):
            return
        c = self.ctx
        if self.clips:
            c.save()
            self._apply_clips()
            self.clips, saved = (), self.clips
            try:
                self.draw(segs, fp, sp, width, st, evenodd)
            finally:
                self.clips = saved
                c.restore()
            return
        self._path(segs)
        if fp:
            c.set_fill_rule(self.cairo.FILL_RULE_EVEN_ODD if evenodd else self.cairo.FILL_RULE_WINDING)
            if fp[0] == "sections":
                c.save()
                c.clip()
                c.set_antialias(self.cairo.ANTIALIAS_NONE)
                for section, paint in fp[1]:
                    self._path(section)
                    c.set_source(self._src(paint))
                    c.fill()
                c.restore()
            else:
                c.set_source(textures.cairo_source(self, fp, c.fill_extents())
                             if fp[0] in ("texture", "sampled") else self._src(fp))
                c.fill_preserve()
        if sp:
            self._stroke_style(width, st)
            c.set_source(textures.cairo_source(self, sp, c.stroke_extents())
                         if sp[0] in ("texture", "sampled") else self._src(sp))
            c.stroke_preserve()
        c.new_path()

    def text(self, segs, sp, width, st, info=None, m=None):
        if sp:
            self.draw(segs, None, sp, width, st, False)

    def finish(self):
        pass

    def png(self, path):
        self.surface.write_to_png(path)


def render_png(doc, path=None, scale=1.0, size=None, templates=None, t=0.0, page=0, info=None, *, line_palette=None):
    """Render with optional material slot overrides mapping names to RGB8 triples."""
    be = CairoBackend(scale, size)
    it = Interpreter(be, templates, t=t, page=page, line_palette=line_palette)
    try:
        it.run(doc)
    except AttributeError:
        if be.surface is None or not hasattr(be, "ctx"):
            raise ValueError("the document draws before it declares a canvas (no H chunk): nothing to render") from None
        raise
    if info is not None:
        info.update(links=it.links, pages=it.pages, incomplete=it.incomplete,
                    warnings=it.warnings, notices=getattr(it, "notices", []), extra_fields=it.extra_fields)
    if path:
        if be.surface is None:
            raise ValueError("the document has no canvas (no H chunk): nothing to write")
        be.png(path)
    return be.surface


def surface_to_pil(surface):
    from PIL import Image
    w, h = surface.get_width(), surface.get_height()
    buf = bytes(surface.get_data())
    im = Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", surface.get_stride(), 1)
    return im.convert("RGB")
