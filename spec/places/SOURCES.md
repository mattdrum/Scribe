# Places dictionary sources (dictionary id 3)

`places-v1.json` is built by `tools/build_places.py` from the CSVs in this folder; the CSVs were made once from the
raw downloads below with `tools/build_places.py --seed RAW_DIR`. Every entry has a code, a name, a qualifier (region,
state or country) and a latitude/longitude (WGS 84, five decimals). Downloaded 2 December 2026.

| category | entries | source | licence |
|---|---:|---|---|
| country | 258 | ISO 3166-1 alpha-2 codes (Wikidata property P297, items without an end time or dissolution date), with coordinates (P625) — https://query.wikidata.org/ | Wikidata data is CC0 |
| subdivision | 4,156 | ISO 3166-2 codes (Wikidata P300, current items) with coordinates | CC0 |
| airport | 9,343 | OurAirports `airports.csv` (https://ourairports.com/data/, mirror https://davidmegginson.github.io/ourairports-data/): every `large_airport` and `medium_airport` worldwide, plus every US airport the FAA lists as public use; FAA NASR 28-day subscription `APT_BASE.csv`, cycle 26 Nov 2026 (https://nfdc.faa.gov/webContent/28DaySub/extra/26_Nov_2026_APT_CSV.zip): site type A, facility use PU, status O; matched to OurAirports by FAA location id, the rest taken from the FAA record | OurAirports: public domain ("all data is released to the Public Domain"); FAA NASR: US Government work, public domain |
| county | 3,269 | NWS counties shapefile attributes `c_16ap26` (https://www.weather.gov/gis/Counties), one row per 5-digit FIPS code; names as NWS gives them, "County" added except for parishes, boroughs, cities and territories | US Government work, public domain |
| nws_zone | 4,080 | NWS public forecast zones shapefile attributes `z_16ap26` (https://www.weather.gov/gis/PublicZones); code SSZnnn, name, state, forecast office (CWA) and the zone centroid | US Government work, public domain |

ISO 3166 code lists are published by ISO; the codes themselves are facts used everywhere (e.g. as Wikidata
properties). SCRIBE takes them, with names and coordinates, from Wikidata under CC0, not from the ISO Online Browsing
Platform.

Columns of every CSV: `code,name,qual,lat,lon,extra`. Airport `extra` holds `iata=`, `faa=`, the OurAirports type and
`public-use`; county and zone `extra` hold the NWS forecast office (`cwa=`).

Entry order is the code space: countries, subdivisions, airports (large, medium, then US public-use), counties, zones.
Version 1 is frozen once published; additions go at the end in a new version (SPEC 32.1).

## Not included

* **POTA parks** — see `spec/lexicon/POTA.md`: the terms of use do not allow redistribution, so SCRIBE does not bundle the
  park list. A receiver may import its own copy (`tools/pota_import.py`).
* **SOTA summits** — Summits on the Air General Rules v1.20, rule 3.17: "All documents published by the official SOTA
  Programme are the copyright of The Programme. No documents or data may be copied or used for commercial or website
  use without permission." (https://www.sota-dl.de/media/SOTA-General-Rules-v1.20.pdf). No licence that permits
  bundling; not included.
* **IOTA islands** — IOTA downloads page: "The IOTA Directory may be downloaded, in full or in part, for your own
  personal non-commercial home use" (https://www.iota-world.org/islands-on-the-air/downloads.html). Not a licence to
  redistribute; not included.
* US amateur licence (ULS) personal data — never bundled.
