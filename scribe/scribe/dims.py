"""SCRIBE dimension annotations for 3D models (extension id 64, capability bit 8192).

Engineering dimensions travel as one ignorable extension op, `XOP 64`, right after the `M3_DRAW` they
annotate. Anchor points are ordinary model-space integers (the same units as the meshes), so the
receiver projects them with the same camera and rotation as the model and the dimension lines turn with
it. Values are never sent: the receiver measures the geometry, converts it to the display unit and
formats it. A sender may override the text, and may add a tolerance.

Wire format (normative text: SPEC section 13.1; an XOP payload is a sequence of items until its end):

    item   = b head (kind = head & 15, flags = head >> 4) body
    SETUP  kind 0   b (model_unit | display_unit << 3)  b (precision | text_size << 4)
                    [u multiplier x100 (flag 1)] [u design freq kHz (flag 2)]      flag 4: no unit suffix
    LIN    kind 1   3 s a (from pen)  3 s b (from a)  offset  [opts]               flags 0-2 offset mode, 8 opts
    CHAIN  kind 2   3 s base (from pen)  u (n << 2 | offset axis)  s offset  n x s gap  [opts]
                                                                                  flags 0-1 axis, 4 overall, 8 opts
    RAD    kind 3   3 s centre (from pen)  u r  b angle (1/256 turn)  [opts]       flag 1 diameter, 2-4 normal axis, 8 opts
    ANG    kind 4   3 s vertex (from pen)  3 s arm1  3 s arm2 (from vertex)  u arc radius  [opts]   flag 8 opts
    NOTE   kind 5   3 s anchor (from pen)  s dx  s dy (canvas units)  str text    flag 1 arrowhead, 2 no leader
    PARAM  kind 6   [str title (flag 1)]  u x  u y  u n  n x entry                  flag 2: x is the right edge
    EXT    kind 15  u len  bytes (skipped by length)
    opts   = b mask [b unit] [b precision] [u tol] [u tol+ u tol-] [str text]
             mask bit0 unit, bit1 precision, bit2 +/- tolerance, bit3 +tol/-tol, bit4 text ("<>" = measured value),
             bit5 reference (parentheses), bit6 toggle the unit suffix
Kinds 7-14 are reserved: a receiver stops reading the payload at the first one it does not know.
"""
from __future__ import annotations

import math

from . import format as F
from . import hershey

EXT_ID = 64
CAP_DIMS = 8192
MAX_DIM_LABEL_BYTES = 4096
DIM_LABEL_NOTICE = "Dimension label exceeds the receiver limit; label omitted."

UNIT_NAMES = ["mm", "cm", "m", "in", "ft", "λ", "km", "mil"]
UNIT_MM = [1.0, 10.0, 1000.0, 25.4, 304.8, None, 1e6, 0.0254]
MM, CM, M, IN, FT, LAM, KM, MIL = range(8)
C_MM_MHZ = 299792.458      # mm * MHz: wavelength in mm = C / f(MHz)

K_SETUP, K_LIN, K_CHAIN, K_RAD, K_ANG, K_NOTE, K_PARAM, K_EXT = 0, 1, 2, 3, 4, 5, 6, 15
KIND_NAMES = {0: "SETUP", 1: "LIN", 2: "CHAIN", 3: "RAD", 4: "ANG", 5: "NOTE", 6: "PARAM", 15: "EXT"}

# registered PARAM keys (core 1-47). type: u/s scaled by `scale`, enum index, or str.
# key: (label, type, scale/enum list, unit text)
MATERIALS = ["aluminium", "copper", "steel", "galvanized steel", "stainless steel", "brass",
             "fibreglass", "PVC", "copper-clad steel", "wood"]
POLARIZATION = ["horizontal", "vertical", "RHCP", "LHCP", "slant 45"]
MATCHES = ["direct 50 ohm", "gamma", "hairpin", "beta", "T-match", "1:1 balun", "4:1 balun",
           "9:1 unun", "49:1 unun", "folded dipole", "none"]
PARAMS = {
    1: ("Freq", "u", 1, "kHz"),            # shown in MHz
    2: ("Gain", "s", 0.1, "dBd"),
    3: ("Gain", "s", 0.1, "dBi"),
    4: ("F/B", "u", 0.1, "dB"),
    5: ("SWR", "u", 0.01, ":1"),
    6: ("Feed Z", "u", 0.1, "Ω"),
    7: ("Element dia", "u", 0.01, "mm"),
    8: ("Material", "enum", MATERIALS, ""),
    9: ("H beamwidth", "u", 1, "°"),
    10: ("V beamwidth", "u", 1, "°"),
    11: ("Boom", "str", None, ""),
    12: ("Height", "u", 0.01, "m"),
    13: ("Polarization", "enum", POLARIZATION, ""),
    14: ("Bandwidth", "u", 1, "kHz"),
    15: ("Weight", "u", 1, "g"),            # shown in kg above 1 kg
    16: ("Rated wind", "u", 1, "km/h"),
    17: ("Match", "enum", MATCHES, ""),
    18: ("Source", "str", None, ""),
    19: ("Note", "str", None, ""),
    20: ("Takeoff", "u", 0.1, "°"),
    21: ("Elements", "u", 1, ""),
    22: ("Max power", "u", 1, "W"),
    23: ("Wire", "u", 1, "AWG"),
    24: ("Sections", "u", 1, ""),
    25: ("Radials", "u", 1, ""),
    26: ("Model", "u", 1, ""),             # equipment dictionary code (index << 4 | category), SPEC 29
}
PARAM_KEYS = {v[0] + (" " + v[3] if k in (2, 3) else ""): k for k, v in PARAMS.items()}
KEY_NAMES = {1: "FREQ", 2: "GAIN_DBD", 3: "GAIN_DBI", 4: "FB", 5: "SWR", 6: "FEED_Z", 7: "ELEM_DIA", 8: "MATERIAL",
             9: "BEAM_H", 10: "BEAM_V", 11: "BOOM", 12: "HEIGHT", 13: "POL", 14: "BANDWIDTH", 15: "WEIGHT",
             16: "WIND", 17: "MATCH", 18: "SOURCE", 19: "NOTE", 20: "TAKEOFF", 21: "ELEMENTS", 22: "POWER",
             23: "AWG", 24: "SECTIONS", 25: "RADIALS", 26: "EQUIP"}
KEY_BY_NAME = {v: k for k, v in KEY_NAMES.items()}


# ------------------------------------------------------------------ binary codec
def _p3(w, p, pen):
    for i in range(3):
        w.s(p[i] - pen[i])


def _r3(r, pen):
    return tuple(F._checked_i64(coord + r.s()) for coord in pen)


def _opts_enc(w, o):
    o = o or {}
    m = 0
    if "unit" in o:
        m |= 1
    if "prec" in o:
        m |= 2
    if "tol" in o:
        m |= 4
    if "tolpm" in o:
        m |= 8
    if "text" in o:
        m |= 16
    if o.get("ref"):
        m |= 32
    if o.get("suffix"):
        m |= 64
    w.u8(m)
    if m & 1:
        w.u8(o["unit"])
    if m & 2:
        w.u8(o["prec"])
    if m & 4:
        w.u(o["tol"])
    if m & 8:
        w.u(o["tolpm"][0])
        w.u(o["tolpm"][1])
    if m & 16:
        w.str(o["text"])


def _opts_dec(r):
    m = r.u8()
    o = {}
    if m & 1:
        o["unit"] = r.u8()
    if m & 2:
        o["prec"] = r.u8()
    if m & 4:
        o["tol"] = r.u()
    if m & 8:
        o["tolpm"] = (r.u(), r.u())
    if m & 16:
        o["text"] = r.str()
    if m & 32:
        o["ref"] = True
    if m & 64:
        o["suffix"] = True
    return o


def encode_items(items) -> bytes:
    """items: tuples as documented on the `Dim*` constructors below -> XOP 64 payload bytes."""
    w = F.W()
    pen = (0, 0, 0)
    for it in items:
        k = it[0]
        if k == "SETUP":
            _, unit, disp, prec, tsize, mult, freq, nosuffix = it
            fl = (1 if mult else 0) | (2 if freq else 0) | (4 if nosuffix else 0)
            w.u8(K_SETUP | fl << 4)
            w.u8(unit | disp << 3)
            w.u8(prec | tsize << 4)
            if mult:
                w.u(mult)
            if freq:
                w.u(freq)
        elif k == "LIN":
            _, a, b, off, opts = it
            mode, extra = _off_mode(off)
            w.u8(K_LIN | (mode | (8 if opts else 0)) << 4)
            _p3(w, a, pen)
            _p3(w, b, a)
            for v in extra:
                w.s(v)
            if opts:
                _opts_enc(w, opts)
            pen = b
        elif k == "CHAIN":
            _, axis, base, oaxis, d, gaps, overall, opts = it
            w.u8(K_CHAIN | (axis | (4 if overall else 0) | (8 if opts else 0)) << 4)
            _p3(w, base, pen)
            w.u(len(gaps) << 2 | oaxis)
            w.s(d)
            for g in gaps:
                w.s(g)
            if opts:
                _opts_enc(w, opts)
            pen = base
        elif k == "RAD":
            _, diam, axis, c, r_, ang, opts = it
            w.u8(K_RAD | ((1 if diam else 0) | axis << 1 | (8 if opts else 0)) << 4)
            _p3(w, c, pen)
            w.u(r_)
            w.u8(ang & 255)
            if opts:
                _opts_enc(w, opts)
            pen = c
        elif k == "ANG":
            _, v, p1, p2, arc, opts = it
            w.u8(K_ANG | (8 if opts else 0) << 4)
            _p3(w, v, pen)
            _p3(w, p1, v)
            _p3(w, p2, v)
            w.u(arc)
            if opts:
                _opts_enc(w, opts)
            pen = v
        elif k == "NOTE":
            _, anchor, dx, dy, text, flags = it
            w.u8(K_NOTE | (flags & 7) << 4)
            _p3(w, anchor, pen)
            w.s(dx)
            w.s(dy)
            w.str(text)
            pen = anchor
        elif k == "PARAM":
            _, title, x, y, right, entries = it
            w.u8(K_PARAM | ((1 if title else 0) | (2 if right else 0)) << 4)
            if title:
                w.str(title)
            w.u(x)
            w.u(y)
            w.u(len(entries))
            for key, val in entries:
                if isinstance(key, str):
                    w.u8(0)
                    w.str(key)
                    w.str(str(val))
                else:
                    meta = PARAMS[key]
                    if meta[1] == "str" or isinstance(val, str):
                        w.u8(key | 128)
                        w.str(str(val))
                    else:
                        w.u8(key)
                        (w.s if meta[1] == "s" else w.u)(int(val))
        elif k == "EXT":
            w.u8(K_EXT)
            w.u(len(it[1]))
            w.raw(it[1])
        else:
            raise ValueError(f"unknown dimension item {k}")
    return bytes(w.b)


def _off_mode(off):
    if off is None:
        return 0, ()
    from operator import index
    try:
        parts = tuple(off)
        if len(parts) == 2 and parts[0] in ("x", "y", "z"):
            mode, values = "xyz".index(parts[0]) + 1, parts[1:]
        elif len(parts) == 3:
            mode, values = 4, parts
        else:
            raise ValueError
        return mode, tuple(F._checked_i64(index(n)) for n in values)
    except (TypeError, ValueError, OverflowError) as error:
        raise ValueError("LIN offset must be an axis and distance or a three-integer vector") from error


def decode_items(data: bytes, *, fuel=None):
    """XOP 64 payload -> list of item tuples (absolute coordinates). Stops at an unknown kind."""
    r = F.R(data, fuel=fuel)
    out = []
    pen = (0, 0, 0)
    while r.more():
        head = r.u8()
        k, fl = head & 15, head >> 4
        try:
            if k == K_SETUP:
                a = r.u8()
                b = r.u8()
                mult = r.u() if fl & 1 else 0
                freq = r.u() if fl & 2 else 0
                out.append(("SETUP", a & 7, a >> 3 & 7, b & 15, b >> 4, mult, freq, bool(fl & 4)))
            elif k == K_LIN:
                a = _r3(r, pen)
                b = _r3(r, a)
                mode = fl & 7
                off = None if mode == 0 else (("xyz"[mode - 1], r.s()) if mode <= 3 else tuple(r.s() for _ in range(3)))
                out.append(("LIN", a, b, off, _opts_dec(r) if fl & 8 else None))
                pen = b
            elif k == K_CHAIN:
                base = _r3(r, pen)
                v = r.u()
                d = r.s()
                gaps = [r.s() for _ in range(v >> 2)]
                out.append(("CHAIN", fl & 3, base, v & 3, d, gaps, bool(fl & 4), _opts_dec(r) if fl & 8 else None))
                pen = base
            elif k == K_RAD:
                c = _r3(r, pen)
                rr = r.u()
                ang = r.u8()
                out.append(("RAD", bool(fl & 1), fl >> 1 & 3, c, rr, ang, _opts_dec(r) if fl & 8 else None))
                pen = c
            elif k == K_ANG:
                v = _r3(r, pen)
                p1 = _r3(r, v)
                p2 = _r3(r, v)
                arc = r.u()
                out.append(("ANG", v, p1, p2, arc, _opts_dec(r) if fl & 8 else None))
                pen = v
            elif k == K_NOTE:
                anchor = _r3(r, pen)
                dx, dy = r.s(), r.s()
                out.append(("NOTE", anchor, dx, dy, r.str(), fl & 7))
                pen = anchor
            elif k == K_PARAM:
                title = r.str() if fl & 1 else None
                x, y, n = r.u(), r.u(), r.u()
                ents = []
                for _ in range(n):
                    key = r.u8()
                    if key == 0:
                        ents.append((r.str(), r.str()))
                    else:
                        meta = PARAMS.get(key & 127)
                        if key & 128 or (meta and meta[1] == "str"):
                            ents.append((key & 127, r.str()))
                        elif meta is None:
                            raise ValueError("unknown PARAM key")   # cannot skip: stop reading
                        else:
                            ents.append((key, r.s() if meta[1] == "s" else r.u()))
                out.append(("PARAM", title, x, y, bool(fl & 2), ents))
            elif k == K_EXT:
                out.append(("EXT", r.raw(r.u())))
            else:
                out.append(("STOP", k))
                break
        except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
            raise
        except ValueError:
            out.append(("STOP", k))
            break
    return out


def describe(data: bytes) -> str:
    """One-line human summary for the assembly listing."""
    parts = []
    for it in decode_items(data):
        k = it[0]
        if k == "LIN":
            parts.append(f"LIN {it[1]}->{it[2]}" + (f" off {it[3]}" if it[3] else ""))
        elif k == "CHAIN":
            parts.append(f"CHAIN {'xyz'[it[1]]} x{len(it[5])}" + (" +overall" if it[6] else ""))
        elif k == "RAD":
            parts.append(("DIA" if it[1] else "RAD") + f" r={it[4]}")
        elif k == "PARAM":
            parts.append(f"PARAM {len(it[5])} rows")
        else:
            parts.append(k)
    return "dims: " + "; ".join(parts)


# ------------------------------------------------------------------ measuring and formatting
def unit_factor(model_unit, mult, disp, freq_khz):
    """display value = model length * factor"""
    mm = UNIT_MM[model_unit if model_unit != LAM else MM] * (mult / 100 if mult else 1.0)
    if disp == LAM:
        if not freq_khz:
            return mm / 1.0, MM          # no frequency: cannot express in wavelengths, fall back to mm
        return mm / (C_MM_MHZ / (freq_khz / 1000)), LAM
    if not 0 <= disp < len(UNIT_MM):      # unknown unit code: millimetres
        disp = MM
    return mm / UNIT_MM[disp], disp


def fmt_num(v, prec):
    s = f"{v:.{prec}f}"
    if s.startswith("-0") and float(s) == 0:
        s = s[1:]
    return s


class Setup:
    def __init__(self, it=None):
        self.model_unit, self.disp, self.prec, self.tsize = MM, MM, 0, 0
        self.mult, self.freq, self.nosuffix = 0, 0, False
        if it:
            _, self.model_unit, self.disp, self.prec, self.tsize, self.mult, self.freq, self.nosuffix = it

    @property
    def text_size(self):
        return 7.0 if self.tsize == 0 else 4.0 + self.tsize


def _utf8_size(text):
    total = 0
    for ch in text:
        n = ord(ch)
        total += 1 if n < 0x80 else 2 if n < 0x800 else 3 if n < 0x10000 else 4
    return total


def _warn_label(warn):
    if warn is not None and DIM_LABEL_NOTICE not in warn:
        warn.append(DIM_LABEL_NOTICE)


def _fit_label(text, *, spend=None, warn=None):
    if len(text) > MAX_DIM_LABEL_BYTES:
        _warn_label(warn)
        return False
    if spend is not None and not spend(len(text)):
        return False
    if _utf8_size(text) > MAX_DIM_LABEL_BYTES:
        _warn_label(warn)
        return False
    return True


def value_text(measure, setup: Setup, opts=None, kind="len", *, prefix="", spend=None, warn=None):
    """The label the receiver draws for a measured length (model units) or angle (degrees, kind 'ang')."""
    o = opts or {}
    if kind == "ang":
        prec = o.get("prec", 0)
        num, unit = fmt_num(measure, prec), "°"
        tail = "°"
    else:
        f, disp = unit_factor(setup.model_unit, setup.mult, o.get("unit", setup.disp), setup.freq)
        prec = o.get("prec", setup.prec if disp != LAM else max(setup.prec, 2))
        num = fmt_num(measure * f, prec)
        show = setup.nosuffix == bool(o.get("suffix"))      # the flag toggles the document default
        unit = (" " + UNIT_NAMES[disp]) if show else ""
        tail = unit
    scale = 10 ** prec
    if "tol" in o:
        body = f"{num}{'' if kind == 'ang' else ''} ±{fmt_num(o['tol'] / scale, prec)}{tail}"
    elif "tolpm" in o:
        body = f"{num} +{fmt_num(o['tolpm'][0] / scale, prec)}/-{fmt_num(o['tolpm'][1] / scale, prec)}{tail}"
    else:
        body = num + (unit if kind != "ang" else "°")
    text = o.get("text")
    wrap = bool(o.get("ref"))
    body_bytes = _utf8_size(body)
    out_bytes = _utf8_size(prefix) + 2 * wrap
    if text is None:
        out_bytes += body_bytes
    else:
        # '<>' is two bytes and the measurement is never empty. Even if
        # every source pair shrank to one byte, this source cannot fit.
        if len(text) > 2 * MAX_DIM_LABEL_BYTES:
            _warn_label(warn)
            return ""
        if spend is not None and not spend(2 * len(text)):
            return ""
        slots = text.count("<>")
        out_bytes += _utf8_size(text) - 2 * slots + body_bytes * slots
    if out_bytes > MAX_DIM_LABEL_BYTES:
        _warn_label(warn)
        return ""
    if spend is not None and not spend(out_bytes):
        return ""
    if text is not None:
        body = text.replace("<>", body)
    if wrap:
        body = f"({body})"
    return prefix + body


def param_text(key, val):
    if key not in PARAMS:          # a key from a newer writer, or a damaged stream
        return f"param {key}", str(val)
    label, typ, scale, unit = PARAMS[key]
    if isinstance(val, str):
        return label, val
    if typ == "enum":
        return label, scale[val] if val < len(scale) else f"#{val}"
    if key == 26:                              # equipment dictionary link (equip.py)
        from . import equip as _E
        cat, idx = _E.split_code(val)
        d = _E.load()
        e = d.entry(cat, idx) if cat in _E.CAT_NAME else None
        return label, _E.entry_name(_E.CAT_NAME[cat], e) if e else f"unknown model #{idx} (dict v{d.version})"
    if key == 1:
        mhz = val / 1000
        s = f"{mhz:.3f}".rstrip("0")
        s += "0" if s.endswith(".") else ""
        return label, s + " MHz"
    if key == 15:
        return label, (f"{val / 1000:.1f} kg" if val >= 1000 else f"{val} g")
    if key == 5:
        return label, f"{val * scale:.2f}:1"
    v = val * scale
    if key in (2, 3):
        return label, f"{v:.1f} {unit}"
    if isinstance(scale, float):
        s = f"{v:.2f}".rstrip("0").rstrip(".")
    else:
        s = str(v)
    return label, s + ((" " + unit) if unit else "")


# ------------------------------------------------------------------ text strokes (Hershey + a few drafting glyphs)
def _arc_pts(cx, cy, r, a0, a1, n=12):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


_SPECIAL = {
    "°": (14, [_arc_pts(7, -16, 5, 0, 360, 14)]),
    "±": (18, [[(9, -19), (9, -7)], [(3, -13), (15, -13)], [(3, -2), (15, -2)]]),
    "⌀": (24, [_arc_pts(12, -10.5, 8.5, 0, 360, 18), [(4, -1), (20, -20)]]),
    "Ω": (22, [_arc_pts(11, -10, 8.2, 220, -40, 16)[:], [(2, 0), (7.5, 0), (7.1, -2.2)], [(14.9, -2.2), (14.5, 0), (20, 0)]]),
    "λ": (20, [[(3, -21), (17, 0)], [(10.5, -10.5), (3, 0)]]),
}


def _glyphs(s: str):
    font = hershey.font(0)
    for ch in s:
        simple = _SPECIAL.get(ch)
        if simple is not None:
            width, strokes = simple
            yield width, strokes, 0, 0
        else:
            glyph = next(font.glyphs_for_text(ch), None)
            if glyph is not None:
                yield glyph.char_width, glyph.strokes, -glyph.left_offset, -9


def lay(s: str):
    """Layout admitted labels in Hershey units without caching sender text."""
    x = 0.0
    strokes = []
    for width, glyph, dx, dy in _glyphs(s):
        strokes.extend([[(px + dx + x, py + dy) for px, py in line] for line in glyph])
        x += width
    return x, strokes


def labels(data: bytes):
    """The text the receiver must draw for each item of an XOP 64 payload, in order: [(kind, text)].
    This is the conformance surface for viewers: labels are computed, never sent."""
    out = []
    setup = Setup()
    for item in decode_items(data):
        k = item[0]
        if k == "SETUP":
            setup = Setup(item)
        elif k == "LIN":
            out.append(("LIN", value_text(_len(_sub(item[2], item[1])), setup, item[4])))
        elif k == "CHAIN":
            _, axis, base, _oa, _d, gaps, overall, opts = item
            out += [("CHAIN", value_text(abs(g), setup, opts)) for g in gaps]
            if overall and len(gaps) > 1:
                out.append(("CHAIN", value_text(abs(sum(gaps)), setup, opts)))
        elif k == "RAD":
            out.append(("RAD", value_text(2 * item[4] if item[1] else item[4], setup, item[6], prefix="\u2300" if item[1] else "R")))
        elif k == "ANG":
            _, v, p1, p2, _arc, opts = item
            a, b = _sub(p1, v), _sub(p2, v)
            c = max(-1.0, min(1.0, _dot(_unit(a), _unit(b))))
            out.append(("ANG", value_text(math.degrees(math.acos(c)), setup, opts, "ang")))
        elif k == "NOTE":
            out.append(("NOTE", item[4]))
        elif k == "PARAM":
            out.append(("PARAM", [param_text(a, b) if isinstance(a, int) else (a, str(b)) for a, b in item[5]]))
    return out


# ------------------------------------------------------------------ drawing (reference renderer)
def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _mul(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _len(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _len(a) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


AXES = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
PLANE = {0: (1, 2), 1: (2, 0), 2: (0, 1)}        # normal axis -> (u, v) axes of the circle plane


class _Ctx:
    def __init__(self, it, st, d3):
        from .render import mscale
        self.it, self.st, self.d3 = it, st, d3
        self.setup = Setup()
        self.m = st["m"]
        self.k = mscale(self.m)
        a = st["alpha"]
        self.line_paint = it.paint(st["stroke"], self.m, a) or ("solid", (255, 200, 0, 255))
        self.text_paint = it.paint(st["tcolor"], self.m, a) or self.line_paint
        self.halo = getattr(it, "bg_rgba", None)
        self.ls = dict(st)
        self.ls["capjoin"] = 5
        self.ls["dash"] = ()
        self.ts = dict(st)
        self.ts["capjoin"] = 1 | (1 << 2)
        self.ts["dash"] = ()


    # --- projection
    def P(self, p):
        matrix, distance, (cx, cy), scale = self.d3
        x, y, _z = self.it.scene.to_screen(matrix, p, cx, cy, scale, distance=distance)
        return (x, y)

    # --- primitives (screen space before the object matrix)
    def stroke(self, pts, width=0.6, dash=None, closed=False):
        from .render import tf_segs
        segs = [("M", pts[0])] + [("L", p) for p in pts[1:]] + ([("Z",)] if closed else [])
        ls = self.ls
        if dash:
            ls = dict(ls)
            ls["dash"] = dash
        self.it.be.clips = self.st["clips"]
        self.it.be.draw(tf_segs(self.m, segs), None, self.line_paint, width * self.k, ls, False)

    def fill_poly(self, pts):
        from .render import tf_segs
        segs = [("M", pts[0])] + [("L", p) for p in pts[1:]] + [("Z",)]
        self.it.be.clips = self.st["clips"]
        self.it.be.draw(tf_segs(self.m, segs), self.line_paint, self.line_paint, 0.3 * self.k, self.ls, False)

    def arrow(self, tip, toward, size=None):
        """filled arrowhead with its tip at `tip`, opening away from `toward`"""
        L = size or self.setup.text_size * 0.75
        dx, dy = toward[0] - tip[0], toward[1] - tip[1]
        n = math.hypot(dx, dy) or 1.0
        ux, uy = dx / n, dy / n
        bx, by = tip[0] + ux * L, tip[1] + uy * L
        hw = L * 0.28
        self.fill_poly([tip, (bx - uy * hw, by + ux * hw), (bx + uy * hw, by - ux * hw)])

    def text(self, s, x, y, ang=0.0, align="c", size=None, mid=True):
        if not s:
            return
        from .render import tf_segs
        if not _fit_label(s, spend=self.it.spend, warn=self.it.warnings):
            return
        segments = sum(max(2, len(line)) for _, strokes, _, _ in _glyphs(s) for line in strokes)
        # Prepay the stroke geometry, transforming it and both backend passes.
        if not self.it.draw_work(self.ts, segments, copies=4 if self.halo else 3):
            return
        size = size or self.setup.text_size
        w, strokes = lay(s)
        kk = size / 21.0
        ax = {"l": 0.0, "c": w / 2, "r": w}[align]
        c, sn = math.cos(ang), math.sin(ang)
        segs = []
        for st_ in strokes:
            pts = []
            for px, py in st_:
                u = (px - ax) * kk
                v = (py + (10.5 if mid else 0.0)) * kk
                pts.append((x + u * c - v * sn, y + u * sn + v * c))
            segs.append(("M", pts[0]))
            segs += [("L", p) for p in (pts[1:] or [pts[0]])]
        wpx = max(0.5, size / 14.0) * self.k
        self.it.be.clips = self.st["clips"]
        sg = tf_segs(self.m, segs)
        if self.halo:
            self.it.be.text(sg, ("solid", (*self.halo[:3], 235)), wpx * 4.2, self.ts)
        self.it.be.text(sg, self.text_paint, wpx, self.ts)
        return w * kk

    def text_width(self, s, size=None):
        if not _fit_label(s, spend=self.it.spend, warn=self.it.warnings):
            return 0.0
        return sum(width for width, _, _, _ in _glyphs(s)) * (size or self.setup.text_size) / 21.0

    def label(self, measure, opts=None, kind="len", prefix=""):
        return value_text(measure, self.setup, opts, kind, prefix=prefix,
                          spend=self.it.spend, warn=self.it.warnings)

    # --- dimension kinds
    def linear(self, a, b, off, label):
        A, B = self.P(a), self.P(b)
        if off is None:
            vec = (0, 0, 0)
        elif isinstance(off[0], str):
            vec = _mul(AXES["xyz".index(off[0])], off[1])
        else:
            vec = tuple(off)
        a2, b2 = _add(a, vec), _add(b, vec)
        A2, B2 = self.P(a2), self.P(b2)
        ts = self.setup.text_size
        if vec != (0, 0, 0):
            for P0, P1 in ((A, A2), (B, B2)):
                dx, dy = P1[0] - P0[0], P1[1] - P0[1]
                n = math.hypot(dx, dy)
                if n > 1.0:
                    ux, uy = dx / n, dy / n
                    self.stroke([(P0[0] + ux * 1.5, P0[1] + uy * 1.5), (P1[0] + ux * 2.5, P1[1] + uy * 2.5)], 0.45)
        dx, dy = B2[0] - A2[0], B2[1] - A2[1]
        n = math.hypot(dx, dy)
        L = ts * 0.75
        if n < 0.5:
            return
        ux, uy = dx / n, dy / n
        if n >= 2.4 * L:
            self.stroke([A2, B2], 0.55)
            self.arrow(A2, B2)
            self.arrow(B2, A2)
        else:                                   # too short for arrows inside: arrows outside, stub lines
            self.stroke([(A2[0] - ux * 2.5 * L, A2[1] - uy * 2.5 * L), (B2[0] + ux * 2.5 * L, B2[1] + uy * 2.5 * L)], 0.55)
            self.arrow(A2, (A2[0] - ux, A2[1] - uy))
            self.arrow(B2, (B2[0] + ux, B2[1] + uy))
        ang = math.atan2(dy, dx)
        if ang > math.pi / 2 or ang <= -math.pi / 2:
            ang += math.pi
        mx, my = (A2[0] + B2[0]) / 2, (A2[1] + B2[1]) / 2
        up = (math.sin(ang), -math.cos(ang))
        g = ts * 0.75 + 0.8
        self.text(label, mx + up[0] * g, my + up[1] * g, ang)

    def chain(self, it_):
        _, axis, base, oaxis, d, gaps, overall, opts = it_
        axis = axis if axis < 3 else 0        # an axis code above 2 reads as x (damaged stream)
        oaxis = oaxis if oaxis < 3 else 0
        if not self.it.spend(len(gaps) + 1):
            return
        pts = [base]
        for g in gaps:
            pts.append(_add(pts[-1], _mul(AXES[axis], g)))
        off = ("xyz"[oaxis], d)
        for p0, p1 in zip(pts, pts[1:]):
            if not self.it.spend(1):
                return
            self.linear(p0, p1, off, self.label(_len(_sub(p1, p0)), opts))
        if overall and len(pts) > 2:
            self.linear(pts[0], pts[-1], ("xyz"[oaxis], d * 2), self.label(_len(_sub(pts[-1], pts[0])), opts))

    def radial(self, it_):
        _, diam, axis, c, r, ang8, opts = it_
        if axis not in PLANE:
            # Rust defaults an unsupported radial normal to axis 0 (YZ).
            warn = "Unsupported radial dimension axis; using the YZ plane."
            if warn not in self.it.warnings:
                self.it.warnings.append(warn)
            axis = 0
        ua, va = PLANE[axis]
        th = ang8 / 256 * 2 * math.pi
        dirv = _add(_mul(AXES[ua], math.cos(th)), _mul(AXES[va], math.sin(th)))
        p1 = _add(c, _mul(dirv, r))
        p2 = _sub(c, _mul(dirv, r))
        C, P1, P2 = self.P(c), self.P(p1), self.P(p2)
        ts = self.setup.text_size
        L = ts * 0.75
        label = self.label(2 * r if diam else r, opts, prefix="⌀" if diam else "R")
        sr = math.hypot(P1[0] - C[0], P1[1] - C[1])
        dx, dy = P1[0] - C[0], P1[1] - C[1]
        n = math.hypot(dx, dy)
        if n < 1e-6:                       # circle seen edge-on or tiny: leader goes up and right
            dx, dy, n = 0.7, -0.7, 1.0
        ux, uy = dx / n, dy / n
        # circle drawn as a thin ring when it is the only thing there (receivers draw it, the model may not)
        if sr >= 2.6 * L:
            self.stroke([P2, P1], 0.55)
            self.arrow(P1, C)
            if diam:
                self.arrow(P2, C)
            tail = (P1[0] + ux * ts * 0.9, P1[1] + uy * ts * 0.9)
        else:
            tail = (P1[0] + ux * ts * 2.2, P1[1] + uy * ts * 2.2)
            self.stroke([tail, P1], 0.55)
            self.arrow(P1, tail)
        right = ux >= 0
        self.stroke([tail, (tail[0] + (ts * 0.8 if right else -ts * 0.8), tail[1])], 0.55)
        tx = tail[0] + (ts * 0.9 if right else -ts * 0.9)
        self.text(label, tx, tail[1], 0.0, "l" if right else "r")

    def angular(self, it_):
        _, v, p1, p2, arc, opts = it_
        a, b = _sub(p1, v), _sub(p2, v)
        la, lb = _len(a), _len(b)
        if la < 1e-9 or lb < 1e-9:
            return
        ua = _unit(a)
        cosang = max(-1.0, min(1.0, _dot(ua, _unit(b))))
        theta = math.acos(cosang)
        e = _sub(_unit(b), _mul(ua, cosang))
        if _len(e) < 1e-9:
            return
        ue = _unit(e)
        R = arc or 0.6 * min(la, lb)
        N = max(8, int(theta / math.radians(6)))
        arcp = [self.P(_add(v, _add(_mul(ua, R * math.cos(theta * i / N)), _mul(ue, R * math.sin(theta * i / N)))))
                for i in range(N + 1)]
        V = self.P(v)
        for arm in (p1, p2):
            tip = _add(v, _mul(_unit(_sub(arm, v)), R * 1.12))
            self.stroke([V, self.P(tip)], 0.45)
        self.stroke(arcp, 0.55)
        self.arrow(arcp[0], arcp[1])
        self.arrow(arcp[-1], arcp[-2])
        mid = arcp[len(arcp) // 2]
        dx, dy = mid[0] - V[0], mid[1] - V[1]
        n = math.hypot(dx, dy) or 1.0
        ts = self.setup.text_size
        label = self.label(math.degrees(theta), opts, "ang")
        w = self.text_width(label)
        off = ts * 0.9 + w * 0.5 * abs(dx / n)
        self.text(label, mid[0] + dx / n * off, mid[1] + dy / n * (ts * 0.9), 0.0)

    def note(self, it_):
        _, anchor, dx, dy, text, flags = it_
        A = self.P(anchor)
        T = (A[0] + dx, A[1] + dy)
        ts = self.setup.text_size
        right = dx < 0
        if not flags & 2:
            shelf = (T[0] + (ts * 0.6 if right else -ts * 0.6), T[1])
            self.stroke([A, shelf, T], 0.5)
            if flags & 1:
                self.arrow(A, shelf)
            else:
                self.fill_poly([(A[0] + 1.3 * math.cos(i * math.pi / 4), A[1] + 1.3 * math.sin(i * math.pi / 4)) for i in range(8)])
        self.text(text, T[0] + (-ts * 0.3 if right else ts * 0.3), T[1], 0.0, "r" if right else "l")

    def param(self, it_):
        from .render import rrect_segs, tf_segs
        _, title, x, y, right, entries = it_
        ts = self.setup.text_size * 0.9
        if not self.it.spend(len(entries)):
            return
        rows = [param_text(k, v) if isinstance(k, int) else (k, str(v)) for k, v in entries]
        lw = max((self.text_width(a, ts) for a, _ in rows), default=0)
        vw = max((self.text_width(b, ts) for _, b in rows), default=0)
        pad = ts * 0.5
        rh = ts * 1.6
        W = lw + vw + pad * 3
        if title:
            W = max(W, self.text_width(title, ts) + pad * 2)
        if not self.it.spend(1):
            return
        H = rh * (len(rows) + (1 if title else 0)) + pad * 0.4
        x0 = x - W if right else x
        be = self.it.be
        be.clips = self.st["clips"]
        if self.halo:
            be.draw(tf_segs(self.m, rrect_segs(x0, y, W, H, 0)), ("solid", (*self.halo[:3], 225)), None, 0, self.ls, False)
        self.stroke([(x0, y), (x0 + W, y), (x0 + W, y + H), (x0, y + H)], 0.6, closed=True)
        yy = y + pad * 0.2
        if title:
            self.text(title, x0 + W / 2, yy + rh / 2, 0.0, "c", ts)
            yy += rh
            self.stroke([(x0, yy), (x0 + W, yy)], 0.5)
        for a, b in rows:
            if not self.it.spend(1):
                return
            self.text(a, x0 + pad, yy + rh / 2, 0.0, "l", ts)
            self.text(b, x0 + W - pad, yy + rh / 2, 0.0, "r", ts)
            yy += rh


DIMS_NO_CONTEXT = "DIMS_NO_CONTEXT: Dimension annotations require a preceding M3_DRAW in this object."


def render(it, st, data: bytes):
    """Draw the dimension items of one XOP 64 payload on top of the last M3_DRAW."""
    if st["hidden"]:
        return
    anchor = st.get("dim_view")
    if anchor is None:
        if DIMS_NO_CONTEXT not in it.warnings:
            it.warnings.append(DIMS_NO_CONTEXT)
        return
    ctx = _Ctx(it, st, anchor)
    for item in decode_items(data, fuel=it.budget.fuel):
        if not it.spend(1):
            break
        k = item[0]
        if k == "SETUP":
            ctx.setup = Setup(item)
        elif k == "PARAM":
            ctx.param(item)
        elif k == "STOP":
            it.warnings.append("A dimension block has an item this receiver does not know; the rest of it is skipped. "
                               "Upgrade recommended.")
            break
        elif k == "EXT":
            continue
        elif k == "LIN":
            _, a, b, off, opts = item
            ctx.linear(a, b, off, ctx.label(_len(_sub(b, a)), opts))
        elif k == "CHAIN":
            ctx.chain(item)
        elif k == "RAD":
            ctx.radial(item)
        elif k == "ANG":
            ctx.angular(item)
        elif k == "NOTE":
            ctx.note(item)


# ------------------------------------------------------------------ item constructors (what a sender writes)
def setup(model_unit=MM, display=MM, precision=0, text_size=0, multiplier=0, freq_khz=0, no_suffix=False):
    """Document defaults. `multiplier` x 0.01 model-unit sizes (0 = 1.0); `text_size` 0 = 7, n = 4 + n canvas units."""
    return ("SETUP", model_unit, display, precision, text_size, multiplier, freq_khz, no_suffix)


def lin(a, b, offset=None, **opts):
    """Linear dimension between model points a and b. offset: None, ('x'|'y'|'z', signed distance) or (dx, dy, dz).
    opts: unit, prec, tol, tolpm=(plus, minus), text ('<>' = measured value), ref, suffix."""
    return ("LIN", tuple(a), tuple(b), offset, opts or None)


def chain(axis, base, gaps, offset_axis, offset, overall=False, **opts):
    """Baseline chain of consecutive dimensions along `axis` ('x'|'y'|'z'), starting at `base`, with the given gaps."""
    return ("CHAIN", "xyz".index(axis), tuple(base), "xyz".index(offset_axis), offset, list(gaps), overall, opts or None)


def radius(centre, r, normal_axis, angle_deg=45, diameter=False, **opts):
    """Radial (or diameter) dimension of a circle of radius r about `normal_axis` ('x'|'y'|'z')."""
    return ("RAD", diameter, "xyz".index(normal_axis), tuple(centre), r, round(angle_deg / 360 * 256) & 255, opts or None)


def angle(vertex, p1, p2, arc_radius=0, **opts):
    """Angle at `vertex` between the rays through p1 and p2 (measured in the plane they span)."""
    return ("ANG", tuple(vertex), tuple(p1), tuple(p2), arc_radius, opts or None)


def note(anchor, dx, dy, text, arrow=False, leader=True):
    """Leader note: text at (dx, dy) canvas units from the projected anchor."""
    return ("NOTE", tuple(anchor), dx, dy, text, (1 if arrow else 0) | (0 if leader else 2))


def params(entries, x, y, title=None, right=False):
    """Compact parameter table at canvas (x, y). entries: (key, value) with key a PARAMS id or a custom label string."""
    return ("PARAM", title, x, y, right, list(entries))
