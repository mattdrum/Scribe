"""SCRIBE maps: waypoints, routes, tracks, areas and map-drawing tools.

Everything here is *additive*: the opcodes are registered into the core table with
`format.register_ops`, and every one is length-prefixed (`code u len body`), so a decoder that
does not know an op can skip it. Drawing lives in `mapdraw.py`, symbols in `mapsyms.py`.

Units. Default: coordinates 1e-5 degrees (about 1.1 m); elevation decimetres; time seconds; datum WGS84. One
optional precision byte per record selects finer units (down to 1.1 mm, 1 mm, 1 ms) and a datum
(SPEC 15.8). The IR holds Unix seconds; the stream holds seconds since 2025-01-01T00:00:00Z as a
signed varint. Geodesy is ellipsoidal (Karney, geodesy.py), declination is WMM2025 (magnetic.py), basemap
layers stay at the receiver (layers.py).

Records (r chunk, ancillary):          Drawing ops (D chunk, need caps `geo`):
  AB WPT    waypoint                     B0 MOPT    options: collision avoidance, units, coord format
  AC ROUTE  waypoint refs / points       B1 MWPT    draw waypoints with labels
  AD GTRACK delta-coded recorded track   B2 MROUTE  draw a route with leg distance / bearing labels
  AE AREA   polygon(s)                   B3 MTRACK  draw a track (elevation ramp, ticks, stats)
                                         B4 MAREA   fill/hatch an area, area/perimeter, search grid
                                         B5 MRINGS  range rings (km / mi / nm; interval in tenths of a unit)
                                         B6 MLINE   straight / great-circle / rhumb line
                                         B7 MRAY    bearing line from a point
                                         B8 MGRID   lat/lon or Maidenhead overlay
                                         B9 MSCALE  scale bar        BA MNORTH  north arrow
                                         BB MLEGEND legend           BC MCOORD  coordinate label
                                         BD MTEXT   label with optional collision avoidance
                                         BE MDECL   declination diagram (WMM2025 at the receiver)
                                         BF MLAYER  receiver-side layer reference (contours, roads, ...)
Projections (MAPVIEW proj byte): 0 equirectangular, 1 Web Mercator (default), 2 azimuthal
equidistant centred on (lat0, lon0) with radius lat1 (degrees of arc, 1e-5).
"""
from __future__ import annotations

import datetime as _dt
import math
import re

from . import format as F
from . import mapsyms

R_KM = _G_R = 6371.0088           # sphere radius, only for model="sphere"
KM_PER_DEG = R_KM * math.pi / 180   # nominal km per degree of arc: sets the scale of an AEQD "radius in degrees"
UNIT_KM = {0: 1.0, 1: 1.609344, 2: 1.852}
UNIT_NAME = {0: "km", 1: "mi", 2: "nm"}
TIME_EPOCH = 1735689600          # 2025-01-01T00:00:00Z
COORD_FMTS = {"DD": 0, "DDM": 1, "DMS": 2, "UTM": 3, "MGRS": 4, "MAIDENHEAD": 5}


def e5(deg):
    return int(round(deg * 1e5))


# =================================================================== precision (SPEC 15.8)
# A record (and a few draw ops) may carry one *precision byte*, announced by bit 7 of its flags byte.
# Without it everything is the default: 1e-5 degree (1.1 m), 0.1 m elevation, 1 s time, WGS84.
#   bits 0-1 coordinate unit   0 1e-5 deg (1.11 m)  1 1e-6 (11.1 cm)  2 1e-7 (1.11 cm)  3 1e-8 (1.11 mm)
#   bits 2-3 elevation unit    0 0.1 m   1 0.01 m   2 1 m   3 0.001 m
#   bits 4-5 time unit         0 1 s     1 0.1 s    2 0.01 s   3 0.001 s
#   bit  6   datum code (u) follows            bit 7 reserved, 0
COORD_UNIT_DEG = (1e-5, 1e-6, 1e-7, 1e-8)
ELE_UNIT_M = (0.1, 0.01, 1.0, 0.001)
TIME_UNIT_S = (1.0, 0.1, 0.01, 0.001)
from collections import namedtuple as _nt


class Prec(_nt("Prec", "coord ele time datum")):
    __slots__ = ()

    def __new__(cls, coord=0, ele=0, time=0, datum=0):
        assert 0 <= coord < 4 and 0 <= ele < 4 and 0 <= time < 4, (coord, ele, time)
        return super().__new__(cls, coord, ele, time, datum)

    @property
    def is_default(self):
        return tuple(self) == (0, 0, 0, 0)

    @property
    def coord_m(self):                  # ground size of one coordinate step at the equator, metres
        return COORD_UNIT_DEG[self.coord] * 111319.49

    def q_deg(self, deg):
        return int(round(deg / COORD_UNIT_DEG[self.coord]))

    def q_ele(self, m):
        return int(round(m / ELE_UNIT_M[self.ele]))

    def q_time(self, t):
        return int(round(t / TIME_UNIT_S[self.time]))

    def label(self):
        return f"{self.coord_m * 100:.0f} cm" if self.coord_m < 1 else f"{self.coord_m:.1f} m"


PREC_STANDARD = Prec(0, 0, 0)            # ~1.1 m, 0.1 m, 1 s: the default, free
PREC_FINE = Prec(1, 1, 1)                # ~11 cm, 1 cm, 0.1 s
PREC_SURVEY = Prec(2, 3, 3)              # ~1.1 cm, 1 mm, 1 ms
PRECISIONS = {"standard": PREC_STANDARD, "fine": PREC_FINE, "survey": PREC_SURVEY}


def as_prec(p):
    if p is None:
        return PREC_STANDARD
    if isinstance(p, str):
        return PRECISIONS[p]
    return p if isinstance(p, Prec) else Prec(*p)


def _wprec(w, pr):
    pr = as_prec(pr)
    w.u8(pr.coord | pr.ele << 2 | pr.time << 4 | (64 if pr.datum else 0))
    if pr.datum:
        w.u(pr.datum)


def _rprec(r):
    b = r.u8()
    return Prec(b & 3, b >> 2 & 3, b >> 4 & 3, r.u() if b & 64 else 0)


def _split_prec(a, n):
    """IR args -> (first n args, Prec or None); the optional precision rides as one trailing element"""
    a = list(a)
    if len(a) > n:
        pr = as_prec(a[n])
        return a[:n], (None if pr.is_default else pr)
    return a, None


def normalize_record(op):
    """Record op with any precision -> the same record in default units (coordinates as 1e-5 degree,
    elevation as decimetres, time as Unix seconds; floats when finer than the default). Used by the
    renderer and by GPX/KML export so they never care which precision a record was sent at.
    Returns (op, Prec)."""
    n = op[0]
    base = {"WPT": 9, "ROUTE": 5, "GTRACK": 5, "AREA": 5}.get(n)
    if base is None or len(op) <= base:
        return op, PREC_STANDARD
    pr = as_prec(op[base])
    cu = COORD_UNIT_DEG[pr.coord] / 1e-5
    eu = ELE_UNIT_M[pr.ele] * 10
    tu = TIME_UNIT_S[pr.time]
    f = lambda v: v * cu
    if n == "WPT":
        _, wid, la, lo, ele, tm, sym, name, cmt = op[:9]
        return ("WPT", wid, f(la), f(lo), None if ele is None else ele * eu, None if tm is None else tm * tu,
                sym, name, cmt), pr
    if n == "ROUTE":
        items = [it if it[0] == "w" else ("p", f(it[1]), f(it[2])) for it in op[4]]
        return ("ROUTE", op[1], op[2], op[3], items), pr
    if n == "GTRACK":
        segs = [[(f(p[0]), f(p[1]), None if p[2] is None else p[2] * eu, None if p[3] is None else p[3] * tu)
                 for p in sg] for sg in op[4]]
        return ("GTRACK", op[1], op[2], op[3], segs), pr
    return ("AREA", op[1], op[2], op[3], [[(f(la), f(lo)) for la, lo in r] for r in op[4]]), pr


# =================================================================== geodesy (WGS84 ellipsoid by default)
# All of these go through scribe.geodesy.Earth (Karney's algorithm). The current figure is the
# ellipsoid of the stream's datum unless MOPT asks for a sphere; spherical formulas are never the default.
from . import geodesy as _G
from contextlib import contextmanager

_EARTH = [_G.WGS84]


def use_earth(model="ellipsoid", datum=0):
    _EARTH[0] = _G.Earth(model, datum)
    return _EARTH[0]


def current_earth():
    return _EARTH[0]


@contextmanager
def earth_ctx(model=None, datum=None):
    """temporarily switch the figure (a record with its own datum, a line forced onto the sphere)"""
    old = _EARTH[0]
    _EARTH[0] = _G.Earth(model or old.model, old.datum if datum is None else datum)
    try:
        yield _EARTH[0]
    finally:
        _EARTH[0] = old


def dist_km(la1, lo1, la2, lo2):
    return _EARTH[0].dist_km(la1, lo1, la2, lo2)


def bearing(la1, lo1, la2, lo2):
    return _EARTH[0].bearing(la1, lo1, la2, lo2)


def dest(la, lo, brg, d_km):
    return _EARTH[0].dest(la, lo, brg, d_km)


def gc_points(la1, lo1, la2, lo2, n=48):
    """n+1 points along the geodesic (the great circle on a sphere), equally spaced in distance."""
    if abs(la1 - la2) < 1e-12 and abs(lo1 - lo2) < 1e-12:
        return [(la1, lo1)] * 2
    return _EARTH[0].line_points(la1, lo1, la2, lo2, n)


def rhumb_points(la1, lo1, la2, lo2, n=24):
    return _EARTH[0].rhumb_points(la1, lo1, la2, lo2, n)


def rhumb(la1, lo1, la2, lo2):
    return _EARTH[0].rhumb(la1, lo1, la2, lo2)


def ring_area_km2(ring):
    """Geodesic polygon area (km^2) of a ring of (lat, lon) degrees on the current figure."""
    return _EARTH[0].ring_area_km2(ring)


def ring_perimeter_km(ring):
    return _EARTH[0].ring_perimeter_km(ring)


def polyline_km(pts):
    return _EARTH[0].polyline_km(pts)


# =================================================================== coordinate display formats
def _hemi(v, pos, neg):
    return pos if v >= 0 else neg


def fmt_dd(lat, lon, prec=5):
    return f"{abs(lat):.{prec}f}°{_hemi(lat, 'N', 'S')} {abs(lon):.{prec}f}°{_hemi(lon, 'E', 'W')}"


def fmt_ddm(lat, lon, prec=3):
    def one(v, w, pos, neg):
        a = abs(v)
        d = int(a)
        m = (a - d) * 60
        if round(m, prec) >= 60:
            d, m = d + 1, 0.0
        return f"{d:0{w}d}°{m:0{prec + 3}.{prec}f}'{_hemi(v, pos, neg)}"
    return one(lat, 2, "N", "S") + " " + one(lon, 3, "E", "W")


def fmt_dms(lat, lon, prec=1):
    def one(v, w, pos, neg):
        a = abs(v)
        d = int(a)
        m = int((a - d) * 60)
        s = round(((a - d) * 60 - m) * 60, prec)
        if s >= 60:
            s, m = 0.0, m + 1
        if m >= 60:
            m, d = 0, d + 1
        return f"{d:0{w}d}°{m:02d}'{s:0{prec + 3}.{prec}f}\"{_hemi(v, pos, neg)}"
    return one(lat, 2, "N", "S") + " " + one(lon, 3, "E", "W")


_UTM_A, _UTM_F = 6378137.0, 1 / 298.257223563


def utm_zone(lat, lon):
    z = int((lon + 180) // 6) + 1
    if 56 <= lat < 64 and 3 <= lon < 12:
        z = 32
    elif 72 <= lat < 84:
        for zz, lo, hi in ((31, 0, 9), (33, 9, 21), (35, 21, 33), (37, 33, 42)):
            if lo <= lon < hi:
                z = zz
    return max(1, min(60, z))


def utm_band(lat):
    return "CDEFGHJKLMNPQRSTUVWXX"[max(0, min(20, int((lat + 80) // 8)))]


def utm(lat, lon, zone=None):
    """WGS84 UTM (Kruger series). -> (zone, band, easting m, northing m)."""
    a, f, k0 = _UTM_A, _UTM_F, 0.9996
    n = f / (2 - f)
    A = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    alpha = (n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16 + 41 * n ** 4 / 180,
             13 * n ** 2 / 48 - 3 * n ** 3 / 5 + 557 * n ** 4 / 1440,
             61 * n ** 3 / 240 - 103 * n ** 4 / 140,
             49561 * n ** 4 / 161280)
    zone = zone or utm_zone(lat, lon)
    lon0 = (zone - 1) * 6 - 180 + 3
    phi, lam = math.radians(lat), math.radians(lon - lon0)
    e = math.sqrt(f * (2 - f))
    t = math.sinh(math.atanh(math.sin(phi)) - e * math.atanh(e * math.sin(phi)))
    xi0 = math.atan2(t, math.cos(lam))
    eta0 = math.atanh(math.sin(lam) / math.sqrt(1 + t * t))
    xi = xi0 + sum(alpha[j - 1] * math.sin(2 * j * xi0) * math.cosh(2 * j * eta0) for j in range(1, 5))
    eta = eta0 + sum(alpha[j - 1] * math.cos(2 * j * xi0) * math.sinh(2 * j * eta0) for j in range(1, 5))
    E = 500000 + k0 * A * eta
    N = k0 * A * xi + (10000000 if lat < 0 else 0)
    return zone, utm_band(lat), E, N


def utm_inverse(zone, south, E, N):
    """-> (lat, lon) degrees (used by tests and MGRS parsing)."""
    a, f, k0 = _UTM_A, _UTM_F, 0.9996
    n = f / (2 - f)
    A = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    beta = (n / 2 - 2 * n ** 2 / 3 + 37 * n ** 3 / 96 - n ** 4 / 360,
            n ** 2 / 48 + n ** 3 / 15 - 437 * n ** 4 / 1440,
            17 * n ** 3 / 480 - 37 * n ** 4 / 840,
            4397 * n ** 4 / 161280)
    delta = (2 * n - 2 * n ** 2 / 3 - 2 * n ** 3 + 116 * n ** 4 / 45,
             7 * n ** 2 / 3 - 8 * n ** 3 / 5 - 227 * n ** 4 / 45,
             56 * n ** 3 / 15 - 136 * n ** 4 / 35,
             4279 * n ** 4 / 630)
    xi = (N - (10000000 if south else 0)) / (k0 * A)
    eta = (E - 500000) / (k0 * A)
    xi0 = xi - sum(beta[j - 1] * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j in range(1, 5))
    eta0 = eta - sum(beta[j - 1] * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j in range(1, 5))
    chi = math.asin(math.sin(xi0) / math.cosh(eta0))
    lat = chi + sum(delta[j - 1] * math.sin(2 * j * chi) for j in range(1, 5))
    lon0 = (zone - 1) * 6 - 180 + 3
    return math.degrees(lat), lon0 + math.degrees(math.atan2(math.sinh(eta0), math.cos(xi0)))


def fmt_utm(lat, lon, dec=0):
    z, b, E, N = utm(lat, lon)
    dec = min(dec, 3)
    return f"{z}{b} {E:.{dec}f}E {N:.{dec}f}N" if dec else f"{z}{b} {round(E)}E {round(N)}N"


_MGRS_COLS = ("ABCDEFGH", "JKLMNPQR", "STUVWXYZ")
_MGRS_ROWS = "ABCDEFGHJKLMNPQRSTUV"


def fmt_mgrs(lat, lon, digits=5):
    z, b, E, N = utm(lat, lon)
    col = _MGRS_COLS[(z - 1) % 3][int(E // 100000) - 1]
    row = _MGRS_ROWS[(int(N // 100000) + (5 if z % 2 == 0 else 0)) % 20]
    k = 10 ** (5 - digits)
    return f"{z}{b} {col}{row} {int(E % 100000) // k:0{digits}d} {int(N % 100000) // k:0{digits}d}"


def to_maidenhead(lat, lon, n=6):
    lat = max(-89.99999, min(89.99999, lat))
    lon = (lon + 180) % 360 - 180
    lo, la = lon + 180, lat + 90
    out = chr(65 + int(lo // 20)) + chr(65 + int(la // 10))
    lo %= 20
    la %= 10
    out += str(int(lo // 2)) + str(int(la // 1))
    lo %= 2
    la %= 1
    out += chr(97 + int(lo * 12)) + chr(97 + int(la * 24))
    lo = lo * 12 % 1
    la = la * 24 % 1
    out += str(int(lo * 10)) + str(int(la * 10))
    return out[:n]


def from_maidenhead(loc):
    """-> (lat, lon, dlat, dlon): centre and full cell size in degrees."""
    loc = loc.strip()
    lon = (ord(loc[0].upper()) - 65) * 20 - 180
    lat = (ord(loc[1].upper()) - 65) * 10 - 90
    dlon, dlat = 20.0, 10.0
    if len(loc) >= 4:
        lon += int(loc[2]) * 2
        lat += int(loc[3])
        dlon, dlat = 2.0, 1.0
    if len(loc) >= 6:
        lon += (ord(loc[4].lower()) - 97) * (2 / 24)
        lat += (ord(loc[5].lower()) - 97) * (1 / 24)
        dlon, dlat = 2 / 24, 1 / 24
    if len(loc) >= 8:
        lon += int(loc[6]) * (2 / 240)
        lat += int(loc[7]) * (1 / 240)
        dlon, dlat = 2 / 240, 1 / 240
    return lat + dlat / 2, lon + dlon / 2, dlat, dlon


def fmt_coord(lat, lon, fmt, extra=0):
    """Display a position: 0 DD, 1 DDM, 2 DMS, 3 UTM, 4 MGRS, 5 Maidenhead (6 chars).
    `extra` adds digits for records sent at a finer precision than the 1.1 m default."""
    if isinstance(fmt, str):
        fmt = COORD_FMTS[fmt.upper()]
    if fmt == 0:
        return fmt_dd(lat, lon, 5 + extra)
    if fmt == 1:
        return fmt_ddm(lat, lon, 3 + extra)
    if fmt == 2:
        return fmt_dms(lat, lon, 1 + extra)
    if fmt == 3:
        return fmt_utm(lat, lon, extra)
    if fmt == 4:
        return fmt_mgrs(lat, lon)
    return to_maidenhead(lat, lon, 6)


# =================================================================== projections
def aeqd_xy_km(lat0, lon0, lat, lon):
    """Azimuthal equidistant centred on (lat0, lon0) -> (east_km, north_km); exact on the current figure."""
    return _EARTH[0].aeqd_xy_km(lat0, lon0, lat, lon)


def project_aeqd(mv, lat, lon):
    x, y, w, h, la0, lo0, rad_deg, _rot, _p = mv
    rpx = min(w, h) / 2
    sc = rpx / (max(rad_deg, 1e-6) * KM_PER_DEG)
    e, n = aeqd_xy_km(la0, lo0, lat, lon)
    return (x + w / 2 + e * sc, y + h / 2 - n * sc)


def north_angle(mv, x, y):
    """Direction of geographic north on the screen at canvas point (x, y), in radians clockwise from 'up'.
    0 for equirectangular and Web Mercator; for azimuthal equidistant it follows the converging meridians
    (points beyond the antipodal circle use the nearest valid point)."""
    if mv[8] != 2:
        return 0.0
    fx, fy, w, h, la0, lo0, rad_deg, _r, _p = mv
    rpx = min(w, h) / 2
    sc = rpx / (max(rad_deg, 1e-6) * KM_PER_DEG)
    dx, dy = (x - (fx + w / 2)) / sc, -(y - (fy + h / 2)) / sc          # km east, km north of the centre
    rho = math.hypot(dx, dy)
    if rho < 1e-6:
        return 0.0
    rho = min(rho, _G.HALF_CIRCUMFERENCE_KM - 5)
    la, lo = dest(la0, lo0, math.degrees(math.atan2(dx, dy)) % 360, rho)
    la_n = la + 0.05 if la < 89.9 else la - 0.05
    x1, y1 = aeqd_xy_km(la0, lo0, la, lo)
    x2, y2 = aeqd_xy_km(la0, lo0, la_n, lo)
    th = math.atan2(x2 - x1, y2 - y1)                                    # clockwise from up (north is +y)
    return th if la < 89.9 else th + math.pi


def km_per_unit(mv):
    """Ground distance represented by one canvas unit (true at the centre of the view)."""
    x, y, w, h, la0, lo0, la1, lo1, proj = mv
    if proj == 2:
        return la1 * KM_PER_DEG / (min(w, h) / 2)
    if proj == 1:
        m0 = math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, la0))) / 2))
        m1 = math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, la1))) / 2))
        lat_c = math.degrees(math.atan(math.sinh((m0 + m1) / 2)))
    else:
        lat_c = (la0 + la1) / 2
    return abs(lo1 - lo0) * KM_PER_DEG * math.cos(math.radians(lat_c)) / w


def mercator_bounds(clat, clon, width_km, w, h):
    """lat/lon bounds of a Web-Mercator view whose pixels are square and `width_km` wide at the centre."""
    k = math.cos(math.radians(clat))
    dlon = width_km / (KM_PER_DEG * k)
    psi = lambda la: math.log(math.tan(math.pi / 4 + math.radians(la) / 2))
    half = math.radians(dlon) / 2 * h / w
    pc = psi(clat)
    inv = lambda p: math.degrees(2 * math.atan(math.exp(p)) - math.pi / 2)
    return inv(pc + half), clon - dlon / 2, inv(pc - half), clon + dlon / 2


# =================================================================== codecs
def _tm(t, tl=0):    # time in the record's own units -> stream (signed units since TIME_EPOCH)
    return t - TIME_EPOCH * 10 ** tl


def _utm(v, tl=0):
    return F._checked_i64(v + TIME_EPOCH * 10 ** tl)


LAYERS = {"land": 1, "coast": 2, "water": 3, "roads": 4, "contours": 5, "hillshade": 6, "relief": 7,
          "buildings": 8, "places": 9, "emops": 10}
LAYER_NAMES = {v: k for k, v in LAYERS.items()}


def to_days(d):
    """date -> days since 2025-01-01 (the MOPT / MDECL date field)"""
    if isinstance(d, str):
        d = _dt.date.fromisoformat(d)
    if isinstance(d, _dt.datetime):
        d = d.date()
    return (d - _dt.date(2025, 1, 1)).days


def from_days(n):
    return _dt.date(2025, 1, 1) + _dt.timedelta(days=n)


def _pack_flags(*bits):
    v = 0
    for i, b in enumerate(bits):
        v |= (1 if b else 0) << i
    return v


def enc_wpt(w, a):
    a, pr = _split_prec(a, 8)
    wid, lat, lon, ele, tm, sym, name, cmt = a
    w.u(wid)
    w.u8(_pack_flags(ele is not None, tm is not None, bool(cmt), 0, 0, 0, 0, pr is not None))
    if pr:
        _wprec(w, pr)
    w.s(lat); w.s(lon)
    if ele is not None:
        w.s(ele)
    if tm is not None:
        w.s(_tm(tm, pr.time if pr else 0))
    w.u(sym)
    w.str(name)
    if cmt:
        w.str(cmt)


def dec_wpt(r):
    wid = r.u()
    fl = r.u8()
    pr = _rprec(r) if fl & 128 else None
    lat, lon = r.s(), r.s()
    ele = r.s() if fl & 1 else None
    tm = _utm(r.s(), pr.time if pr else 0) if fl & 2 else None
    sym = r.u()
    name = r.str()
    cmt = r.str() if fl & 4 else ""
    return [wid, lat, lon, ele, tm, sym, name, cmt] + ([pr] if pr else [])


def enc_route(w, a):
    a, pr = _split_prec(a, 4)
    rid, name, flags, items = a
    w.u(rid); w.str(name); w.u8(flags | (128 if pr else 0))
    if pr:
        _wprec(w, pr)
    w.u(len(items))
    pla = plo = 0
    for it in items:
        if it[0] == "w":
            w.u(it[1] << 1 | 1)
        else:
            w.u(0)
            w.s(it[1] - pla); w.s(it[2] - plo)
            pla, plo = it[1], it[2]


def dec_route(r):
    rid = r.u(); name = r.str(); flags = r.u8()
    pr = _rprec(r) if flags & 128 else None
    flags &= 127
    items = []
    pla = plo = 0
    for _ in range(r.u()):
        v = r.u()
        if v & 1:
            items.append(("w", v >> 1))
        else:
            pla = F._checked_i64(pla + r.s()); plo = F._checked_i64(plo + r.s())
            items.append(("p", pla, plo))
    return [rid, name, flags, items] + ([pr] if pr else [])


BLOCK = 32


def _enc_series(w, vals):
    """signed deltas, in blocks so one jump does not force varints on the whole track"""
    for i in range(0, len(vals), BLOCK):
        F._enc_deltas(w, vals[i:i + BLOCK])


def _dec_series(r, n):
    out = []
    while len(out) < n:
        out += F._dec_deltas(r)
    return out[:n]


def enc_track(w, a):
    a, pr = _split_prec(a, 4)
    tid, name, flags, segs = a          # flags bit0 elevation, bit1 time
    tl = pr.time if pr else 0
    w.u(tid); w.str(name)
    has_e, has_t = flags & 1, flags & 2
    dts = set()
    if has_t:
        for sg in segs:
            for p, q in zip(sg, sg[1:]):
                dts.add(q[3] - p[3])
    regular = has_t and len(dts) == 1
    w.u8(flags | (4 if regular else 0) | (128 if pr else 0))
    if pr:
        _wprec(w, pr)
    if regular:
        w.u(next(iter(dts)))
    w.u(len(segs))
    for sg in segs:
        w.u(len(sg))
        if not sg:
            continue
        p0 = sg[0]
        w.s(p0[0]); w.s(p0[1])
        if has_e:
            w.s(p0[2])
        if has_t:
            w.s(_tm(p0[3], tl))
        d = lambda k: [sg[i][k] - sg[i - 1][k] for i in range(1, len(sg))]
        _enc_series(w, d(0)); _enc_series(w, d(1))
        if has_e:
            _enc_series(w, d(2))
        if has_t and not regular:
            _enc_series(w, d(3))


def dec_track(r):
    tid = r.u(); name = r.str(); fl = r.u8()
    pr = _rprec(r) if fl & 128 else None
    tl = pr.time if pr else 0
    has_e, has_t, regular = fl & 1, fl & 2, fl & 4
    dt0 = F._checked_i64(r.u()) if regular else 0
    segs = []
    for _ in range(r.u()):
        n = r.u()
        if n == 0:
            segs.append([]); continue
        la, lo = r.s(), r.s()
        ele = r.s() if has_e else None
        tm = _utm(r.s(), tl) if has_t else None
        dla, dlo = _dec_series(r, n - 1), _dec_series(r, n - 1)
        dele = _dec_series(r, n - 1) if has_e else None
        dtm = _dec_series(r, n - 1) if has_t and not regular else None
        sg = [(la, lo, ele, tm)]
        for i in range(n - 1):
            la = F._checked_i64(la + dla[i]); lo = F._checked_i64(lo + dlo[i])
            if has_e:
                ele = F._checked_i64(ele + dele[i])
            if has_t:
                tm = F._checked_i64(tm + (dt0 if regular else dtm[i]))
            sg.append((la, lo, ele, tm))
        segs.append(sg)
    return [tid, name, fl & 3, segs] + ([pr] if pr else [])


def enc_area(w, a):
    a, pr = _split_prec(a, 4)
    aid, name, flags, rings = a
    w.u(aid); w.str(name); w.u8(flags | (128 if pr else 0))
    if pr:
        _wprec(w, pr)
    w.u(len(rings))
    for ring in rings:
        w.u(len(ring))
        if not ring:
            continue
        w.s(ring[0][0]); w.s(ring[0][1])
        _enc_series(w, [ring[i][0] - ring[i - 1][0] for i in range(1, len(ring))])
        _enc_series(w, [ring[i][1] - ring[i - 1][1] for i in range(1, len(ring))])


def dec_area(r):
    aid = r.u(); name = r.str(); flags = r.u8()
    pr = _rprec(r) if flags & 128 else None
    flags &= 127
    rings = []
    for _ in range(r.u()):
        n = r.u()
        if n == 0:
            rings.append([]); continue
        la, lo = r.s(), r.s()
        dla, dlo = _dec_series(r, n - 1), _dec_series(r, n - 1)
        ring = [(la, lo)]
        for i in range(n - 1):
            la = F._checked_i64(la + dla[i]); lo = F._checked_i64(lo + dlo[i])
            ring.append((la, lo))
        rings.append(ring)
    return [aid, name, flags, rings] + ([pr] if pr else [])


def simple(spec):
    """codec for ops whose body is a flat sequence of u/s/b/str fields"""
    kinds = spec.split()

    def enc(w, a):
        assert len(a) == len(kinds), (spec, a)
        for k, v in zip(kinds, a):
            {"u": w.u, "s": w.s, "b": w.u8, "str": w.str}[k](v)

    def dec(r):
        return [{"u": r.u, "s": r.s, "b": r.u8, "str": r.str}[k]() for k in kinds]
    return enc, dec


def simple_p(spec, flag_idx):
    """like simple(), for ops with coordinates: bit 7 of the flags field announces a precision byte
    (SPEC 15.8) that follows the flags field. IR: the base args, plus one trailing Prec if not default."""
    kinds = spec.split()
    W = lambda w: {"u": w.u, "s": w.s, "b": w.u8, "str": w.str}
    R = lambda r: {"u": r.u, "s": r.s, "b": r.u8, "str": r.str}

    def enc(w, a):
        a, pr = _split_prec(a, len(kinds))
        for i, (k, v) in enumerate(zip(kinds, a)):
            if i == flag_idx and pr:
                v = v | 128
            W(w)[k](v)
            if i == flag_idx and pr:
                _wprec(w, pr)

    def dec(r):
        out, pr = [], None
        for i, k in enumerate(kinds):
            v = R(r)[k]()
            if i == flag_idx and v & 128:
                v &= 127
                pr = _rprec(r)
            out.append(v)
        return out + ([pr] if pr else [])
    return enc, dec


# MOPT: flags (b0 avoid collisions, b1 no halo, b7 extension follows), units, coord format,
#   [ext byte: b0 sphere model, b1 bearings labelled magnetic, b2 map date follows, b3 datum follows]
#   [u date: days since 2025-01-01]  [u datum code]
def enc_mopt(w, a):
    flags, units, fmt = a[:3]
    ext = a[3] if len(a) > 3 and a[3] else 0
    date = a[4] if len(a) > 4 else None
    datum = a[5] if len(a) > 5 else 0
    if date is not None:
        ext |= 4
    if datum:
        ext |= 8
    w.u8(flags | (128 if ext else 0)); w.u8(units); w.u8(fmt)
    if ext:
        w.u8(ext)
        if ext & 4:
            w.u(date)
        if ext & 8:
            w.u(datum)


def dec_mopt(r):
    flags = r.u8(); units = r.u8(); fmt = r.u8()
    if not flags & 128:
        return [flags, units, fmt]
    ext = r.u8()
    date = r.u() if ext & 4 else None
    datum = r.u() if ext & 8 else 0
    return [flags & 127, units, fmt, ext & 3, date, datum]


# MDECL: corner, size, flags (b0 diagram, b1 date follows, b2 also print the annual change), [u days]
def enc_mdecl(w, a):
    corner, size, flags = a[:3]
    date = a[3] if len(a) > 3 else None
    w.u8(corner); w.u(size); w.u8(flags | (2 if date is not None else 0))
    if date is not None:
        w.u(date)


def dec_mdecl(r):
    corner = r.u8(); size = r.u(); fl = r.u8()
    return [corner, size, fl] + ([r.u()] if fl & 2 else [])


# MLAYER: receiver-side map layer reference. No geometry over the air (SPEC 15.10).
#   b layer id, b flags (b0 explicit area follows, b1 labels), u param (contour interval in tenths of a metre,
#   zoom level for tile layers), [area: s lat0 s lon0 s lat1 s lon1, 1e-5 deg]
def enc_mlayer(w, a):
    layer, flags, param = a[:3]
    area = a[3] if len(a) > 3 else None
    w.u8(layer); w.u8(flags | (1 if area else 0)); w.u(param)
    if area:
        for v in area:
            w.s(v)


def dec_mlayer(r):
    layer = r.u8(); fl = r.u8(); param = r.u()
    return [layer, fl, param] + ([[r.s() for _ in range(4)]] if fl & 1 else [])


def enc_legend(w, a):
    corner, entries = a
    w.u8(corner); w.u(len(entries))
    for kind, arg, text in entries:
        w.u8(kind); w.u(arg); w.str(text)


def dec_legend(r):
    corner = r.u8()
    return [corner, [(r.u8(), r.u(), r.str()) for _ in range(r.u())]]


CAP_GEO = 64
RECORD_OPS = {"WPT": 0xAB, "ROUTE": 0xAC, "GTRACK": 0xAD, "AREA": 0xAE}
DRAW_OPS = ("MOPT", "MWPT", "MROUTE", "MTRACK", "MAREA", "MRINGS", "MLINE", "MRAY", "MGRID",
            "MSCALE", "MNORTH", "MLEGEND", "MCOORD", "MTEXT", "MDECL", "MLAYER")
_TABLE = [
    (0xAB, "WPT", enc_wpt, dec_wpt, 0),
    (0xAC, "ROUTE", enc_route, dec_route, 0),
    (0xAD, "GTRACK", enc_track, dec_track, 0),
    (0xAE, "AREA", enc_area, dec_area, 0),
    (0xB0, "MOPT", enc_mopt, dec_mopt, CAP_GEO),            # flags (1 avoid label collisions), units, coord format, [earth model/date/datum]
    (0xB1, "MWPT", *simple("u b u"), CAP_GEO),             # waypoint id (0 = all), label flags, symbol size
    (0xB2, "MROUTE", *simple("u b"), CAP_GEO),             # route id, flags
    (0xB3, "MTRACK", *simple("u b"), CAP_GEO),             # track id, flags
    (0xB4, "MAREA", *simple("u b u u"), CAP_GEO),          # area id, flags, search-grid rows, cols
    (0xB5, "MRINGS", *simple_p("s s u u b b", 5), CAP_GEO),     # lat lon, step (x0.1 unit), count, unit, flags
    (0xB6, "MLINE", *simple_p("s s s s b str", 4), CAP_GEO),    # lat1 lon1 lat2 lon2 flags label
    (0xB7, "MRAY", *simple_p("s s u u b b str", 5), CAP_GEO),   # lat lon bearing(1/10 deg) length unit flags label
    (0xB8, "MGRID", *simple("b u b"), CAP_GEO),            # kind, step, flags
    (0xB9, "MSCALE", *simple("b b"), CAP_GEO),             # corner, flags
    (0xBA, "MNORTH", *simple("b u"), CAP_GEO),             # corner, size
    (0xBB, "MLEGEND", enc_legend, dec_legend, CAP_GEO),    # corner, [(kind, arg, text)]
    (0xBC, "MCOORD", *simple_p("s s b b str", 3), CAP_GEO),     # lat lon format flags label
    (0xBE, "MDECL", enc_mdecl, dec_mdecl, CAP_GEO),         # magnetic declination diagram: corner, size, flags, [date]
    (0xBF, "MLAYER", enc_mlayer, dec_mlayer, CAP_GEO),      # receiver-side layer reference: id, flags, param, [area]
    (0xBD, "MTEXT", *simple_p("s s b str", 2), CAP_GEO),        # lat lon flags text
]
F.register_ops(_TABLE)


# =================================================================== library 10: waypoint symbols
def _register_library():
    from . import libs
    libs.REGISTRY[10] = ("map-symbols", 1, "symbol ids 512-639", "waypoint / APRS-style symbols")
    libs.LIBSETS[1][10] = 1
    libs.FALLBACK[10] = "use the local symbol set; unknown ids draw a placeholder box"
    libs.HASHERS[10] = lambda: libs._sha(repr([(s[0], s[1], s[2], s[3]) for s in mapsyms.SYMS]))[:4]
    libs.SYMBOL_RANGES["lib10"] = (512, 639)


_register_library()


# =================================================================== builder API
class MapBuilder:
    """Convenience wrapper over a `Builder`: records go to the r chunk, drawing ops to D."""

    def __init__(self, b, precision=None):
        """precision: None/'standard' (1.1 m, free), 'fine' (11 cm), 'survey' (1.1 cm, 1 mm, 1 ms) or a Prec.
        Every record and coordinate op this builder writes uses it; the receiver learns it from one byte."""
        self.b = b
        self.prec = as_prec(precision)
        self._ids = {"WPT": 0, "ROUTE": 0, "GTRACK": 0, "AREA": 0}

    def _p(self):
        return () if self.prec.is_default else (self.prec,)

    def q(self, deg):
        return self.prec.q_deg(deg)

    def _id(self, kind, given):
        if given is None:
            self._ids[kind] += 1
            return self._ids[kind]
        self._ids[kind] = max(self._ids[kind], given)
        return given

    # -- view
    def view(self, x, y, w, h, bounds=None, proj="mercator", basemap="none", center=None, radius_deg=None,
             graticule=False, frame=True):
        """proj: 'equirect' | 'mercator' (Web Mercator, default) | 'aeqd' (centre + radius_deg)."""
        bm = {"none": 0, "osm": 1, "land": 2}[basemap] | (16 if graticule else 0) | (0 if frame else 32)
        if proj == "aeqd":
            (la, lo), rd = center, radius_deg
            self.b.cur.add("MAPVIEW", F_ipt((x, y)), round(w), round(h), e5(la), e5(lo), e5(rd), 0, 2, bm)
        else:
            la0, lo0, la1, lo1 = bounds
            self.b.cur.add("MAPVIEW", F_ipt((x, y)), round(w), round(h), e5(la0), e5(lo0), e5(la1), e5(lo1),
                           {"equirect": 0, "mercator": 1}[proj], bm)

    def opt(self, avoid_collisions=False, units="km", coord="DD", halo=True, earth="ellipsoid", datum=0,
            date=None, magnetic_bearings=False):
        """earth: 'ellipsoid' (default: the datum's ellipsoid, Karney geodesics) or 'sphere' (R = 6371.0088 km).
        datum: code or name (WGS84 default, NAD83 ...). date: map date (datetime.date / 'YYYY-MM-DD') used for
        the magnetic declination; omitted = the receiver's date. magnetic_bearings: label bearings 'M'."""
        from . import geodesy as G
        if isinstance(datum, str):
            datum = G.DATUM_BY_NAME[datum.upper()]
        ext = (1 if earth == "sphere" else 0) | (2 if magnetic_bearings else 0)
        days = None if date is None else to_days(date)
        args = [_pack_flags(avoid_collisions, not halo), {"km": 0, "mi": 1, "nm": 2}[units],
                COORD_FMTS[coord.upper()] if isinstance(coord, str) else coord]
        if ext or days is not None or datum:
            args += [ext, days, datum]
        self.b.cur.add("MOPT", *args)

    def declination(self, corner="br", size=70, date=None, change=True):
        """declination diagram (true / grid / magnetic north); the receiver computes the angles from WMM"""
        args = [CORNERS[corner], size, _pack_flags(1, 0, change)]
        if date is not None:
            args.append(to_days(date))
        self.add("MDECL", *args)

    def layer(self, name, interval_m=None, zoom=None, area=None, labels=False, fips=None):
        """receiver-side basemap layer by id (SPEC 15.10); `area` = (lat0, lon0, lat1, lon1) or the map view"""
        lid = LAYERS[name]
        param = fips if fips is not None else (round(interval_m * 10) if interval_m else (zoom or 0))
        args = [lid, _pack_flags(0, labels), param]
        if area:
            args.append([e5(v) for v in area])
        self.add("MLAYER", *args)

    # -- records
    def waypoint(self, lat, lon, name="", sym="pin", ele_m=None, time=None, comment="", wid=None,
                 *, marker_theme=None, marker_size=13, marker_role=None, underlay=None, boxed=False):
        """Record the feature; an optional theme also places its compound in the current map view."""
        wid = self._id("WPT", wid)
        pr = self.prec
        self.b.record("WPT", wid, pr.q_deg(lat), pr.q_deg(lon), None if ele_m is None else pr.q_ele(ele_m),
                      None if time is None else pr.q_time(time), mapsyms.sym_index(sym), name, comment, *self._p())
        if marker_theme is not None:
            self.b.geomark(lat, lon, name, mapsyms.SYM_BASE + mapsyms.sym_index(sym),
                           marker_theme=marker_theme, marker_size=marker_size, marker_role=marker_role,
                           underlay=underlay, boxed=boxed)
        return wid

    def route(self, items, name="", closed=False, rid=None):
        """items: waypoint ids (int) or (lat, lon) pairs"""
        rid = self._id("ROUTE", rid)
        its = [("w", i) if isinstance(i, int) else ("p", self.q(i[0]), self.q(i[1])) for i in items]
        self.b.record("ROUTE", rid, name, 1 if closed else 0, its, *self._p())
        return rid

    def track(self, points, name="", tid=None, simplify_m=None, elev_res_m=None):
        """points: [(lat, lon, ele_m|None, unix_s|None)], one segment, or a list of segments"""
        tid = self._id("GTRACK", tid)
        segs = points if points and isinstance(points[0], list) else [points]
        segs = [track_to_ir(s, simplify_m, elev_res_m, self.prec) for s in segs]
        has_e = all(p[2] is not None for s in segs for p in s) and any(segs)
        has_t = all(p[3] is not None for s in segs for p in s) and any(segs)
        segs = [[(p[0], p[1], p[2] if has_e else None, p[3] if has_t else None) for p in s] for s in segs]
        self.b.record("GTRACK", tid, name, (1 if has_e else 0) | (2 if has_t else 0), segs, *self._p())
        return tid

    def area(self, rings, name="", aid=None):
        """rings: one ring [(lat, lon)...] or a list of rings (holes use even-odd fill)"""
        aid = self._id("AREA", aid)
        rr = rings if rings and isinstance(rings[0], list) else [rings]
        self.b.record("AREA", aid, name, 0, [[(self.q(la), self.q(lo)) for la, lo in r] for r in rr], *self._p())
        return aid

    # -- drawing
    def add(self, name, *args):
        self.b.cur.add(name, *args)

    def draw_waypoints(self, wid=0, name=True, ele=False, comment=False, time=False, coords=False, size=14):
        self.add("MWPT", wid, _pack_flags(name, ele, comment, time, coords), size)

    def draw_route(self, rid, dist=True, brg=True, arrows=False, total=True, numbers=False, geodesic=False):
        self.add("MROUTE", rid, _pack_flags(dist, brg, arrows, total, numbers, geodesic))

    def draw_track(self, tid, ends=True, ramp=False, stats=False, ticks=False):
        self.add("MTRACK", tid, _pack_flags(ends, ramp, stats, ticks))

    def draw_area(self, aid, name=True, area=False, perimeter=False, grid=(0, 0)):
        self.add("MAREA", aid, _pack_flags(name, area, perimeter), grid[0], grid[1])

    def rings(self, lat, lon, step, count, unit="km", labels=True):
        self.add("MRINGS", self.q(lat), self.q(lon), round(step * 10), count, {"km": 0, "mi": 1, "nm": 2}[unit],
                 _pack_flags(labels), *self._p())

    def line(self, p1, p2, mode="gc", label="", dist=False, brg=False, arrow=False, mid=False, magnetic=False):
        """mode: 'straight' (on the screen), 'gc' (the geodesic, i.e. great circle on a sphere) or 'rhumb'.
        magnetic: label the bearing as magnetic (receiver applies WMM declination)."""
        m = {"straight": 0, "gc": 1, "rhumb": 2}[mode]
        self.add("MLINE", self.q(p1[0]), self.q(p1[1]), self.q(p2[0]), self.q(p2[1]),
                 m | _pack_flags(0, 0, dist, brg, arrow, mid) | (64 if magnetic else 0), label, *self._p())

    def ray(self, lat, lon, bearing_deg, length=0, unit="km", label="", brg=True, arrow=False, magnetic=False):
        """bearing_deg is true unless magnetic=True (then it is a magnetic bearing and the receiver converts)"""
        self.add("MRAY", self.q(lat), self.q(lon), round(bearing_deg * 10), length, {"km": 0, "mi": 1, "nm": 2}[unit],
                 _pack_flags(1, 0, brg, 0, arrow) | (64 if magnetic else 0), label, *self._p())

    def grid(self, kind="latlon", step=None, labels=True, dashed=False, labels_only=False):
        """labels_only: draw just the grid-square names (flag b2). Emit it *after* the other overlays so the
        names yield to them: with MOPT collision avoidance a name that would overlap anything is skipped."""
        fl = _pack_flags(labels or labels_only, dashed, labels_only)
        if kind == "maidenhead":
            self.add("MGRID", 1, step or 2, fl)
        else:
            self.add("MGRID", 0, round((step or 1) * 100), fl)

    def scale(self, corner="bl", units_flag=0):
        self.add("MSCALE", CORNERS[corner], units_flag)

    def north(self, corner="tr", size=30):
        self.add("MNORTH", CORNERS[corner], size)

    def legend(self, corner, entries):
        """entries: (kind, arg, text) kind: 'line' paint | 'area' paint | 'dot' paint | 'sym' name | 'dash' paint"""
        ks = {"line": 0, "area": 1, "dot": 2, "sym": 3, "dash": 4}
        self.add("MLEGEND", CORNERS[corner],
                 [(ks[k], mapsyms.sym_index(a) if k == "sym" else a, t) for k, a, t in entries])

    def coord(self, lat, lon, fmt="DD", label="", dot=True):
        self.add("MCOORD", self.q(lat), self.q(lon), COORD_FMTS[fmt.upper()] if isinstance(fmt, str) else fmt,
                 _pack_flags(dot), label, *self._p())

    def text(self, lat, lon, s, dot=False):
        self.add("MTEXT", self.q(lat), self.q(lon), _pack_flags(dot), s, *self._p())


CORNERS = {"bl": 0, "br": 1, "tl": 2, "tr": 3}


def F_ipt(p):
    return (int(round(p[0])), int(round(p[1])))


# =================================================================== track processing
def _local_xy(pts):
    lat0 = sum(p[0] for p in pts) / len(pts)
    k = math.cos(math.radians(lat0))
    return [(p[1] * KM_PER_DEG * k * 1000, p[0] * KM_PER_DEG * 1000) for p in pts]


def simplify_dp(points, tol_m):
    """Douglas-Peucker on (lat, lon, ...) tuples; returns the kept subset in order. Time and
    elevation ride along on the kept points (they are not interpolated)."""
    n = len(points)
    if n < 3 or tol_m <= 0:
        return list(points)
    xy = _local_xy(points)
    keep = [False] * n
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        i, j = stack.pop()
        (x1, y1), (x2, y2) = xy[i], xy[j]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        best, bi = -1.0, -1
        for k in range(i + 1, j):
            x, y = xy[k]
            if L2 == 0:
                d = math.hypot(x - x1, y - y1)
            else:
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
                d = math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
            if d > best:
                best, bi = d, k
        if best > tol_m:
            keep[bi] = True
            stack += [(i, bi), (bi, j)]
    return [p for p, k in zip(points, keep) if k]


def max_deviation_m(orig, kept):
    """Largest distance (m) from any original point to the simplified polyline (kept is a subsequence of orig)."""
    xy = _local_xy(list(orig))
    ki, j = [], 0
    for q in kept:                       # kept is an ordered subsequence: match by identity/equality
        while orig[j] is not q and orig[j] != q:
            j += 1
        ki.append(j)
    worst = 0.0
    for a, b in zip(ki, ki[1:]):
        (x1, y1), (x2, y2) = xy[a], xy[b]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        for k in range(a + 1, b):
            x, y = xy[k]
            t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / L2))
            worst = max(worst, math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)))
    return worst


def track_to_ir(points, simplify_m=None, elev_res_m=None, prec=None):
    """[(lat_deg, lon_deg, ele_m|None, unix_s|None)] -> IR points in the precision's units
    (default: 1e-5 deg, dm, s), optionally simplified. elev_res_m rounds elevation to that step first."""
    pr = as_prec(prec)
    pts = list(points)
    if simplify_m:
        pts = simplify_dp(pts, simplify_m)
    out = []
    for p in pts:
        ele = p[2]
        if ele is not None:
            ele = pr.q_ele(round(ele / elev_res_m) * elev_res_m if elev_res_m else ele)
        out.append((pr.q_deg(p[0]), pr.q_deg(p[1]), ele, None if p[3] is None else pr.q_time(p[3])))
    return out


def track_stats(seg):
    """seg: IR points -> (distance_km, ascent_m, duration_s|None)"""
    pts = [(p[0] / 1e5, p[1] / 1e5) for p in seg]
    d = polyline_km(pts)
    asc = 0.0
    if seg and seg[0][2] is not None:
        for p, q in zip(seg, seg[1:]):
            asc += max(0, q[2] - p[2]) / 10
    dur = seg[-1][3] - seg[0][3] if seg and seg[0][3] is not None else None
    return d, asc, dur


# =================================================================== GPX / KML
def _iso(t, frac=0):
    d = _dt.datetime.fromtimestamp(t, _dt.timezone.utc)
    if frac:
        return d.strftime("%Y-%m-%dT%H:%M:%S") + f"{t % 1:.{frac}f}"[1:] + "Z"
    return d.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_iso(s):
    s = s.strip()
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)[T ](\d\d):(\d\d):(\d\d)(\.\d+)?(Z|[+-]\d\d:?\d\d)?$", s)
    if not m:
        raise ValueError(f"bad GPX time {s!r}")
    y, mo, d, h, mi, se = (int(m.group(i)) for i in range(1, 7))
    t = _dt.datetime(y, mo, d, h, mi, se, tzinfo=_dt.timezone.utc).timestamp()
    if m.group(7):
        t += float(m.group(7))
    tz = m.group(8)
    if tz and tz != "Z":
        sign = 1 if tz[0] == "+" else -1
        hh, mm = int(tz[1:3]), int(tz[-2:])
        t -= sign * (hh * 3600 + mm * 60)
    return t if m.group(7) else int(round(t))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _child(el, name):
    for c in el:
        if _local(c.tag) == name:
            return c
    return None


def _text(el, name):
    c = _child(el, name)
    return c.text.strip() if c is not None and c.text else None


def _xml_root(text):
    """Parse untrusted XML: DTDs and entity declarations (entity-expansion bombs, external entities) are refused."""
    import xml.etree.ElementTree as ET
    head = text if isinstance(text, str) else bytes(text).decode("utf-8", "replace")
    if re.search(r"<!\s*(DOCTYPE|ENTITY)", head, re.I):
        raise ValueError("XML with a DOCTYPE/ENTITY declaration is refused")
    return ET.fromstring(text)


def gpx_parse(text):
    """GPX 1.0/1.1 -> dict(waypoints, routes, tracks) in float form:
    waypoints: [dict(lat, lon, ele, time, name, cmt, sym)]
    routes:    [dict(name, pts=[dict(lat, lon, ele, name)])]
    tracks:    [dict(name, segs=[[(lat, lon, ele, time)]])]"""
    root = _xml_root(text)

    def pt(e):
        ele = _text(e, "ele")
        tm = _text(e, "time")
        return dict(lat=float(e.get("lat")), lon=float(e.get("lon")),
                    ele=float(ele) if ele else None, time=_parse_iso(tm) if tm else None,
                    name=_text(e, "name") or "", cmt=_text(e, "cmt") or _text(e, "desc") or "",
                    sym=_text(e, "sym") or "")
    out = dict(waypoints=[], routes=[], tracks=[])
    for e in root:
        t = _local(e.tag)
        if t == "wpt":
            out["waypoints"].append(pt(e))
        elif t == "rte":
            out["routes"].append(dict(name=_text(e, "name") or "",
                                      pts=[pt(c) for c in e if _local(c.tag) == "rtept"]))
        elif t == "trk":
            segs = []
            for sg in e:
                if _local(sg.tag) == "trkseg":
                    segs.append([(p["lat"], p["lon"], p["ele"], p["time"])
                                 for p in (pt(c) for c in sg if _local(c.tag) == "trkpt")])
            out["tracks"].append(dict(name=_text(e, "name") or "", segs=segs))
    return out


def gpx_to_records(g, simplify_m=None, elev_res_m=None, prec=None):
    """parsed GPX -> list of record ops (WPT, ROUTE, TRACK). Route points that coincide with a
    named waypoint become references."""
    pr = as_prec(prec)
    extra = () if pr.is_default else (pr,)
    e5 = pr.q_deg                      # (shadows the module's e5 on purpose: every coordinate uses the chosen unit)
    recs, wid = [], 0
    by_pos = {}
    for w in g["waypoints"]:
        wid += 1
        la, lo = e5(w["lat"]), e5(w["lon"])
        by_pos.setdefault((la, lo, w["name"]), wid)
        recs.append(("WPT", wid, la, lo, None if w["ele"] is None else pr.q_ele(w["ele"]),
                     None if w["time"] is None else pr.q_time(w["time"]),
                     mapsyms.sym_from_gpx(w["sym"]) if w["sym"] else 0, w["name"], w["cmt"]) + extra)
    for i, rt in enumerate(g["routes"], 1):
        items = []
        for p in rt["pts"]:
            key = (e5(p["lat"]), e5(p["lon"]), p["name"])
            items.append(("w", by_pos[key]) if key in by_pos else ("p", e5(p["lat"]), e5(p["lon"])))
        recs.append(("ROUTE", i, rt["name"], 0, items) + extra)
    for i, tk in enumerate(g["tracks"], 1):
        segs = [track_to_ir(s, simplify_m, elev_res_m, pr) for s in tk["segs"]]
        has_e = any(segs) and all(p[2] is not None for s in segs for p in s)
        has_t = any(segs) and all(p[3] is not None for s in segs for p in s)
        segs = [[(p[0], p[1], p[2] if has_e else None, p[3] if has_t else None) for p in s] for s in segs]
        recs.append(("GTRACK", i, tk["name"], (1 if has_e else 0) | (2 if has_t else 0), segs) + extra)
    return recs


def gpx_import(text, **kw):
    return gpx_to_records(gpx_parse(text), **kw)


def _esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def gpx_export(records, creator="SCRIBE", precision=None, unit=1e5):
    """record ops (WPT/ROUTE/TRACK) -> GPX 1.1 text. Records at any precision are written with enough
    decimals to keep it (5 for the default 1.1 m ... 8 for 1.1 mm; elevation 1-3 decimals)."""
    norm = [normalize_record(r) for r in records]
    records = [n[0] for n in norm]
    pmax = Prec(max((n[1].coord for n in norm), default=0), max((n[1].ele for n in norm), default=0),
                max((n[1].time for n in norm), default=0))
    precision = 5 + pmax.coord if precision is None else precision
    edec = {0: 1, 1: 2, 2: 0, 3: 3}[pmax.ele]
    wp = {r[1]: r for r in records if r[0] == "WPT"}
    fm = f"{{:.{precision}f}}"

    def pt(tag, la, lo, ele=None, tm=None, name="", cmt="", sym=None, ind="  "):
        s = f'{ind}<{tag} lat="{fm.format(la / unit)}" lon="{fm.format(lo / unit)}">'
        inner = []
        if ele is not None:
            inner.append(f"<ele>{ele / 10:.{edec}f}</ele>")
        if tm is not None:
            inner.append(f"<time>{_iso(tm, pmax.time)}</time>")
        if name:
            inner.append(f"<name>{_esc(name)}</name>")
        if cmt:
            inner.append(f"<cmt>{_esc(cmt)}</cmt>")
        if sym is not None:
            inner.append(f"<sym>{_esc(sym)}</sym>")
        return s + "".join(inner) + f"</{tag}>"
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           f'<gpx version="1.1" creator="{_esc(creator)}" xmlns="http://www.topografix.com/GPX/1/1">']
    for r in records:
        if r[0] == "WPT":
            _, wid, la, lo, ele, tm, sym, name, cmt = r
            out.append(pt("wpt", la, lo, ele, tm, name, cmt, mapsyms.SYM_TO_GPX.get(sym, "Waypoint")))
    for r in records:
        if r[0] == "ROUTE":
            out.append(f"  <rte><name>{_esc(r[2])}</name>")
            for it in r[4]:
                if it[0] == "w":
                    w = wp[it[1]]
                    out.append(pt("rtept", w[2], w[3], w[4], w[5], w[7], "", None, "    "))
                else:
                    out.append(pt("rtept", it[1], it[2], ind="    "))
            out.append("  </rte>")
    for r in records:
        if r[0] == "GTRACK":
            out.append(f"  <trk><name>{_esc(r[2])}</name>")
            for sg in r[4]:
                out.append("    <trkseg>")
                for p in sg:
                    out.append(pt("trkpt", p[0], p[1], p[2], p[3], ind="      "))
                out.append("    </trkseg>")
            out.append("  </trk>")
    out.append("</gpx>")
    return "\n".join(out) + "\n"


def kml_export(records, name="SCRIBE"):
    """Optional KML 2.2 export: waypoints -> Placemark/Point, routes and tracks -> LineString in
    folders 'Routes' / 'Tracks', areas -> Polygon. No time or symbols (use GPX for those)."""
    norm = [normalize_record(r) for r in records]
    records = [n[0] for n in norm]
    dec = 5 + max((n[1].coord for n in norm), default=0)
    wp = {r[1]: r for r in records if r[0] == "WPT"}
    co = lambda la, lo, ele=None: f"{lo / 1e5:.{dec}f},{la / 1e5:.{dec}f}" + (f",{ele / 10:.3f}".rstrip("0").rstrip(".") if ele is not None else "")
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
           f"<name>{_esc(name)}</name>"]
    for r in records:
        if r[0] == "WPT":
            out.append(f"<Placemark><name>{_esc(r[7])}</name><description>{_esc(r[8])}</description>"
                       f"<Point><coordinates>{co(r[2], r[3], r[4])}</coordinates></Point></Placemark>")
    out.append("<Folder><name>Routes</name>")
    for r in records:
        if r[0] == "ROUTE":
            cs = " ".join(co(*(wp[it[1]][2:4] if it[0] == "w" else it[1:3])) for it in r[4])
            out.append(f"<Placemark><name>{_esc(r[2])}</name><LineString><coordinates>{cs}</coordinates></LineString></Placemark>")
    out.append("</Folder><Folder><name>Tracks</name>")
    for r in records:
        if r[0] == "GTRACK":
            for sg in r[4]:
                cs = " ".join(co(p[0], p[1], p[2]) for p in sg)
                out.append(f"<Placemark><name>{_esc(r[2])}</name><LineString><coordinates>{cs}</coordinates></LineString></Placemark>")
    out.append("</Folder>")
    for r in records:
        if r[0] == "AREA":
            rings = ["<outerBoundaryIs><LinearRing><coordinates>%s</coordinates></LinearRing></outerBoundaryIs>"
                     % " ".join(co(*p) for p in (r[4][0] + r[4][0][:1]))]
            rings += ["<innerBoundaryIs><LinearRing><coordinates>%s</coordinates></LinearRing></innerBoundaryIs>"
                      % " ".join(co(*p) for p in (h + h[:1])) for h in r[4][1:]]
            out.append(f"<Placemark><name>{_esc(r[2])}</name><Polygon>{''.join(rings)}</Polygon></Placemark>")
    out.append("</Document></kml>")
    return "\n".join(out) + "\n"


def kml_import(text):
    root = _xml_root(text)
    recs, wid, rid, tid, aid = [], 0, 0, 0, 0

    def coords(el):
        pts = []
        for tok in (el.text or "").split():
            v = tok.split(",")
            pts.append((e5(float(v[1])), e5(float(v[0])), round(float(v[2]) * 10) if len(v) > 2 else None))
        return pts

    def walk(el, folder=""):
        nonlocal wid, rid, tid, aid
        for c in el:
            t = _local(c.tag)
            if t in ("Document", "Folder"):
                walk(c, _text(c, "name") or folder if t == "Folder" else folder)
            elif t == "Placemark":
                name = _text(c, "name") or ""
                for e in c.iter():
                    lt = _local(e.tag)
                    if lt == "Point":
                        cc = coords(next(x for x in e.iter() if _local(x.tag) == "coordinates"))[0]
                        wid += 1
                        recs.append(("WPT", wid, cc[0], cc[1], cc[2], None, 0, name, _text(c, "description") or ""))
                    elif lt == "LineString":
                        cc = coords(next(x for x in e.iter() if _local(x.tag) == "coordinates"))
                        if folder == "Tracks":
                            tid += 1
                            has_e = all(p[2] is not None for p in cc)
                            recs.append(("GTRACK", tid, name, 1 if has_e else 0,
                                         [[(p[0], p[1], p[2] if has_e else None, None) for p in cc]]))
                        else:
                            rid += 1
                            recs.append(("ROUTE", rid, name, 0, [("p", p[0], p[1]) for p in cc]))
                    elif lt == "Polygon":
                        rings = []
                        for b in e.iter():
                            if _local(b.tag) in ("outerBoundaryIs", "innerBoundaryIs"):
                                cc = coords(next(x for x in b.iter() if _local(x.tag) == "coordinates"))
                                if cc and cc[0] == cc[-1]:
                                    cc = cc[:-1]
                                rings.append([(p[0], p[1]) for p in cc])
                        aid += 1
                        recs.append(("AREA", aid, name, 0, rings))
    walk(root)
    return recs
