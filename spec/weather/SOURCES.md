# Weather dictionary sources (dictionary id 5)

`weather-v1.json` is built by `tools/build_weather.py`; the CSVs were parsed once by `tools/weather_seed.py`.

| table | entries | source | licence |
|---|---:|---|---|
| WMO 4677 present weather (ww 00–99) | 100 | WMO Manual on Codes (WMO-No. 306) code table 4677, as published in the NOAA NCEI archive: https://www.nodc.noaa.gov/archive/arc0021/0002199/1.1/data/0-data/HTML/WMO-CODE/WMO4677.HTM | Code table facts; NOAA archive copy is a US Government work |
| Cloud genera | 10 | WMO International Cloud Atlas, https://cloudatlas.wmo.int/en/clouds-genera.html (names and abbreviations of the ten genera) | Names and abbreviations only |
| Spotter cloud features | 13 | NWS Weather Spotter's Field Guide (June 2011), https://www.weather.gov/media/owlie/SGJune6-11.pdf | US Government work |
| VTEC phenomena (pp) | 56 | NWS Instruction 10-1703 (VTEC), section 5.2, https://www.weather.gov/media/directives/010_pdfs/pd01017003curr.pdf | US Government work |
| VTEC significance (s) | 7 | NWSI 10-1703 section 6 (W, A, Y, S, F, O, N) | US Government work |
| Beaufort scale | 13 | NOAA Storm Prediction Center, https://www.spc.noaa.gov/faq/tornado/beaufort.html (force, knots, WMO name, sea and land effects) | US Government work |
| Hail sizes | 15 | NWS Weather Spotter's Field Guide, hail size table | US Government work |
| SKYWARN report fields and events | 14 / 25 | NWS Weather Spotter's Field Guide, section 1 (WHO, WHAT, WHEN, WHERE and the per-hazard details) | US Government work |

The `texts` list (728 entries) is what lexicon sub 5 indexes: headline names ("Tornado Warning", "WINTER STORM WATCH",
for every phenomenon with W, A and Y), phenomenon and significance names, Beaufort names, cloud genera, spotter features,
SKYWARN events, hail size phrases ("golf ball size hail", "pea-size") and the WMO 4677 texts. A headline name in the list
is not a claim that NWS issues that product. Append-only.
