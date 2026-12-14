"""Form records (SPEC section 32.6): a filled form as (field id, value) pairs against the forms dictionary.

An ``x`` chunk, extension id 68 (ancillary, advisory capability 262144). Only filled fields travel; the receiver
draws the form (title, labels, table grid) from its copy of the schema (dictionary 4, spec/forms/forms-v1.json), so
the bytes are the values and little else. Every value is lossless: a typed value is used only when it renders back
to exactly the characters typed, otherwise the field is sent as text.

Payload::

    u8 version (1)   u8 flags (1 box, 2 dictionary version list; bits 2-7 reserved = 0)
    [box: u x, u y, u w, u h]   [u n, then n x (u dict_id, u version)]
    u form_id   u nfields   nfields x (u field_id, value)

    value by the field's schema type:
      text                u v: v = 0 a single literal, str follows; otherwise nseg = v >> 1 lexicon segments
                          (SPEC 30 / 32.4, any sub) follow, names upper case when v & 1; v = 1 is reserved
      table               u nrows, per row: u presence mask (bit j = column j+1), the present cells' values
      any other type      u tag; tag & 1 = 1: the value follows as text (as above); else x = tag >> 1 is:
        date              days since 2020-01-01, shown YYYY-MM-DD
        time              minutes << 2 | zone (0 none, 1 "L", 2 "Z"), shown HHMM + zone letter
        datetime          minutes since 2020-01-01 00:00 << 2 | zone, shown "YYYY-MM-DD HHMM" + zone letter
        int               the number
        freq              hertz / 100, shown in MHz with three decimals (four when the 100 Hz digit is set)
        enum:<list>       index into the list (spec/forms enums; dict:<id>:<path> lists live in another dictionary)
        place             index into the places dictionary (3), shown as the entry's code
        latlon            x = 0, then s lat * 1e5, s lon * 1e5, shown "lat, lon" with five decimals
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

from . import dicts as D
from . import format as F
from . import lexicon as L

EXT_ID = 68
CAP = 262144
VERSION = 1
FL_BOX, FL_DICTS = 1, 2
EPOCH = dt.date(2020, 1, 1)
ZONES = ("", "L", "Z")


def schema(form):
    d = D.data(4)
    for f in d["forms"]:
        if f["id"] == form or f["code"] == form:
            return f
    raise KeyError(form)


def enum_values(name):
    d = D.data(4)
    v = d["enums"][name]
    if isinstance(v, list):
        return v
    kind, *rest = v.split(":")
    if kind == "self":
        src = d[rest[0]]
    else:
        src = D.data(int(rest[0]))
        for k in rest[1].split("."):
            src = src[k]
    return [x if isinstance(x, str) else str(x[2] if rest[-1] == "beaufort" else x[0]) for x in src]


# ------------------------------------------------------------------ typed values
def _fmt(typ, x):
    if typ == "date":
        return (EPOCH + dt.timedelta(days=x)).isoformat()
    if typ == "time":
        m, z = x >> 2, x & 3
        return f"{m // 60:02d}{m % 60:02d}{ZONES[z]}" if m < 1440 and z < 3 else None
    if typ == "datetime":
        m, z = x >> 2, x & 3
        t = dt.datetime(2020, 1, 1) + dt.timedelta(minutes=m)
        return f"{t:%Y-%m-%d %H%M}{ZONES[z]}" if z < 3 else None
    if typ == "int":
        return str(x)
    if typ == "freq":
        return f"{x / 10000:.3f}" if x % 10 == 0 else f"{x / 10000:.4f}"
    if typ.startswith("enum:"):
        v = enum_values(typ[5:])
        return v[x] if 0 <= x < len(v) else None
    if typ == "place":
        return D.places().text(x, 1)
    raise ValueError(typ)


def _parse(typ, s):
    """Typed value for s, or None when s is not exactly the typed rendering."""
    try:
        if typ == "date" and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            x = (dt.date.fromisoformat(s) - EPOCH).days
        elif typ == "time" and re.fullmatch(r"\d{4}[LZ]?", s):
            x = (int(s[:2]) * 60 + int(s[2:4])) << 2 | ZONES.index(s[4:])
        elif typ == "datetime" and re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{4}[LZ]?", s):
            t = dt.datetime.strptime(s[:15], "%Y-%m-%d %H%M")
            x = int((t - dt.datetime(2020, 1, 1)).total_seconds() // 60) << 2 | ZONES.index(s[15:])
        elif typ == "int" and re.fullmatch(r"0|[1-9]\d{0,17}", s):
            x = int(s)
        elif typ == "freq" and re.fullmatch(r"\d{1,6}\.\d{3,4}", s):
            x = round(float(s) * 10000)
        elif typ.startswith("enum:"):
            v = enum_values(typ[5:])
            x = v.index(s) if s in v else None
        elif typ == "place":
            x = D.places().index_of_code(s)
        else:
            return None
    except (ValueError, OverflowError):
        return None
    if x is None or x < 0 or _fmt(typ, x) != s:
        return None
    return x


def _latlon(s):
    m = re.fullmatch(r"(-?\d{1,2}\.\d{5}), (-?\d{1,3}\.\d{5})", s)
    if not m:
        return None
    la, lo = round(float(m.group(1)) * 1e5), round(float(m.group(2)) * 1e5)
    return (la, lo) if f"{la / 1e5:.5f}, {lo / 1e5:.5f}" == s else None


# ------------------------------------------------------------------ text values (lexicon segments)
def _code(s):
    t = L.code_text(s)
    return t.segments, t.upper_names


def _wtext(w, s):
    segs, up = _code(s)
    if len(segs) == 1 and segs[0].kind == "lit":
        w.u(0)                                 # a single literal: the str follows directly
        w.str(s)
        return
    w.u(len(segs) << 1 | (1 if up else 0))
    for x in segs:
        L._wseg(w, x)


def _rtext(r):
    v = r.u()
    if v == 0:
        return r.str()
    if v == 1:
        raise ValueError("reserved text header")
    segs = L._rsegs(r, v >> 1, True)
    return L.render(L.Text(segs, None, bool(v & 1)))


def _wval(w, typ, s):
    if typ == "text":
        _wtext(w, s)
        return
    if typ == "latlon":
        ll = _latlon(s)
        if ll:
            w.u(0)
            w.s(ll[0])
            w.s(ll[1])
            return
    else:
        x = _parse(typ, s)
        if x is not None:
            w.u(x << 1)
            return
    w.u(1)
    _wtext(w, s)


def _rval(r, typ):
    if typ == "text":
        return _rtext(r)
    tag = r.u()
    if tag & 1:
        return _rtext(r)
    if typ == "latlon":
        return f"{r.s() / 1e5:.5f}, {r.s() / 1e5:.5f}"
    v = _fmt(typ, tag >> 1)
    if v is None:
        raise ValueError(f"{typ} value out of range")
    return v


# ------------------------------------------------------------------ record
@dataclass
class Record:
    form: int                    # form id in dictionary 4
    values: dict                 # key -> str, or key -> [row, ...] for a table (row: dict col key -> str, or list)
    box: tuple | None = None
    dict_versions: tuple = ()
    unknown: list = field(default_factory=list)


def _cells(row, cols):
    values = row if isinstance(row, dict) else dict(zip((c["key"] for c in cols), row))
    return {key: value for key, value in values.items() if value not in (None, "")}


CUSTOM_VERSION = 3
MAX_CUSTOM_BYTES = 65_536
MAX_CUSTOM_FIELDS = 256
MAX_CUSTOM_STRING = 8_192


@dataclass
class CustomForm:
    title: str
    fields: list[dict]     # Ordered id, label, role byte, type byte and typed value.
    schema_hash: int | None = None


class _CustomReader(F.R):
    def u(self):
        start = self.p
        value = super().u()
        if self.p - start != max(1, (value.bit_length() + 6) // 7):
            raise ValueError("non-shortest custom form integer")
        return value

    def str(self):
        from . import textcode
        header = self.u()
        length = header >> 1
        if length > MAX_CUSTOM_STRING:
            raise ValueError("custom form string too long")
        if header & 1:
            return textcode.decode(self.raw(length), MAX_CUSTOM_STRING, fuel=self.fuel)
        return self.raw(length).decode("utf-8")


def _decode_custom(b, fuel):
    if len(b) > MAX_CUSTOM_BYTES:
        raise ValueError("custom form too large")
    r = _CustomReader(b, pos=1, fuel=fuel if fuel is not None else F.ReceiveFuel())
    flags = r.u8()
    if flags & ~1:
        raise ValueError("reserved custom form flags")
    title = r.str()
    schema_bytes = bytearray(b[2:r.p]) if flags else None
    checksum = int.from_bytes(r.raw(2), "big") if flags else None
    start = r.p
    count = r.u()
    if count > MAX_CUSTOM_FIELDS:
        raise ValueError("too many custom form fields")
    if flags:
        schema_bytes.extend(b[start:r.p])
    fields = []
    for _ in range(count):
        start = r.p
        fid, label, role, typ = r.str(), r.str(), r.u8(), r.u8()
        if flags:
            schema_bytes.extend(b[start:r.p])
        if typ in (1, 2, 4, 6):
            value = r.str()
        elif typ == 3:
            byte = r.u8()
            if byte > 1:
                raise ValueError("invalid custom form boolean")
            value = bool(byte)
        elif typ == 5:
            n = r.u()
            if n > r.end - r.p:
                raise ValueError("truncated custom form choices")
            value = [r.str() for _ in range(n)]
        else:
            raise ValueError("unknown custom form field type")
        fields.append(dict(id=fid, label=label, role=role, type=typ, value=value))
    if r.more():
        raise ValueError("trailing custom form bytes")
    if flags and F.crc16(schema_bytes) != checksum:
        raise ValueError("custom form schema hash mismatch")
    return CustomForm(title, fields, checksum)


def _custom_str(w, value):
    if (not isinstance(value, str) or len(value) > MAX_CUSTOM_STRING
            or len(value.encode("utf-8")) > MAX_CUSTOM_STRING):
        raise ValueError("invalid custom form string")
    w.str(value)
    if len(w.b) > MAX_CUSTOM_BYTES:
        raise ValueError("custom form too large")


def encode_custom(rec: CustomForm, *, with_schema_hash=None) -> bytes:
    """Write revision 3, retaining hash presence by default and recomputing its CRC."""
    if len(rec.fields) > MAX_CUSTOM_FIELDS:
        raise ValueError("too many custom form fields")
    hashed = rec.schema_hash is not None if with_schema_hash is None else with_schema_hash
    if not isinstance(hashed, bool):
        raise ValueError("with_schema_hash must be a boolean")
    w = F.W()
    w.u8(CUSTOM_VERSION)
    w.u8(int(hashed))
    _custom_str(w, rec.title)
    hash_at = len(w.b)
    if hashed:
        schema_bytes = w.b[2:]
        w.raw(b"\0\0")
    start = len(w.b)
    w.u(len(rec.fields))
    if hashed:
        schema_bytes.extend(w.b[start:])
    for f in rec.fields:
        start = len(w.b)
        _custom_str(w, f["id"])
        _custom_str(w, f["label"])
        role, typ, value = f.get("role", 0), f["type"], f["value"]
        if type(role) is not int or not 0 <= role <= 255 or type(typ) is not int or not 1 <= typ <= 6:
            raise ValueError("invalid custom form role or type")
        w.u8(role)
        w.u8(typ)
        if hashed:
            schema_bytes.extend(w.b[start:])
        if typ == 3:
            if type(value) is not bool:
                raise ValueError("invalid custom form boolean")
            w.u8(int(value))
        elif typ == 5:
            if not isinstance(value, list) or len(value) > MAX_CUSTOM_BYTES - len(w.b):
                raise ValueError("invalid custom form choices")
            w.u(len(value))
            for item in value:
                _custom_str(w, item)
        else:
            _custom_str(w, value)
        if len(w.b) > MAX_CUSTOM_BYTES:
            raise ValueError("custom form too large")
    if hashed:
        w.b[hash_at:hash_at + 2] = F.crc16(schema_bytes).to_bytes(2, "big")
    return bytes(w.b)


def encode(rec: Record | CustomForm) -> bytes:
    if isinstance(rec, CustomForm):
        return encode_custom(rec)
    sc = schema(rec.form)
    w = F.W()
    w.u8(VERSION)
    w.u8((FL_BOX if rec.box else 0) | (FL_DICTS if rec.dict_versions else 0))
    if rec.box:
        for v in rec.box:
            w.u(int(v))
    if rec.dict_versions:
        w.u(len(rec.dict_versions))
        for i, v in rec.dict_versions:
            w.u(i)
            w.u(v)
    w.u(sc["id"])
    by_key = {f["key"]: f for f in sc["fields"]}
    present = [(by_key[k], v) for k, v in rec.values.items() if v not in (None, "", [])]
    bad = [k for k in rec.values if k not in by_key]
    if bad:
        raise KeyError(f"{sc['code']} has no field {bad}")
    present.sort(key=lambda fv: fv[0]["id"])
    w.u(len(present))
    for i, (f, v) in enumerate(present):
        w.u(f["id"])
        if f["type"] == "table":
            cols = f["cols"]
            w.u(len(v))
            v = [_cells(row, cols) for row in v]
            present[i] = f, v
            for cells in v:
                mask = 0
                for j, c in enumerate(cols):
                    if c["key"] in cells:
                        mask |= 1 << j
                w.u(mask)
                for j, c in enumerate(cols):
                    if mask >> j & 1:
                        _wval(w, c["type"], cells[c["key"]])
        else:
            _wval(w, f["type"], v)
    if rec.box:
        _check_text_width(rec, present)
    return bytes(w.b)


def decode(b: bytes, *, fuel=None) -> Record | CustomForm:
    if b[:1] == bytes([CUSTOM_VERSION]):
        return _decode_custom(b, fuel)
    r = F.R(b, fuel=fuel)
    if r.u8() != VERSION:
        raise ValueError("form record version not supported")
    fl = r.u8()
    if fl & ~3:
        raise ValueError("reserved form flags set")
    box = tuple(r.u() for _ in range(4)) if fl & FL_BOX else None
    dv = tuple((r.u(), r.u()) for _ in range(r.u())) if fl & FL_DICTS else ()
    sc = schema(r.u())
    by_id = {f["id"]: f for f in sc["fields"]}
    vals = {}
    for _ in range(r.u()):
        fid = r.u()
        f = by_id.get(fid)
        if f is None:
            raise ValueError(f"{sc['code']} field {fid} is newer than this receiver's forms dictionary")
        if f["type"] == "table":
            rows = []
            for _ in range(r.u()):
                mask = r.u()
                if mask >> len(f["cols"]):
                    raise ValueError("table column newer than this receiver's forms dictionary")
                rows.append({c["key"]: _rval(r, c["type"]) for j, c in enumerate(f["cols"]) if mask >> j & 1})
            vals[f["key"]] = rows
        else:
            vals[f["key"]] = _rval(r, f["type"])
    return Record(sc["id"], vals, box, dv)


def chunk(rec: Record | CustomForm) -> F.Chunk:
    c = F.Chunk("x")
    c.ext_id = EXT_ID
    c.data = encode(rec)
    return c


def from_chunk(c, *, fuel=None):
    if c.type == "x" and getattr(c, "ext_id", None) == EXT_ID:
        try:
            return decode(c.data, fuel=fuel)
        except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
            raise
        except Exception:
            return None
    return None


def lines(rec: Record):
    """The filled form as text lines (label: value; tables as 'label | col: v; ...')."""
    sc = schema(rec.form)
    out = [f"{sc['code']}  {sc['title']}"]
    for f in sc["fields"]:
        v = rec.values.get(f["key"])
        if v in (None, "", []):
            continue
        if f["type"] == "table":
            out.append(f["label"])
            for row in v:
                out.append("  " + "; ".join(f"{c['label']}: {row[c['key']]}" for c in f["cols"] if c["key"] in row))
        else:
            out.append(f"{f['label']}: {v}")
    return out


# ------------------------------------------------------------------ receiver drawing (render.py calls this)
INK, LABEL, RULE, BAND, HEAD = (26, 26, 26, 255), (122, 46, 14, 255), (29, 53, 87, 255), (247, 241, 227, 255), (29, 53, 87, 255)


FIELD_TEXT_OMITTED = "More field text omitted"


def _fitted_size(s, size, maxw, measured_width, charge):
    from . import textlayout
    if maxw is None:
        return size
    fit = maxw - 0.5
    width = measured_width if measured_width is not None else textlayout.advance(0, s, size, charge)
    if fit <= 0 or (width > fit and size * fit / width < 3.0):
        return None
    return size * fit / width if width > fit else size


def _txt(rd, x, y, s, size, rgba, maxw=None, *, measured_width=None):
    if not s:
        return
    size = _fitted_size(s, size, maxw, measured_width, rd.budget.fuel.charge)
    if size is None:
        note = "Form text omitted: too wide to fit; original form bytes retained."
        if note not in rd.incomplete:
            rd.incomplete.append(note)
        return
    st = rd.fresh_state()
    st["tsize"] = size
    rd.text_raw(st, x, y, s, rgba)


def _rect(rd, x, y, w, h, fill=None, stroke=RULE):
    from .render import rrect_segs
    st = rd.fresh_state()
    rd.be.clips = []
    rd.be.draw(rrect_segs(x, y, w, h, 0), ("solid", fill) if fill else None, ("solid", stroke) if stroke else None,
               0.6, st, False, kind=("rect", x, y, w, h, 0))


def _display(f, v):
    """The value as drawn: a place code also shows the entry's name from the places dictionary."""
    if f["type"] == "place":
        i = D.places().index_of_code(v)
        if i is not None:
            e = D.places().info(i)
            return f"{v}  ({e['name']}{', ' + e['qual'] if e['qual'] and e['cat'] != 'airport' else ''})"
    return v


def draw(rd, rec: Record):
    """Draw the form in rec.box from the schema: a title band, one ruled row per filled field (label left, value
    right, long text wrapped), and a grid per table with only the columns that have values."""
    from functools import partial
    if rec.box:
        _layout(rec, rd.h, rd.budget.fuel.charge, partial(_rect, rd), partial(_txt, rd))


def _check_text_width(rec, rows):
    import warnings

    too_wide = False

    def ignore(*args, **kwargs):
        pass

    def check(x, y, s, size, rgba, maxw=None, *, measured_width=None):
        nonlocal too_wide
        if s and not too_wide:
            too_wide = _fitted_size(s, size, maxw, measured_width, ignore) is None

    _layout(rec, rec.box[1] + rec.box[3], ignore, ignore, check, rows=rows)
    if too_wide:
        warnings.warn("Form text is too wide to display in its box; widen the box or shorten the text.",
                      UserWarning, stacklevel=3)


def _layout(rec, canvas_height, charge, rect, text, *, rows=None):
    from . import hershey, textlayout
    sc = schema(rec.form)
    x0, y0, w, h = rec.box
    if rows is None:
        rows = [(f, rec.values[f["key"]]) for f in sc["fields"] if rec.values.get(f["key"]) not in (None, "", [])]
    label_widths = {f["key"]: textlayout.advance(0, f["label"], 0.9, charge)
                    for f, _ in rows if f["type"] != "table"}
    label_unit_width = max(label_widths.values(), default=0)
    measured = [
        None if f["type"] == "table" else textlayout.Words(
            _display(f, v), lambda word: hershey.advance_width(0, word, 1), charge, literal_spaces=True)
        for f, v in rows
    ]

    def label_w(sz):
        return min(label_unit_width * sz + 14, w * 0.34)

    def height(sz):
        col_width = (w - label_w(sz) - 12) / (sz * 1.1)
        tot = sz * 2.4
        for (_, v), words in zip(rows, measured):
            if words is None:
                tot += sz * 1.9 * (len(v) + 2)
            else:
                tot += sz * 1.8 * max(1, words.line_count(col_width)) + sz * 0.6
        return tot

    # Keep the historical size grid. Measured height grows monotonically
    # with size, so find the largest fit with a few count-only probes.
    candidates = [12.0]
    while candidates[-1] > 4:
        candidates.append(candidates[-1] * 0.94)
    lo, hi = 0, len(candidates) - 1
    while lo < hi:
        middle = (lo + hi) // 2
        if height(candidates[middle]) <= h:
            hi = middle
        else:
            lo = middle + 1
    size = candidates[lo]
    lw = label_w(size)
    title = sc["title"].upper()
    head = title if sc["code"].upper() in title else f"{sc['code']}  {title}"
    rect(x0, y0, w, size * 2.2, fill=HEAD, stroke=None)
    text(x0 + 8, y0 + size * 1.55, head, size * 1.25, (255, 255, 255, 255), w - 16)
    y = y0 + size * 2.4
    for k, ((f, v), words) in enumerate(zip(rows, measured)):
        if f["type"] == "table":
            cols = [c for c in f["cols"] if any(c["key"] in r for r in v)]
            text(x0 + 6, y + size * 1.3, f["label"], size, LABEL, w - 12)
            y += size * 1.9
            lens = [max([min(len(c["label"]), 12)] + [len(r.get(c["key"], "")) for r in v]) for c in cols]
            tot = sum(min(n, 60) for n in lens) or 1
            cw = [w * min(n, 60) / tot for n in lens]
            xx = x0
            for c, wc in zip(cols, cw):
                rect(xx, y, wc, size * 1.9, fill=BAND)
                text(xx + 3, y + size * 1.35, c["label"], size * 0.85, LABEL, wc - 6)
                xx += wc
            y += size * 1.9
            for r in v:
                xx = x0
                for c, wc in zip(cols, cw):
                    rect(xx, y, wc, size * 1.9)
                    text(xx + 3, y + size * 1.35, r.get(c["key"], ""), size, INK, wc - 6)
                    xx += wc
                y += size * 1.9
            continue
        wl, omitted = words.bounded_lines((w - lw - 12) / (size * 1.1))
        rh = size * 1.8 * max(1, len(wl)) + size * 0.6
        rect(x0, y, w, rh, fill=BAND if k % 2 == 0 else (255, 255, 255, 255))
        text(x0 + 6, y + size * 1.45, f["label"], size * 0.9, LABEL, lw - 10,
             measured_width=label_widths[f["key"]] * size)
        yy = y + size * 1.55
        if omitted:
            # Keep the fitted height and the 64-line cap. If the bottom
            # row would be clipped by a short box/canvas, flag at the top.
            notice = (FIELD_TEXT_OMITTED, None)
            if yy + (len(wl) - 1) * size * 1.8 <= min(y0 + h, canvas_height):
                wl[-1] = notice
            else:
                wl.insert(0, notice)
                wl.pop()
        for ln, width in wl:
            measured_width = None if width is None else width * size * 1.1
            text(x0 + lw, yy, ln, size * 1.1, LABEL if width is None else INK,
                 w - lw - 8, measured_width=measured_width)
            yy += size * 1.8
        y += rh
