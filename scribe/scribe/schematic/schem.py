"""SCHEM record: a schematic as parts + nets and/or explicit orthogonal wires.

Payload (the body of the length-prefixed SCHEM op; see SCHEM_SPEC.md):
  s ox, s oy           origin in canvas units
  u step               canvas units per schematic grid step (symbol scale = step / 8)
  b flags              0 IEC bodies | 1 RKM values (4k7) | 2 hop crossings | 3 hide refdes
                       | 4 hide values | 5 extension list follows | 6 nets follow | 7 wires follow
  u w, u h             extent in grid steps (placeholder box for receivers without the capability)
  [ext]                u n, n x (u tag, u len, body); unknown tags are skipped by length
                       tag 1: u tsize (label cap height, canvas units; default round(1.2 * step))
                       tag 2: symbol definition (user symbols, or a fallback for library types
                              the receiver may lack): u type, str name, str prefix, b label side,
                              s x0 s y0 s x1 s y1 (body box, symbol units), u npins,
                              npins x (str pin, s gx, s gy (pin grid), b dir 0 L 1 R 2 U 3 D),
                              u len, SCRIBE drawing ops (0 = draw the box)
  u nparts, parts      u type (sid - 256) | b o | s dx s dy (grid, from previous part)
                       | [u param] [pin names] | [value] | [u refnum]
      o: bits 0-1 rotation (x90 deg clockwise), bit 2 mirror (x -> -x before rotation),
         bits 3-4 value kind (0 none, 1 number, 2 text, 3 number + text),
         bit 5 explicit reference number, bit 6 labels on the opposite side, bit 7 param
  nets:  u n, n x ( u (k << 1 | named) [str name]  u pin0  (k-1) x u (gap-1) )
         pin = global pin index (pins numbered part by part in library order)
  wires: u n, n x ( u (nseg << 2 | startpin << 1 | vertical_first)
                    startpin ? u pin : s dx s dy (from the previous wire end)
                    nseg x s length (grid steps, alternating H/V) )
         nseg = 0: free polyline  u k, k x (s dx, s dy)
"""
from __future__ import annotations
import math
from .. import format as F
from .symlib import REG, BY_NAME, ic_unpack
from . import values as V
from . import v02

FL_IEC, FL_RKM, FL_HOP, FL_NOREF, FL_NOVAL, FL_EXT, FL_NETS, FL_WIRES = (1 << i for i in range(8))
SIDES = {"n": (0, -1), "e": (1, 0), "s": (0, 1), "w": (-1, 0)}


class CustomSym:
    """A symbol defined inside the payload (ext tag 2): user symbol or fallback body."""
    klass, cat, unit, param, desc = "part", "user", None, None, "user symbol"

    def __init__(self, idx, name, prefix="U", label="n", box=(-16, -16, 16, 16), pins=(), ops=None):
        self.idx, self.name, self.prefix, self.label = idx, name, prefix, label
        self.box, self.pin_list, self.body = tuple(box), [tuple(p) for p in pins], ops
        self._cache = {}

    def pins(self, param=None):
        return self.pin_list

    def build(self, style="ieee", param=None):
        if style not in self._cache:
            from .draw import D
            d = D(style)
            d.label_side = self.label
            x0, y0, x1, y1 = self.box
            if self.body:
                d.ops.extend(self.body); d._bb((x0, y0), (x1, y1))
            else:
                d.rect(x0, y0, x1 - x0, y1 - y0)
                d.text(0, (y0 + y1) / 2 + 3, self.name[:8], size=6, align=1)
            for name, x, y, dr in self.pin_list:
                # stub from the box edge to the pin
                ex, ey = min(max(x, x0), x1), min(max(y, y0), y1)
                if (ex, ey) != (x, y):
                    d.line(ex, ey, x, y)
                d.pin(name, x, y, dr)
            self._cache[style] = d
        return self._cache[style]


class Part:
    def __init__(self, name, x, y, rot=0, mirror=False, value=None, ref=None, flip=False, param=None,
                 pinnames=None, unit=0, sym=None):
        self.sym = sym if sym is not None else BY_NAME[name]
        self.unit = unit
        self.x, self.y, self.rot, self.mirror = x, y, rot % 4, mirror
        if isinstance(value, str) and value not in V.PART_IDX and self.sym.klass != "label":
            num = V.parse_value(value)
            if num is not None:
                value = num
            elif " " in value and V.parse_value(value.split(" ", 1)[0]) is not None:
                a, b = value.split(" ", 1)
                value = (V.parse_value(a), b)
        self.value, self.ref, self.flip, self.param = value, ref, flip, param
        self.pinnames = pinnames
        self.refname = ""

    # geometry -------------------------------------------------------------
    def tf(self, px, py):
        """symbol units -> grid-relative symbol units (rotated / mirrored)"""
        if self.mirror:
            px = -px
        for _ in range(self.rot):
            px, py = -py, px
        return px, py

    def pins(self):
        return self.sym.pins(self.param)

    def pin_grid(self, i):
        name, px, py, d = self.pins()[i]
        tx, ty = self.tf(px, py)
        return (self.x + round(tx / 8), self.y + round(ty / 8))

    def pin_dir(self, i):
        d = self.pins()[i][3]
        v = {"L": (-1, 0), "R": (1, 0), "U": (0, -1), "D": (0, 1)}[d]
        return tuple(int(round(c)) for c in self.tf(*v))

    def pin_index(self, name):
        for i, p in enumerate(self.pins()):
            if p[0] == name:
                return i
        raise KeyError(f"{self.sym.name} has no pin {name!r}: {[p[0] for p in self.pins()]}")


class _WirePart(Part):
    """Use the core catalog's available bodies when resolving received pin references and NOEXT."""

    def pins(self):
        if isinstance(self.sym, CustomSym):
            pins = self.sym.pin_list
        else:
            body = v02.library_body(self.sym.idx, "ieee", self.param)
            pins = body["pins"] if body else ()
        if not pins and self.sym.name == "ic" and self.param is not None:
            return BY_NAME["ic"].pins(self.param)
        return pins

    def wire_box(self, style):
        if isinstance(self.sym, CustomSym):
            box, pins = self.sym.box, self.sym.pin_list
        else:
            body = v02.library_body(self.sym.idx, style, self.param)
            box, pins = (body["box"], body["pins"]) if body else ((-16, -12, 16, 12), ())
        if not pins and self.sym.name == "ic" and self.param is not None:
            left, right, top, bottom, width = ic_unpack(self.param)
            x, y = 8 * width, 8 * max(left, right, 1)
            return (-x - 16 * bool(left), -y - 16 * bool(top),
                    x + 16 * bool(right), y + 16 * bool(bottom))
        return box


class Schematic:
    def __init__(self, origin=(0, 0), step=6, style="ieee", rkm=False, hops=False, tsize=None,
                 hide_ref=False, hide_val=False):
        self.origin, self.step, self.style, self.rkm, self.hops = origin, step, style, rkm, hops
        self.tsize, self.hide_ref, self.hide_val = tsize, hide_ref, hide_val
        self.parts: list[Part] = []
        self.nets: list[tuple] = []      # (name or None, [(part_idx, pin_idx)])
        self.wires: list[list] = []      # [[(gx, gy), ...]]
        self.names = {}
        self.symdefs = {}                # type index -> CustomSym (sent in ext tag 2)

    def define(self, name, pins, box=None, ops=None, prefix="U", label="n", idx=None):
        """Define a user symbol. pins: [(name, x, y, dir)] in symbol units (multiples of 8).
        ops: optional SCRIBE drawing ops (symbol units); default draws the box. Returns its name;
        place it with add(name, ...). Type index defaults to the private range from 1024."""
        if idx is None:
            idx = max([1023] + list(self.symdefs)) + 1
        if box is None:
            xs = [p[1] for p in pins] + [-16, 16]; ys = [p[2] for p in pins] + [-16, 16]
            box = (min(xs) + 8, min(ys) + 8, max(xs) - 8, max(ys) - 8)
        cs = CustomSym(idx, name, prefix, label, box, pins, ops)
        self.symdefs[idx] = cs
        return name

    def _sym(self, name):
        for cs in self.symdefs.values():
            if cs.name == name:
                return cs
        return None

    # building ---------------------------------------------------------------
    def add(self, name, x, y, key=None, **kw):
        p = Part(name, x, y, sym=self._sym(name), **kw)
        self.parts.append(p)
        if key:
            self.names[key] = len(self.parts) - 1
        return len(self.parts) - 1

    def ref(self, s):
        """'R1.2' / 'Q1.B' / part key -> (part_idx, pin_idx)"""
        k, _, pin = s.rpartition(".")
        i = self.names[k]
        return i, self.parts[i].pin_index(pin)

    def net(self, *pins, name=None):
        self.nets.append((name, [self.ref(p) if isinstance(p, str) else p for p in pins]))

    def wire(self, *pts):
        """points: (gx, gy) or 'KEY.PIN'"""
        out = []
        for p in pts:
            if isinstance(p, str):
                i, j = self.ref(p)
                p = self.parts[i].pin_grid(j)
            out.append(tuple(p))
        self.wires.append(out)

    # numbering ----------------------------------------------------------------
    def extent(self, with_wires=True):
        """(w, h): size in grid steps of the box from the origin to the far edge of the parts (and wires),
        rounded up plus one step. Sent in the payload header so a receiver without the schematic
        capability can draw a placeholder box of the right size."""
        import math
        mx = my = 0.0
        for p in self.parts:
            x0, y0, x1, y1 = p.sym.build(self.style, p.param).bbox()
            for x in (x0, x1):
                for y in (y0, y1):
                    tx, ty = p.tf(x, y)
                    mx = max(mx, p.x + tx / 8)
                    my = max(my, p.y + ty / 8)
        if with_wires:
            for w in self.wires:
                for q in w:
                    mx, my = max(mx, q[0]), max(my, q[1])
        return max(1, math.ceil(mx) + 1), max(1, math.ceil(my) + 1)

    def pin_base(self):
        base, n = [], 0
        for p in self.parts:
            base.append(n); n += len(p.pins())
        return base, n

    def assign_refs(self):
        cnt = {}
        for p in self.parts:
            pre = p.sym.prefix
            if not pre or p.sym.klass != "part":
                p.refname = ""
                continue
            if p.ref is not None:
                cnt[pre] = p.ref
            else:
                cnt[pre] = cnt.get(pre, 0) + 1
            p.refname = f"{pre}{cnt[pre]}" + (" ABCDEFG"[p.unit] if p.unit else "")

    def pin_points(self):
        """{grid point: [(part, pin)]}"""
        out = {}
        for i, p in enumerate(self.parts):
            for j in range(len(p.pins())):
                out.setdefault(p.pin_grid(j), []).append((i, j))
        return out


# =============================================================== encoding
def _flags(s, nets, wires):
    f = (FL_IEC if s.style == "iec" else 0) | (FL_RKM if s.rkm else 0) | (FL_HOP if s.hops else 0)
    f |= (FL_NOREF if s.hide_ref else 0) | (FL_NOVAL if s.hide_val else 0)
    f |= (FL_EXT if (s.tsize or s.symdefs) else 0) | (FL_NETS if nets else 0) | (FL_WIRES if wires else 0)
    return f


def _auto_refs(s):
    """which parts need an explicit ref number (sender's numbering differs from auto)"""
    cnt, need = {}, []
    for p in s.parts:
        pre = p.sym.prefix
        if not pre or p.sym.klass != "part":
            need.append(False); continue
        auto = cnt.get(pre, 0) + 1
        if (p.ref is not None and p.ref != auto) or p.unit:
            need.append(True); cnt[pre] = p.ref
        else:
            need.append(False); cnt[pre] = auto
    return need


def cnt_auto(s, part):
    """auto number the part would get"""
    cnt = {}
    for p in s.parts:
        pre = p.sym.prefix
        if not pre or p.sym.klass != "part":
            continue
        cnt[pre] = p.ref if p.ref is not None else cnt.get(pre, 0) + 1
        if p is part:
            return cnt[pre]


def encode(s: Schematic, nets=True, wires=True) -> bytes:
    nets = nets and bool(s.nets)
    wires = wires and bool(s.wires)
    w = F.W()
    w.s(s.origin[0]); w.s(s.origin[1]); w.u(s.step); w.u8(_flags(s, nets, wires))
    ew, eh = s.extent(wires)
    w.u(ew); w.u(eh)                      # placeholder box (grid steps); skipped by decoders that render the schematic
    if s.tsize or s.symdefs:
        tags = []
        if s.tsize:
            x = F.W(); x.u(s.tsize); tags.append((1, x))
        for cs in s.symdefs.values():
            tags.append((2, _enc_symdef(cs)))
        w.u(len(tags))
        for tag, x in tags:
            w.u(tag); w.u(len(x.b)); w.raw(bytes(x.b))
    w.u(len(s.parts))
    px = py = 0
    need = _auto_refs(s)
    for p, nr in zip(s.parts, need):
        v = norm_value(p.value)
        vk = 0 if v is None else 2 if isinstance(v, str) else 3 if isinstance(v[0], tuple) else 1
        has_param = p.param is not None and p.param != p.sym.param
        o = p.rot | (4 if p.mirror else 0) | vk << 3 | (32 if nr else 0) | (64 if p.flip else 0) | (128 if has_param else 0)
        w.u(p.sym.idx); w.u8(o); w.s(p.x - px); w.s(p.y - py)
        px, py = p.x, p.y
        if has_param:
            w.u(p.param)
        if p.sym.name == "ic":
            names = p.pinnames or [""] * len(p.pins())
            for t in names:
                V.enc_pinname(w, t)
        if vk == 1:
            V.enc_me(w, *v)
        elif vk == 2:
            V.enc_text(w, v)
        elif vk == 3:
            V.enc_me(w, *v[0]); V.enc_text(w, v[1])
        if nr:
            w.u((p.ref if p.ref is not None else cnt_auto(s, p)) << 3 | p.unit)
    base, _ = s.pin_base()
    if nets:
        w.u(len(s.nets))
        for name, pins in s.nets:
            g = sorted(set(base[i] + j for i, j in pins))
            w.u(len(g) << 1 | (1 if name else 0))
            if name:
                w.str(name)
            prev = None
            for x in g:
                w.u(x if prev is None else x - prev - 1)
                prev = x
    if wires:
        pinpos = {}
        for i, p in enumerate(s.parts):
            for j in range(len(p.pins())):
                pinpos.setdefault(p.pin_grid(j), base[i] + j)
        w.u(len(s.wires))
        cur = (0, 0)
        for pts in s.wires:
            pts = simplify(pts)
            ortho = all(a[0] == b[0] or a[1] == b[1] for a, b in zip(pts, pts[1:]))
            alt = ortho and all((a[0] == b[0]) != (b[0] == c[0]) for a, b, c in zip(pts, pts[1:], pts[2:]))
            start = pts[0]
            sp = pinpos.get(start)
            if ortho and alt and len(pts) > 1:
                vfirst = pts[0][0] == pts[1][0]
                w.u((len(pts) - 1) << 2 | (2 if sp is not None else 0) | (1 if vfirst else 0))
                if sp is not None:
                    w.u(sp)
                else:
                    w.s(start[0] - cur[0]); w.s(start[1] - cur[1])
                for a, b in zip(pts, pts[1:]):
                    w.s((b[0] - a[0]) + (b[1] - a[1]))
            else:
                w.u(0); w.u(len(pts))
                for q in pts:
                    w.s(q[0] - cur[0]); w.s(q[1] - cur[1]); cur = q
            cur = pts[-1]
    return bytes(w.b)


_DIRS = "LRUD"


def _enc_symdef(cs):
    w = F.W()
    w.u(cs.idx); w.str(cs.name); w.str(cs.prefix); w.u8("nesw".index(cs.label) if cs.label in "nesw" else 0)
    for v in cs.box:
        w.s(round(v))
    w.u(len(cs.pin_list))
    for name, x, y, d in cs.pin_list:
        w.str(name); w.s(x // 8); w.s(y // 8); w.u8(_DIRS.index(d))
    if cs.body:
        x = F.W(); F.encode_ops(cs.body, x)
        w.u(len(x.b)); w.raw(bytes(x.b))
    else:
        w.u(0)
    return w


def _dec_symdef(r, *, table_work=None, logical=False):
    idx, name, prefix = r.u(), r.str(), r.str()
    label = "nesw"[r.u8() & 3]
    box = tuple(r.s() for _ in range(4))
    pins = []
    for _ in range(r.u()):
        pn = r.str(); x, y = r.s() * 8, r.s() * 8
        if logical and not (-(1 << 63) <= x < 1 << 63 and -(1 << 63) <= y < 1 << 63):
            raise ValueError("pin coordinate out of range")
        pins.append((pn, x, y, _DIRS[r.u8() & 3]))
    n = r.u()
    ops = None
    if n:
        body = r.raw(n)
        ops = F.decode_ops(F.R(body, fuel=r.fuel), len(body), table_work=table_work)
    return CustomSym(idx, name, prefix, label, box, pins, ops)


def simplify(pts):
    out = [pts[0]]
    for q in pts[1:]:
        if q == out[-1]:
            continue
        if len(out) >= 2:
            a, b = out[-2], out[-1]
            if (a[0] == b[0] == q[0]) or (a[1] == b[1] == q[1]):
                out[-1] = q
                continue
        out.append(q)
    return out


def _grid_add(value, delta):
    result = value + delta
    if not -(1 << 63) <= result < (1 << 63):
        raise ValueError("schematic coordinate out of range")
    return result


def decode(b: bytes, *, table_work=None, fuel=None) -> Schematic:
    return _read_scene(F.R(b, fuel=fuel), table_work, logical=isinstance(b, v02.LogicalBody))


def convert_v02(r, *, unpack, table_work=None):
    """Transcode placement and flags while the scene parser delimits the unchanged bytes."""
    out = F.W()
    scene = _read_scene(r, table_work, logical=True, out=out, unpack=unpack)
    _admit_scene(scene)
    return v02.LogicalBody(out.b) if unpack else bytes(out.b)


def _read_scene(r, table_work, *, logical, out=None, unpack=False):
    ox, oy, step = r.s(), r.s(), r.u()
    if logical and not step:
        raise ValueError("schematic render coordinate out of range")
    compact = noext = False
    if unpack:
        fl, compact, noext = v02.read_flags(r)
    else:
        fl = r.u8()
    if out is not None:
        out.s(ox)
        out.s(oy)
        out.u(step)
        if unpack:
            out.u8(fl)
        else:
            out.u(v02.packed_flags(fl))
    if noext:
        extent_at = len(out.b)
    else:
        ew, eh = r.u(), r.u()
        if not logical and (ew >= 1 << 63 or eh >= 1 << 63):
            raise ValueError("integer does not fit")
        if out is not None:
            out.u(ew)
            out.u(eh)
    ext_start = r.p
    s = Schematic((ox, oy), step, "iec" if fl & FL_IEC else "ieee", bool(fl & FL_RKM), bool(fl & FL_HOP),
                  hide_ref=bool(fl & FL_NOREF), hide_val=bool(fl & FL_NOVAL))
    if fl & FL_EXT:
        for _ in range(r.u()):
            tag, ln = r.u(), r.u()
            body = F.R(r.raw(ln), fuel=r.fuel)
            if tag == 1:
                try:
                    size = body.u()
                    if size or not logical:
                        s.tsize = size
                except F.ReceiveWorkLimit:
                    raise
                except ValueError:
                    if not logical:
                        raise
            elif tag == 2:
                cs = _dec_symdef(body, table_work=table_work, logical=logical)
                s.symdefs[cs.idx] = cs
            # other tags: skipped by length (forward compatible)
    if out is not None:
        out.raw(r.b[ext_start:r.p])
    n = r.u()
    if out is not None:
        out.u(n)
    px = py = 0
    part_type = _WirePart if logical else Part
    for _ in range(n):
        if unpack:
            t, o, dx, dy = v02.read_part(r, compact)
            v02.write_long(out, t, o, dx, dy)
        else:
            t, o, dx, dy = r.u(), r.u8(), r.s(), r.s()
            if out is not None:
                v02.write_part(out, t, o, dx, dy)
        tail = r.p
        px, py = _grid_add(px, dx), _grid_add(py, dy)
        info = s.symdefs.get(t) or (REG[t] if t < len(REG) else None)
        if info is None and logical:
            # Both catalog additions and unassigned wire ids retain their identity.
            info = CustomSym(t, "", box=(-16, -12, 16, 12),
                             ops=[("RECT", (-16, -12), 32, 24)])
        if info is None:
            raise ValueError(f"unknown schematic symbol index {t} (library 9 v1 has {len(REG)}; "
                             f"the sender should include a tag-2 definition)")
        param = r.u() if o & 128 else None
        p = part_type(info.name, px, py, o & 3, bool(o & 4), flip=bool(o & 64), param=param, sym=info)
        if info.name == "ic":
            p.pinnames = [V.dec_pinname(r, fallback=logical) for _ in range(len(p.pins()))]
        vk = o >> 3 & 3
        if vk == 1:
            p.value = V.dec_num(r)
        elif vk == 2:
            p.value = V.dec_text(r, fallback=logical)
        elif vk == 3:
            p.value = (V.dec_num(r), V.dec_text(r, fallback=logical))
        if o & 32:
            v = r.u(); p.ref, p.unit = v >> 3, v & 7
        s.parts.append(p)
        if out is not None:
            out.raw(r.b[tail:r.p])
    connections = r.p
    owner = []
    for i, p in enumerate(s.parts):
        count = len(p.pins())
        if logical:
            r.charge(count + 1)
        owner.extend((i, j) for j in range(count))
    if fl & FL_NETS:
        for _ in range(r.u()):
            h = r.u()
            name = r.str() if h & 1 else None
            k = h >> 1
            pins, prev = [], None
            for _ in range(k):
                delta = r.u()
                x = delta if prev is None else prev + 1 + delta
                if x > (1 << 64) - 1:
                    raise ValueError("schematic net pin index out of range")
                if not logical or x < len(owner):
                    pins.append(owner[x])
                prev = x
            s.nets.append((name, pins))
    if fl & FL_WIRES:
        cur = (0, 0)
        for _ in range(r.u()):
            h = r.u()
            nseg = h >> 2
            if nseg == 0:
                pts = []
                for _ in range(r.u()):
                    cur = (_grid_add(cur[0], r.s()), _grid_add(cur[1], r.s())); pts.append(cur)
            else:
                if h & 2:
                    pin = r.u()
                    st = cur
                    if not logical or pin < len(owner):
                        i, j = owner[pin]
                        x, y = s.parts[i].pin_grid(j)
                        st = (_grid_add(x, 0), _grid_add(y, 0))
                else:
                    st = (_grid_add(cur[0], r.s()), _grid_add(cur[1], r.s()))
                pts = [st]
                vert = bool(h & 1)
                for _ in range(nseg):
                    L = r.s()
                    x, y = pts[-1]
                    pts.append((x, _grid_add(y, L)) if vert else (_grid_add(x, L), y))
                    vert = not vert
            s.wires.append(pts)
            if pts:
                cur = pts[-1]
    if out is not None:
        out.raw(r.b[connections:r.end])
    if noext:
        size = F.W()
        for cells in _missing_extent(s):
            if cells >= 1 << 64:
                raise ValueError("SCHEM NOEXT extent out of range")
            size.u(cells)
        r.charge(len(out.b))
        out.b[extent_at:extent_at] = size.b
    return s


def _missing_extent(scene):
    # Round the symbol-relative edge before adding its integral grid position.
    right = bottom = 0
    for p in scene.parts:
        box = p.wire_box(scene.style)
        a = p.tf(box[0], box[1])
        b = p.tf(box[2], box[3])
        right = max(right, p.x + math.ceil(max(a[0], b[0]) / 8))
        bottom = max(bottom, p.y + math.ceil(max(a[1], b[1]) / 8))
    for wire in scene.wires:
        for x, y in wire:
            right, bottom = max(right, x), max(bottom, y)
    return right + 1, bottom + 1


def _admit_render_int(value):
    if not -(1 << 63) <= value < (1 << 63):
        raise ValueError("schematic render coordinate out of range")


def admit(body: bytes, *, table_work=None, fuel=None):
    """Check structural and projected integer limits without routing or emitting ops."""
    _admit_scene(decode(body, table_work=table_work, fuel=fuel))


def _admit_scene(scene):
    step = float(scene.step)
    sx, sy = (float(v) for v in scene.origin)
    # Match the emitter's width check where that projection is defined.
    if step:
        w = max(0.11 * step, 0.5)
        _admit_render_int(max(2 * w / (step / 8), 1.0))
    for part in scene.parts:
        _admit_render_int(sx + float(part.x) * step)
        _admit_render_int(sy + float(part.y) * step)
        _admit_render_int((step / 8) * 256)
        for idx in range(len(part.pins())):
            x, y = part.pin_grid(idx)
            _grid_add(x, 0)
            _grid_add(y, 0)
    for wire in scene.wires:
        if len(wire) < 2:
            continue
        for x, y in wire:
            _admit_render_int(sx + float(x) * step)
            _admit_render_int(sy + float(y) * step)
    _admit_render_int(float(scene.tsize) if scene.tsize else max(round(1.2 * step), 1))
    _admit_render_int(max(0.18 * step, 1.0))


# =============================================================== value numbers
def norm_value(v):
    """encoder-side value -> decoder-side form (m, e) / str / ((m, e), str)"""
    if v is None or isinstance(v, str):
        return v
    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str):
        return (norm_value(v[0]), v[1])
    if isinstance(v, tuple):
        return v
    return V.num_split(v)


def value_text(p, rkm=False):
    v = norm_value(p.value)
    if v is None:
        return ""
    unit = p.sym.unit
    show_unit = {"ohm": None, "F": None, "H": "H", "Hz": "Hz", "V": "V", "A": "A"}.get(unit)
    if isinstance(v, str):
        return v
    if isinstance(v[0], tuple):
        return V.fmt_num(*v[0], show_unit, rkm) + " " + v[1]
    out = V.fmt_num(*v, show_unit, rkm)
    if p.sym.name == "rail_up" and v[0] > 0:
        out = "+" + out
    return out


# =============================================================== connectivity
def segments(wires):
    segs = []
    for wi, pts in enumerate(wires):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                segs.append((wi, a, b))
    return segs


def _on_seg(p, a, b):
    if a[0] == b[0] == p[0]:
        return min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    if a[1] == b[1] == p[1]:
        return min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
    return False


def nodes(s: Schematic, wires=None, wire_map=None, use_nets=True):
    """Union-find connectivity of pins via wires. Returns list of sets of (part, pin)."""
    wires = s.wires if wires is None else wires
    parent = {}

    def f(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x

    def u(a, b):
        parent[f(a)] = f(b)
    pinpts = s.pin_points()
    for prs in pinpts.values():            # pins that touch are connected
        for pr in prs[1:]:
            u(("p",) + pr, ("p",) + prs[0])
    segs = segments(wires)
    for wi, pts in enumerate(wires):
        for q in pts:
            f(("w", wi))
        for end in (pts[0], pts[-1]):
            for pr in pinpts.get(end, []):
                u(("p",) + pr, ("w", wi))
            for wj, a, b in segs:
                if wj != wi and _on_seg(end, a, b):
                    u(("w", wi), ("w", wj))
    for name, pins in (s.nets if use_nets else ()):     # explicit nets
        for pr in pins[1:]:
            u(("p",) + tuple(pr), ("p",) + tuple(pins[0]))
    # power / ground symbols and net labels connect by name (global nets)
    for i, p in enumerate(s.parts):
        key = rail_key(p)
        if key is not None:
            u(("p", i, 0), ("rail",) + key)
    groups = {}
    for i, p in enumerate(s.parts):
        for j in range(len(p.pins())):
            groups.setdefault(f(("p", i, j)), set()).add((i, j))
    if wire_map is not None:
        roots = list(groups)
        for wi in range(len(wires)):
            r = f(("w", wi))
            wire_map[wi] = roots.index(r) if r in roots else None
    return [g for g in groups.values()]


def rail_key(p):
    """global-net key of a power/ground symbol or label, else None"""
    if p.sym.klass not in ("rail", "label"):
        return None
    if p.sym.name.startswith("ground"):
        return ("gnd", p.sym.name)
    v = norm_value(p.value)
    return ("name", repr(v))


def junctions(s: Schematic, wires):
    """Points that get a dot: wire arms + pins meeting at a connected point >= 3."""
    arms = {}
    ends = set()
    for pts in wires:
        pts = simplify(pts)
        ends.add(pts[0]); ends.add(pts[-1])
        for a, b in zip(pts, pts[1:]):
            arms.setdefault(a, set()).add(_dir(a, b)); arms.setdefault(b, set()).add(_dir(b, a))
    segs = segments(wires)
    pinpts = s.pin_points()
    dots = []
    for e in ends:
        a = set(arms.get(e, ()))
        for _, p, q in segs:
            if _on_seg(e, p, q) and e != p and e != q:
                a.add(_dir(e, p)); a.add(_dir(e, q))
        n = len(a) + len(pinpts.get(e, []))
        if n >= 3:
            dots.append(e)
    return sorted(set(dots))


def _dir(a, b):
    return ((b[0] > a[0]) - (b[0] < a[0]), (b[1] > a[1]) - (b[1] < a[1]))


def crossings(wires, dots):
    """interior H/V crossings that are not connections -> list of points"""
    segs = segments(wires)
    hs = [(a, b) for _, a, b in segs if a[1] == b[1]]
    vs = [(a, b) for _, a, b in segs if a[0] == b[0]]
    out = set()
    for a, b in hs:
        for c, d in vs:
            x, y = c[0], a[1]
            if min(a[0], b[0]) < x < max(a[0], b[0]) and min(c[1], d[1]) < y < max(c[1], d[1]):
                if (x, y) not in dots:
                    out.add((x, y))
    return sorted(out)


def to_netlist(s: Schematic, keep_wires=False):
    """copy of s whose connectivity is given as nets (derived from its wires)"""
    import copy
    t = copy.copy(s)
    t.parts = s.parts
    groups = [sorted(g) for g in nodes(s) if len(g) > 1]
    groups.sort(key=lambda g: g[0])
    t.nets = []
    for g in groups:
        at = {}
        for pr in g:
            at.setdefault(s.parts[pr[0]].pin_grid(pr[1]), []).append(pr)
        if len(at) < 2:
            continue                       # all pins touch: connected by geometry
        reps = []
        for pt, prs in at.items():
            rail = [q for q in prs if rail_key(s.parts[q[0]]) is not None]
            reps.append((rail or prs)[0])
        if all(rail_key(s.parts[q[0]]) is not None for q in reps) and \
                len({rail_key(s.parts[q[0]]) for q in reps}) == 1:
            continue                       # only same-named rails: connected by name
        t.nets.append((None, sorted(reps)))
    t.wires = list(s.wires) if keep_wires else []
    return t


def hybrid(s: Schematic, keep_pins):
    """netlist + explicit wires for the nets that contain any of keep_pins ('KEY.PIN')"""
    t = to_netlist(s)
    wm = {}
    groups = nodes(s, None, wm)
    keep = set()
    for kp in keep_pins:
        pr = s.ref(kp)
        keep |= {gi for gi, g in enumerate(groups) if pr in g}
    t.wires = [w for wi, w in enumerate(s.wires) if wm.get(wi) in keep]
    kept_pins = set().union(*[groups[g] for g in keep]) if keep else set()
    t.nets = [n for n in t.nets if not (set(n[1]) & kept_pins)]
    return t
