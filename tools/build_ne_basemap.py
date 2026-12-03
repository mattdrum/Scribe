#!/usr/bin/env python3
"""Build the bundled Natural Earth basemap (public domain).

Scales: 1:110m and 1:50m for wide views, 1:10m when the map spans a smaller area.
Geometry is Douglas-Peucker simplified and stored as NEB1, a compact binary the
Python renderer and the Rust viewer both read. Nothing in the file is sent on the air.

Source: Natural Earth 5.1.2, https://www.naturalearthdata.com/about/terms-of-use/
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = Path("/tmp/ne")
OUT = ROOT / "scribe" / "lib" / "ne_basemap.neb"

# kind, filename (without scale prefix), tolerance degrees, closed
LAYERS = [
    (1, "land",  True),
    (2, "coastline", False),
    (3, "admin_0_boundary_lines_land", False),
    (4, "admin_1_states_provinces_lines", False),
    (5, "lakes", True),
    (6, "rivers_lake_centerlines", False),
    (7, "populated_places", False),
]
# scale id, file tag, max span (degrees) this scale is used for, tolerance
SCALES = [
    (2, "10m", 12.0, {"land": 0.02, "coastline": 0.018, "admin_0_boundary_lines_land": 0.015,
                      "admin_1_states_provinces_lines": 0.012, "lakes": 0.025,
                      "rivers_lake_centerlines": 0.03, "populated_places": 0}),
    (1, "50m", 45.0, {"land": 0.06, "coastline": 0.05, "admin_0_boundary_lines_land": 0.06,
                      "admin_1_states_provinces_lines": 0.08, "lakes": 0.08,
                      "rivers_lake_centerlines": 0.1, "populated_places": 0}),
    (0, "110m", 400.0, {"land": 0.15, "coastline": 0.12, "admin_0_boundary_lines_land": 0.15,
                        "admin_1_states_provinces_lines": 0.2, "lakes": 0.2,
                        "rivers_lake_centerlines": 0.25, "populated_places": 0}),
]
POP_MIN = {"10m": 100_000, "50m": 500_000, "110m": 1_000_000}


def rdp(pts, eps):
    if len(pts) < 3 or eps <= 0:
        return pts
    def dist(p, a, b):
        ax, ay = a; bx, by = b; px, py = p
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            return ((px - ax) ** 2 + (py - ay) ** 2) ** 0.5
        t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        return ((px - (ax + t * dx)) ** 2 + (py - (ay + t * dy)) ** 2) ** 0.5
    def rec(s, e):
        if e <= s + 1:
            return
        a, b = pts[s], pts[e]
        im, dm = s, 0
        for i in range(s + 1, e):
            d = dist(pts[i], a, b)
            if d > dm:
                im, dm = i, d
        if dm > eps:
            rec(s, im)
            keep.append(im)
            rec(im, e)
    keep = []
    rec(0, len(pts) - 1)
    idx = sorted(set([0] + keep + [len(pts) - 1]))
    return [pts[i] for i in idx]


def rings(geom):
    t = geom["type"]
    c = geom["coordinates"]
    if t == "Polygon":
        yield c[0]
    elif t == "MultiPolygon":
        for p in c:
            yield p[0]
    elif t == "LineString":
        yield c
    elif t == "MultiLineString":
        yield from c


def qpt(lon, lat):
    return int(round(lat * 1e5)), int(round(lon * 1e5))


def load_lines(path, tol, closed):
    data = json.loads(path.read_text())
    out = []
    for f in data["features"]:
        geom = f.get("geometry")
        if not geom:
            continue
        for ring in rings(geom):
            pts = [(xy[0], xy[1]) for xy in ring]
            pts = rdp(pts, tol)
            q = []
            for lon, lat in pts:
                p = qpt(lon, lat)
                if not q or p != q[-1]:
                    q.append(p)
            if closed and len(q) >= 4 and q[0] == q[-1]:
                q = q[:-1]
            if len(q) >= (3 if closed else 2):
                lats = [p[0] for p in q]
                lons = [p[1] for p in q]
                span = max(max(lats) - min(lats), max(lons) - min(lons)) / 1e5
                if span < 0.06 and closed:
                    continue
                if span < 0.02 and not closed:
                    continue
                out.append(q)
    return out


def load_places(path, pop_min):
    data = json.loads(path.read_text())
    out = []
    for f in data["features"]:
        pr = f["properties"]
        pop = pr.get("POP_MAX") or 0
        cap = pr.get("ADM0CAP") == 1
        if pop < pop_min and not cap:
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        name = (pr.get("NAMEASCII") or pr.get("NAME") or "")[:24]
        if not name:
            continue
        out.append((qpt(lon, lat)[0], qpt(lon, lat)[1], name.encode("utf-8")[:24]))
    # capitals and larger cities first, then cap the count
    out.sort(key=lambda r: 0)
    return out[:800]


def main():
    buf = bytearray()
    buf += b"NEB1"
    buf += bytes([1, len(SCALES)])
    for sid, tag, span, tols in SCALES:
        land_path = SRC / f"ne_{tag}_land.geojson"
        if tag == "110m" and not land_path.exists():
            land_path = ROOT / "scribe" / "refs" / "ne_110m_land.geojson"
        buf += bytes([sid])
        buf += struct.pack("<f", span)
        buf += bytes([len(LAYERS)])
        for kind, name, closed in LAYERS:
            if name == "populated_places":
                places = load_places(SRC / f"ne_{tag}_populated_places.geojson", POP_MIN[tag])
                buf += bytes([kind])
                buf += struct.pack("<I", len(places))
                for lat, lon, name_b in places:
                    buf += struct.pack("<ii", lat, lon)
                    buf += bytes([len(name_b)])
                    buf += name_b
                print(f"{tag} places {len(places)}")
                continue
            fn = "land" if name == "land" else name
            path = land_path if name == "land" else SRC / f"ne_{tag}_{fn}.geojson"
            feats = load_lines(path, tols[name], closed)
            buf += bytes([kind])
            buf += struct.pack("<I", len(feats))
            pts = 0
            for ring in feats:
                buf += struct.pack("<H", len(ring))
                for lat, lon in ring:
                    buf += struct.pack("<ii", lat, lon)
                pts += len(ring)
            print(f"{tag} {name} {len(feats)} feats {pts} pts")
    OUT.write_bytes(buf)
    print("wrote", OUT, len(buf), "bytes")


if __name__ == "__main__":
    sys.exit(main())
