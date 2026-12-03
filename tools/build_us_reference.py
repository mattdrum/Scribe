"""Build the receiver's U.S. reference map with pyshp 2.3.1 and Brotli.

Run with an input directory to cache the four pinned Census downloads.
"""
import csv
import hashlib
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import brotli
import shapefile

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://www2.census.gov/"
SOURCES = {
    "county.zip": ("geo/tiger/GENZ2025/shp/cb_2025_us_county_5m.zip", "faec522080681e79be5be435c981009a77891206ff8a7f1d142f3bf5da9ebd74"),
    "state.zip": ("geo/tiger/GENZ2025/shp/cb_2025_us_state_5m.zip", "8a45692bc532dbd38938a1924f445850cef2682ea67d750d7fd2f19cfe836903"),
    "place.zip": ("geo/docs/maps-data/data/gazetteer/2025_Gazetteer/2025_Gaz_place_national.zip", "49644173a453469d9bd77fb7a493b027f87567e209edaf2078aac7543ac2ee29"),
    "pop.csv": ("programs-surveys/popest/datasets/2020-2024/cities/totals/sub-est2024.csv", "af9cd4835c93552a2161fc88bf4d7aa31e81b4f16f7457980b95295cf91e49e9"),
}


def source(folder, name):
    path = folder / name
    url, digest = SOURCES[name]
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(BASE + url, timeout=90).read())
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected download for " + name)
    return path


def regions(path, states, anchors):
    result = []
    for item in shapefile.Reader(str(path)).iterShapeRecords():
        record = item.record
        name = record.NAME if states else record.NAMELSAD
        if not states:
            name = re.sub(r" County$", " Co.", name)
        coords = item.shape.points
        # Keep the Aleutian chain contiguous across the date line.
        pts = [(round((lon-360 if record.STUSPS == "AK" and lon > 0 else lon)*10000), round(lat*10000))
               for lon, lat in coords]
        xs, ys = zip(*pts)
        bounds = [min(xs), min(ys), max(xs), max(ys)]
        anchor = anchors.get(record.GEOID, [(bounds[0]+bounds[2])//2, (bounds[1]+bounds[3])//2])
        rings = []
        for start, end in zip(item.shape.parts, [*item.shape.parts[1:], len(pts)]):
            last = (0, 0)
            ring = []
            for pt in pts[start:end]:
                if pt != last:
                    ring.append([pt[0]-last[0], pt[1]-last[1]])
                    last = pt
            if len(ring) >= 4:
                rings.append(ring)
        result.append([name, bounds, anchor, rings])
    return sorted(result, key=lambda r: (r[0], r[1]))


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with (ROOT / "spec/places/counties.csv").open() as fp:
        anchors = {r["code"]: [round(float(r["lon"])*10000), round(float(r["lat"])*10000)] for r in csv.DictReader(fp)}
    states = regions(source(folder,"state.zip"), True, {})
    counties = regions(source(folder,"county.zip"), False, anchors)
    with source(folder,"pop.csv").open(encoding="latin1") as fp:
        ranks = {r["STATE"]+r["PLACE"]: int(r["POPESTIMATE2024"]) for r in csv.DictReader(fp)
                 if r["SUMLEV"] == "162"}
    places = []
    with zipfile.ZipFile(source(folder,"place.zip")) as z:
        with io.TextIOWrapper(z.open("2025_Gaz_place_national.txt"), encoding="utf8") as fp:
            for r in csv.DictReader(fp, delimiter="|"):
                name = re.sub(r" (city|town|village|borough|municipality|CDP)$", "", r["NAME"])
                # Land area only breaks ties among places without an incorporated-place estimate.
                priority = ranks.get(r["GEOID"], 0)
                places.append((priority, int(r["ALAND"]), name, round(float(r["INTPTLONG"])*10000), round(float(r["INTPTLAT"])*10000)))
    places.sort(key=lambda p: (-p[0], -p[1], p[2], p[3]))
    data = [states, counties, [[name,x,y] for _,_,name,x,y in places]]
    out = ROOT / "scribe/lib/us-reference-v1.json.br"
    out.write_bytes(brotli.compress(json.dumps(data, separators=(",",":"), ensure_ascii=False).encode(), quality=9))
    print(len(states), "states and equivalents,", len(counties), "counties and equivalents,", len(places), "places,", out.stat().st_size, "bytes")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
