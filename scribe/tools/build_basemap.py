"""Builds lib/ne110_land.sbrd (standard library 8): Natural Earth 1:110m land polygons
(public domain), simplified (RDP 0.08 deg) and stored as SCRIBE GEOPATH ops at 2^13 x 1e-5 deg
(~0.08 deg) quantisation."""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scribe.format import Chunk, encode
from spline_bench import rdp

Q = 13
gj = json.loads((ROOT / "refs/ne_110m_land.geojson").read_text())
ops = []
for f in gj["features"]:
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for poly in polys:
        ring = [(lat, lon) for lon, lat in poly[0]]
        ring = rdp(ring, 0.08)
        if len(ring) < 4:
            continue
        qq = 1 << Q
        pts = []
        for lat, lon in ring[:-1]:
            p = (round(lat * 1e5 / qq) * qq, round(lon * 1e5 / qq) * qq)
            if not pts or p != pts[-1]:
                pts.append(p)
        if len(pts) >= 3:
            ops.append(("GEOPATH", 3, (Q, pts)))
from scribe.format import as_file
b = encode([Chunk("D", ops=ops)])
(ROOT / "lib/ne110_land.sbrd").write_bytes(as_file(b))
print(len(ops), "polygons", sum(len(o[2][1]) for o in ops), "points", len(b), "bytes")
