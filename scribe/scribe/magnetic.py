"""Magnetic declination for SCRIBE maps, computed by the *receiver* from the World Magnetic Model.

The sender never transmits an angle: it sets a flag ("label bearings magnetic", or "draw a declination
diagram") and, optionally, the map date (2 bytes, days since 2025-01-01). The receiver evaluates
WMM2025 (valid 2025.0 - 2030.0) for the map's centre and date, so a map drawn in 2029 is still right.
Coefficients are NOAA/NCEI + BGS public-domain data; the evaluation is `pygeomag`'s port of the
reference C code, checked against the official WMM2025_TestValues.txt (tests/test_declination.py).

Sign convention: declination D is positive when magnetic north lies EAST of true north.
    magnetic bearing = true bearing - D        true bearing = magnetic bearing + D
"""
from __future__ import annotations

import datetime as _dt
import math

WMM_MODEL = "WMM2025"
WMM_VALID = (2025.0, 2030.0)
_GM = {}


def _geomag():
    if "g" not in _GM:
        from pygeomag import GeoMag
        _GM["g"] = GeoMag(coefficients_file="wmm/WMM_2025.COF")
    return _GM["g"]


def decimal_year(d=None):
    d = d or _dt.date.today()
    if isinstance(d, _dt.datetime):
        d = d.date()
    y0 = _dt.date(d.year, 1, 1)
    y1 = _dt.date(d.year + 1, 1, 1)
    return d.year + (d - y0).days / (y1 - y0).days


def field(lat, lon, date=None, alt_m=0.0):
    """-> dict(decl, incl, h, f, annual, year, status). `date` is a date, a datetime or a decimal year."""
    t = date if isinstance(date, (int, float)) else decimal_year(date)
    g = _geomag()
    kw = dict(allow_date_outside_lifespan=True)
    r = g.calculate(glat=lat, glon=lon, alt=alt_m / 1000.0, time=t, **kw)
    r2 = g.calculate(glat=lat, glon=lon, alt=alt_m / 1000.0, time=t + 0.5, **kw)
    r1 = g.calculate(glat=lat, glon=lon, alt=alt_m / 1000.0, time=t - 0.5, **kw)
    dd = (r2.d - r1.d + 540) % 360 - 180
    status = "ok"
    if not WMM_VALID[0] <= t <= WMM_VALID[1]:
        status = f"outside {WMM_MODEL} lifespan ({WMM_VALID[0]:.0f}-{WMM_VALID[1]:.0f}); declination may be off"
    elif r.h < 2000:
        status = "within 2000 nT of the poles: declination unreliable"
    return {"decl": r.d, "incl": r.i, "h": r.h, "f": r.f, "annual": dd, "year": t, "status": status}


def declination(lat, lon, date=None, alt_m=0.0):
    return field(lat, lon, date, alt_m)["decl"]


def true_to_magnetic(true_deg, decl):
    return (true_deg - decl) % 360.0


def magnetic_to_true(mag_deg, decl):
    return (mag_deg + decl) % 360.0


def fmt_decl(d):
    """'6.98° W' / '2.10° E'"""
    return f"{abs(d):.1f}\u00b0 {'E' if d >= 0 else 'W'}"


def utm_convergence(lat, lon, zone=None):
    """Grid convergence (deg) of the UTM zone for the point: positive when grid north is EAST of true north.
    gamma = atan(tan(dlon) sin(lat)), exact enough for map labelling (<0.001 deg inside the zone)."""
    if zone is None:
        zone = int((lon + 180) // 6) + 1
    lon0 = (zone - 1) * 6 - 180 + 3
    return math.degrees(math.atan(math.tan(math.radians(lon - lon0)) * math.sin(math.radians(lat))))
