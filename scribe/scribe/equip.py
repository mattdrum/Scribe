"""SCRIBE equipment dictionary: codes for rigs, antennas, towers, software and the rest of a station.

Extension chunk ``x`` with registry id 65 (ignorable). Capability bit 32768 (advisory, ignorable by position).
Normative text: SPEC section 28. Data: ``spec/equipment/equipment-dict-v1.json`` (built from the CSV files by
``tools/build_equipment.py``; ids are append-only, so a code never changes meaning).

Wire format (payload after the ``x`` chunk's ``u ext_id``)::

    EQUIP  = b dict_version  b flags  [u dict_id]  [str title]  [u x u y u w u h]  [user table]  u n  item*
    flags  = bit0 box (receiver draws the list in that canvas rectangle), bit1 user table, bit2 dict_id present,
             bit3 title present; bits 4-7 reserved (must be 0)
    user table = u n, n * (b head, str name, [attrs])           head = cat | has_attrs << 4
    item   = b head  body  [attrs]  [str note]
    head   = cat (bits 0-3) | has_attrs << 4 | has_note << 5 | form << 6     form 0 dictionary, 1 free text, 2 user table
    body   = form 0: u index   form 1: str text   form 2: u user-table index
    attrs  = u n, n * (u key, value)       key = (attr_id << 2) | class;  class 0 u, 1 s (zigzag), 2 str, 3 ulist
                                           attr_id 31 = CUSTOM: str name, str value (class bits ignored)

A code is ``(index, category)``; the dictionary is organised by category so indexes stay small (index < 128 is
one byte). Dictionary version N never changes an index issued by version M < N: new entries are appended.
"""
from __future__ import annotations

import difflib
import json
from .receive_io import read_file
import math
import re
import struct
from pathlib import Path
from .resources import RESOURCE_ROOT

from . import format as F

EXT_ID = 65
CAP_EQUIP = 32768
CAT = {"rig": 1, "computer": 2, "antenna": 3, "tower": 4, "rotator": 5, "software": 6, "amplifier": 7, "tuner": 8,
       "feedline": 9, "power": 10, "interface": 11, "accessory": 12, "mode": 13}
CAT_NAME = {v: k for k, v in CAT.items()}
# CSV file name -> category name
FILE_CAT = {"rigs": "rig", "computers": "computer", "antennas": "antenna", "towers": "tower", "rotators": "rotator",
            "software": "software", "amplifiers": "amplifier", "tuners": "tuner", "feedlines": "feedline",
            "power": "power", "interfaces": "interface", "accessories": "accessory", "modes": "mode"}
FORM_DICT, FORM_TEXT, FORM_USER = 0, 1, 2
BANDS = ["2200 m", "630 m", "160 m", "80 m", "60 m", "40 m", "30 m", "20 m", "17 m", "15 m", "12 m", "10 m",
         "6 m", "4 m", "2 m", "1.25 m", "70 cm", "33 cm", "23 cm", "13 cm", "9 cm", "5 cm", "3 cm", "other"]
MODE_BITS = ["AM", "FM", "SSB", "CW", "RTTY", "DV", "DATA", "WFM", "AMS"]
IFACES = ["USB", "CAT", "soundcard", "serial", "Ethernet", "WiFi", "Bluetooth", "GPIO", "USB-OTG", "GPS", "CI-V", "PTT", "I2C"]
ROLES = ["main", "backup", "portable", "mobile", "base", "repeater", "receive only", "contest", "emergency"]

# attribute registry: id -> (name, class, label, unit, scale)   scale: displayed value = raw * scale
CLS_U, CLS_S, CLS_STR, CLS_LIST = 0, 1, 2, 3
ATTRS = {
    1: ("power_w", CLS_U, "Power", "W", 1),
    2: ("height_dm", CLS_U, "Height", "m", 0.1),
    3: ("bands", CLS_U, "Bands", "", 1),
    4: ("elements", CLS_U, "Elements", "", 1),
    5: ("gain_dbi_x10", CLS_S, "Gain", "dBi", 0.1),
    6: ("boom_cm", CLS_U, "Boom", "cm", 1),
    7: ("length_dm", CLS_U, "Length", "m", 0.1),
    8: ("count", CLS_U, "Qty", "", 1),
    9: ("version", CLS_STR, "Version", "", 1),
    10: ("os", CLS_STR, "OS", "", 1),
    11: ("cpu", CLS_STR, "CPU", "", 1),
    12: ("ram_mb", CLS_U, "RAM", "MB", 1),
    13: ("iface", CLS_U, "Interface", "", 1),
    14: ("modes", CLS_LIST, "Modes", "", 1),
    15: ("sections", CLS_U, "Sections", "", 1),
    16: ("wind_area_dft2", CLS_U, "Wind area", "ft2", 0.1),
    17: ("rotator", CLS_U, "Rotator", "", 1),
    18: ("feedline", CLS_U, "Feedline", "", 1),
    19: ("antenna", CLS_U, "Antenna", "", 1),
    20: ("tower", CLS_U, "Tower", "", 1),
    21: ("freq_khz", CLS_U, "Frequency", "kHz", 1),
    22: ("name", CLS_STR, "Label", "", 1),
    23: ("role", CLS_U, "Role", "", 1),
    24: ("power_mw", CLS_U, "Power", "mW", 1),
    25: ("serial", CLS_STR, "Serial", "", 1),
    26: ("year", CLS_U, "Year", "", 1),
    27: ("link", CLS_U, "Link", "", 1),
    28: ("capacity_kg", CLS_U, "Load", "kg", 1),
    29: ("mast_mm", CLS_U, "Mast", "mm", 1),
    30: ("tilt_deg", CLS_U, "Tilt", "deg", 1),
    31: ("custom", CLS_STR, "", "", 1),
}
ATTR_ID = {v[0]: k for k, v in ATTRS.items()}
CODE_ATTRS = {"rotator", "feedline", "antenna", "tower", "link"}   # values are full codes (index << 4 | cat)
CUSTOM_ID = 31

DATA_PATH = RESOURCE_ROOT / "spec" / "equipment" / "equipment-dict-v1.json"


def code(cat, index: int) -> int:
    """Full code of a dictionary entry: index << 4 | category (used by link attributes and by dims PARAM 26)."""
    c = CAT[cat] if isinstance(cat, str) else cat
    return (index << 4) | c


def split_code(c: int):
    return c & 15, c >> 4


# ------------------------------------------------------------------ the dictionary (data side)
class Dictionary:
    def __init__(self, data: dict):
        self.data = data
        self.version = data["version"]
        self.dict_id = data.get("id", 0)
        self.cats = {}
        for name, c in data["categories"].items():
            self.cats[CAT[name]] = c["entries"]
        self._norm = {}

    def size(self, cat=None) -> int:
        if cat is None:
            return sum(len(v) for v in self.cats.values())
        return len(self.cats.get(CAT[cat] if isinstance(cat, str) else cat, []))

    def entry(self, cat, index: int):
        c = CAT[cat] if isinstance(cat, str) else cat
        e = self.cats.get(c, [])
        return e[index] if 0 <= index < len(e) else None

    def name(self, cat, index: int) -> str | None:
        e = self.entry(cat, index)
        return None if e is None else entry_name(CAT_NAME[CAT[cat] if isinstance(cat, str) else cat], e)

    # ---- lookup
    def find(self, cat, text: str):
        """Exact (normalised) match of a display name or model: returns the index or None."""
        c = CAT[cat] if isinstance(cat, str) else cat
        t = _norm(text)
        for i, e in enumerate(self.cats.get(c, [])):
            n = entry_name(CAT_NAME[c], e)
            if _norm(n) == t or _norm(e.get("model", e.get("name", ""))) == t:
                return i
        return None

    def search(self, text: str, cat=None, limit: int = 8, min_score: float = 0.55):
        """Fuzzy match. Returns [(score 0..1, cat_name, index, display name)], best first."""
        q = _norm(text)
        if not q:
            return []
        cats = [CAT[cat] if isinstance(cat, str) else cat] if cat else sorted(self.cats)
        res = []
        qtok = set(_tokens(text))
        for c in cats:
            cn = CAT_NAME[c]
            for i, e in enumerate(self.cats[c]):
                key = (c, i)
                if key not in self._norm:
                    full = entry_name(cn, e)
                    mdl = e.get("model") or e.get("name") or ""
                    self._norm[key] = (full, _norm(full), _norm(mdl), set(_tokens(full)))
                full, nf, nm, toks = self._norm[key]
                if q == nf or q == nm:
                    s = 1.0
                elif nm and q in nm and len(q) >= 3:            # the query is a prefix or part of the model name
                    s = 0.75 + 0.2 * len(q) / len(nm)
                elif nm and nm in q and len(nm) >= 3:           # the model name is inside a longer query
                    s = 0.6 + 0.25 * len(nm) / len(q)
                elif q in nf and len(q) >= 3:
                    s = 0.70 + 0.2 * len(q) / len(nf)
                elif qtok and len(qtok) >= 2 and qtok <= toks:   # every word of the query is a word of the entry
                    s = 0.7 + 0.25 * len(qtok) / len(toks)
                else:
                    s = difflib.SequenceMatcher(None, q, nf).ratio() * 0.9
                    if qtok and toks:
                        s = max(s, 0.85 * len(qtok & toks) / len(qtok | toks))
                if s >= min_score:
                    res.append((round(s, 3), cn, i, full))
        res.sort(key=lambda r: (-r[0], CAT[r[1]], r[2]))
        return res[:limit]

    def best(self, text: str, cat=None, threshold: float = 0.8):
        r = self.search(text, cat, 1, threshold)
        return r[0] if r else None


_DICT = None


def load(path=None) -> Dictionary:
    global _DICT
    if path is None and _DICT is not None:
        return _DICT
    p = Path(path) if path else DATA_PATH
    d = Dictionary(json.loads(read_file(p)))
    if path is None:
        _DICT = d
    return d


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9+]", "", (s or "").lower())


def _tokens(s: str):
    return [t for t in re.split(r"[^a-z0-9+]+", (s or "").lower()) if t]


def entry_name(cat_name: str, e: dict) -> str:
    if cat_name in ("rig", "antenna", "amplifier", "tuner", "power", "interface", "accessory", "rotator"):
        make, model = e.get("make", ""), e.get("model", "")
        return (make + " " + model).strip() if make and not model.lower().startswith(make.lower()) else (model or make)
    return e.get("name") or e.get("model", "")


# ------------------------------------------------------------------ data model for a station list
class Item(dict):
    """{cat, form, index|text|user, attrs, note}. attrs maps attribute name -> value."""


def bands_to_mask(bands) -> int:
    m = 0
    for b in bands:
        m |= 1 << (BANDS.index(b) if isinstance(b, str) else b)
    return m


def mask_to_bands(m: int):
    return [BANDS[i] for i in range(len(BANDS)) if m >> i & 1]


def ref(cat, index, attrs=None, note=None):
    return Item(cat=CAT[cat] if isinstance(cat, str) else cat, form=FORM_DICT, index=index, attrs=dict(attrs or {}), note=note)


def text(cat, s, attrs=None, note=None):
    return Item(cat=(CAT[cat] if isinstance(cat, str) else cat) if cat else 0, form=FORM_TEXT, text=s,
                attrs=dict(attrs or {}), note=note)


def user_ref(cat, i, attrs=None, note=None):
    return Item(cat=CAT[cat] if isinstance(cat, str) else cat, form=FORM_USER, user=i, attrs=dict(attrs or {}), note=note)


class Equip:
    """A decoded or to-be-encoded equipment list."""

    def __init__(self, items=(), dict_version=None, dict_id=0, title=None, box=None, user_table=()):
        self.items = list(items)
        self.dict_version = dict_version if dict_version is not None else load().version
        self.dict_id = dict_id
        self.title = title
        self.box = box
        self.user_table = list(user_table)       # [Item(cat, text, attrs)]
        self.unknown_attrs = []
        self.damaged = False

    def __eq__(self, o):
        return isinstance(o, Equip) and encode(self) == encode(o)


def _attr_value_enc(w, aid, v):
    name, cls = ATTRS[aid][0], ATTRS[aid][1]
    if cls == CLS_U:
        w.u(int(v))
    elif cls == CLS_S:
        w.s(int(v))
    elif cls == CLS_STR:
        w.str(str(v))
    else:
        w.u(len(v))
        for x in v:
            w.u(int(x))


def _attrs_enc(w, attrs: dict):
    keys = []
    for k, v in attrs.items():
        if k == "custom":
            for cn, cv in (v.items() if isinstance(v, dict) else v):
                keys.append(("custom", (cn, cv)))
        else:
            keys.append((k, v))
    w.u(len(keys))
    for k, v in keys:
        aid = ATTR_ID[k]
        w.u((aid << 2) | ATTRS[aid][1])
        if aid == CUSTOM_ID:
            w.str(v[0]); w.str(str(v[1]))
        else:
            _attr_value_enc(w, aid, v)


def _attrs_dec(r, unknown=None):
    n = r.u()
    out = {}
    for _ in range(n):
        key = r.u()
        aid, cls = key >> 2, key & 3
        if aid == CUSTOM_ID:
            cn, cv = r.str(), r.str()
            out.setdefault("custom", {})[cn] = cv
            continue
        if cls == CLS_U:
            v = r.u()
        elif cls == CLS_S:
            v = r.s()
        elif cls == CLS_STR:
            v = r.str()
        else:
            v = [r.u() for _ in range(r.u())]
        if aid in ATTRS and ATTRS[aid][1] == cls:
            out[ATTRS[aid][0]] = v
        elif unknown is not None:
            unknown.append((aid, v))          # an attribute from a newer registry: parsed by class, kept, not shown
    return out


def encode(eq: Equip) -> bytes:
    w = F.W()
    w.u8(eq.dict_version)
    flags = (1 if eq.box else 0) | (2 if eq.user_table else 0) | (4 if eq.dict_id else 0) | (8 if eq.title else 0)
    w.u8(flags)
    if flags & 4:
        w.u(eq.dict_id)
    if flags & 8:
        w.str(eq.title)
    if flags & 1:
        for v in eq.box:
            w.u(v)
    if flags & 2:
        w.u(len(eq.user_table))
        for it in eq.user_table:
            has = bool(it.get("attrs"))
            w.u8(it["cat"] | (16 if has else 0))
            w.str(it["text"])
            if has:
                _attrs_enc(w, it["attrs"])
    w.u(len(eq.items))
    for it in eq.items:
        has_a = bool(it.get("attrs"))
        has_n = bool(it.get("note"))
        w.u8(it["cat"] | (16 if has_a else 0) | (32 if has_n else 0) | (it["form"] << 6))
        if it["form"] == FORM_DICT:
            w.u(it["index"])
        elif it["form"] == FORM_TEXT:
            w.str(it["text"])
        else:
            w.u(it["user"])
        if has_a:
            _attrs_enc(w, it["attrs"])
        if has_n:
            w.str(it["note"])
    return bytes(w.b)


def decode(b: bytes, *, fuel=None) -> Equip:
    r = F.R(b, fuel=fuel)
    ver = r.u8()
    flags = r.u8()
    eq = Equip(dict_version=ver)
    if flags & 0xF0:
        raise ValueError("reserved equipment flags")
    if flags & 4:
        eq.dict_id = r.u()
    if flags & 8:
        eq.title = r.str()
    if flags & 1:
        eq.box = tuple(r.u() for _ in range(4))
    if flags & 2:
        for _ in range(r.u()):
            h = r.u8()
            name = r.str()
            attrs = _attrs_dec(r, eq.unknown_attrs) if h & 16 else {}
            eq.user_table.append(Item(cat=h & 15, form=FORM_TEXT, text=name, attrs=attrs))
    try:
        for _ in range(r.u()):
            h = r.u8()
            form = h >> 6
            it = Item(cat=h & 15, form=form, attrs={}, note=None)
            if form == FORM_DICT:
                it["index"] = r.u()
            elif form == FORM_TEXT:
                it["text"] = r.str()
            elif form == FORM_USER:
                it["user"] = r.u()
            else:
                r.raw(r.u())
                continue
            if h & 16:
                it["attrs"] = _attrs_dec(r, eq.unknown_attrs)
            if h & 32:
                it["note"] = r.str()
            eq.items.append(it)
    except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
        raise
    except ValueError:
        if not eq.items:
            raise
        eq.damaged = True
    return eq


# ------------------------------------------------------------------ chunk integration
def chunk(eq: Equip) -> F.Chunk:
    c = F.Chunk("x")
    c.ext_id = EXT_ID
    c.data = encode(eq)
    return c


def from_chunk(c, *, fuel=None) -> Equip | None:
    if c.type == "x" and getattr(c, "ext_id", None) == EXT_ID:
        try:
            return decode(c.data, fuel=fuel)
        except (F.ReceiveWorkLimit, F.DecodeTextLimit, F.DecodeTextArithmetic):
            raise
        except Exception:                      # a damaged or newer payload: ignorable, the picture still draws
            return None
    return None


def find_equipment(doc):
    return [e for e in (from_chunk(c) for c in doc) if e is not None]


# ------------------------------------------------------------------ resolution and text (receiver side)
def _fmt_num(v):
    return str(int(v)) if float(v) == int(v) else f"{v:.1f}".rstrip("0").rstrip(".")


def attr_text(name: str, v, d: Dictionary | None = None) -> str:
    aid = ATTR_ID[name]
    _, cls, label, unit, scale = ATTRS[aid]
    if name == "bands":
        return "/".join(b.replace(" ", "") for b in mask_to_bands(v)) or "?"
    if name == "iface":
        return "+".join(IFACES[i] for i in range(len(IFACES)) if v >> i & 1)
    if name == "role":
        return ROLES[v] if v < len(ROLES) else f"role {v}"
    if name == "elements":
        return f"{v}-el"
    if name == "sections":
        return f"{v} section{'s' if v != 1 else ''}"
    if name == "modes":
        d = d or load()
        return ",".join(d.name("mode", i) or f"mode #{i}" for i in v)
    if name in CODE_ATTRS:
        d = d or load()
        cat, idx = split_code(v)
        n = d.name(cat, idx) if cat in CAT_NAME and d.entry(cat, idx) else f"unknown {CAT_NAME.get(cat, 'item')} #{idx}"
        return {"rotator": "rotator ", "feedline": "", "antenna": "", "tower": "", "link": "-> "}[name] + n
    if name == "height_dm":
        return f"{_fmt_num(v * scale)} m high"
    if name == "length_dm":
        return f"{_fmt_num(v * scale)} m"
    if cls == CLS_STR:
        return str(v)
    val = v * scale
    return f"{_fmt_num(val)} {unit}".strip()


def describe(item: Item, eq: Equip | None = None, d: Dictionary | None = None) -> str:
    """One display line for an item, using the receiver's local dictionary. A code the local dictionary does
    not have (or a dictionary of another id) reads 'unknown model #N (dict vV): upgrade the dictionary'."""
    d = d or load()
    ver = eq.dict_version if eq else d.version
    cat = CAT_NAME.get(item["cat"], "item")
    if item["form"] == FORM_TEXT:
        base = item["text"]
    elif item["form"] == FORM_USER:
        ut = eq.user_table if eq else []
        u = ut[item["user"]] if item["user"] < len(ut) else None
        base = u["text"] if u else f"unknown user entry #{item['user']}"
        if u:
            item = Item(item, attrs={**u["attrs"], **item["attrs"]})
    else:
        e = d.entry(item["cat"], item["index"]) if (eq is None or eq.dict_id == d.dict_id) else None
        label = "model" if cat in ("rig", "antenna", "amplifier", "tuner", "rotator") else cat
        if e is None:
            base = f"unknown {label} #{item['index']} (dict v{ver})"
            if eq is None or eq.dict_version > d.version or eq.dict_id != d.dict_id:
                base += ": upgrade the equipment dictionary"
        else:
            base = entry_name(cat, e)
    parts = [base]
    for k, v in item["attrs"].items():
        if k == "custom":
            parts += [f"{cn} {cv}" for cn, cv in v.items()]
        elif k != "name":
            parts.append(attr_text(k, v, d))
    s = ", ".join(parts)
    if item["attrs"].get("name"):
        s = item["attrs"]["name"] + ": " + s
    if item.get("note"):
        s += f" ({item['note']})"
    return s


def lines(eq: Equip, d: Dictionary | None = None):
    return [describe(it, eq, d) for it in eq.items]


def spec_summary(item: Item, d: Dictionary | None = None) -> dict:
    """The dictionary entry's own facts for a dictionary item (what the receiver can show on tap)."""
    d = d or load()
    if item["form"] != FORM_DICT:
        return {}
    e = d.entry(item["cat"], item["index"])
    return dict(e) if e else {}


def feedline_loss_db(entry: dict, mhz: float, length_m: float):
    """Interpolated loss (dB) of a coax entry at a frequency, from the datasheet points (30-900 MHz);
    None outside that range or when the dictionary has no loss data for it."""
    pts = [(f, entry.get(f"loss_{f}mhz")) for f in (30, 50, 150, 450, 900)]
    pts = [(f, float(v)) for f, v in pts if v not in (None, "")]
    if len(pts) < 2 or not (pts[0][0] <= mhz <= pts[-1][0]):
        return None
    for (f0, a0), (f1, a1) in zip(pts, pts[1:]):
        if f0 <= mhz <= f1:
            t = (math.log(mhz) - math.log(f0)) / (math.log(f1) - math.log(f0))
            per100ft = math.exp(math.log(a0) + t * (math.log(a1) - math.log(a0)))
            return per100ft * (length_m / 0.3048) / 100.0
    return None


# ------------------------------------------------------------------ free text -> codes (editor helper)
_UNIT = [(r"(\d+(?:\.\d+)?)\s*(?:kW)\b", lambda v: ("power_w", round(float(v) * 1000))),
         (r"(\d+(?:\.\d+)?)\s*(?:W|watts?)\b", lambda v: ("power_w", round(float(v))) if float(v) >= 1 else ("power_mw", round(float(v) * 1000))),
         (r"(\d+(?:\.\d+)?)\s*mW\b", lambda v: ("power_mw", round(float(v)))),
         (r"(\d+(?:\.\d+)?)\s*(?:m|meters?|metres?)\s*(?:high|up|agl|tall|height)\b", lambda v: ("height_dm", round(float(v) * 10))),
         (r"(\d+(?:\.\d+)?)\s*(?:ft|feet|')\s*(?:high|up|agl|tall|height)\b", lambda v: ("height_dm", round(float(v) * 3.048))),
         (r"(\d+)\s*-?\s*(?:el|ele|element)s?\b", lambda v: ("elements", int(v))),
         (r"(\d+(?:\.\d+)?)\s*dBi\b", lambda v: ("gain_dbi_x10", round(float(v) * 10)))]


def suggest(line: str, d: Dictionary | None = None, threshold: float = 0.8):
    """Turn a free-text equipment line ('IC-7300 100 W into a 3 el Yagi 12 m up') into an item: the best
    dictionary match for the name part plus the numeric attributes found. Returns an Item; when nothing matches
    well enough it is a free-text item (form 1), so nothing is lost."""
    d = d or load()
    attrs = {}
    rest = line
    for pat, fn in _UNIT:
        m = re.search(pat, rest, re.I)
        if m:
            k, v = fn(m.group(1))
            attrs.setdefault(k, v)
            rest = rest[:m.start()] + " " + rest[m.end():]
    name = re.sub(r"\b(into|with|on|at|using|a|an|the|and|up)\b", " ", rest, flags=re.I)
    name = re.sub(r"[,;]+", " ", name).strip()
    best = d.best(name, None, threshold) if name else None
    if best:
        s, cn, idx, full = best
        return ref(cn, idx, attrs)
    return text(None, line.strip())


# ------------------------------------------------------------------ compact binary form of the dictionary
SBEQ_MAGIC = b"SBEQ"
NUM_COLS = {   # per category, the numeric columns carried in the compact binary form (CSV column, scale to int)
    "rig": [("bands_mask", 1), ("modes_mask", 1), ("max_power_w", 1000), ("year_from", 1), ("year_to", 1)],
    "amplifier": [("max_output_w", 1)],
    "feedline": [("z_ohm", 1), ("loss_30mhz", 1000), ("loss_150mhz", 1000), ("loss_450mhz", 1000)],
    "rotator": [("vertical_load_kg", 1), ("vertical_momentary_kg", 1)],
    "tower": [("face_width_in", 100), ("std_guyed_height_ft", 1)],
    "power": [("max_current_a", 100)],
}


def _num(v, scale):
    try:
        return round(float(v) * scale)
    except (TypeError, ValueError):
        return None


def to_binary(d: Dictionary) -> bytes:
    """Names plus the main numeric facts, for devices that cannot afford the JSON (``.sbeq``)."""
    w = F.W()
    w.raw(SBEQ_MAGIC)
    w.u8(1)                               # binary form version
    w.u(d.dict_id)
    w.u(d.version)
    w.u(len(d.cats))
    for c in sorted(d.cats):
        cn = CAT_NAME[c]
        cols = NUM_COLS.get(cn, [])
        w.u8(c)
        w.u(len(d.cats[c]))
        for e in d.cats[c]:
            w.str(entry_name(cn, e))
            vals = [_num(e.get(k), sc) for k, sc in cols]
            mask = sum(1 << i for i, v in enumerate(vals) if v is not None)
            w.u(mask)
            for v in vals:
                if v is not None:
                    w.u(v)
    return bytes(w.b)


def from_binary(b: bytes) -> dict:
    """Parse ``.sbeq`` into {cat_name: [{'name':..., column: value}]} with the dictionary id and version."""
    r = F.R(b)
    if bytes(b[:4]) != SBEQ_MAGIC:
        raise ValueError("not an SBEQ file")
    r.p = 4
    r.u8()
    out = {"id": r.u(), "version": r.u(), "categories": {}}
    for _ in range(r.u()):
        c = r.u8()
        cn = CAT_NAME[c]
        cols = NUM_COLS.get(cn, [])
        ents = []
        for _ in range(r.u()):
            e = {"name": r.str()}
            mask = r.u()
            for i, (k, sc) in enumerate(cols):
                if mask >> i & 1:
                    v = r.u()
                    e[k] = v / sc if sc != 1 else v
            ents.append(e)
        out["categories"][cn] = ents
    return out


# ------------------------------------------------------------------ suggest-or-replace (shared policy, matcher.py)
def _item_cost(it) -> int:
    return len(encode(Equip([it]))) - len(encode(Equip([])))


def decide(line: str, policy=None, d: Dictionary | None = None, cat=None, context: str | None = None, span=None):
    """Whether a free-text equipment name should be replaced by a dictionary code, offered as a suggestion, or left
    alone (SPEC 30.8, non-normative). Returns a matcher.Decision whose candidate.key is the dictionary Item.
    `context` is the surrounding text and `span` the name's position in it, for the protected-span rules."""
    from . import matcher as M
    d = d or load()
    prot = M.protected_spans(context) if context is not None else M.protected_spans(line)
    sp = span if span is not None else (0, len(line))
    hits = d.search(line, cat, limit=4, min_score=0.5)
    orig = text(CAT[cat] if isinstance(cat, str) else cat, line.strip()) if cat else text(None, line.strip())
    cands = []
    for s, cn, i, full in hits:
        e = d.entry(cn, i)
        mdl = e.get("model") or e.get("name") or ""
        if line in (full, mdl):
            why = "exact"
        elif s >= 1.0:
            why = "normalized"
        else:
            why = "fuzzy"
        it = ref(cn, i)
        cands.append(M.Candidate(full, s, why, _item_cost(it), it))
    return M.decide(line, cands, _item_cost(orig), policy, sp if context is not None else None,
                    prot if context is not None else None)
