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
