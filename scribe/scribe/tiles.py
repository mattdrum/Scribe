"""Receiver-side raster basemap tiles (SPEC 15.10, MAPVIEW basemap = 1).

A SCRIBE stream never carries imagery. MAPVIEW only says "basemap 1"; the *receiver* decides which
tile service backs it, fetches tiles it is allowed to use, caches them on its own disk and paints
them under the vector overlay. None of this is part of the .sbrd bytes.

Sources (all attribution strings are drawn on the picture by the renderer):

  usgs-topo      USGS The National Map: USGS Topo.          Public domain, credit USGS.
  usgs-imagery   USGS The National Map: Orthoimagery.       Public domain, credit USDA and USGS.
  osm            OpenStreetMap standard tiles.              (c) OpenStreetMap contributors, ODbL.
  opentopomap    OpenTopoMap.                               CC-BY-SA; OSM data and SRTM.

Usage policy handling: tiles are cached under SCRIBE_TILE_CACHE (default ~/.cache/scribe/tiles) and never
fetched twice; requests are serial with a pause between them, carry an identifying User-Agent, and a
single render is capped at MAX_TILES tiles. Network use is OFF unless a program calls
`configure(online=True)` or the environment sets SCRIBE_TILES=online, so tests and offline receivers
never touch the network; a missing tile then follows the mismatch policy (labelled placeholders).
The tile cache is never committed to the repository.
"""
from __future__ import annotations

import io
import math
import os
import time
import urllib.request
from pathlib import Path

from . import raster
from .receive_io import read_file, read_bounded

USER_AGENT = "SCRIBE-reference-receiver/1.0 (+https://github.com/mattdrum/Scribe; gallery renderer, cached, low volume)"
MAX_TILES = 40
MAX_TILE_BYTES = 512 * 1024
MAX_TILE_PIXELS = 256 * 256
MAX_MAP_OUTPUT_PIXELS = 1024 * 1024
PAUSE_S = 0.25

SOURCES = {
    "usgs-topo": dict(
        url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer/tile/{z}/{y}/{x}",
        ext="jpg", maxz=16,
        credit="Basemap: USGS The National Map, public domain",
        long_credit="USGS The National Map: National Boundaries Dataset, 3DEP Elevation Program, Geographic Names "
                    "Information System, National Hydrography Dataset, National Land Cover Database, National "
                    "Structures Dataset and National Transportation Dataset; USFS road data; Natural Earth; U.S. Census "
                    "Bureau TIGER/Line. Public domain, credit USGS requested.",
        license="Public domain (USGS)"),
    "usgs-imagery": dict(
        url="https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}",
        ext="jpg", maxz=17,
        credit="Imagery: USDA, USGS The National Map, public domain",
        long_credit="USDA, USGS The National Map: Orthoimagery. Public domain, credit USGS requested.",
        license="Public domain (USDA, USGS)"),
    "osm": dict(
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png", ext="png", maxz=17,
        credit="Basemap: \u00a9 OpenStreetMap contributors (ODbL)",
        long_credit="\u00a9 OpenStreetMap contributors, Open Database Licence (https://www.openstreetmap.org/copyright).",
        license="ODbL 1.0"),
    "opentopomap": dict(
        url="https://a.tile.opentopomap.org/{z}/{x}/{y}.png", ext="png", maxz=15,
        credit="\u00a9 OSM contributors, SRTM | OpenTopoMap (CC-BY-SA)",
        long_credit="Map data \u00a9 OpenStreetMap contributors, SRTM; map style \u00a9 OpenTopoMap (CC-BY-SA).",
        license="CC-BY-SA 3.0"),
}

_cfg = {"source": os.environ.get("SCRIBE_BASEMAP", "usgs-topo"),
        "online": os.environ.get("SCRIBE_TILES", "").lower() == "online",
        "cache": Path(os.environ.get("SCRIBE_TILE_CACHE", Path.home() / ".cache" / "scribe" / "tiles"))}
_last = [0.0]


def configure(source=None, online=None, cache=None):
    """Choose the receiver's basemap source and whether it may fetch tiles."""
    if source is not None:
        if source not in SOURCES:
            raise ValueError(f"unknown basemap source {source!r}; choose from {sorted(SOURCES)}")
        _cfg["source"] = source
    if online is not None:
        _cfg["online"] = bool(online)
    if cache is not None:
        _cfg["cache"] = Path(cache)
    return dict(_cfg)


def current():
    return _cfg["source"], SOURCES[_cfg["source"]]


def _merc(lat):
    lat = max(-85.05112878, min(85.05112878, lat))
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def world_xy(lat, lon, z):
    n = 256 * 2 ** z
    return (lon + 180) / 360 * n, (1 - _merc(lat) / math.pi) / 2 * n


def get_tile(src_name, z, x, y, charge=None):
    """-> PIL RGB image of one tile, or None if it is neither cached nor fetchable."""
    from PIL import Image
    src = SOURCES[src_name]
    path = _cfg["cache"] / src_name / str(z) / str(x) / f"{y}.{src['ext']}"
    def admitted(data):
        if charge is not None and not charge(len(data)):
            return None
        # Providers occasionally return PNG on a .jpg URL.
        for codec in (1, 2):
            size = raster.dimensions(codec, data, max_pixels=MAX_TILE_PIXELS)
            if size != (256, 256):
                continue
            if charge is not None and not charge(2 * MAX_TILE_PIXELS):
                return None
            try:
                with Image.open(io.BytesIO(data), formats=[raster.FORMATS[codec]]) as image:
                    if image.size != size or getattr(image, "n_frames", 1) != 1:
                        return None
                    return image.convert("RGB")
            except (OSError, ValueError):
                return None
        return None

    if path.exists():
        try:
            local = admitted(read_file(path, MAX_TILE_BYTES))
            if local is not None:
                return local
        except (OSError, ValueError):
            pass
    if not _cfg["online"]:
        return None
    wait = PAUSE_S - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    req = urllib.request.Request(src["url"].format(z=z, x=x, y=y), headers={"User-Agent": USER_AGENT})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = read_bounded(r, MAX_TILE_BYTES)
            im = admitted(data)
            if im is None:
                return None
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return im
        except (OSError, ValueError):
            time.sleep(1.5 * (attempt + 1))
        finally:
            _last[0] = time.time()
    return None


def choose_zoom(src, w_px, lon_span_deg, bounds=None):
    """zoom whose tile resolution is about the output resolution, capped at the source maximum and MAX_TILES."""
    z = round(math.log2(max(1e-9, 360 * w_px / (max(lon_span_deg, 1e-9) * 256))))
    z = max(0, min(src["maxz"], z))
    if bounds:
        la0, lo0, la1, lo1 = bounds
        while z > 0:
            x0, y0 = world_xy(la0, lo0, z)
            x1, y1 = world_xy(la1, lo1, z)
            n = (int(x1 // 256) - int(x0 // 256) + 1) * (int(y1 // 256) - int(y0 // 256) + 1)
            if n <= MAX_TILES:
                break
            z -= 1
    return z


def basemap_png(mv, dev_w, dev_h, charge=None):
    """Tiles resampled to the map view `mv` (x, y, w, h, la0, lo0, la1, lo1, proj 0 equirect or 1 mercator).

    Returns (png_bytes, source_name, zoom, tiles) or None when any needed tile is unavailable."""
    import numpy as np
    from PIL import Image
    x, y, w, h, la0, lo0, la1, lo1, proj = mv
    if proj not in (0, 1) or not all(math.isfinite(n) for n in (la0, lo0, la1, lo1)):
        return None
    if not (0 < dev_w <= 4096 and 0 < dev_h <= 4096 and dev_w * dev_h <= MAX_MAP_OUTPUT_PIXELS):
        return None
    if charge is not None and not charge(dev_w + dev_h):
        return None
    name, src = current()
    # device pixel centres -> lat/lon
    u = (np.arange(dev_w) + 0.5) / dev_w
    v = (np.arange(dev_h) + 0.5) / dev_h
    lon = lo0 + u * (lo1 - lo0)
    if proj == 1:
        m0, m1 = _merc(la0), _merc(la1)
        mm = m0 + v * (m1 - m0)
        lat = np.degrees(2 * np.arctan(np.exp(mm)) - np.pi / 2)
    else:
        lat = la0 + v * (la1 - la0)
    z = choose_zoom(src, dev_w, abs(lo1 - lo0), (max(la0, la1), min(lo0, lo1), min(la0, la1), max(lo0, lo1)))
    n = 256 * 2 ** z
    X = (lon + 180) / 360 * n
    Y = (1 - np.vectorize(_merc)(lat) / math.pi) / 2 * n
    tx0, tx1 = int(X.min() // 256), int(X.max() // 256)
    ty0, ty1 = int(Y.min() // 256), int(Y.max() // 256)
    columns, rows = tx1 - tx0 + 1, ty1 - ty0 + 1
    if not 0 < columns * rows <= MAX_TILES:
        return None
    # The mosaic, float conversion and output grids/colour planes allocate
    # separately. Charge their conservative work before each staging phase.
    mosaic = None
    count = 0
    for tx in range(tx0, tx1 + 1):
        for ty in range(ty0, ty1 + 1):
            address = (name, z, tx % (2 ** z), ty)
            t = get_tile(*address, charge=charge) if charge is not None else get_tile(*address)
            if t is None:
                return None
            if mosaic is None:
                if charge is not None and not charge(4 * columns * rows * MAX_TILE_PIXELS):
                    return None
                mosaic = Image.new("RGB", (columns * 256, rows * 256), (236, 236, 232))
            mosaic.paste(t, ((tx - tx0) * 256, (ty - ty0) * 256))
            count += 1
    if mosaic is None or (charge is not None and not charge(12 * dev_w * dev_h)):
        return None
    arr = np.asarray(mosaic, dtype=np.float32)
    fx = X - tx0 * 256 - 0.5
    fy = Y - ty0 * 256 - 0.5
    gx, gy = np.meshgrid(fx, fy)
    x0 = np.clip(np.floor(gx).astype(int), 0, arr.shape[1] - 2)
    y0 = np.clip(np.floor(gy).astype(int), 0, arr.shape[0] - 2)
    ax = np.clip(gx - x0, 0, 1)[..., None]
    ay = np.clip(gy - y0, 0, 1)[..., None]
    out = (arr[y0, x0] * (1 - ax) * (1 - ay) + arr[y0, x0 + 1] * ax * (1 - ay)
           + arr[y0 + 1, x0] * (1 - ax) * ay + arr[y0 + 1, x0 + 1] * ax * ay)
    buf = io.BytesIO()
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype("uint8")).save(buf, "PNG")
    return buf.getvalue(), name, z, count
