"""GPX / KML / GeoJSON -> SCRIBE map importer (existing V1 primitives only).

Parses GPX 1.1, KML 2.2 and GeoJSON with the Python standard library only
(xml.etree.ElementTree, json) and maps every feature onto existing SCRIBE map
primitives:

* waypoint    -> WPT record drawn by MWPT (marker + short label)
* track/route -> GTRACK / ROUTE polyline (Douglas-Peucker simplified)
* polygon     -> AREA outline (outer ring + holes)

No new opcodes, no wire-format changes. Features that cannot be represented
are skipped and reported in ``GeoImport.skipped``; the CLI prints a warning
summary.

Usage
-----
    scribe geo2sbrd in.(gpx|kml|geojson) out.sbrd [--tolerance-m N] [--png out.png]

``parse(src, fmt=None) -> GeoImport`` is the library entry point (src may be a
file path or raw text); ``to_doc(imp, tolerance_m=...) -> Builder`` builds the
card (call ``.build()`` to get the Doc), and ``render_preview(raw_bytes, path)``
writes a PNG preview of an encoded card.

Scope notes
-----------
* Auto-fit: view bounds are computed from all feature coordinates with a small
  margin (6% of span per side, floor ~550 m); the canvas is sized to the
  Mercator aspect ratio so shapes are not distorted.
* Simplification: tracks and routes are simplified with maps.simplify_dp at
  ``tolerance_m`` metres (default 8). Worst-case deviation stays under ~10 m
  including standard-precision quantization (~0.79 m, see quant_bound_m).
* Labels: names are truncated so the full label fits inside the map frame at
  MWPT label size (V1 has no fixed character limit; long labels would be
  clipped by the renderer anyway). GPX comments/descriptions and KML
  <description> text are dropped by design - no notes on the card.
* Route/track points are stored inline (position only); elevation and time are
  carried when present. A KML LineString in a folder named "Tracks" becomes a
  GTRACK, any other line a ROUTE (same convention as kml_import).
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from . import maps, mapsyms
from .builder import Builder
from .maps import MapBuilder

DEFAULT_TOL_M = 8.0    # DP tolerance: deviation <= tol + ~0.79 m quantization < 10 m
LABEL_SIZE = 10        # MWPT label text size (px), used for truncation measurement
OFF = 8                # map frame margin inside the canvas (px)
MARGIN_FRAC = 0.06     # auto-fit margin as a fraction of the span, per side
MIN_MARGIN_DEG = 0.005 # ~550 m floor so single points don't zoom to street level


@dataclass
class GeoFeature:
    """One imported feature in float degrees (lat first)."""
    kind: str                       # "wpt" | "route" | "track" | "area"
    name: str = ""
    lat: float | None = None        # wpt only
    lon: float | None = None        # wpt only
    ele: float | None = None        # wpt only (m)
    time: int | None = None         # wpt only (unix s)
    sym: str = ""                   # wpt only (GPX <sym> name, if any)
    pts: list = field(default_factory=list)   # route: [(lat, lon)]
    segs: list = field(default_factory=list)  # track: [[(lat, lon, ele|None, time|None), ...], ...]
    rings: list = field(default_factory=list) # area: [[(lat, lon), ...], ...] (first outer, rest holes)


@dataclass
class GeoImport:
    fmt: str                        # "gpx" | "kml" | "geojson"
    features: list                  # [GeoFeature]
    skipped: list                   # [str] one line per feature that could not be represented
    bounds: tuple                   # auto-fitted (la0, lo0, la1, lo1) with margin


def quant_bound_m(precision=1e-5):
    """Worst-case coordinate error in metres from quantizing to `precision` degrees (equator)."""
    half = 0.5 * precision * 111319.49
    return math.hypot(half, half)   # ~0.787 m at standard precision


def _num(x, what):
    try:
        v = float(str(x).strip())
    except (TypeError, ValueError):
        raise ValueError(f"{what}: not a number: {x!r}") from None
    if not math.isfinite(v):
        raise ValueError(f"{what}: not finite: {x!r}")
    return v


# ------------------------------------------------------------------ GPX

def _xml(fn, text):
    """Run an XML parser, normalizing ElementTree/attribute errors to ValueError (clean CLI failures)."""
    import xml.etree.ElementTree as ET
    try:
        return fn(text)
    except (ET.ParseError, TypeError, KeyError) as e:
        raise ValueError(f"malformed input: {e}") from None


def parse_gpx(text):
    """GPX 1.0/1.1 text -> (features, skipped). Raises ValueError on malformed input."""
    feats, skipped = [], []
    g = _xml(maps.gpx_parse, text)   # raises ValueError with context on bad XML / coordinates
    for w in g["waypoints"]:
        feats.append(GeoFeature(
            kind="wpt", name=w.get("name") or "", lat=w["lat"], lon=w["lon"],
            ele=w.get("ele"), time=int(round(w["time"])) if w.get("time") else None,
            sym=w.get("sym") or ""))
    for r in g["routes"]:
        pts = [(p["lat"], p["lon"]) for p in r["pts"]]
        if len(pts) < 2:
            skipped.append(f"GPX route '{r['name'] or '#'}': fewer than 2 points")
            continue
        feats.append(GeoFeature(kind="route", name=r.get("name") or "", pts=pts))
    for t in g["tracks"]:
        segs = []
        for i, seg in enumerate(t["segs"]):          # seg: [(lat, lon, ele|None, time|None), ...] tuples
            s = [(p[0], p[1], p[2], int(round(p[3])) if p[3] else None) for p in seg]
            if len(s) < 2:
                skipped.append(f"GPX track '{t['name'] or '#'}' segment {i + 1}: fewer than 2 points")
                continue
            segs.append(s)
        if not segs:
            skipped.append(f"GPX track '{t['name'] or '#'}': no usable segments")
            continue
        feats.append(GeoFeature(kind="track", name=t.get("name") or "", segs=segs))
    return feats, skipped


# ------------------------------------------------------------------ KML

_KML_GEOMS = ("Point", "LineString", "Polygon", "MultiGeometry")


def _kml_children(el, tag):
    return [c for c in el if isinstance(c.tag, str) and maps._local(c.tag) == tag]


def parse_kml(text):
    """KML 2.2 text -> (features, skipped). Raises ValueError on malformed input."""
    feats, skipped = [], []
    root = _xml(maps._xml_root, text)   # refuses DOCTYPE/ENTITY bombs; raises on bad XML
    doc = maps._child(root, "Document")
    if doc is None:
        doc = root

    def coords_of(el, ctx):
        raw = maps._text(el, "coordinates") or ""
        out = []
        for tok in raw.split():
            parts = tok.split(",")
            if len(parts) < 2:
                raise ValueError(f"KML {ctx}: bad coordinate token {tok!r}")
            lo = _num(parts[0], f"{ctx} lon")
            la = _num(parts[1], f"{ctx} lat")
            alt = _num(parts[2], f"{ctx} altitude") if len(parts) > 2 else None
            out.append((la, lo, alt))
        return out

    def geom_of(geom_el, label, folder):
        tag = maps._local(geom_el.tag)
        if tag == "Point":
            c = coords_of(geom_el, f"point '{label}'")
            if not c:
                skipped.append(f"KML point '{label}': no coordinates")
                return
            la, lo, alt = c[0]
            feats.append(GeoFeature(kind="wpt", name=label, lat=la, lon=lo, ele=alt))
        elif tag == "LineString":
            pts = coords_of(geom_el, f"linestring '{label}'")
            if len(pts) < 2:
                skipped.append(f"KML linestring '{label}': fewer than 2 points")
                return
            kind = "track" if folder == "Tracks" else "route"   # kml_import convention
            if kind == "track":
                feats.append(GeoFeature(kind="track", name=label,
                                        segs=[[(la, lo, alt, None) for la, lo, alt in pts]]))
            else:
                feats.append(GeoFeature(kind="route", name=label,
                                        pts=[(la, lo) for la, lo, _ in pts]))
        elif tag == "Polygon":
            ring_els = []
            outer = maps._child(geom_el, "outerBoundaryIs")
            if outer is not None:
                ring_els.append(outer)
            ring_els += _kml_children(geom_el, "innerBoundaryIs")
            rings, dropped = [], 0
            for re_ in ring_els:
                lin = maps._child(re_, "LinearRing")
                pts = coords_of(lin, f"polygon '{label}'") if lin is not None else []
                if len(pts) < 3:
                    dropped += 1
                    continue
                rings.append([(la, lo) for la, lo, _ in pts])
            if not ring_els or not rings:
                skipped.append(f"KML polygon '{label}': no usable ring ({dropped} too small)")
                return
            if dropped:
                skipped.append(f"KML polygon '{label}': {dropped} ring(s) with fewer than 3 points dropped")
            feats.append(GeoFeature(kind="area", name=label, rings=rings))
        elif tag == "MultiGeometry":
            subs = [c for c in geom_el if isinstance(c.tag, str) and maps._local(c.tag) in _KML_GEOMS]
            if not subs:
                skipped.append(f"KML multigeometry '{label}': no usable parts")
                return
            for sub in subs:
                geom_of(sub, label, folder)

    def placemark(pm, idx, folder):
        nm = (maps._text(pm, "name") or "").strip()
        label = nm or f"{folder or 'KML'} placemark {idx + 1}"
        g = next((c for c in pm if isinstance(c.tag, str) and maps._local(c.tag) in _KML_GEOMS), None)
        if g is None:
            skipped.append(f"KML placemark '{label}': no geometry")
            return
        geom_of(g, label, folder)

    def walk(el, folder):
        idx = 0
        for pm in _kml_children(el, "Placemark"):
            placemark(pm, idx, folder)
            idx += 1
        for fo in _kml_children(el, "Folder"):
            nm = (maps._text(fo, "name") or "").strip() or folder
            walk(fo, nm)

    walk(doc, "")
    return feats, skipped


# ------------------------------------------------------------------ GeoJSON

_GJ_GEOM_TYPES = {"Point", "MultiPoint", "LineString", "MultiLineString",
                  "Polygon", "MultiPolygon", "GeometryCollection"}


def parse_geojson(text):
    """GeoJSON text -> (features, skipped). Raises ValueError on malformed input."""
    feats, skipped = [], []
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"GeoJSON is not valid JSON: {e}") from None

    def pos(p, ctx):
        if not isinstance(p, (list, tuple)) or len(p) < 2:
            raise ValueError(f"{ctx}: coordinate must be [lon, lat]")
        lo = _num(p[0], f"{ctx} lon")
        la = _num(p[1], f"{ctx} lat")
        return la, lo              # extra z values are ignored

    def geom(g, label):
        if not isinstance(g, dict) or "type" not in g:
            raise ValueError(f"{label}: GeoJSON geometry object missing 'type'")
        t = g["type"]
        ctx = f"geometry '{label}'"
        if t == "Point":
            la, lo = pos(g.get("coordinates"), ctx)
            feats.append(GeoFeature(kind="wpt", name=label, lat=la, lon=lo))
        elif t == "MultiPoint":
            for i, p in enumerate(g.get("coordinates") or []):
                la, lo = pos(p, f"{ctx} point {i + 1}")
                feats.append(GeoFeature(kind="wpt", name=label, lat=la, lon=lo))
        elif t == "LineString":
            pts = [pos(c, ctx) for c in g.get("coordinates") or []]
            if len(pts) < 2:
                skipped.append(f"GeoJSON linestring '{label}': fewer than 2 points")
                return
            feats.append(GeoFeature(kind="route", name=label, pts=pts))
        elif t == "MultiLineString":
            for i, line in enumerate(g.get("coordinates") or []):
                pts = [pos(c, f"{ctx} line {i + 1}") for c in line]
                if len(pts) < 2:
                    skipped.append(f"GeoJSON multilinestring '{label}' part {i + 1}: fewer than 2 points")
                    continue
                feats.append(GeoFeature(kind="route", name=label, pts=pts))
        elif t == "Polygon":
            rings, dropped = [], 0
            for i, ring in enumerate(g.get("coordinates") or []):
                pts = [pos(c, f"{ctx} ring {i + 1}") for c in ring]
                if len(pts) < 3:
                    dropped += 1
                    continue
                rings.append(pts)
            if not g.get("coordinates") or not rings:
                skipped.append(f"GeoJSON polygon '{label}': no usable ring ({dropped} too small)")
                return
            if dropped:
                skipped.append(f"GeoJSON polygon '{label}': {dropped} ring(s) with fewer than 3 points dropped")
            feats.append(GeoFeature(kind="area", name=label, rings=rings))
        elif t == "MultiPolygon":
            for i, poly in enumerate(g.get("coordinates") or []):
                rings, dropped = [], 0
                for j, ring in enumerate(poly):
                    pts = [pos(c, f"{ctx} polygon {i + 1} ring {j + 1}") for c in ring]
                    if len(pts) < 3:
                        dropped += 1
                        continue
                    rings.append(pts)
                if not poly or not rings:
                    skipped.append(f"GeoJSON multipolygon '{label}' part {i + 1}: no usable ring ({dropped} too small)")
                    continue
                if dropped:
                    skipped.append(f"GeoJSON multipolygon '{label}' part {i + 1}: {dropped} ring(s) with fewer than 3 points dropped")
                feats.append(GeoFeature(kind="area", name=label, rings=rings))
        elif t == "GeometryCollection":
            for sub in g.get("geometries") or []:
                geom(sub, label)
        else:
            skipped.append(f"GeoJSON geometry '{label}': unsupported type {t!r}")

    def feature(f, ctx="feature"):
        if not isinstance(f, dict) or f.get("type") != "Feature":
            raise ValueError(f"{ctx}: GeoJSON object is not a Feature")
        props = f.get("properties")
        label = ""
        if isinstance(props, dict) and isinstance(props.get("name"), str):
            label = props["name"].strip()
        g = f.get("geometry")
        if g is None:
            skipped.append(f"GeoJSON feature '{label or ctx}': no geometry")
            return
        geom(g, label)

    if not isinstance(data, dict):
        raise ValueError("GeoJSON: expected a JSON object (FeatureCollection, Feature or geometry)")
    t = data.get("type")
    if t == "FeatureCollection":
        fs = data.get("features")
        if not isinstance(fs, list):
            raise ValueError("GeoJSON FeatureCollection missing 'features' array")
        for i, f in enumerate(fs):
            feature(f, f"feature {i + 1}")
    elif t == "Feature":
        feature(data)
    elif t in _GJ_GEOM_TYPES:
        geom(data, "")
    else:
        raise ValueError(f"GeoJSON: unsupported top-level type {t!r}")
    return feats, skipped


# ------------------------------------------------------------------ entry points

def detect_format(text, hint=""):
    """'gpx' | 'kml' | 'geojson', by file extension first, then content sniffing."""
    h = hint.lower()
    if h.endswith(".gpx"):
        return "gpx"
    if h.endswith(".kml"):
        return "kml"
    if h.endswith((".geojson", ".json")):
        return "geojson"
    t = text.lstrip().lower()
    if not t:
        raise ValueError("empty input")
    if t.startswith("<"):
        head = t[:4096]
        if "<gpx" in head:
            return "gpx"
        if "<kml" in head:
            return "kml"
        raise ValueError("unrecognized XML format (expected GPX or KML)")
    if t.startswith("{") or t.startswith("["):
        return "geojson"
    raise ValueError("unrecognized input format (expected .gpx/.kml/.geojson)")


def parse(src, fmt=None):
    """Parse a GPX/KML/GeoJSON file path or raw text -> GeoImport (features + auto-fit bounds).

    Raises ValueError with a clear message on malformed input or when nothing is mappable.
    """
    if isinstance(src, Path) or (isinstance(src, str) and not src.lstrip()[:1] in ("<", "{")):
        p = Path(str(src))
        if not p.is_file():
            raise ValueError(f"no such file: {p}")
        text = p.read_text(encoding="utf-8")
        name = p.name
    else:
        text, name = src, ""
    fmt = fmt or detect_format(text, hint=name)
    if fmt == "gpx":
        feats, skipped = parse_gpx(text)
    elif fmt == "kml":
        feats, skipped = parse_kml(text)
    else:
        feats, skipped = parse_geojson(text)
    return GeoImport(fmt=fmt, features=feats, skipped=skipped, bounds=_bounds_of(feats))


def _all_points(feats):
    for f in feats:
        if f.kind == "wpt":
            yield f.lat, f.lon
        elif f.kind == "route":
            yield from f.pts
        elif f.kind == "track":
            for seg in f.segs:
                for p in seg:
                    yield p[0], p[1]
        elif f.kind == "area":
            for ring in f.rings:
                yield from ring


def _bounds_of(feats):
    """(la0, lo0, la1, lo1) covering all features with a small margin (Mercator-safe)."""
    lats = [p[0] for p in _all_points(feats)]
    lons = [p[1] for p in _all_points(feats)]
    if not lats:
        raise ValueError("no mappable features found")
    la0, la1 = min(lats), max(lats)
    lo0, lo1 = min(lons), max(lons)
    ma = max(MIN_MARGIN_DEG, MARGIN_FRAC * (la1 - la0))
    mo = max(MIN_MARGIN_DEG, MARGIN_FRAC * (lo1 - lo0))
    return (max(-85.0, la0 - ma), min(lo0 - mo, 179.999), min(85.0, la1 + ma), max(lo1 + mo, -179.999))


def _merc_y(lat):
    return math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def _canvas_for(bnds, target_w=1200, min_h=360, max_h=1920):
    """Canvas (w, h) matching the Mercator aspect ratio of the fitted bounds."""
    la0, lo0, la1, lo1 = bnds
    dy = _merc_y(la1) - _merc_y(la0)
    dx = math.radians(lo1 - lo0)
    if dy <= 0 or dx <= 0:
        raise ValueError("degenerate map bounds")
    ratio = dy / dx                      # h / w in projected units
    w, h = target_w, round(target_w * ratio)
    if not (min_h <= h <= max_h):
        h = min(max(h, min_h), max_h)
        w = round(h / ratio)
    return w, h


def _truncate_label(s, max_px, size=LABEL_SIZE):
    """Shorten s (with '...') so its Hershey width at `size` px fits in max_px."""
    from . import mapdraw             # lazy: keeps parse-only use light on render deps
    if not s or mapdraw.text_width(s, size) <= max_px:
        return s
    t = s.rstrip()
    while len(t) > 1 and mapdraw.text_width(t + "...", size) > max_px:
        t = t[:-1]
    return (t + "...") if t != s else s


# ------------------------------------------------------------------ card building

AREA_FILL, AREA_STROKE = "#d9e5f1", "#3a6ea5"
TRACK_STROKE = "#4a4a4a"
ROUTE_STROKE = "#0b5fd1"


def to_doc(imp, tolerance_m=DEFAULT_TOL_M):
    """Build the map card for a GeoImport -> Builder (call .build() for the Doc).

    Records: WPT / ROUTE / GTRACK / AREA. One MAPVIEW auto-fitted to imp.bounds,
    then draw ops in layer order (areas, tracks, routes, waypoints on top).
    """
    la0, lo0, la1, lo1 = imp.bounds
    w, h = _canvas_for(imp.bounds)
    b = Builder(w, h, bg=2)
    m = MapBuilder(b)
    max_label_px = (w - 2 * OFF) - 10   # MWPT labels must fit inside the map frame

    area_ids, track_ids, route_ids = [], [], []
    n_wpt = 0
    for f in imp.features:
        if f.kind == "wpt":
            sym = mapsyms.sym_from_gpx(f.sym) if f.sym else "pin"
            m.waypoint(f.lat, f.lon, name=_truncate_label(f.name, max_label_px),
                       sym=sym, ele_m=f.ele, time=f.time)
            n_wpt += 1
        elif f.kind == "route":
            pts = [(p[0], p[1]) for p in f.pts]
            if tolerance_m > 0:
                pts = maps.simplify_dp(pts, tolerance_m)
            route_ids.append(m.route(pts, name=_truncate_label(f.name, max_label_px)))
        elif f.kind == "track":
            segs = [maps.simplify_dp(seg, tolerance_m) if tolerance_m > 0 else list(seg)
                    for seg in f.segs]
            track_ids.append(m.track(segs, name=_truncate_label(f.name, max_label_px), simplify_m=None))
        elif f.kind == "area":
            area_ids.append(m.area(f.rings, name=f.name))

    m.view(OFF, OFF, w - 2 * OFF, h - 2 * OFF, bounds=(la0, lo0, la1, lo1),
           proj="mercator", basemap="none")
    m.opt(avoid_collisions=True, units="km", coord="DD")

    for aid in area_ids:
        b.style(fill=AREA_FILL, stroke=AREA_STROKE, width=2)
        m.draw_area(aid, name=False)
    for tid in track_ids:
        b.style(stroke=TRACK_STROKE, width=3)
        m.draw_track(tid, ends=False)
    for rid in route_ids:
        b.style(stroke=ROUTE_STROKE, width=4)
        m.draw_route(rid, dist=False, brg=False, arrows=False, total=False, numbers=False)
    if n_wpt:
        b.style(size=LABEL_SIZE, tcolor=1)
        m.draw_waypoints(0, name=True, size=20)
    return b


def render_preview(raw_bytes, path):
    """Decode an encoded card (file or stream form) and write a PNG preview."""
    from . import format as F
    from . import render
    doc = F.decode(bytes(raw_bytes))
    render.render_png(doc, str(path))
