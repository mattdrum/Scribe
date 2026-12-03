#!/usr/bin/env python3
"""Build the Tennessee emergency-ops detail pack (not bundled in the app).

Sources, all U.S. government works (public domain, 17 U.S.C. § 105):
  * Census TIGER/Line 2023 primary roads (MTFCC S1100), tl_2023_47_prisecroads
  * Census TIGER/Line 2023 places, tl_2023_47_place (internal points)
  * Census TIGER/Line 2023 point landmarks, tl_2023_47_pointlm
    hospitals (MTFCC K1231), fire stations (K2193), and names containing SHELTER

No OpenStreetMap / ODbL data. No EOC layer: TIGER has no emergency-operations-center
code for Tennessee, and no other public-domain point set was confirmed.
"""
import struct
import zipfile
from pathlib import Path

import shapefile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "spec" / "regions"
ROADS = Path("/tmp/roads/tl_2023_47_prisecroads.shp")
PLACES = Path("/tmp/place/tl_2023_47_place.shp")
POINTS = Path("/tmp/pointlm/tl_2023_47_pointlm.shp")


def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    def dist(p, a, b):
        ax, ay = a; bx, by = b
        dx, dy = bx - ax, by - ay
        if dx == dy == 0:
            return ((p[0] - ax) ** 2 + (p[1] - ay) ** 2) ** 0.5
        t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / (dx * dx + dy * dy)))
        return ((p[0] - (ax + t * dx)) ** 2 + (p[1] - (ay + t * dy)) ** 2) ** 0.5
    keep = []
    def rec(s, e):
        if e <= s + 1:
            return
        im, dm = s, 0
        for i in range(s + 1, e):
            d = dist(pts[i], pts[s], pts[e])
            if d > dm:
                im, dm = i, d
        if dm > eps:
            rec(s, im); keep.append(im); rec(im, e)
    rec(0, len(pts) - 1)
    return [pts[i] for i in sorted(set([0] + keep + [len(pts) - 1]))]


def q(lon, lat):
    return int(round(lat * 1e5)), int(round(lon * 1e5))


def main():
    roads = []
    sf = shapefile.Reader(str(ROADS))
    for shape, rec in zip(sf.shapes(), sf.records()):
        if rec["MTFCC"] != "S1100":
            continue
        pts = rdp([(x, y) for x, y in shape.points], 0.002)
        ring = []
        for lon, lat in pts:
            p = q(lon, lat)
            if not ring or p != ring[-1]:
                ring.append(p)
        if len(ring) >= 2:
            roads.append(ring)
    towns = []
    sf = shapefile.Reader(str(PLACES))
    for rec in sf.records():
        lat = float(rec["INTPTLAT"])
        lon = float(rec["INTPTLON"])
        name = str(rec["NAME"]).strip()[:24]
        if name:
            towns.append((*q(lon, lat), name.encode()))
    fac = []
    sf = shapefile.Reader(str(POINTS))
    for shape, rec in zip(sf.shapes(), sf.records()):
        code = rec["MTFCC"]
        name = (rec["FULLNAME"] or "").strip()
        kind = None
        if code == "K1231":
            kind = 1
        elif code == "K2193":
            kind = 4
        elif "SHELTER" in name.upper():
            kind = 2
        if kind is None or not shape.points:
            continue
        lon, lat = shape.points[0]
        fac.append((kind, *q(lon, lat), name[:32].encode()))
    buf = bytearray(b"REB1")
    buf += bytes([1])
    buf += struct.pack("<H", 47)
    state = b"Tennessee"
    buf += bytes([len(state)]) + state
    buf += struct.pack("<I", len(roads))
    for ring in roads:
        buf += struct.pack("<H", len(ring))
        for lat, lon in ring:
            buf += struct.pack("<ii", lat, lon)
    buf += struct.pack("<I", len(towns))
    for lat, lon, name in towns:
        buf += struct.pack("<ii", lat, lon)
        buf += bytes([len(name)]) + name
    buf += struct.pack("<I", len(fac))
    for kind, lat, lon, name in fac:
        buf += bytes([kind])
        buf += struct.pack("<ii", lat, lon)
        buf += bytes([len(name)]) + name
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "tn-emops-v1.reb").write_bytes(buf)
    print(f"roads {len(roads)} towns {len(towns)} facilities {len(fac)} bytes {len(buf)}")


if __name__ == "__main__":
    main()
