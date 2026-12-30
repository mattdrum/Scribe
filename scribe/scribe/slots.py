"""Starter-pack slot registry (SPEC section 31).

A *slot* is a named, typed value a template shows: call, name, QTH, grid, date, UTC, band, mode, RST and so on.
Slot ids are global and append-only, so a receiver that has no copy of a template can still decode every slot
and list ``label: value`` (the graceful fallback of SPEC 31.6). Types fix the wire encoding::

    str    u byte count + UTF-8                    callsigns, names, free text, references
    grid   u    4-, 6- or 8-character Maidenhead locator (ADR 0013 §4)
    date   u    days since 2020-01-01 (UTC)
    utc    u    minutes since 00:00
    band   u    standard BANDS index; class-3 escape for a custom label
    mode   u    standard MODES index; class-3 escape for a custom label
    rst    u    599 -> 599, 59 -> 1059, signed dB (FT8) -> 2099 + dB      readability/strength/tone
    snr    s    signal-to-noise ratio in dB (FT8 style)
    freq   u    units of 100 Hz (14.074 MHz -> 140740)
    uint   u
    qslreq u    index into QSL_REQ
    qsos   u n, n * (str call, u utc, u band, u mode, u rst_sent, u rst_rcvd)

A field format (``"{band} {mode}"``) is the little language a template uses to build a displayed string from slots; a
field naming a slot that was not sent is the empty string (SPEC 31.4).
"""
from __future__ import annotations

import datetime as dt
import json
import re

from . import equip as E
from . import maps as M
from . import keyed_slots as wire
from . import starter_bundle
from .records import grid_pack, grid_unpack
from .format import R, W

EPOCH = dt.date(2020, 1, 1)
BANDS = list(E.BANDS)            # '2200 m' .. 'other'; shared with the equipment dictionary
MODES = ["", "SSB", "CW", "FM", "AM", "FT8", "FT4", "RTTY", "PSK31", "JS8", "VARA HF", "VARA FM", "Packet",
         "APRS", "DMR", "D-STAR", "C4FM", "Olivia", "SSTV", "Hell", "Q65", "MSK144", "JT65", "WSPR", "Meshtastic",
         "LoRa", "Winlink", "Pactor", "FreeDV", "Digital", "USB", "LSB", "Echolink", "AllStar", "ARDOP", "Contestia"]
QSL_REQ = ["", "PSE QSL", "TNX QSL", "QSL via bureau", "QSL via LoTW", "eQSL", "QSL direct", "QSL via M0OXO"]

# id: (name, type, label, example)
SLOTS = {
    1: ("call", "str", "Call", "N0OUR"),
    2: ("name", "str", "Name", "Alex"),
    3: ("qth", "str", "QTH", "Skybend, TN"),
    4: ("grid", "grid", "Grid", "FN42cd"),
    5: ("date", "date", "Date", "2026-12-02"),
    6: ("utc", "utc", "UTC", "1432"),
    7: ("band", "band", "Band", "20 m"),
    8: ("mode", "mode", "Mode", "FT8"),
    9: ("rst_s", "rst", "RST sent", "599"),
    10: ("rst_r", "rst", "RST rcvd", "579"),
    11: ("freq", "freq", "Frequency MHz", "14.074"),
    12: ("their_call", "str", "To radio", "W1AW"),
    13: ("their_grid", "grid", "Their grid", "FN31pr"),
    14: ("their_name", "str", "Their name", "Hiram"),
    15: ("park_ref", "str", "Park", "K-4571"),
    16: ("summit_ref", "str", "Summit", "W4T/SU-001"),
    17: ("iota_ref", "str", "IOTA", "NA-067"),
    18: ("satellite", "str", "Satellite", "AO-91"),
    19: ("power_w", "uint", "Power W", "5"),
    20: ("snr", "snr", "SNR dB", "-06"),
    21: ("qsl_via", "str", "QSL via", "LoTW"),
    22: ("greeting", "str", "Greeting", "Merry Christmas and 73"),
    23: ("message", "str", "Message", "Tnx fer the QSO"),
    24: ("event", "str", "Event", "Hamvention 2027"),
    25: ("venue", "str", "Venue", "Dayton Arena"),
    26: ("contest", "str", "Contest", "ARRL SS CW"),
    27: ("exch_s", "str", "Exchange sent", "001 A 72 TN"),
    28: ("exch_r", "str", "Exchange rcvd", "112 B 68 VA"),
    29: ("dxcc", "str", "Country", "United States"),
    30: ("operator", "str", "Operator", "N0OUR"),
    31: ("year", "uint", "Year", "2026"),
    32: ("rig_text", "str", "Rig", "IC-7300"),
    33: ("ant_text", "str", "Antenna", "3-el Yagi"),
    34: ("qsos", "qsos", "QSOs", ""),
    35: ("max_el", "uint", "Max elevation", "62"),
    36: ("sat_mode", "str", "Sat mode", "V/U FM"),
    37: ("uplink", "freq", "Uplink MHz", "145.960"),
    38: ("downlink", "freq", "Downlink MHz", "435.250"),
    39: ("score", "uint", "Score", "184200"),
    40: ("qso_num", "uint", "QSO number", "1"),
    41: ("url", "str", "URL", "https://www.qrz.com/db/N0OUR"),
    42: ("sota_pts", "uint", "SOTA points", "10"),
    43: ("elev_m", "uint", "Elevation m", "1234"),
    44: ("qsl_req", "qslreq", "QSL request", "TNX QSL"),
    45: ("tagline", "str", "Tagline", "Chasing photons since 1999"),
    46: ("club", "str", "Club", "Greene County ARC"),
    47: ("heard", "str", "Heard", "W1AW"),
    48: ("pass_utc", "utc", "Pass UTC", "1844"),
}
BY_NAME = {v[0]: (k, v[1], v[2], v[3]) for k, v in SLOTS.items()}
REGISTRY = json.loads(starter_bundle.read_resource(starter_bundle.SLOTS))
KEYED_SLOTS = {s["id"]: s for s in REGISTRY["slots"]}
KEYED_NAMES = {s["name"]: s for s in REGISTRY["slots"]}
TYPES = {t["name"]: t for t in REGISTRY["types"]}
CUSTOM_ENUMS = {"band", "mode", "enum", "section", "equip"}


EQUIP_SLOT = "equip"      # not on the slot wire: a separate x chunk (ext 65), drawn in the template's equip box


def band_index(b) -> int:
    if isinstance(b, int):
        return b
    s = str(b).strip().lower().replace(" ", "")
    for i, x in enumerate(BANDS):
        if x.replace(" ", "").lower() == s:
            return i
    return len(BANDS) - 1


def mode_index(m) -> int:
    if isinstance(m, int):
        return m
    s = str(m).strip().lower()
    for i, x in enumerate(MODES):
        if i and x.lower() == s:
            return i
    return 0


# Each precision occupies its own consecutive range of mixed-radix locators.
_GRID6_START = 18 * 18 * 10 * 10
_GRID6_COUNT = _GRID6_START * 24 * 24
_GRID8_START = _GRID6_START + _GRID6_COUNT
_GRID_LIMIT = _GRID8_START + _GRID6_COUNT * 100


def grid_to_int(g: str) -> int:
    g = g.strip()
    if not re.fullmatch(r"[A-R]{2}[0-9]{2}(?:[A-X]{2}(?:[0-9]{2})?)?", g, re.ASCII | re.I):
        raise ValueError(f"invalid 4-, 6- or 8-character grid {g!r}")
    value, length = grid_pack(g)
    return value + {4: 0, 6: _GRID6_START, 8: _GRID8_START}[length]


def int_to_grid(n: int) -> str:
    if not 0 <= n < _GRID_LIMIT:
        raise ValueError("template grid is outside its defined range")
    if n < _GRID6_START:
        return grid_unpack(n, 4)
    if n < _GRID8_START:
        return grid_unpack(n - _GRID6_START, 6)
    return grid_unpack(n - _GRID8_START, 8)


def norm_date(d) -> str:
    if isinstance(d, dt.datetime):
        d = d.date()
    if isinstance(d, dt.date):
        return d.isoformat()
    return dt.date.fromisoformat(str(d)).isoformat()


def norm_utc(t) -> str:
    if isinstance(t, (dt.time, dt.datetime)):
        return f"{t.hour:02d}{t.minute:02d}"
    s = str(t).strip().lower().rstrip("z").replace(":", "")
    s = s.zfill(4)
    h, m = int(s[:2]), int(s[2:4])
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError(f"UTC {t!r}")
    return f"{h:02d}{m:02d}"


def norm_rst(r) -> str:
    """a report: 2 or 3 digits (RS / RST) or a signed dB value (-06, +05: FT8 style)"""
    s = str(r).strip()
    if re.fullmatch(r"[+-]\d{1,2}", s):
        return f"{int(s):+03d}"
    if not (s.isdigit() and len(s) in (2, 3)):
        raise ValueError(f"report {r!r}: 2-3 digits or a signed dB value")
    return s


def norm_freq(f) -> str:
    """-> MHz string with at least 3 decimals (the display form), exact to 100 Hz"""
    n = freq_to_int(f)
    s = f"{n / 10000:.4f}"
    return s[:-1] if s.endswith("0") else s


def freq_to_int(f) -> int:
    return int(round(float(f) * 10000))


def norm(slot: str, v):
    """The canonical (display-equal, round-trip-stable) Python value of a slot value."""
    field = KEYED_NAMES[slot]
    t = field["type"]
    if t == "call":
        if not isinstance(v, str) or not re.fullmatch(r"[A-Z0-9/]+", v):
            raise ValueError("callsign must use uppercase ASCII letters, digits or /")
        return v
    if t in ("enum", "section", "equip"):
        return v
    if t in ("str", "image"):
        return str(v)
    if t == "grid":
        g = str(v).strip()
        return int_to_grid(grid_to_int(g))
    if t == "date":
        return norm_date(v)
    if t == "utc":
        return norm_utc(v)
    if t == "band":
        i = band_index(v)
        return BANDS[i] if i < len(BANDS) - 1 else str(v)
    if t == "mode":
        return MODES[mode_index(v)] if mode_index(v) else str(v)
    if t == "rst":
        return norm_rst(v)
    if t == "snr":
        return int(v)
    if t == "freq":
        return norm_freq(v)
    if t == "uint":
        return int(v)
    if t == "qslreq":
        if isinstance(v, int):
            return QSL_REQ[v]
        return QSL_REQ[QSL_REQ.index(v)]
    if t == "qsos":
        return [norm_qso(q) for q in v]
    raise KeyError(t)


def norm_qso(q) -> dict:
    if not isinstance(q, dict):
        q = dict(zip(("call", "utc", "band", "mode", "rst_s", "rst_r"), q))
    return {"call": str(q["call"]), "utc": norm_utc(q["utc"]), "band": norm("band", q["band"]),
            "mode": norm("mode", q["mode"]), "rst_s": norm_rst(q.get("rst_s", "599")),
            "rst_r": norm_rst(q.get("rst_r", "599"))}


def _w_str_enum(w: W, idx: int, text, other_idx: int):
    w.u(idx)
    if idx == other_idx:
        w.str(str(text))


def _enc_rst(r: str) -> int:
    if r[0] in "+-":
        return 2000 + 99 + int(r)
    return int(r) if len(r) == 3 else 1000 + int(r)


def _dec_rst(n: int) -> str:
    if n >= 2000:
        return f"{n - 2099:+03d}"
    return f"{n:03d}" if n < 1000 else f"{n - 1000:02d}"


def _enc_value(w: W, t: str, v):
    if t == "str":
        w.rawstr(v)
    elif t == "grid":
        w.u(grid_to_int(v))
    elif t == "date":
        n = (dt.date.fromisoformat(v) - EPOCH).days
        if n < 0:
            raise ValueError("date before 2020-01-01")
        w.u(n)
    elif t == "utc":
        w.u(int(v[:2]) * 60 + int(v[2:]))
    elif t == "band":
        i = band_index(v)
        w.u(i)
        if i == len(BANDS) - 1:
            w.rawstr(str(v))
    elif t == "mode":
        i = mode_index(v)
        w.u(i)
        if i == 0:
            w.rawstr(str(v))
    elif t == "rst":
        w.u(_enc_rst(v))
    elif t == "snr":
        w.s(v)
    elif t == "freq":
        w.u(freq_to_int(v))
    elif t == "uint":
        w.u(v)
    elif t == "qslreq":
        w.u(QSL_REQ.index(v))
    elif t == "qsos":
        w.u(len(v))
        for q in v:
            w.rawstr(q["call"])
            _enc_value(w, "utc", q["utc"])
            _enc_value(w, "band", q["band"])
            _enc_value(w, "mode", q["mode"])
            w.u(_enc_rst(q["rst_s"]))
            w.u(_enc_rst(q["rst_r"]))
    else:
        raise KeyError(t)


def _dec_value(r: R, t: str, keyed=False):
    def read_string():
        if keyed:
            return r.rawstr()
        try:
            return r.str()
        except UnicodeDecodeError as error:
            return error.object.hex()
    if t == "str":
        return read_string()
    if t == "grid":
        return int_to_grid(r.u())
    if t == "date":
        return (EPOCH + dt.timedelta(days=r.u())).isoformat()
    if t == "utc":
        n = r.u()
        return f"{n // 60:02d}{n % 60:02d}"
    if t == "band":
        i = r.u()
        if i == len(BANDS) - 1:
            return read_string()
        return BANDS[i]
    if t == "mode":
        i = r.u()
        return read_string() if i == 0 else MODES[i]
    if t == "rst":
        return _dec_rst(r.u())
    if t == "snr":
        return r.s()
    if t == "freq":
        n = r.u()
        s = f"{n / 10000:.4f}"
        return s[:-1] if s.endswith("0") else s
    if t == "uint":
        return r.u()
    if t == "qslreq":
        i = r.u()
        return QSL_REQ[i] if i < len(QSL_REQ) else ""
    if t == "qsos":
        out = []
        for _ in range(r.u()):
            c = read_string()
            out.append({"call": c, "utc": _dec_value(r, "utc"), "band": _dec_value(r, "band", keyed),
                        "mode": _dec_value(r, "mode", keyed), "rst_s": _dec_rst(r.u()), "rst_r": _dec_rst(r.u())})
        return out
    raise KeyError(t)


IMAGE_KINDS = ("symbol", "SYMDEF", "IMAGE", "hash")


def encode_field(slot, value):
    """Map a semantic value to its canonical registry-v1 wire field."""
    name, sid, t = slot["name"], slot["id"], slot["type"]
    if isinstance(value, int) and t in ("band", "mode"):
        lower, end = (0, len(BANDS) - 1) if t == "band" else (1, len(MODES))
        if not lower <= value < end:
            raise ValueError("custom enum values require a label")
    value = norm(name, value)
    if slot.get("wire_class") == 1:
        return wire.Field(sid, 1, int(value))
    if t in ("str", "call"):
        return wire.Field(sid, 2, value.encode("utf-8"))
    if t == "image":
        label, _, arg = value.partition(" ")
        kind = IMAGE_KINDS.index(label) + 1
        w = W()
        w.u(kind)
        if kind == 4:
            digest = bytes.fromhex(arg)
            if len(digest) != 8:
                raise ValueError("expected 8-byte cached image hash")
            w.u8(1)  # SHA-256, truncated to eight bytes for the image selector
            w.raw(digest)
        else:
            wire._uint(w, int(arg))
        return wire.Field(sid, 2, bytes(w.b))
    if t in CUSTOM_ENUMS:
        if t == "band":
            index = band_index(value)
            custom = index == len(BANDS) - 1
        elif t == "mode":
            index = mode_index(value)
            custom = index == 0
        elif isinstance(value, int):
            index, custom = value, False
        else:
            choices = slot.get("enum", [])
            index = choices.index(value) + 1 if value in choices else 0
            custom = index == 0
        if custom:
            return wire.Field(sid, 3, wire.TypedValue(TYPES[t]["id"], 0, value.encode("utf-8")))
        return wire.Field(sid, 0, index)
    w = W()
    _enc_value(w, t, value)
    wc = TYPES[t]["wire_class"]
    if wc == 2:
        return wire.Field(sid, wc, bytes(w.b))
    reader = R(w.b)
    return wire.Field(sid, wc, reader.s() if wc == 1 else reader.u())


def encode_slots(slots: dict) -> bytes:
    fields = [encode_field(KEYED_NAMES[k], v) for k, v in slots.items() if v is not None and k != EQUIP_SLOT]
    return wire.encode(sorted(fields, key=lambda f: f.slot_id))


def decode_slots(r: R) -> tuple[dict, list]:
    return decode_fields(wire.decode(r))


def decode_fields(fields):
    out, unknown = {}, []
    for field in fields:
        slot = KEYED_SLOTS.get(field.slot_id)
        if not slot:
            unknown.append(field.slot_id)
            continue
        name, t = slot["name"], slot["type"]
        typ = TYPES[t]
        v = field.value
        if t in CUSTOM_ENUMS and isinstance(v, wire.TypedValue) and (v.type_id, v.version) == (typ["id"], 0):
            try:
                value = v.payload.decode("utf-8")
            except UnicodeDecodeError:
                unknown.append(field.slot_id)
                continue
        elif field.wire_class != slot.get("wire_class", typ["wire_class"]):
            unknown.append(field.slot_id)
            continue
        elif t in ("str", "call"):
            try:
                value = norm(name, v.decode("utf-8"))
            except UnicodeDecodeError:
                unknown.append(field.slot_id)
                continue
        elif t == "image":
            body = R(v)
            kind = body.u()
            if not 1 <= kind <= len(IMAGE_KINDS):
                unknown.append(field.slot_id)
                continue
            if kind == 4:
                if body.u8() != 1:
                    unknown.append(field.slot_id)
                    continue
                arg = body.raw(8).hex()
            else:
                arg = body.u()
            if body.more():
                raise ValueError("trailing image reference bytes")
            value = f"{IMAGE_KINDS[kind - 1]} {arg}"
        elif t in ("section", "equip", "enum"):
            choices = slot.get("enum", [])
            value = choices[v - 1] if 0 < v <= len(choices) else v
        elif t in ("band", "mode"):
            choices = BANDS if t == "band" else MODES
            if v >= len(choices) or v == (len(BANDS) - 1 if t == "band" else 0):
                unknown.append(field.slot_id)
                continue
            value = choices[v]
        elif field.wire_class == 1:
            value = v
        elif t == "qsos":
            body = R(v)
            try:
                value = _dec_value(body, t, keyed=True)
            except UnicodeDecodeError:
                unknown.append(field.slot_id)
                continue
            if body.p != body.end:
                raise ValueError("invalid QSO rows length")
        elif name in BY_NAME or t in {"grid", "date", "utc", "rst", "freq", "uint", "qslreq"}:
            w = W()
            w.u(v)
            value = _dec_value(R(w.b), t)
        else:
            unknown.append(field.slot_id)
            continue
        out[name] = value
    return out, unknown


def decode_alpha_slots(r: R, *, spans=None) -> tuple[dict, list]:
    """-> (known slots by name, [slot ids this receiver does not know]). A slot id this registry lacks ends the list
    (its length is unknown), so ids are only ever appended after every older id has been issued."""
    n = r.u()
    out, unknown = {}, []
    for _ in range(n):
        start = r.p
        sid = r.u8()
        if sid not in SLOTS:
            unknown.append(sid)
            break
        name, t, _l, _e = SLOTS[sid]
        out[name] = _dec_value(r, t)
        if spans is not None and name in ("call", "their_call"):
            spans.append((sid, start, r.p))
    return out, unknown


# ------------------------------------------------------------------ display and field formats
def display(name: str, v) -> str:
    """The text a slot shows."""
    t = KEYED_NAMES[name]["type"]
    if t == "snr":
        return f"{int(v):+03d}"
    if t == "uint":
        return str(v)
    return str(v)


_FMT = re.compile(r"\{([a-z0-9_.]+)(?:\|[^{}]*)?\}")


def fields_of(fmt: str):
    return _FMT.findall(fmt)


def flat(slots: dict) -> dict:
    """slot name -> display text, plus the qsos rows as q1.call, q1.utc, ..."""
    out = {}
    for k, v in slots.items():
        if k == "qsos":
            for i, q in enumerate(v, 1):
                out[f"q{i}.call"] = q["call"]
                out[f"q{i}.utc"] = q["utc"]
                out[f"q{i}.band"] = q["band"]
                out[f"q{i}.mode"] = q["mode"]
                out[f"q{i}.rst"] = q["rst_s"]
                out[f"q{i}.rstr"] = q["rst_r"]
            out["qn"] = str(len(v))
        elif k != EQUIP_SLOT:
            out[k] = display(k, v)
    return out


_OPT = re.compile(r"\{\?(.*?)\?\}")
_FLD = re.compile(r"\{([a-z0-9_.]+)(?:\|([^{}]*))?\}")


def expand_field(fmt: str, flat_slots: dict, *, placed=None) -> str:
    """Field-format evaluation (SPEC 31.4): ``{slot}``; ``{slot|default}`` (the default when the slot was not sent);
    ``{? optional {slot} text ?}`` (dropped when it names an absent slot). A field naming an absent slot, with no default,
    is the empty string."""
    used = set() if placed is not None else None

    def one(f, optional=False):
        miss = False

        def rep(m):
            nonlocal miss
            n, d = m.group(1), m.group(2)
            if n in flat_slots:
                if used is not None:
                    if optional:
                        return m[0]  # Substitute on the final pass if the group survives.
                    used.add(n)
                return flat_slots[n]
            if d is not None:
                return m[0] if optional and used is not None else d
            miss = True
            return ""
        out = _FLD.sub(rep, f)
        return "" if miss else out
    value = one(_OPT.sub(lambda m: one(m.group(1), optional=True), fmt))
    if value and used is not None:
        placed.update(used)
    return value


def grid_latlon(g: str):
    la, lo, _dla, _dlo = M.from_maidenhead(g)
    return la, lo
