"""Named MAPVIEW types and explicit Custom maps. Legacy frames keep their original interpretation."""
import json
from pathlib import Path

REGISTRY = json.loads((Path(__file__).resolve().parents[2] / "app/web/map-types.json").read_text())
BY_ID = {p["id"]: p for p in REGISTRY}
BY_KEY = {p["key"]: p for p in REGISTRY}
SOURCES = {1: "usgs-topo", 3: "usgs-imagery", 4: "osm", 5: "opentopomap"}
BASES = {"none": 0, "land": 2, **{v: k for k, v in SOURCES.items()}}
PROJECTIONS = {"equirect": 0, "mercator": 1, "aeqd": 2}


def resolve(projection, code):
    preset = BY_ID.get(code)
    if preset:
        return preset["projection"], preset["base"], preset["guides"]
    if 64 <= code < 128:
        return projection & 3, code & 63, (projection >> 2) & 7
    return projection, code & 63, 0


def encode_style(map_type, proj, basemap, graticule, frame, guides, default_proj, default_base):
    config = (proj, basemap, graticule, frame, guides)
    if map_type is None and all(x is None for x in config):
        map_type = default_base
    if map_type not in (None, "custom"):
        if any(x is not None for x in config):
            raise ValueError("Map configuration options require a custom map")
        preset = BY_KEY[map_type]
        return preset["projection"], preset["id"]
    projection = PROJECTIONS[proj or default_proj]
    if guides is None:
        guides = 0
    if not isinstance(guides, int) or not 0 <= guides <= 7:
        raise ValueError("guides must be a mask from 0 to 7")
    if map_type is None and basemap == "osm":
        # Historically this spelling selected the caller's configured tile provider.
        from .tiles import current
        basemap = current()[0]
    base = BASES[basemap or ("land" if default_base == "physical" else "none")]
    return projection | (guides << 2), 64 | base | (16 if graticule else 0) | (32 if frame is False else 0)
