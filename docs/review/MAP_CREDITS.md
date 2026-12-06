# Map credits outside the artwork

This renderer-only draft removes the automatically painted Natural Earth credit from reference Python SVG/PNG output. Rust now exposes all its receiver map credits as metadata rather than drawing them, even when a caller requests the old attribution flag. The installed browser About dialog and Pages About page give the static source credits. Both apps put mandatory tile credits just below the live artwork, not over it, only once an applicable tile is admitted and shown. Authored labels, Maidenhead grids, waypoints, clipping, and route strokes are untouched. No `.sbrd`, asset pack, map definition, or receive/format limit changes.

## Layer inventory and placement decision

| Layer or data path | Provider and license | Credit and scope |
|---|---|---|
| Offline Natural Earth land, water and administrative outlines | [Natural Earth terms](https://www.naturalearthdata.com/about/terms-of-use/): public domain, credit optional | NEB1 (Python/Rust/browser); includes the coarse public-domain library-8 fallback. Credit lives in About. |
| Offline U.S. boundaries and populated-place names | [Census cartographic boundaries](https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html) and [Gazetteer files](https://www.census.gov/geographies/reference-files/time-series/geo/gazetteer-files.html): U.S. government data, public domain | Rust local map guides/browser. About credits Census; place names are map content, not attributions. |
| Tennessee emergency-ops pack (roads, places and landmarks) | [TIGER/Line 2023](https://www2.census.gov/geo/tiger/TIGER2023/), public domain; [technical notice](https://www2.census.gov/geo/pdfs/maps-data/data/tiger/tgrshp2023/TGRSHP2023_TechDoc.pdf) asks redistributors to identify statistical boundaries | REB1, receiver-local. Retain the source and its statistical-use notice in About/pack documentation. No OSM material in this pack. |
| Local contours/elevation | [SRTM crop provenance](../../scribe/layers/dem/README.md), NASA/NGA SRTM 1 arc-second, public domain | Python/Rust receiver-side DEM, not encoded by a contour request. About credit. |
| U.S. magnetic declination | [NOAA World Magnetic Model](https://www.ncei.noaa.gov/products/world-magnetic-model), WMM2025 NOAA/NCEI and BGS; model coefficients distributed for public use | Computation in map/compass labels, not a raster provider. Preserve bundled model acknowledgments in About. |
| USGS Topo and Orthoimagery | [The National Map service/data terms](https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map): public domain; [USGS requests credit](https://www.usgs.gov/information-policies-and-instructions/acknowledging-or-crediting-usgs) and identifies exceptions for some [US Topo products](https://www.usgs.gov/faqs/are-usgs-topographic-maps-copyrighted) and other third-party assets | Optional Python/browser tiles. The two listed National Map services are credited in About. Do not apply this placement to other USGS-provided images if separately licensed. |
| OpenStreetMap standard raster tiles | [OSMF attribution guidelines](https://osmfoundation.org/wiki/Licence/Attribution_Guidelines), ODbL 1.0; [tile usage policy](https://operations.osmfoundation.org/policies/tiles/) also applies | Visible beside live tiles, linked to the provider. PNG and SVG containing the tiles have a separate page footer and attribution metadata. About alone is not enough. |
| OpenTopoMap online raster tiles | [OpenTopoMap credits](https://opentopomap.org/about): OSM data under ODbL, SRTM (and upstream DEM contributors), online map style CC BY-SA; GARMIN downloads are a different product | Same distinct placement as OSM. [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) is linked in export metadata; retain the source and its applicable share-alike terms. No additional providers or cache permissions. |
| NWS forecast-zone outlines and optional geodata in a sample | [NWS Public Forecast Zones](https://www.weather.gov/gis/publiczones) and [NWS disclaimer](https://www.weather.gov/disclaimer): public domain unless otherwise marked | The gallery uses a simplified geometry in the document itself, not a fetched basemap. Retain source, no endorsement, and distinguish illustrative outlines from official maps. The wire samples are untouched. |
| USGS Landsat via NASA GIBS, in the branded showcase | [USGS Landsat data terms](https://www.usgs.gov/landsat-missions/landsat-data-processing-archive-and-distribution): public domain; credit requested by [USGS EROS](https://www.usgs.gov/centers/eros/data-citation) | Pre-rendered showcase basemap; not an installed map provider. Image provenance in About/media docs. Other GIBS layers may have different licenses. |
| Authored marks, tracks, areas, links and local computed overlays | Owned by the source author; provider-dependent on imported GPX/GeoJSON/TLE/image/other inputs. Grid, range, bearing and geometry calculated from admitted values are not a licensed tile source. | No blanket redistribution permission. Retain the provider terms for imported data. Offline placeholders are generated labels, not OSM imagery. |

Matthew approved visible attribution beside the live map and outside the card in PNG/SVG exports, with a metadata copy. The switch removes all local raster detail for a credit-free export: only the bundled vector basemap or a plain map background remains. The Pages JPEG/PDF/GIF/WebM paths use fresh renders without local raster tiles and explicitly say so. Python PNG export includes the margin and PNG metadata when local OSM/OTM tiles are painted; its SVG renderer does not embed tiles. Python callers may use the renderers’ `credit_free=True` argument to omit local tile detail and placeholders. The CLI shell and gallery builder stay unchanged in this draft because they contain pre-existing sample content covered by the separate refresh. Receiver-export SVG pages with attribution are not an editable SCRIBE source; ordinary SCRIBE Save continues to write the same document bytes. No provider claims, caching permissions, or licensing terms are inferred for imported user data.

## Regenerated PNGs

**31 refreshed in this draft:**

- `app/web/examples/map_ares/thumb.png`
- `app/web/examples/map_fieldday/thumb.png`
- `app/web/examples/map_rover/thumb.png`
- `samples/gallery/map_ares/map_ares.png`
- `samples/gallery/map_ares/thumb.png`
- `samples/gallery/map_fieldday/map_fieldday.png`
- `samples/gallery/map_fieldday/thumb.png`
- `samples/gallery/map_rover/map_rover.png`
- `samples/gallery/map_rover/thumb.png`
- `samples/starter/blocks/map_pin.png`
- `samples/starter/templates/classic-l/classic-l.png`
- `samples/starter/templates/classic-p/classic-p.png`
- `samples/starter/templates/pota-l/pota-l.png`
- `samples/starter/templates/pota-p/pota-p.png`
- `samples/starter/templates/sota-l/sota-l.png`
- `samples/starter/templates/sota-p/sota-p.png`
- `samples/starter/themes/blueprint.png`
- `samples/starter/themes/christmas.png`
- `samples/starter/themes/contrast.png`
- `samples/starter/themes/dark.png`
- `samples/starter/themes/modern.png`
- `samples/starter/themes/mono.png`
- `samples/starter/themes/nautical.png`
- `samples/starter/themes/parchment.png`
- `samples/starter/themes/park.png`
- `samples/starter/themes/print.png`
- `samples/starter/themes/retro.png`
- `samples/starter/themes/sunset.png`
- `samples/starter/themes/tactical.png`
- `samples/starter/themes/winter.png`
- `samples/starter/themes_sheet.png`

The old/new offline renders reproduced the existing starter and vector PNGs before removing their credit plate. For the USGS gallery rasters the rebuild used fresh provider tiles, so their imagery can also differ as the service changes. The hike and azimuthal previews did not gain or lose a credit in the verified render and remain unchanged. The archived orbit screenshot already has no credit.

**Regenerated locally, deliberately not uploaded yet:** These existing examples must be refreshed from approved source data, not reissued with their old data or silently made inconsistent with their paired .sbrd. The renderer fix applies to newly rendered pages.

| PNG | Why held |
|---|---|
| `app/conformance/goldens/p2/orbit.png` | Wait for the separate callsign/drill source refresh. |
| `app/web/examples/map_repeater/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `app/web/examples/map_sar/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `app/web/examples/sat_pass/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `app/web/examples/weather_map/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/map_repeater/map_repeater.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/map_repeater/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/map_sar/map_sar.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/map_sar/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/pota_spot/pota_spot.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/pota_spot/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/sat_pass/sat_pass.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/sat_pass/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/skywarn_report/skywarn_report.png` | Existing forecast-zone and city labels; the separate drill-map decision is pending. |
| `samples/gallery/skywarn_report/thumb.png` | Existing forecast-zone and city labels; the separate drill-map decision is pending. |
| `samples/gallery/weather_map/thumb.png` | Wait for the separate callsign/drill source refresh. |
| `samples/gallery/weather_map/weather_map.png` | Wait for the separate callsign/drill source refresh. |
| `samples/hero/hero.png` | Wait for the separate callsign/drill source refresh. |
| `samples/starter/blocks_sheet.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/contact_sheet.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/matrix_landscape.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/matrix_portrait.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/templates/classic-l-multi/classic-l-multi.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/templates/dx-l-multi/dx-l-multi.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/templates/dx-l/dx-l.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/templates/dx-p/dx-p.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |
| `samples/starter/templates/pota-l-multi/pota-l-multi.png` | Contains an unapproved contact or mixed-in multi-contact fixture; needs a starter-preview source update. |

No source .sbrd, bundled map layer or provider cache is changed.

The packaged shell creates the new footer and checkbox at runtime. Its pre-existing sample markup and the gallery index are unchanged in this renderer draft. That avoids republishing unrelated demo identities or duplicating the separate source cleanup. The index's older presentation measurements will be refreshed with that cleanup. Updated PNG sizes for the three regenerated raster gallery entries:

- `samples/gallery/map_ares/map_ares.png`: 500,218 bytes (PNG, not wire).
- `samples/gallery/map_rover/map_rover.png`: 519,591 bytes (PNG, not wire).
- `samples/gallery/map_fieldday/map_fieldday.png`: 445,387 bytes (PNG, not wire).

In the two touched browser modules only, the pre-existing QR placeholder and test literals use the approved demo identity. No checked-in wire assets were regenerated from those literals.
