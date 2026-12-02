Reference inputs for rebuilding the receiver-side data. Only the small one is kept in the repository.

* `ne_110m_land.geojson`: Natural Earth 1:110m land (public domain), used by `tools/build_basemap.py` to make `lib/ne110_land.sbrd` (library 8).
* Not included (large, re-fetchable): `dem/N36W083.hgt` (SRTM 1-arcsecond tile, NASA/NGA, public domain; for example from the AWS `elevation-tiles-prod` skadi mirror)
  for `tools/build_dem_crop.py`; `corpus_norvig_big.txt` for `tools/build_stx.py`; the specification and reference PDFs/pages used while writing the comparison notes.
