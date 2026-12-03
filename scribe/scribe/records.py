"""Typed data records (r chunks): key tables, packers and text-format converters.

kv keys are (id << 1 | is_string). Unknown keys are still parseable because the
type bit is in the key, so a receiver can show or skip fields it doesn't know."""
from __future__ import annotations
import datetime as dt
import hashlib
import math
import json
from pathlib import Path
from urllib.parse import urlsplit

from .format import KV_STR


def _keys(spec):
    """spec: 'NAME:s NAME2:i ...' -> (name->key, key->name)"""
    n2k, k2n = {}, {}
    for i, item in enumerate(spec.split()):
        name, typ = item.split(":")
        k = (i << 1) | (KV_STR if typ == "s" else 0)
        n2k[name] = k
        k2n[k] = name
    return n2k, k2n


META = _keys("TITLE:s AUTHOR:s CREATED:i DESC:s LICENSE:s LANG:s SOFTWARE:s SERIAL:i URL:s KEYWORDS:s")
GEOX = _keys("NAME:s ALT:i ACC:i TIME:i NOTE:s")
APRSX = _keys("COURSE:i SPEED:i ALT:i COMMENT:s WIND_DIR:i WIND:i GUST:i TEMP:i RAIN_1H:i RAIN_24H:i "
              "RAIN_MID:i HUM:i BARO:i SRC:s DST:s PATH:s")
VCARD = _keys("FN:s N:s ORG:s TITLE:s TEL:s EMAIL:s URL:s ADR:s NOTE:s CALL:s GRID:i TZ:s")
QSO = _keys("CALL:s QSO_DATE:i TIME_ON:i FREQ:i MODE:i MODE_STR:s RST_SENT:s RST_RCVD:s GRIDSQUARE:i NAME:s "
            "QTH:s TX_PWR:i COMMENT:s STATION_CALLSIGN:s OPERATOR:s TIME_OFF:i SUBMODE:s PROP_MODE:s SAT_NAME:s")
SCHED = _keys("START:i DUR:i FREQ:i MODE:i LABEL:s EVERY:i NET:s URL:s")
DATA = _keys("TITLE:s XLABEL:s YLABEL:s X0:i DX:i YEXP:i UNIT:s XEXP:i")
MODES = ["CW", "SSB", "USB", "LSB", "AM", "FM", "RTTY", "PSK31", "FT8", "FT4", "JS8", "SSTV", "OLIVIA",
         "MFSK", "DIGITALVOICE", "PKT", "VARA", "ARDOP", "PACTOR", "M17", "DSTAR", "DMR", "C4FM", "FSQ",
         "JT65", "WSPR", "MSK144", "Q65", "HELL", "THOR", "SCRIBE", "DATA"]


# These registered string keys have the same meaning on META, VCARD and SCHED rows.
EXTENDED_URL_INDEX = 95
EXTENDED_URL_KEY = 2 * EXTENDED_URL_INDEX + 1
URL_SERVICES = {index: prefix for index, _, prefix, _ in json.loads(
    (Path(__file__).resolve().parents[1] / "lib/link-prefixes-v1.json").read_text())}
LINK_PREFIXES = {2 * index + 1: prefix for index, prefix in URL_SERVICES.items()
                 if index < EXTENDED_URL_INDEX}
for table in (META, VCARD, SCHED):
    for key in LINK_PREFIXES:
        name = f"URL_PREFIX_{key // 2}"
        table[0][name] = key
        table[1][key] = name
    table[0]["URL_EXT"] = EXTENDED_URL_KEY
    table[1][EXTENDED_URL_KEY] = "URL_EXT"


def url_field(table, url):
    """Encode a web link as one registered key and its suffix, or a literal URL."""
    if table not in (META, VCARD, SCHED):
        raise ValueError("unsupported URL record type")
    parts = urlsplit(url)
    if (parts.scheme not in ("http", "https", "webcal") or not parts.hostname
            or parts.username is not None or parts.password is not None
            or any(c.isspace() or ord(c) < 32 or ord(c) == 127 or c == chr(92) for c in url)):
        raise ValueError("invalid web link")
    for index, prefix in sorted(URL_SERVICES.items(), key=lambda item: -len(item[1])):
        if url.startswith(prefix) and len(url) > len(prefix):
            suffix = url[len(prefix):]
            if index < EXTENDED_URL_INDEX:
                return 2 * index + 1, suffix
            return EXTENDED_URL_KEY, f"{index - EXTENDED_URL_INDEX}:{suffix}"
    return table[0]["URL"], url


def record_urls(table, items):
    """Expand all URL fields, preserving repeated services and field order."""
    urls = []
    for key, value in items:
        if key == table[0]["URL"]:
            urls.append(value)
        elif key in LINK_PREFIXES:
            urls.append(LINK_PREFIXES[key] + value)
        elif key == EXTENDED_URL_KEY:
            code, sep, suffix = value.partition(":")
            if sep and code.isascii() and code.isdecimal() and len(code) <= 16:
                index = int(code)
                prefix = URL_SERVICES.get(EXTENDED_URL_INDEX + index)
                if prefix and str(index) == code:
                    urls.append(prefix + suffix)
    return urls


def kv(table, **fields):
    n2k = table[0]
    return [(n2k[k], v) for k, v in fields.items() if v is not None]


def unkv(table, items):
    k2n = table[1]
    return {k2n.get(k, f"key{k}"): v for k, v in items}


# ------------------------------------------------------------------ geo
def e5(deg):
    return int(round(deg * 1e5))


def grid_pack(loc: str):
    """Maidenhead locator (2-10 chars) -> (int, nchars). Mixed radix 18,18,10,10,24,24,10,10,24,24."""
    loc = loc.strip()
    radix = [18, 18, 10, 10, 24, 24, 10, 10, 24, 24]
    v = 0
    for i, ch in enumerate(loc):
        if i in (0, 1):
            d = ord(ch.upper()) - 65
        elif i in (4, 5, 8, 9):
            d = ord(ch.lower()) - 97
        else:
            d = int(ch)
        assert 0 <= d < radix[i], loc
        v = v * radix[i] + d
    return v, len(loc)


def grid_unpack(v, n):
    radix = [18, 18, 10, 10, 24, 24, 10, 10, 24, 24][:n]
    ds = []
    for r in reversed(radix):
        ds.append(v % r); v //= r
    ds.reverse()
    out = ""
    for i, d in enumerate(ds):
        out += chr(65 + d) if i in (0, 1) else chr(97 + d) if i in (4, 5, 8, 9) else str(d)
    return out


def latlon_to_grid(lat, lon, n=6):
    lon += 180; lat += 90
    out = chr(65 + int(lon // 20)) + chr(65 + int(lat // 10))
    lon %= 20; lat %= 10
    out += str(int(lon // 2)) + str(int(lat // 1))
    lon %= 2; lat %= 1
    out += chr(97 + int(lon * 12)) + chr(97 + int(lat * 24))
    return out[:n]


# ------------------------------------------------------------------ TLE
def _tle_exp(s):
    """' 31941-3' / '-11606-4' / ' 00000+0' -> (mantissa, exp)."""
    s = s.strip()
    sign = -1 if s.startswith("-") else 1
    s = s.lstrip("+-")
    m, e = s[:-2], s[-2:]
    return sign * int(m), int(e)


def _fmt_exp(m, e):
    sign = "-" if m < 0 else " "
    return f"{sign}{abs(m):05d}{'-' if e < 0 else '+'}{abs(e)}"


def _cks(line):
    return sum(int(c) if c.isdigit() else (1 if c == "-" else 0) for c in line[:68]) % 10


def tle_pack(name, l1, l2):
    """-> ORBIT op args. Keeps every field of the two-line set, so tle_unpack() rebuilds the lines exactly."""
    satnum = int(l1[2:7])
    intl = l1[9:17].strip()
    yy = int(l1[18:20])
    day = round(float(l1[20:32]) * 1e8)
    nd = l1[33:43].strip()
    ndot = round(float(nd) * 1e8)
    nddot = _tle_exp(l1[44:52])
    bstar = _tle_exp(l1[53:61])
    elset = int(l1[64:68])
    inc = round(float(l2[8:16]) * 1e4)
    raan = round(float(l2[17:25]) * 1e4)
    ecc = int(l2[26:33])
    argp = round(float(l2[34:42]) * 1e4)
    ma = round(float(l2[43:51]) * 1e4)
    mm = round(float(l2[52:63]) * 1e8)
    rev = int(l2[63:68])
    return ("ORBIT", satnum, yy, day, inc, raan, ecc, argp, ma, mm, rev, ndot, *nddot, *bstar, elset, intl, name)


def tle_unpack(op):
    (_, satnum, yy, day, inc, raan, ecc, argp, ma, mm, rev, ndot, ndm, nde, bm, be, elset, intl, name) = op
    nd = f"{ndot / 1e8:.8f}"
    nd = ("-" if ndot < 0 else " ") + nd.lstrip("-")[1:]          # ' .00002182'
    l1 = (f"1 {satnum:05d}U {intl:<8s} {yy:02d}{day / 1e8:012.8f} {nd} {_fmt_exp(ndm, nde)} "
          f"{_fmt_exp(bm, be)} 0 {elset:4d}")
    l1 += str(_cks(l1))
    l2 = (f"2 {satnum:05d} {inc / 1e4:8.4f} {raan / 1e4:8.4f} {ecc:07d} {argp / 1e4:8.4f} "
          f"{ma / 1e4:8.4f} {mm / 1e8:11.8f}{rev:5d}")
    l2 += str(_cks(l2))
    return name, l1, l2


def ground_track(op, start_unix_min, dur_min, step_s):
    """-> list of (lat, lon) degrees using SGP4."""
    from sgp4.api import Satrec, jday
    name, l1, l2 = tle_unpack(op)
    sat = Satrec.twoline2rv(l1, l2)
    out = []
    t0 = dt.datetime.fromtimestamp(start_unix_min * 60, dt.timezone.utc)
    step_s = max(1, step_s)                                  # SPEC 21: as app/core/src/track.rs
    for k in range(min(int(dur_min * 60 / step_s) + 1, 20_000)):
        t = t0 + dt.timedelta(seconds=k * step_s)
        jd, fr = jday(t.year, t.month, t.day, t.hour, t.minute, t.second)
        e, r, _ = sat.sgp4(jd, fr)
        if e:
            continue
        # TEME -> ECEF with GMST (IAU-82), then geodetic (WGS84, iterative)
        T = (jd + fr - 2451545.0) / 36525
        gmst = (67310.54841 + (876600 * 3600 + 8640184.812866) * T + 0.093104 * T * T) % 86400 / 240
        th = math.radians(gmst)
        x = r[0] * math.cos(th) + r[1] * math.sin(th)
        y = -r[0] * math.sin(th) + r[1] * math.cos(th)
        z = r[2]
        lon = math.degrees(math.atan2(y, x))
        a, f = 6378.137, 1 / 298.257223563
        e2 = f * (2 - f)
        p = math.hypot(x, y)
        lat = math.atan2(z, p * (1 - e2))
        for _ in range(5):
            N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
            lat = math.atan2(z + e2 * N * math.sin(lat), p)
        out.append((math.degrees(lat), lon))
    return out


# ------------------------------------------------------------------ APRS
def aprs_text(src, lat, lon, symtab, symcode, course=None, speed=None, wx=None, comment="", path="APRS,WIDE2-1"):
    """Uncompressed APRS position report text (APRS101 ch. 8/12) for size comparison."""
    la = f"{int(abs(lat)):02d}{(abs(lat) % 1) * 60:05.2f}{'N' if lat >= 0 else 'S'}"
    lo = f"{int(abs(lon)):03d}{(abs(lon) % 1) * 60:05.2f}{'E' if lon >= 0 else 'W'}"
    body = f"!{la}{symtab}{lo}{symcode}"
    if wx:
        body += (f"{wx['WIND_DIR']:03d}/{wx['WIND']:03d}g{wx['GUST']:03d}t{wx['TEMP']:03d}"
                 f"r{wx['RAIN_1H']:03d}p{wx['RAIN_24H']:03d}P{wx['RAIN_MID']:03d}h{wx['HUM']:02d}b{wx['BARO']:05d}")
    elif course is not None:
        body += f"{course:03d}/{speed:03d}"
    return f"{src}>{path}:{body}{comment}"


# ------------------------------------------------------------------ vCard / ADIF
def _card_text(value):
    value = str(value).replace("\r\n", "\n").replace("\r", "\n")
    return (value.replace("\\", "\\\\").replace("\n", "\\n")
            .replace(";", "\\;").replace(",", "\\,"))


def _fold_card_line(line):
    parts, width = [], 0
    for char in line:
        size = len(char.encode("utf-8"))
        if width + size > 75:
            parts.append("\r\n ")
            width = 1
        parts.append(char)
        width += size
    return "".join(parts)


def vcard_text(d):
    """vCard 4.0 from decoded fields or ordered kv pairs (including repeated links)."""
    if isinstance(d, dict):
        pairs = [(VCARD[0][name], value) for name, value in d.items() if name in VCARD[0]]
    else:
        pairs = list(d)
        d = unkv(VCARD, pairs)
    name = d.get("FN") or d.get("CALL") or d.get("ORG") or d.get("EMAIL") or "Contact"
    lines = ["BEGIN:VCARD", "VERSION:4.0", "FN:" + _card_text(name)]
    for key in ("N", "ORG", "TITLE", "TEL", "EMAIL", "ADR", "NOTE", "CALL", "TZ"):
        if key not in d:
            continue
        value = _card_text(d[key])
        if key in ("N", "ADR"):
            parts = d[key].split(";")
            if key == "ADR" and len(parts) == 1:
                parts = ["", ""] + parts
            count = 5 if key == "N" else 7
            parts.extend([""] * max(0, count - len(parts)))
            value = ";".join(map(_card_text, parts[:count-1] + [";".join(parts[count-1:])]))
        prop = {"CALL": "X-CALLSIGN", "TEL": "TEL;VALUE=text"}.get(key, key)
        lines.append(f"{prop}:{value}")
    if "GRID" in d:
        lines.append(f"X-MAIDENHEAD:{grid_unpack(d['GRID'] >> 3, d['GRID'] & 7 or 8)}")
    for url in record_urls(VCARD, pairs):
        if not any(c in url for c in "\r\n"):
            lines.append("URL:" + url)
    lines.append("END:VCARD")
    return "\r\n".join(map(_fold_card_line, lines)) + "\r\n"


def grid_int(loc):
    v, n = grid_pack(loc)
    return v << 3 | (n if n < 8 else 0)


def adif_text(d):
    """ADIF 3 .adi record text."""
    out = []

    def f(name, val):
        val = str(val)
        out.append(f"<{name}:{len(val)}>{val} ")
    for k, v in d.items():
        if k == "QSO_DATE":
            v = (dt.date(1970, 1, 1) + dt.timedelta(days=v)).strftime("%Y%m%d")
        elif k in ("TIME_ON", "TIME_OFF"):
            v = f"{v // 60:02d}{v % 60:02d}"
        elif k == "FREQ":
            v = f"{v / 1e6:.6f}".rstrip("0").rstrip(".")
        elif k == "MODE":
            v = MODES[v]
        elif k == "GRIDSQUARE":
            v = grid_unpack(v >> 3, v & 7 or 8)
        f(k, v)
    return "".join(out) + "<EOR>\n"


# ------------------------------------------------------------------ signatures
def stream_digest(stream: bytes):
    return hashlib.sha256(stream).digest()


def key_id(pub: bytes):
    return hashlib.sha256(pub).digest()[:8]


def sign_stream(stream: bytes, priv, signer: str, full_key=False):
    """Ed25519 over every byte before the r chunk that carries the SIG. Returns the SIG op."""
    from cryptography.hazmat.primitives import serialization
    pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    sig = priv.sign(stream)
    return ("SIG", 1, signer, pub if full_key else key_id(pub), sig)


def verify_stream(stream: bytes, pubkeys):
    """Find SIG records and verify them. pubkeys: {key_id or pub: pub}. -> list of (signer, ok)."""
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from .format import R, Doc, read_header, parse_payload, FILE_MAGIC
    if stream[:len(FILE_MAGIC)] == FILE_MAGIC:       # signatures cover the stream form, so either form verifies
        stream = stream[len(FILE_MAGIC):]
    r = R(stream)
    read_header(r, Doc(), policy="best-effort")
    res = []
    while r.more():
        start = r.p
        t = chr(r.u8()); n = r.u(); p = r.raw(n); r.raw(2)
        if t == "r":
            for op in parse_payload(t, p).ops:
                if op[0] == "SIG":
                    _, alg, signer, kid, sig = op
                    pub = kid if len(kid) == 32 else pubkeys.get(bytes(kid))
                    ok = False
                    if pub:
                        try:
                            Ed25519PublicKey.from_public_bytes(pub).verify(sig, stream[:start]); ok = True
                        except Exception:
                            ok = False
                    res.append((signer, ok))
    return res
