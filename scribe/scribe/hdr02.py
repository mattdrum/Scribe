"""SCRIBE grammar-2 stream framing and bounded message header (D4, D18)."""
from dataclasses import dataclass
from math import modf

from . import format as F

GRAMMAR = 2
MSG, NOCRC, LIBSET, CANVAS, LITE = 0x08, 0x10, 0x20, 0x40, 0x80
MAX_HEADER = 2048
MAX_TO = 64
DAMAGED = "message header damaged"

_ALPHABET = b"ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 /-"
_GRID = (("A", 18), ("A", 18), ("0", 10), ("0", 10), ("a", 24), ("a", 24))
_TARGETS = ("NA SA EU AF AS OC AN AK AL AR AZ CA CO CT DC DE FL GA HI IA ID IL IN KS KY LA "
            "MA MD ME MI MN MO MS MT NC ND NE NH NJ NM NV NY OH OK OR PA RI SC SD TN TX UT "
            "VA VT WA WI WV WY US-AS US-GU US-MP US-PR US-VI").split()
_ROLES = {0: "to", 1: "to", 9: "to", 16: "to", 24: "to", 32: "to", 33: "to", 51: "to",
          8: "priority", 17: "loc", 25: "loc", 50: "loc", 26: "time", 34: "from",
          35: "callsign", 48: "subject", 49: "message"}


def is_v02(byte):
    return byte & 7 == GRAMMAR


def _has_header_crc(byte):
    return bool(byte & (MSG | CANVAS)) and not byte & NOCRC


@dataclass
class Header:
    caps: int
    libset: int
    canvas: dict | None
    entries: bytes | None
    crc_error: str | None
    id_bytes: memoryview


def read_header(r, byte, libraries=None, *, skipped=None, table_work=None):
    """Read after byte 0. A receipt scanner can omit the library collection."""
    caps = r.u()
    start = r.p
    libset = r.u() if byte & LIBSET else F.DEFAULT_LIBSET
    if libset == 0:
        count = r.u()
        if count > (r.end - r.p) // 4:
            raise ValueError("short library list")
        for _ in range(count):
            item = (r.u(), r.u(), r.raw(2))
            if libraries is not None:
                r.charge(64)
                libraries.append(item)
    canvas = None
    if byte & CANVAS:
        canvas = dict(w=r.u(), h=r.u(), bg=r.u(), npal=r.u())
        count = canvas["npal"]
        if count > r.end - r.p:
            raise ValueError("read past end")
        # Admit the retained op list before materializing it, including during header scans.
        r.charge(64 * count)
        canvas["ops"] = F.decode_ops(r, r.end, version=GRAMMAR, count=count, skipped=skipped, table_work=table_work)
    entries = None
    crc_error = None
    view = memoryview(r.b)
    error = DAMAGED if byte & MSG else "stream header damaged"
    try:
        if byte & MSG:
            n = r.u()
            if n > MAX_HEADER:
                raise ValueError(DAMAGED)
            entries = r.raw(n)
        end = r.p
        if _has_header_crc(byte):
            checksum = r.raw(2)
            r.charge(end)
            if F.crc16(view[:end]).to_bytes(2, "big") != checksum:
                crc_error = error
    except F.ReceiveWorkLimit:
        raise
    except ValueError as exc:
        raise ValueError(error) from exc
    return Header(caps, libset, canvas, entries, crc_error, view[start:end])


def _text(value):
    if not isinstance(value, str):
        raise ValueError("expected message header string")
    return value


def _uint(value, bits, error):
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError(error)
    return value


def _pack_text(w, value):
    value = _text(value)
    if len(value) > MAX_HEADER:
        raise ValueError(DAMAGED)
    data = value.encode()
    if len(data) > MAX_HEADER:
        raise ValueError(DAMAGED)
    data = data.upper()
    w.u(len(data))
    for i in range(0, len(data), 3):
        word = 0
        for ch in data[i:i + 3].ljust(3):
            digit = _ALPHABET.find(bytes([ch]))
            if digit < 0:
                raise ValueError("invalid base-40 character")
            word = word * 40 + digit
        w.raw(word.to_bytes(2, "big"))


def _unpack_text(chars, body):
    data = bytearray()
    for i in range(0, len(body), 2):
        word = int.from_bytes(body[i:i + 2], "big")
        for digit in (word // 1600, word // 40 % 40, word % 40):
            if digit >= len(_ALPHABET):
                raise ValueError("invalid base-40 word")
            data.append(_ALPHABET[digit])
    return data[:chars].decode("ascii")


def _write_grid(w, value, location):
    s = _text(value)
    if len(s) not in (2, 4, 6) or not s.isascii():
        raise ValueError("invalid grid")
    word = 0
    for ch, (base, radix) in zip(s.upper(), _GRID):
        digit = ord(ch) - ord(base.upper())
        if not 0 <= digit < radix:
            raise ValueError("invalid grid")
        word = word * radix + digit
    if len(s) == 2:
        word += 32400
    w.u8((24 if len(s) == 6 else 16) + location)
    w.raw(word.to_bytes(4 if len(s) == 6 else 2, "big"))


def _unpack_grid(body):
    word = int.from_bytes(body, "big")
    size = 6 if len(body) == 4 else 4
    if size == 4 and word >= 32400:
        size = 2
        word -= 32400
    chars = []
    for base, radix in reversed(_GRID[:size]):
        word, digit = divmod(word, radix)
        chars.append(chr(ord(base) + digit))
    if word:
        raise ValueError("invalid grid")
    return "".join(reversed(chars))


def _cq_value(n):
    if n == 0:
        return "DX"
    if n <= 40:
        return f"Z{n}"
    if n < 41 + len(_TARGETS):
        return _TARGETS[n - 41]
    return {"raw": n}


def _cq_number(value):
    if isinstance(value, dict):
        return _uint(value.get("raw"), 8, "invalid CQ target")
    if isinstance(value, str) and value.isascii():
        name = value.upper()
        if name == "DX":
            return 0
        if name.startswith("Z"):
            digits = name[1:].removeprefix("+").lstrip("0")
            if digits.isdigit() and len(digits) <= 2 and 1 <= int(digits) <= 40:
                return int(digits)
        if name in ("GU", "MP", "PR", "VI"):
            name = "US-" + name
        if name in _TARGETS:
            return 41 + _TARGETS.index(name)
    raise ValueError("invalid CQ target")


def _entry_body(r, tag):
    chars = 0
    if tag < 32:
        size = (0, 1, 2, 4)[tag // 8]
    elif tag < 48:
        chars = r.u()
        size = 2 * ((chars + 2) // 3)
    else:
        size = r.u()
    return chars, r.raw(size)


def _entry_value(tag, chars, body, fuel):
    if tag == 0:
        return {"cq": None}
    if tag == 1:
        return {"everyone": True}
    if tag == 8:
        return body[0]
    if tag == 9:
        return {"cq": _cq_value(body[0])}
    if tag in (16, 17, 24, 25):
        return {"cq_grid" if tag in (16, 24) else "grid": _unpack_grid(body)}
    if tag == 26:
        return int.from_bytes(body, "big")
    if tag in (32, 33, 34, 35):
        s = _unpack_text(chars, body)
        if tag in (32, 33):
            return {"call" if tag == 32 else "group": s}
        return s
    if tag == 50:
        xy = F.R(body, fuel=fuel)
        lat, lon = xy.s(), xy.s()
        if xy.more():
            raise ValueError("invalid coordinates")
        return dict(lat_e5=lat, lon_e5=lon, lat=lat / 1e5, lon=lon / 1e5)
    s = body.decode("utf-8")
    return {"group": s} if tag == 51 else s


def decode_message(data, fuel=None):
    r = F.R(data, fuel=fuel)
    msg, notices, seen = {}, [], set()
    to_count = 0
    while r.more():
        tag = r.u()
        start = r.p
        chars, body = _entry_body(r, tag)
        r.charge(32 + 2 * len(body))
        key = _ROLES.get(tag)
        if key == "to":
            to_count += 1
            if to_count > MAX_TO:
                if to_count == MAX_TO + 1:
                    notices.append("extra To entries ignored")
                continue
        elif key in seen:
            notices.append(f"duplicate {key} ignored")
            continue
        if key is not None:
            seen.add(key)
            try:
                value = _entry_value(tag, chars, body, fuel)
            except F.ReceiveWorkLimit:
                raise
            except ValueError:
                notices.append(f"invalid message header tag {tag} kept raw")
            else:
                if key == "to":
                    msg.setdefault(key, []).append(value)
                else:
                    msg[key] = value
                continue
        msg.setdefault("unknown", []).append({"tag": tag, "hex": data[start:r.p].hex()})
    return msg, notices


def _write_bytes(w, tag, data):
    if len(data) > MAX_HEADER:
        raise ValueError(DAMAGED)
    w.u8(tag)
    w.u(len(data))
    w.raw(data)


def _write_to(w, entry):
    if not isinstance(entry, dict):
        raise ValueError("invalid To entry")
    if "cq" in entry:
        if entry["cq"] is None:
            w.u8(0)
        else:
            w.raw(bytes((9, _cq_number(entry["cq"]))))
    elif entry.get("everyone") is True:
        w.u8(1)
    elif "cq_grid" in entry:
        _write_grid(w, entry["cq_grid"], False)
    elif "call" in entry:
        w.u8(32)
        _pack_text(w, entry["call"])
    elif "group" in entry:
        s = _text(entry["group"])
        if not s or s.startswith("@"):
            raise ValueError("expected group without @")
        if len(s) <= 12 and s.isascii() and all(ch.isalnum() or ch == "-" for ch in s):
            w.u8(33)
            _pack_text(w, s)
        else:
            _write_bytes(w, 51, s.encode())
    else:
        raise ValueError("invalid To entry")


def _coord(loc, key):
    fixed = key + "_e5"
    if fixed in loc:
        n = loc[fixed]
        if type(n) is not int or not -(1 << 63) <= n < 1 << 63:
            raise ValueError("invalid fixed coordinate")
        return n
    if type(loc.get(key)) not in (int, float):
        raise ValueError("missing coordinate")
    if not -(1 << 63) <= loc[key] < 1 << 63:
        raise ValueError("coordinate out of range")
    n = loc[key] * 1e5
    if not -(1 << 63) <= n < 1 << 63:
        raise ValueError("coordinate out of range")
    fraction, whole = modf(n)
    return int(whole) + (fraction >= 0.5) - (fraction <= -0.5)


def _write_unknown(w, entry):
    entry = entry if isinstance(entry, dict) else {}
    tag = _uint(entry.get("tag"), 64, "invalid raw tag")
    s = _text(entry.get("hex"))
    if len(s) > 2 * MAX_HEADER or len(s.encode()) > 2 * MAX_HEADER:
        raise ValueError(DAMAGED)
    if len(s.encode()) % 2:
        raise ValueError("odd hex")
    digits = "0123456789abcdefABCDEF"
    raw = bytearray()
    for i in range(0, len(s), 2):
        # Rust parses each pair as an unsigned radix-16 integer.
        pair = s[i:i + 2].removeprefix("+")
        if not pair or any(ch not in digits for ch in pair):
            raise ValueError("invalid digit found in string")
        raw.append(int(pair, 16))
    r = F.R(raw)
    try:
        _entry_body(r, tag)
    except ValueError as exc:
        raise ValueError("invalid raw entry") from exc
    if r.more():
        raise ValueError("invalid raw entry")
    w.u(tag)
    w.raw(raw)


def encode_message(msg):
    if not isinstance(msg, dict):
        raise ValueError("expected message header object")
    w = F.W()
    recipients = msg.get("to", [])
    if not isinstance(recipients, list):
        raise ValueError("expected To list")
    if len(recipients) > MAX_TO:
        raise ValueError("too many To entries")
    for entry in recipients:
        _write_to(w, entry)
        if len(w.b) > MAX_HEADER:
            raise ValueError(DAMAGED)
    if "priority" in msg:
        w.u8(8)
        w.u8(_uint(msg["priority"], 8, "invalid priority"))
    for key, tag in (("from", 34), ("callsign", 35)):
        if key in msg:
            w.u8(tag)
            _pack_text(w, msg[key])
    if "time" in msg:
        w.u8(26)
        w.raw(_uint(msg["time"], 32, "invalid time").to_bytes(4, "big"))
    for key, tag in (("subject", 48), ("message", 49)):
        if key in msg:
            _write_bytes(w, tag, _text(msg[key]).encode())
    if "loc" in msg:
        loc = msg["loc"] if isinstance(msg["loc"], dict) else {}
        if "grid" in loc:
            _write_grid(w, loc["grid"], True)
        else:
            xy = F.W()
            xy.s(_coord(loc, "lat"))
            xy.s(_coord(loc, "lon"))
            _write_bytes(w, 50, xy.b)
    unknown = msg.get("unknown", [])
    if not isinstance(unknown, list):
        raise ValueError("expected unknown entry list")
    for entry in unknown:
        _write_unknown(w, entry)
        if len(w.b) > MAX_HEADER:
            raise ValueError(DAMAGED)
    if len(w.b) > MAX_HEADER:
        raise ValueError(DAMAGED)
    return w.b


def write_header(w, doc, canvas, nocrc):
    w.version = GRAMMAR
    start = len(w.b)
    byte = GRAMMAR
    if hasattr(doc, "msg"):
        byte |= MSG
    if nocrc:
        byte |= NOCRC
    libset = _uint(doc.libset, 64, "invalid libset")
    if libset != F.DEFAULT_LIBSET:
        byte |= LIBSET
    if canvas is not None:
        byte |= CANVAS
    if getattr(doc, "lite", False) is True:
        byte |= LITE
    w.u8(byte)
    w.u(F.compute_caps(doc) if doc.caps is None else _uint(doc.caps, 64, "invalid caps"))
    if byte & LIBSET:
        F.write_libset(w, doc, libset, v02=True)
    if canvas is not None:
        if not isinstance(canvas, dict):
            raise ValueError("invalid canvas")
        for key in ("w", "h", "bg"):
            w.u(_uint(canvas.get(key), 64, "invalid canvas"))
        ops = canvas.get("ops", [])
        if not isinstance(ops, list):
            raise ValueError("invalid canvas palette")
<<<<<<< HEAD
        supplied = _uint(canvas.get("npal", 0), 64, "invalid npal")
        if "ops" not in canvas and supplied:
            raise ValueError("canvas palette count mismatch")
        palette = w.child()
        count = F._encode_list02(ops, palette, F.Pen())
        w.u(count)
        w.raw(palette.b)
=======
        # The emitted count is the number of retained ops: a decoded skippable
        # palette op is dropped, so the received wire count may be larger.
        n = len(ops)
        w.u(n)
        F.encode_ops(ops, w)
>>>>>>> feat/v02-slice2-tables
    if byte & MSG:
        data = encode_message(doc.msg)
        w.u(len(data))
        w.raw(data)
    if _has_header_crc(byte):
        w.raw(F.crc16(w.b[start:]).to_bytes(2, "big"))
