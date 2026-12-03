"""Receiver-side map layers (SPEC 15.10).

A stream never carries basemap geometry. `MLAYER` names a layer by id ("contours, 20 m interval") and
the receiver draws it from data it already holds, exactly like fonts, symbols and the Natural Earth
land of library 8. A receiver that lacks the layer, or lacks data for the map area, follows the
mismatch policy: render everything else, draw a lat/lon grid in its place and overlay a notice that
suggests installing the layer pack.

Layers in this reference receiver
  1 land       Natural Earth 1:110m land (library 8, built in)
  2 coast      the same polygons, outline only
  5 contours   from DEM tiles in layers/dem/*.npz (SRTM 1-arcsecond crops, built by tools/build_dem_crop.py)
  3 water, 4 roads, 6 hillshade, 7 relief, 8 buildings, 9 places are defined ids; this receiver has no data
  for them, so they take the mismatch path (a grid and a notice).
"""
from __future__ import annotations

import glob
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEM_DIR = ROOT / "layers" / "dem"
_TILES: list | None = None


class DemTile:
    def __init__(self, z, lat_n, lon_w, step, source=""):
        self.z, self.lat_n, self.lon_w, self.step, self.source = z, float(lat_n), float(lon_w), float(step), source
        self.rows, self.cols = z.shape
        self.lat_s = self.lat_n - (self.rows - 1) * self.step
        self.lon_e = self.lon_w + (self.cols - 1) * self.step

    def covers(self, lat_lo, lat_hi, lon_lo, lon_hi, frac=0.6):
        """does the tile cover at least `frac` of the requested box?"""
        la = max(0.0, min(lat_hi, self.lat_n) - max(lat_lo, self.lat_s))
        lo = max(0.0, min(lon_hi, self.lon_e) - max(lon_lo, self.lon_w))
        want = max(1e-9, (lat_hi - lat_lo) * (lon_hi - lon_lo))
        return la * lo / want >= frac

    def window(self, lat_lo, lat_hi, lon_lo, lon_hi):
        r0 = max(0, int(math.floor((self.lat_n - lat_hi) / self.step)))
        r1 = min(self.rows - 1, int(math.ceil((self.lat_n - lat_lo) / self.step)))
        c0 = max(0, int(math.floor((lon_lo - self.lon_w) / self.step)))
        c1 = min(self.cols - 1, int(math.ceil((lon_hi - self.lon_w) / self.step)))
        lat = self.lat_n - np.arange(r0, r1 + 1) * self.step
        lon = self.lon_w + np.arange(c0, c1 + 1) * self.step
        return lon, lat, self.z[r0:r1 + 1, c0:c1 + 1].astype(float)


def dem_tiles():
    global _TILES
    if _TILES is None:
        _TILES = []
        for f in sorted(glob.glob(str(DEM_DIR / "*.npz"))):
            d = np.load(f, allow_pickle=False)
            _TILES.append(DemTile(d["z"], d["lat_n"], d["lon_w"], d["step"], str(d["source"])))
    return _TILES


def find_dem(bounds):
    la_lo, la_hi, lo_lo, lo_hi = bounds
    for t in dem_tiles():
        if t.covers(la_lo, la_hi, lo_lo, lo_hi):
            return t
    return None


def contour_lines(bounds, interval_m, tile=None):
    """-> [(level_m, [ [(lat, lon), ...], ... ])] for every contour level that crosses the box"""
    from contourpy import contour_generator
    tile = tile or find_dem(bounds)
    if tile is None:
        return []
    lon, lat, z = tile.window(*bounds)
    if z.shape[0] < 2 or z.shape[1] < 2:
        return []
    z = _smooth(z)
    gen = contour_generator(lon, lat, z)
    lo, hi = float(z.min()), float(z.max())
    out = []
    k = math.ceil(lo / interval_m)
    while k * interval_m <= hi:
        level = k * interval_m
        lines = [[(float(y), float(x)) for x, y in ln] for ln in gen.lines(level)]
        if lines:
            out.append((level, lines))
        k += 1
    return out


def _smooth(z):
    """3x3 binomial smoothing: removes the one-pixel SRTM speckle so contours are not ragged"""
    p = np.pad(z, 1, mode="edge")
    return (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:] + 2 * p[1:-1, :-2] + 4 * z + 2 * p[1:-1, 2:]
            + p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) / 16.0


# layer id -> (name, provider key or None, what the receiver draws it from)
INFO = {
    1: ("land", "land", "library 8 (Natural Earth 110m)"),
    2: ("coast", "coast", "library 8 outline"),
    3: ("water", None, "no data installed"),
    4: ("roads", None, "no data installed"),
    5: ("contours", "contours", "DEM tiles (layers/dem)"),
    6: ("hillshade", None, "no data installed"),
    7: ("relief", None, "no data installed"),
    8: ("buildings", None, "no data installed"),
    9: ("places", None, "no data installed"),
    11: ("us-reference", "us-reference", "U.S. Census boundaries and Gazetteer places"),
}


def available(layer, bounds, proj=1):
    """-> (ok, reason) for this receiver"""
    name, prov, _src = INFO.get(layer, (f"#{layer}", None, ""))
    if prov == "us-reference":
        return (True, "") if proj in (0, 1) else (False, "requires a rectangular map")
    if prov in ("land", "coast"):
        return True, ""
    if prov == "contours":
        if proj == 2:
            return False, "no elevation data for a whole-globe view"
        if find_dem(bounds) is None:
            return False, "no DEM tile covers this area"
        return True, ""
    return False, "no data installed"
