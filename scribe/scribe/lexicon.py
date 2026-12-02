"""Lexicon text coding: ham terms, names, equipment names and park references inside free text (SPEC section 30).

An ``x`` chunk, extension id 66 (ancillary, advisory capability 65536). The payload is a list of segments; each is a
literal string or a token that decodes to exactly the text it replaced, so the coding is lossless: what the sender
typed is what the receiver shows. Only canonical spellings are tokens (terms as listed, names in Title case or, with
the names-upper flag, upper case); any other spelling stays literal.

Payload::

    u8 version (1)   u8 flags (1 box, 2 dictionary versions present, 4 names upper case; bits 3-7 reserved = 0)
    [box: u x, u y, u w, u h]  [versions: u lexicon_version, u equipment_dict_version]
    u nseg, then nseg segments, each starting with u v:
      v == 0                literal: str (raw or STX1, whichever is shorter)
      v & 3 == 1            term   index v >> 3 into the terms table; bit 2 = one space before
      v & 3 == 2            name   index v >> 3 into the names table; bit 2 = one space before
      v & 3 == 3            extension, sub = v >> 3, bit 2 = one space before:
                              sub 0  equipment, display name: u code (index << 4 | category)
                              sub 1  equipment, model only:   u code
                              sub 2  park / programme reference "XX-1234": u (prefix base-27 << 1 | five_digits), u number
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import format as F
from . import matcher as M

EXT_ID = 66
CAP = 65536
VERSION = 1
FL_BOX, FL_VERS, FL_UPPER = 1, 2, 4
DATA_PATH = Path(__file__).resolve().parents[2] / "spec" / "lexicon" / "lexicon-v1.json"
REF_RE = re.compile(r"(?<![A-Za-z0-9-])([A-Z]{1,3})-(\d{4,5})(?![A-Za-z0-9-])")


class Lexicon:
    def __init__(self, data: dict):
        self.data = data
        self.version = data["version"]
        self.terms = [t[0] for t in data["terms"]]
        self.kinds = [t[1] for t in data["terms"]]
        self.slots = {t[0]: t[2] for t in data["terms"] if len(t) > 2}
        self.names = list(data["names"])
        self.meanings = data.get("term_meanings", {})
        self.term_index = {t: i for i, t in enumerate(self.terms)}
        self.name_index = {n: i for i, n in enumerate(self.names)}
        self.name_upper_index = {}
        for i, n in enumerate(self.names):
            self.name_upper_index.setdefault(n.upper(), i)
        self.holidays = data.get("holidays", [])

    def meaning(self, term):
        return self.meanings.get(term, "")


_LEX = None


def load(path=None) -> Lexicon:
    global _LEX
    if path is None and _LEX is not None:
        return _LEX
    lx = Lexicon(json.loads(Path(path or DATA_PATH).read_text(encoding="utf-8")))
    if path is None:
        _LEX = lx
    return lx


# ------------------------------------------------------------------ segments
@dataclass
class Seg:
    kind: str            # lit | term | name | equip | model | ref
    value: object        # str | index | code | (prefix, number_str)
    space: bool = False


def _prefix_val(p: str) -> int:
    v = 0
    for ch in p:
        v = v * 27 + (ord(ch) - 64)
    return v


def _prefix_str(v: int) -> str:
    out = ""
    while v:
        v, r = divmod(v, 27)
        if r == 0:
            raise ValueError("bad reference prefix")
        out = chr(64 + r) + out
    return out


def _wseg(w: F.W, s: Seg):
    sp = 4 if s.space else 0
    if s.kind == "lit":
        w.u(0)
        w.str(s.value)
    elif s.kind == "term":
        w.u(s.value << 3 | sp | 1)
    elif s.kind == "name":
        w.u(s.value << 3 | sp | 2)
    elif s.kind in ("equip", "model"):
        w.u((0 if s.kind == "equip" else 1) << 3 | sp | 3)
        w.u(s.value)
    elif s.kind == "ref":
        pre, num = s.value
        w.u(2 << 3 | sp | 3)
        w.u(_prefix_val(pre) << 1 | (len(num) == 5))
        w.u(int(num))
    else:
        raise ValueError(s.kind)


def seg_cost(s: Seg) -> int:
    w = F.W()
    _wseg(w, s)
    return len(w.b)


@dataclass
class Text:
    segments: list
    box: tuple | None = None
    upper_names: bool = False
    lexicon_version: int = VERSION
    equip_version: int = 1
    versions: bool = False


def encode(t: Text) -> bytes:
    w = F.W()
    w.u8(1)
    fl = (FL_BOX if t.box else 0) | (FL_VERS if t.versions else 0) | (FL_UPPER if t.upper_names else 0)
    w.u8(fl)
    if t.box:
        for v in t.box:
            w.u(int(v))
    if t.versions:
        w.u(t.lexicon_version)
        w.u(t.equip_version)
    w.u(len(t.segments))
    for s in t.segments:
        _wseg(w, s)
    return bytes(w.b)


def decode(b: bytes) -> Text:
    r = F.R(b)
    ver = r.u8()
    if ver != 1:
        raise ValueError(f"lexicon text version {ver} not supported")
    fl = r.u8()
    if fl & ~7:
        raise ValueError("reserved lexicon flags set")
    box = tuple(r.u() for _ in range(4)) if fl & FL_BOX else None
    lv, ev = (r.u(), r.u()) if fl & FL_VERS else (VERSION, 1)
    segs = []
    for _ in range(r.u()):
        v = r.u()
        sp = bool(v & 4)
        k = v & 3
        if v == 0:
            segs.append(Seg("lit", r.str()))
        elif k == 1:
            segs.append(Seg("term", v >> 3, sp))
        elif k == 2:
            segs.append(Seg("name", v >> 3, sp))
        elif k == 3:
            sub = v >> 3
            if sub in (0, 1):
                segs.append(Seg("equip" if sub == 0 else "model", r.u(), sp))
            elif sub == 2:
                pv = r.u()
                n = r.u()
                segs.append(Seg("ref", (_prefix_str(pv >> 1), f"{n:05d}" if pv & 1 else f"{n:04d}"), sp))
            else:
                raise ValueError(f"unknown lexicon extension {sub}")
        else:
            raise ValueError("bad segment")
    return Text(segs, box, bool(fl & FL_UPPER), lv, ev, bool(fl & FL_VERS))


def render(t: Text, lx: Lexicon | None = None, unknown=None) -> str:
    """The exact text. Indexes beyond the receiver's tables show as [term #n] / [name #n] and are listed in
    `unknown` (a list) so the viewer can say 'newer lexicon: upgrade'."""
    lx = lx or load()
    out = []
    for s in t.segments:
        if s.kind == "lit":
            out.append(s.value)
            continue
        if s.space:
            out.append(" ")
        if s.kind == "term":
            out.append(lx.terms[s.value] if s.value < len(lx.terms) else _unk(unknown, f"[term #{s.value}]"))
        elif s.kind == "name":
            if s.value < len(lx.names):
                n = lx.names[s.value]
                out.append(n.upper() if t.upper_names else n)
            else:
                out.append(_unk(unknown, f"[name #{s.value}]"))
        elif s.kind in ("equip", "model"):
            from . import equip as E
            d = E.load()
            cat, idx = s.value & 15, s.value >> 4
            e = d.entry(cat, idx)
            if e is None:
                out.append(_unk(unknown, f"[equipment #{s.value}]"))
            else:
                out.append(d.name(cat, idx) if s.kind == "equip" else (e.get("model") or e.get("name")))
        elif s.kind == "ref":
            out.append(f"{s.value[0]}-{s.value[1]}")
    return "".join(out)


def _unk(lst, s):
    if lst is not None:
        lst.append(s)
    return s


# ------------------------------------------------------------------ encoder
def _bounded(text, a, b):
    if a > 0 and text[a - 1].isalnum() and text[a].isalnum():
        return False
    if b < len(text) and text[b - 1].isalnum() and text[b].isalnum():
        return False
    return True


class _Index:
    """First-two-characters index of every token string, longest first."""

    def __init__(self, lx: Lexicon, upper: bool, equipment: bool):
        self.map = {}
        for t, i in lx.term_index.items():
            self._add(t, ("term", i))
        names = lx.name_upper_index if upper else lx.name_index
        for n, i in names.items():
            self._add(n, ("name", i))
        if equipment:
            from . import equip as E
            d = E.load()
            for c, entries in d.cats.items():
                for i, e in enumerate(entries):
                    code = i << 4 | c
                    full = d.name(c, i)
                    if full:
                        self._add(full, ("equip", code))
                    mdl = e.get("model")
                    if mdl and len(mdl) >= 4 and mdl != full:
                        self._add(mdl, ("model", code))
        for k in self.map:
            self.map[k].sort(key=lambda x: -len(x[0]))

    def _add(self, s, tok):
        self.map.setdefault(s[:2], []).append((s, tok))

    def at(self, text, p):
        for s, tok in self.map.get(text[p:p + 2], ()):
            if text.startswith(s, p):
                yield s, tok


_IDX = {}


def _index(lx, upper, equipment):
    k = (id(lx), upper, equipment)
    if k not in _IDX:
        _IDX[k] = _Index(lx, upper, equipment)
    return _IDX[k]


def _lit_cost(s, cache={}):
    if s not in cache:
        w = F.W()
        w.u(0)
        w.str(s)
        cache[s] = len(w.b)
    return cache[s]


def segment(text: str, lx: Lexicon | None = None, upper_names=False, equipment=True, protect=True):
    """Cheapest segmentation of `text` (a DP over token matches and literal runs). Never codes inside a protected span
    (quotes, callsigns, number+unit; matcher.protected_spans): the bytes are the same either way, but the receiver's
    term hints must not attach to them."""
    lx = lx or load()
    idx = _index(lx, upper_names, equipment)
    n = len(text)
    prot = M.protected_spans(text) if protect else []
    edges = {}            # start -> [(end, Seg)]
    for p in range(n):
        if p and text[p - 1].isalnum() and text[p].isalnum():
            continue
        for s, (kind, val) in idx.at(text, p):
            b = p + len(s)
            if not _bounded(text, p, b) or M.overlaps((p, b), prot):
                continue
            sg = Seg(kind, val)
            edges.setdefault(p, []).append((b, sg))
            if p and text[p - 1] == " ":
                edges.setdefault(p - 1, []).append((b, Seg(kind, val, True)))
        m = REF_RE.match(text, p)
        if m and _bounded(text, p, m.end()):
            for st, sp in ((p, False), (p - 1, True)):
                if st >= 0 and (not sp or text[st] == " "):
                    edges.setdefault(st, []).append((m.end(), Seg("ref", (m.group(1), m.group(2)), sp)))
    cuts = sorted({0, n} | set(edges) | {b for v in edges.values() for b, _ in v})
    INF = 1 << 60
    best = {0: (0, None, None)}
    for ci, a in enumerate(cuts):
        if a not in best:
            continue
        ca = best[a][0]
        for b, sg in edges.get(a, ()):
            c = ca + seg_cost(sg)
            if c < best.get(b, (INF,))[0]:
                best[b] = (c, a, sg)
        for b in cuts[ci + 1:]:
            c = ca + _lit_cost(text[a:b])
            if c < best.get(b, (INF,))[0]:
                best[b] = (c, a, Seg("lit", text[a:b]))
    segs = []
    p = n
    while p:
        _, a, sg = best[p]
        segs.append(sg)
        p = a
    segs.reverse()
    merged = []                   # adjacent literals are never cheaper apart (same str length class) - join them
    for s in segs:
        if merged and s.kind == "lit" and merged[-1].kind == "lit":
            j = Seg("lit", merged[-1].value + s.value)
            if _lit_cost(j.value) <= _lit_cost(merged[-1].value) + _lit_cost(s.value):
                merged[-1] = j
                continue
        merged.append(s)
    return merged


def code_text(text: str, box=None, lx: Lexicon | None = None, equipment=True) -> Text:
    """Lossless coding of `text`; tries names in Title case and in upper case and keeps the smaller."""
    lx = lx or load()
    best = None
    for up in (False, True):
        t = Text(segment(text, lx, up, equipment), box, up)
        assert render(t, lx) == text
        if best is None or len(encode(t)) < len(encode(best)):
            best = t
    return best


def chunk(t: Text) -> F.Chunk:
    c = F.Chunk("x")
    c.ext_id = EXT_ID
    c.data = encode(t)
    return c


def from_chunk(c):
    if c.type == "x" and getattr(c, "ext_id", None) == EXT_ID:
        try:
            return decode(c.data)
        except Exception:
            return None
    return None


def find_texts(doc):
    return [t for t in (from_chunk(c) for c in doc) if t is not None]


# ------------------------------------------------------------------ smallest on air (SPEC 30.6)
@dataclass
class Choice:
    form: str             # "plain" (TEXT ops in the draw chunk) or "lexicon" (x chunk, ext 66)
    compress: str | None  # the encode(compress=...) mode that gave the smallest stream
    size: int             # bytes of the whole stream with this choice
    doc: F.Doc            # the document with the text placed
    table: list           # [(form, compress, bytes)] every option tried

    @property
    def chunk(self):
        return self.doc[-1] if self.form == "lexicon" else next(c for c in reversed(self.doc) if c.type == "D")


def plain_ops(text: str, box=None, line_height=None):
    x, y, w, h = box or (0, 0, 0, 0)
    lines = text.split("\n")
    lh = line_height or (max(1, h // max(1, len(lines))) if h else 12)
    return [("TEXT", (x, y + lh * (i + 1)), ln) for i, ln in enumerate(lines)]


def place(doc, text: str, box=None, compress=(None, "robust", "dict"), lx: Lexicon | None = None,
          equipment=True) -> Choice:
    """Add `text` to `doc` in whichever lossless form gives the smallest stream on air (SPEC 30.6): the plain TEXT
    ops appended to the last draw chunk (or a new one), or a lexicon x chunk; each encoded with every chunk-compression
    mode in `compress`. The receiver shows the same characters either way."""
    import copy
    plain = copy.copy(doc)
    plain[:] = list(doc)
    di = next((i for i in range(len(plain) - 1, -1, -1) if plain[i].type == "D"), None)
    if di is None:
        plain.append(F.Chunk("D", ops=plain_ops(text, box)))
    else:
        c = copy.copy(plain[di])
        c.ops = list(c.ops) + plain_ops(text, box)
        plain[di] = c
    lex = copy.copy(doc)
    lex[:] = list(doc) + [chunk(code_text(text, box, lx, equipment))]
    table, best = [], None
    for form, d in (("plain", plain), ("lexicon", lex)):
        for cm in compress:
            n = len(F.encode(d, compress=cm))
            table.append((form, cm, n))
            if best is None or n < best[2]:
                best = (form, cm, n, d)
    return Choice(best[0], best[1], best[2], best[3], table)


def smallest(text: str, box=None, compress=(None, "robust", "dict"), lx: Lexicon | None = None, equipment=True) -> Choice:
    """place() into an otherwise empty stream (header chunk only): the cost of the text on its own."""
    d = F.Doc()
    d.append(F.Chunk("H"))
    return place(d, text, box, compress, lx, equipment)


# ------------------------------------------------------------------ term hints (receiver side, optional)
def hints(t: Text, lx: Lexicon | None = None):
    """[(term, kind, meaning)] for the terms in a text, for a receiver's tap-to-explain."""
    lx = lx or load()
    out = []
    for s in t.segments:
        if s.kind == "term" and s.value < len(lx.terms):
            term = lx.terms[s.value]
            out.append((term, lx.kinds[s.value], lx.meaning(term)))
    return out


# ------------------------------------------------------------------ holidays and greetings (SPEC 30.5)
_WD = {"MON": 0, "TUE": 1, "WED": 2, "THU": 3, "FRI": 4, "SAT": 5, "SUN": 6}


def easter(year: int):
    """Western (Gregorian) Easter Sunday: the anonymous Gregorian computus (Meeus/Jones/Butcher)."""
    import datetime as dt
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    month, day = divmod(h + ll - 7 * m + 114, 31)
    return dt.date(year, month, day + 1)


def orthodox_easter(year: int):
    """Orthodox Easter (Julian computus, Meeus) on the Gregorian calendar; valid 1900-2099 (+13 days)."""
    import datetime as dt
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    month, day = divmod(d + e + 114, 31)
    return dt.date(year, month, day + 1) + dt.timedelta(days=13)


def holiday_date(name: str, year: int, observed=False, lx: Lexicon | None = None):
    """Date of a holiday with a computable rule (fixed, nth weekday, last weekday, Easter-based) or None for a lunar
    or lunisolar one (see its notes). observed=True applies the US federal Saturday->Friday, Sunday->Monday rule."""
    import calendar
    import datetime as dt
    lx = lx or load()
    h = next((h for h in lx.holidays if h["name"] == name), None)
    if h is None:
        raise KeyError(name)
    r = h["rule"].split()
    if r[0] == "fixed":
        mo, da = map(int, r[1].split("-"))
        d = dt.date(year, mo, da)
        if observed and h.get("observed") == "us-federal":
            d += dt.timedelta(days={5: -1, 6: 1}.get(d.weekday(), 0))
        return d
    if r[0] == "nth":
        n, wd, mo = int(r[1]), _WD[r[2]], int(r[3])
        first = dt.date(year, mo, 1)
        return first + dt.timedelta(days=(wd - first.weekday()) % 7 + 7 * (n - 1))
    if r[0] == "last":
        wd, mo = _WD[r[1]], int(r[2])
        last = dt.date(year, mo, calendar.monthrange(year, mo)[1])
        return last - dt.timedelta(days=(last.weekday() - wd) % 7)
    if r[0] in ("easter", "orthodox-easter"):
        base = easter(year) if r[0] == "easter" else orthodox_easter(year)
        return base + dt.timedelta(days=int(r[1]))
    return None


def greeting_text(greeting: str, name=None, call=None, year=None, upper=False) -> str:
    """Fill a greeting's slots: 'Happy New Year' + year, '... de' + call, 'Happy Birthday,' + name.
    The result is ordinary text and codes losslessly (the phrase is one term, the name a name token)."""
    parts = [greeting.upper() if upper else greeting]
    if year is not None:
        parts.append(str(year))
    if name:
        parts.append(name.upper() if upper else name)
    if call:
        parts += ["DE" if upper else "de", call]
    return " ".join(parts)


# ------------------------------------------------------------------ local park table (never bundled; tools/pota_import.py)
def park_refs(t: Text):
    return [f"{s.value[0]}-{s.value[1]}" for s in t.segments if s.kind == "ref"]


def park_info(ref: str, table: dict | None):
    """(name, location, lat, lon, grid) from a table the receiver imported itself, or None."""
    if not table:
        return None
    r = table.get("parks", table).get(ref)
    return tuple(r) if r else None
