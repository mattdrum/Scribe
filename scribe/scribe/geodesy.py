"""SCRIBE geodesy: WGS84 ellipsoidal geodesics (Karney 2013), with explicit spherical and rhumb options.

Every distance, bearing, great-circle line, range ring, azimuthal-equidistant position and polygon
area in the map layer goes through `Earth`. The default is the *ellipsoid of the stream's datum*
(WGS84 unless a record or MOPT says otherwise) with Karney's algorithm as implemented by
`geographiclib` (accurate to ~15 nm; it is the reference implementation also used by PROJ). A
sphere (R = 6371.0088 km, the IUGG mean radius) is only used when the sender asks for it, and
rhumb lines (loxodromes) are an explicit line mode; both are exact on the chosen figure.

Datums. A datum code names the ellipsoid used for geodesy and the label shown on the map.
No datum *shift* is applied unless asked for with `to_wgs84()`: NAD83, ETRS89, GDA2020 and JGD2011
agree with WGS84 to about 1-2 m (a transform is only worth doing for survey work and needs the
authority's grid files), so they are drawn as is and the difference is documented in SPEC 15.9.
"""
from __future__ import annotations

import math

from geographiclib.geodesic import Geodesic
from geographiclib.polygonarea import PolygonArea

R_SPHERE_KM = 6371.0088                     # IUGG mean radius, used only for model="sphere"

# ellipsoid name -> (a metres, 1/f; 0 = sphere)
ELLIPSOIDS = {
    "WGS84": (6378137.0, 298.257223563),
    "GRS80": (6378137.0, 298.257222101),
    "CLARKE1866": (6378206.4, 294.978698214),
    "AIRY1830": (6377563.396, 299.3249646),
    "INTL1924": (6378388.0, 297.0),
}
# SCRIBE datum code -> (name, ellipsoid). Code 0 (WGS84) is the default and costs nothing.
DATUMS = {
    0: ("WGS84", "WGS84"),
    1: ("NAD83", "GRS80"),
    2: ("NAD27", "CLARKE1866"),
    3: ("ETRS89", "GRS80"),
    4: ("GDA2020", "GRS80"),
    5: ("OSGB36", "AIRY1830"),
    6: ("ED50", "INTL1924"),
    7: ("JGD2011", "GRS80"),
}
DATUM_BY_NAME = {v[0]: k for k, v in DATUMS.items()}
# datums that agree with WGS84 to ~2 m without a grid shift
WGS84_COMPATIBLE = {0, 1, 3, 4, 7}
MODELS = ("ellipsoid", "sphere")
HALF_CIRCUMFERENCE_KM = 20003.931           # polar half circumference (WGS84 meridian), used to stop rings at the antipode


def _wrap(lon):
    return (lon + 540.0) % 360.0 - 180.0


class Earth:
    """A figure of the Earth: `Earth()` is WGS84; `Earth(model="sphere")`; `Earth(datum=2)` is Clarke 1866."""

    _cache: dict = {}

    def __new__(cls, model="ellipsoid", datum=0):
        key = (model, datum)
        o = cls._cache.get(key)
        if o is None:
            o = super().__new__(cls)
            o._init(model, datum)
            cls._cache[key] = o
        return o

    def _init(self, model, datum):
        if model not in MODELS:
            raise ValueError(f"earth model {model!r}: use one of {MODELS}")
        if datum not in DATUMS:
            raise ValueError(f"unknown datum code {datum}")
        self.model, self.datum = model, datum
        if model == "sphere":
            a, f = R_SPHERE_KM * 1000.0, 0.0
        else:
            a, inv = ELLIPSOIDS[DATUMS[datum][1]]
            f = 1.0 / inv
        self.a, self.f = a, f
        self.e2 = f * (2 - f)
        self.g = Geodesic(a, f)
        self.km_per_deg_lat = None

    @property
    def name(self):
        return "sphere R=6371.0088 km" if self.model == "sphere" else f"{DATUMS[self.datum][0]} ({DATUMS[self.datum][1]})"

    # ---- geodesics (Karney)
    def inverse(self, la1, lo1, la2, lo2):
        """-> (distance km, azimuth at point 1, azimuth at point 2), degrees clockwise from north, 0..360"""
        r = self.g.Inverse(la1, lo1, la2, lo2, Geodesic.DISTANCE | Geodesic.AZIMUTH)
        return r["s12"] / 1000.0, r["azi1"] % 360.0, r["azi2"] % 360.0

    def dist_km(self, la1, lo1, la2, lo2):
        return self.g.Inverse(la1, lo1, la2, lo2, Geodesic.DISTANCE)["s12"] / 1000.0

    def bearing(self, la1, lo1, la2, lo2):
        """initial azimuth of the geodesic from point 1 to point 2"""
        return self.g.Inverse(la1, lo1, la2, lo2, Geodesic.AZIMUTH)["azi1"] % 360.0

    def dest(self, la, lo, brg, d_km):
        r = self.g.Direct(la, lo, brg, d_km * 1000.0, Geodesic.LATITUDE | Geodesic.LONGITUDE)
        return r["lat2"], _wrap(r["lon2"])

    def line_points(self, la1, lo1, la2, lo2, n=48):
        """n+1 points, equally spaced in distance along the geodesic"""
        caps = Geodesic.LATITUDE | Geodesic.LONGITUDE | Geodesic.DISTANCE_IN
        inv = self.g.InverseLine(la1, lo1, la2, lo2, caps)
        out = []
        for i in range(n + 1):
            p = inv.Position(inv.s13 * i / n, Geodesic.LATITUDE | Geodesic.LONGITUDE)
            out.append((p["lat2"], _wrap(p["lon2"])))
        return out

    def polyline_km(self, pts):
        return sum(self.dist_km(*a, *b) for a, b in zip(pts, pts[1:]))

    def ring_area_km2(self, ring):
        """Exact geodesic polygon area (km^2) of a ring of (lat, lon) degrees; sign dropped"""
        pa = PolygonArea(self.g)
        for la, lo in ring:
            pa.AddPoint(la, lo)
        return abs(pa.Compute(False, True)[2]) / 1e6

    def ring_perimeter_km(self, ring):
        pa = PolygonArea(self.g)
        for la, lo in ring:
            pa.AddPoint(la, lo)
        return pa.Compute(False, True)[1] / 1000.0

    # ---- azimuthal equidistant (exact on this figure: x = s sin az, y = s cos az from the centre)
    def aeqd_xy_km(self, lat0, lon0, lat, lon):
        if abs(lat - lat0) < 1e-12 and abs(_wrap(lon - lon0)) < 1e-12:
            return 0.0, 0.0
        s, az, _ = self.inverse(lat0, lon0, lat, lon)
        a = math.radians(az)
        return s * math.sin(a), s * math.cos(a)

    def aeqd_inverse(self, lat0, lon0, east_km, north_km):
        rho = math.hypot(east_km, north_km)
        if rho < 1e-9:
            return lat0, lon0
        return self.dest(lat0, lon0, math.degrees(math.atan2(east_km, north_km)) % 360.0, rho)

    # ---- rhumb lines (loxodromes), ellipsoidal
    def _psi(self, phi):                      # isometric latitude
        e = math.sqrt(self.e2)
        s = math.sin(phi)
        return math.asinh(math.tan(phi)) - e * math.atanh(e * s)

    def _phi(self, psi):
        e = math.sqrt(self.e2)
        phi = 2 * math.atan(math.exp(psi)) - math.pi / 2
        for _ in range(8):
            phi = math.asin(math.tanh(psi + e * math.atanh(e * math.sin(phi))))
        return phi

    def _merid(self, lat):                    # signed distance along the meridian from the equator, metres
        r = self.g.Inverse(0.0, 0.0, abs(lat), 0.0, Geodesic.DISTANCE)["s12"]
        return math.copysign(r, lat)

    def rhumb(self, la1, lo1, la2, lo2):
        """-> (distance km, azimuth degrees); the constant-bearing line, which is not the shortest"""
        la1, la2 = max(-89.9999, min(89.9999, la1)), max(-89.9999, min(89.9999, la2))
        p1, p2 = math.radians(la1), math.radians(la2)
        dlon = math.radians(_wrap(lo2 - lo1))
        dpsi = self._psi(p2) - self._psi(p1)
        az = math.atan2(dlon, dpsi)
        if abs(dpsi) < 1e-12:                 # along a parallel
            pm = (p1 + p2) / 2
            s = abs(dlon) * self.a * math.cos(pm) / math.sqrt(1 - self.e2 * math.sin(pm) ** 2)
        else:
            s = abs((self._merid(la2) - self._merid(la1)) / math.cos(az))
        return s / 1000.0, math.degrees(az) % 360.0

    def rhumb_points(self, la1, lo1, la2, lo2, n=24):
        la1c, la2c = max(-89.9999, min(89.9999, la1)), max(-89.9999, min(89.9999, la2))
        p1, p2 = math.radians(la1c), math.radians(la2c)
        dlon = _wrap(lo2 - lo1)
        ps1, ps2 = self._psi(p1), self._psi(p2)
        return [(math.degrees(self._phi(ps1 + (ps2 - ps1) * i / n)), _wrap(lo1 + dlon * i / n)) for i in range(n + 1)]


WGS84 = Earth()
SPHERE = Earth(model="sphere")


def earth(model="ellipsoid", datum=0):
    return Earth(model, datum)


def to_wgs84(lat, lon, datum=0):
    """Datum shift to WGS84 for drawing against a WGS84 basemap. Identity for datums that agree to ~2 m.
    For others (NAD27, OSGB36, ED50) uses pyproj when installed; returns the input and False if not."""
    if datum in WGS84_COMPATIBLE:
        return lat, lon, True
    try:
        from pyproj import Transformer
        epsg = {2: 4267, 5: 4277, 6: 4230}[datum]
        t = Transformer.from_crs(epsg, 4326, always_xy=True)
        x, y = t.transform(lon, lat)
        return y, x, True
    except Exception:
        return lat, lon, False
