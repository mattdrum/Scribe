# Maps

Part of the [[Home|SCRIBE 1.0 draft]]. [[Records]] [[Libraries]] [[Samples-Gallery]]

## 15. Maps: waypoints, routes, tracks, areas and map tools

Everything here is *additive* (`scribe/maps.py`, `mapdraw.py`, `mapsyms.py`). Data lives in
**records** (r chunk, ancillary, like §12). Drawing lives in **map ops** in the D chunk, which refer to
the records by id and to the nearest preceding MAPVIEW. The receiver computes everything that can be
computed (leg distances and bearings, areas, ring radii, scale bar, grid lines, coordinate text), so
none of it is transmitted.

**Wire form.** Every op in this section is `code  u len  body[len]`. A decoder that does not know an
op, or cannot parse its body, skips it by `len` and goes on (the same rule as §3.1 for newer cores).
Drawing ops need capability `geo` (64). Records need nothing. Opcodes AB-AE and B0-BF are allocated here.

Default units (no precision byte): lat/lon `s` 1e-5° (≈1.1 m), elevation decimetres, time seconds, datum WGS84;
§15.8 lets any record choose finer units. In the stream, time is a signed
varint of seconds since 2025-01-01T00:00:00Z; the IR and GPX use Unix time. Distances carry a unit code:
0 km, 1 mile (1.609344 km), 2 nautical mile (1.852 km). **All geodesy is ellipsoidal** (Karney's algorithms on the
datum's ellipsoid, WGS84 by default, §15.7); a sphere is an explicit option, never the default.

### 15.1 Records

| op | fields | notes |
|---|---|---|
| AB WPT | u id, b flags, s lat, s lon, [s ele], [s time], u sym, str name, [str comment] | flags: b0 elevation, b1 time, b2 comment. `sym` is an index into library 10 (id = 512 + sym) |
| AC ROUTE | u id, str name, b flags, u n, n × item | item: `u (id<<1)|1` = waypoint reference, or `u 0, s dlat, s dlon` = inline point (delta from the previous inline point) |
| AD GTRACK | u id, str name, b flags, [u dt], u nseg, nseg × segment | flags: b0 elevation, b1 time, b2 *regular* (set by the encoder when all dt are equal; one `dt` follows and per-point time is dropped). Segment: `u n`, the first point absolute (`s lat, s lon, [s ele], [s t]`), then the delta series lat, lon, [ele], [dt]; each series in blocks of ≤32 deltas, 4-bit packed when every delta is in -8..7, else varints |
| AE AREA | u id, str name, b flags, u nrings, rings | a ring is `u n`, first vertex absolute, then delta series lat, lon. Several rings = outer ring + holes (even-odd fill) |

The recorded-track encoding costs about 3 bytes per fix for a noisy 10 s walking track (1 662 B for
540 fixes, 1 197 B after the per-chunk zstd of `--robust`), against 97 B per fix for GPX text. *Simplification*
is a sender-side option: Douglas-Peucker in a local plane with a tolerance in metres (the receiver cannot undo it,
so the tolerance is the stated worst-case error). `elev_res_m` rounds elevation to a coarser step.

### 15.2 Projections (MAPVIEW `proj`)

0 equirectangular; **1 Web Mercator** (default; y = ln tan(π/4 + φ/2), the same math as OSM tiles, clamped at ±85.05°);
**2 azimuthal equidistant** centred on `(lat0, lon0)`. For proj 2, `lat1` is the *radius in degrees of arc* (1e-5°; 180° = whole
globe), `lon1` is 0, the frame is a circle inscribed in the w×h box, and distances and bearings measured from the centre are true:
`x = R·c·sin(az)`, `y = R·c·cos(az)` (c = angular distance, az = azimuth). Great circles through the centre are straight
lines; the scale bar is exact only along radii. Basemap 2 (land) is drawn clipped to the circle; with basemap 0 the circle is
filled paper-white. Map furniture (scale bar, north arrow, legend) is not clipped to the circle.

### 15.3 Drawing ops

State is the usual one (fill, stroke, width, dash, text size/colour). `MOPT` (B0: `b flags, b units, b coordfmt`) sets
options for the map frame: flag b0 collision avoidance, b1 no label halo, b7 extension byte follows (§15.7-15.9); default units (0 km, 1 mi, 2 nm); default
coordinate display (0 DD, 1 DDM, 2 DMS, 3 UTM, 4 MGRS, 5 Maidenhead).

| op | fields | draws |
|---|---|---|
| B1 MWPT | u id (0 = all), b flags, u size | waypoint symbols (size in px, pin tip on the position) with labels. flags: b0 name, b1 elevation, b2 comment, b3 time, b4 coordinates |
| B2 MROUTE | u id, b flags | polyline through the route; per-leg labels computed at the receiver. b0 leg distance, b1 leg bearing, b2 arrows, b3 total, b4 leg numbers, b5 geodesic legs |
| B3 MTRACK | u id, b flags | recorded track. b0 start/end markers, b1 elevation-ramp colour (blue→green→yellow→red between track min and max), b2 stats label (distance, ascent, duration), b3 time ticks |
| B4 MAREA | u id, b flags, u rows, u cols | polygon in the current FILL (solid, hatch, pattern) and STROKE. b0 name, b1 area, b2 perimeter. rows×cols > 0 draws a search-sector grid over the bounding box, clipped to the polygon, cells labelled A1, B1, … |
| B5 MRINGS | s lat, s lon, u step, u count, b unit, b flags | `count` circles on the ground (not on the screen) at `k·step/10` units. flags b0 labels |
| B6 MLINE | s lat1, s lon1, s lat2, s lon2, b flags, str label, [prec] | flags b0-1 mode (0 straight on the map, 1 great circle, 2 rhumb), b2 distance, b3 bearing (initial), b4 arrow, b5 label at the midpoint, b6 label the bearing *magnetic* (§15.11), b7 precision byte follows |
| B7 MRAY | s lat, s lon, u bearing (1/10°), u length (0 = to the frame edge), b unit, b flags, str label, [prec] | bearing line; b0 great circle (else rhumb), b2 bearing label, b4 arrow, b6 the bearing is *magnetic*: the receiver converts it to true with the declination (§15.11), b7 precision byte follows |
| B8 MGRID | b kind, u step, b flags | kind 0 lat/lon, step in 1/100° (0 = automatic); kind 1 Maidenhead, step 1 field, 2 square, 3 subsquare. flags b0 labels, b1 dashed, b2 *labels only* (no lines; send it last so the labels sit on top and avoid the drawn features) |
| B9 MSCALE | b corner, b flags | scale bar in the MOPT units with a "nice" length (1/2/5×10ⁿ), about 22% of the frame width |
| BA MNORTH | b corner, u size | north arrow. Points up on projections 0 and 1; on projection 2 it is rotated to the local meridian at the arrow's position, because north is not "up" away from the centre |
| BB MLEGEND | b corner, u n, n × (b kind, u arg, str text) | legend box. kind 0 line, 1 area, 2 dot, 3 library-10 symbol, 4 dashed line; `arg` is a paint (palette slot + 1) or a symbol index |
| BC MCOORD | s lat, s lon, b fmt, b flags, str label | position as text in the chosen format (255 = MOPT default); b0 draws a cross |
| BD MTEXT | s lat, s lon, b flags, str text | a label at a position; b0 dot |
| BE MDECL | b corner, u size, b flags, [u days] | declination diagram (§15.11). flags b0 diagram, b1 map date follows, b2 print the annual change |
| BF MLAYER | b layer, b flags, u param, [area] | receiver-side basemap layer reference (§15.10). Layer 10 `emops` uses `param` as a US state FIPS code. |

Basemap 2 is the bundled Natural Earth set (public domain). The receiver picks 1:110m, 1:50m or 1:10m from the frame's span. Coastlines, borders, lakes, rivers and populated places are drawn from that file. The card does not carry the coordinates.

Layer 10 asks for an optional state pack. Tennessee (FIPS 47) is the sample: Census TIGER/Line 2023 primary roads, towns, hospitals, fire stations and shelters, public domain, downloaded through the dictionary update and not shipped inside the app. Without the pack the map stays on Natural Earth and a notice says so.

Corner codes: 0 bottom-left, 1 bottom-right, 2 top-left, 3 top-right. All furniture is inset 18 px.
Coordinate display formats: DD `36.19170°N 82.70000°W`; DDM `36°11.502'N 082°42.000'W`; DMS `36°11'30.1"N 082°42'00.0"W`; UTM `17S 347148E 4006550N`; MGRS `18S UJ 23394 07395`
(1 m, truncated); Maidenhead 6 characters.

**Label collision avoidance** (`MOPT` b0) is a *rendering* rule. Labels are placed in order of drawing, trying the positions
E, NE, SE, N, S, W, NW, SW round the anchor. The first position that overlaps nothing already placed (symbols,
earlier labels, furniture) and fits inside the frame wins; if none is free the least-overlapping one is used. Receivers may do better, but
must not move a label further than a few label heights from its anchor. Without b0 labels go east of the anchor.

### 15.4 Symbol library 10 (map symbols v1)

49 symbols in a ±16 box, pin tip or centre at the origin, ids 512–560. The library's allocated range is 512–639. Names and the codes below are the *registry*; the
drawing is part of the library data. It covers the commonly used APRS primary-table symbols (`/` dot, `-` house, `>` car,
`k` truck, `b` bike, `s` boat, `'` aircraft, `X` helicopter, `h` hospital, `P` police, `K` school, `;` tent, `c` command post,
`o` EOC, `r` antenna, `#` digipeater, `n` repeater, `O` balloon, `_` weather, `[` person, `a` ambulance, `f` fire truck, `H` hotel,
`A` aid station, `E` eyeball, `G` grid, `V` ATV, `` ` `` dish, `y` yagi, `w` water, `z` shelter, `:` fire, `+` red cross, `\` triangle, `.` x-mark)
plus general waypoint shapes (pin, flags, square, diamond, star, summit, trailhead, parking, danger, fuel, food, restroom, camera).
The index in a WPT record is the position in the registry. Each symbol also has a GPX `<sym>` name (Garmin-style, e.g.
`Campground`, `First Aid`, `Flag, Blue`), used on export and import. On import the GPX name wins over the APRS code (so `X` is the Garmin
x-mark); unknown strings become the pin. APRS secondary-table symbols are not included.

### 15.5 GPX and KML

`maps.gpx_export` and `gpx_import` convert waypoints, routes and tracks. Waypoint name, comment, elevation, time and symbol,
route points (a route point equal to a named waypoint becomes a reference on import), track segments with elevation and time. Not carried:
GPX extensions, `desc`, links, waypoint sorting. The pair is a fixed point: records → GPX → records is the identity, and
GPX text exported by this tool re-exports byte-identically. Tracks from third-party files can be simplified on import
(`simplify_m`). `kml_export` and `kml_import` handle the subset Placemark Point / LineString / Polygon (no time or symbols). The XML parser
refuses DTDs and external entities.

### 15.6 Conformance for maps

A receiver that implements the `geo` capability must render all ops of §15.3 using §15.2, and compute distance, bearing, great-circle
interpolation, rhumb lines and polygon area on the ellipsoid of §15.7 to at least the accuracy stated there, and UTM (Krüger series). It need not
match another receiver's label *placement* pixel for pixel. It must still show every label's text, which is fully determined by the data.
A receiver without `geo` skips the drawing ops by length and still files the records. A receiver that lacks a *layer* or *data*
(§15.10) never rejects the picture: it follows the mismatch policy of §3.1 (render the rest, draw the grid, overlay a notice).

### 15.7 Geodesy

Distance, azimuth, great-circle points, range-ring radii, polygon area and perimeter use **geodesics on the reference ellipsoid**
(Karney 2013, "Algorithms for geodesics"; the reference implementation uses `geographiclib`, accurate to about 15 nm). MOPT extension b0 selects the
model: **0 ellipsoid** (default) or 1 sphere of radius 6371.0088 km (up to 0.5% off, kept for comparing with older tools). An MRAY or MLINE
of mode 1 is a true geodesic; mode 2 is a rhumb line, which on the ellipsoid is computed from the isometric latitude and the meridian
arc (not a spherical approximation). The azimuthal equidistant projection of §15.2 is the exact ellipsoidal one: `x = s·sin α`,
`y = s·cos α` with `s` and `α` the geodesic distance and azimuth from the centre. Areas are geodesic polygon areas (Karney), so they
are exact on the ellipsoid. The verification set in `tests/test_geodesy_precision.py` includes the worked example of the geographiclib
documentation (JFK to Singapore Changi), the Flinders Peak to Buninyong line of the GDA94 technical manual, and a parity run against PROJ (`pyproj.Geod`).

### 15.8 Precision selector

Bit 7 of the flags byte of a record (WPT, ROUTE, GTRACK, AREA) or of a coordinate draw op (MLINE, MRAY, MRINGS, MCOORD, MTEXT)
announces one **precision byte** at the end of the op body. Without it the defaults apply and the op costs nothing extra.

| bits | field | 0 | 1 | 2 | 3 |
|---|---|---|---|---|---|
| 0-1 | coordinate unit | 1e-5° (1.11 m) | 1e-6° (11.1 cm) | 1e-7° (1.11 cm) | 1e-8° (1.11 mm) |
| 2-3 | elevation unit | 0.1 m | 0.01 m | 1 m | 0.001 m |
| 4-5 | time unit | 1 s | 0.1 s | 0.01 s | 0.001 s |
| 6 | datum | WGS84 | a datum code `u` follows | | |

Every `s lat`, `s lon`, `s ele` and `s t` of that op (including the delta series of a track or area) is then an integer in the chosen unit.
A receiver converts to the default units (floating point) before rendering, so a drawing op never needs to know the unit. Presets: *standard* (default,
1.1 m), *fine* (1, 1, 1: 11 cm, 1 cm, 0.1 s) and *survey* (2, 3, 3: 1.1 cm, 1 mm, 1 ms). Measured cost on the 540-fix SAR track
(2 m GPS noise, `results.md` section 9.1): 2.2 B per fix standard, 3.9 fine, 5.4 survey; one waypoint is 35, 38 and 41 B.
Time resolution is almost free because a regular interval is sent once (§15.1 flag b2). GPX and KML export keep the digits (7 decimals at 1e-7°).

### 15.9 Datums

The datum names the ellipsoid and the label of the coordinates; **it does not shift them**. Datum code `u`: 0 WGS84 (default), 1 NAD83 (GRS80),
2 NAD27 (Clarke 1866), 3 ETRS89 (GRS80), 4 GDA2020 (GRS80), 5 OSGB36 (Airy 1830), 6 ED50 (International 1924), 7 JGD2011 (GRS80). It can be set
for the whole map (MOPT extension b3, `u` follows) or for one record (precision byte b6). WGS84, NAD83, ETRS89, GDA2020 and JGD2011 agree to about 1-2 m
and are treated as identical for drawing. For the others a receiver with a transformation library converts to WGS84 (`geodesy.to_wgs84`, via PROJ when installed)
before drawing a basemap; without it the points are drawn as they are and a notice states the datum. Distances and areas between points of one datum are
computed on that datum's ellipsoid.

### 15.10 Layers: basemap data stays at the receiver

`MLAYER` (BF: `b layer, b flags, u param, [s lat0, s lon0, s lat1, s lon1]`) names a layer the receiver already holds and
sends **no geometry**. flags b0 explicit area follows (else the current MAPVIEW), b1 labels. `param` is the contour interval in tenths of a metre,
or the zoom level for tile layers.

| id | layer | | id | layer |
|---|---|---|---|---|
| 1 | land | | 6 | hillshade |
| 2 | coast | | 7 | relief |
| 3 | water | | 8 | buildings |
| 4 | roads | | 9 | places |
| 5 | contours (`param` = interval) | | | |

The reference receiver has land and coast (library 8) and contours from SRTM 1-arcsecond DEM crops (`layers/dem`, 3×3 smoothed, index contour every fifth line;
only for the equirectangular and Mercator views). A receiver without the layer, or without data for the area, follows the **mismatch policy**: it draws a labelled
lat/lon grid in the layer's place and overlays a notice ("Map layer 'roads' is not available on this receiver ... Upgrade recommended"). The rest of the map is unaffected.
The byte cost of a contour layer is 4-5 B.

### 15.11 Declination: true, grid and magnetic north

The receiver computes the **magnetic declination** `D` (positive east) from the World Magnetic Model **WMM2025** (valid 2025.0-2030.0; outside that range it is still evaluated, with a notice) at the map centre and the map date. The map date is the MOPT date (extension b2, days since 2025-01-01), else
the newest record time, else the receiver's clock; the sender transmits nothing else. `MDECL` draws the diagram: true north (star), magnetic north (half arrow), and,
on UTM and MGRS maps, grid north, with the angles as text (declination in degrees and E/W, model and date, `grid conv.` on UTM/MGRS maps, optionally the annual change). A bearing label on MLINE or MRAY is true by default; with flag b6 it is
a **magnetic bearing**: `magnetic = true − D`, and the label carries the suffix `M`. For MRAY with b6 the *sent* bearing is magnetic and the receiver converts it to true to draw the ray.
Grid convergence for UTM is computed from the Krüger series. The implementation matches all 100 official NOAA WMM2025 test rows to 0.01°.

## Imagery credits

The map imagery in these renders is **not part of any `.sbrd` file**. A `MAPVIEW` only says "basemap 1". The receiver (here the reference
renderer, `scribe/tiles.py`) chooses a tile service, fetches and caches tiles on its own disk, paints them under the vector overlay and
prints the credit on the picture. The byte counts in captions and tables are the `.sbrd` stream only; the tiles are the receiver's own
data, the same way fonts, symbols and elevation data are. A receiver with no tiles shows labelled placeholders and still draws every vector.

| Used in | Basemap | License and credit |
|---|---|---|
| `map_sar`, `map_ares`, `map_repeater`, `map_rover`, `weather_map`, `sat_pass` | USGS Topo, [basemap.nationalmap.gov](https://basemap.nationalmap.gov/arcgis/rest/services/USGSTopo/MapServer) | Public domain. Credit: USGS The National Map: National Boundaries Dataset, 3DEP Elevation Program, Geographic Names Information System, National Hydrography Dataset, National Land Cover Database, National Structures Dataset and National Transportation Dataset; USFS road data; Natural Earth; U.S. Census Bureau TIGER/Line. |
| the README hero, `map_hike`, `map_fieldday` | USGS Orthoimagery, [basemap.nationalmap.gov](https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer) | Public domain. Credit: USDA, USGS The National Map: Orthoimagery. |
| contour lines (the README hero) | SRTM 1-arcsecond elevation, NASA/NGA | Public domain. Drawn by the receiver from a local elevation crop; no contour geometry is in the stream. |
| `map_aeqd` | Natural Earth 1:110m land (library 8) | Public domain. Not a tile basemap: the azimuthal equidistant view is not Web Mercator. |
| `skywarn_report` | Natural Earth 1:110m land (library 8); NWS public forecast zone TNZ042 outline | Public domain. The zone outline is simplified to 28 points from the NWS zones shapefile `z_16ap26` (https://www.weather.gov/gis/PublicZones, US Government work) and sent as a GEOPATH. |

Each picture also carries its credit line in the bottom-right corner of the map, drawn by the renderer (it is painted last, so no overlay hides it).

The reference receiver also supports OpenStreetMap standard tiles (© OpenStreetMap contributors, ODbL) and OpenTopoMap (© OpenStreetMap
contributors, SRTM; map style © OpenTopoMap, CC-BY-SA). Neither is used in these samples, so no ODbL or CC-BY-SA material is in the repository.

Tile usage: the gallery build fetched about 120 tiles once, serially with a pause between requests and an identifying `User-Agent`, and caches
them locally (`~/.cache/scribe/tiles`, override with `SCRIBE_TILE_CACHE`). Tiles are never committed; only the rendered PNGs are. Set
`SCRIBE_TILES=offline` to rebuild from the cache without any network use. USGS services are public and unmetered but shared: keep volume low.

## U.S. reference geography

Use the `us-reference` layer on equirectangular or Mercator maps to draw U.S. state and county boundaries and label nearby cities and towns. Smaller places appear when the view has room. The offline pack contains 56 state-level areas, 3,235 counties and equivalents, and 32,350 named places. Coverage follows each source’s published extent.

Weather charts draw the outlines first, then reserve room for weather and ZIP labels before placing state, county and city names. Standard weather types select the shared pack directly. Older drawings can also request it with explicit `MLAYER` records. The receiver uses the same local data when reopening a saved chart.

The boundary data are the U.S. Census Bureau’s 2025 cartographic boundary files at 1:5,000,000. The place coordinates come from the 2025 Gazetteer. The receiver ranks incorporated places using the 2024 population estimates where available. The build script pins the downloads by SHA-256. [Cartographic boundaries](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html) · [Gazetteer](https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html) · [Rebuild the offline pack](../../tools/build_us_reference.py)

## Choosing a map type

In the editor, open **Draw → Map type and settings**. Choose **Topographic**, **Aerial imagery**, **Street map**, **OpenTopoMap**, **Physical map**, or **Outline canvas**, then choose **Add map**. An existing frame has an **Apply map type** button. With several frames, choose the frame first.

Each standard type fixes its projection, basemap and geographic guides. Choose **Custom** to set the tile or vector source, projection, coordinate grid, frame border, state lines, county lines and city labels. Applying the change writes the choices into the drawing. On an azimuthal map the centre and radius define the frame, so its projection stays azimuthal.

The weather request templates supply their own types, including separate types for each forecast day. The receiver places standard geographic guides from its local library. A text-only weather reply still identifies the requested map. Previously received files keep their original bytes when forwarded untouched. Receivers built before typed maps can omit the automatic guides or use their older tile source. See the [wire registry](../../app/web/map-types.json).
