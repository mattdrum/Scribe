# SCRIBE reference implementation

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/scribe-icon/icon-192.png" alt="SCRIBE logo" width="72" height="72">

[Download the SCRIBE logo source](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/scribe-icon/scribe-icon.sbrd).

[Project guide](../docs/wiki/Home.md) · [Examples](../docs/wiki/Samples-Gallery.md) · [Format reference](../docs/wiki/Format-Reference.md)

SCRIBE (Symbolic Compact Radio Instruction-Based Exchange) is a general-purpose ultra-compact multimedia format; amateur radio is its flagship use,
and QR codes, LoRa/Meshtastic, satellite/IoT links, NFC tags and paper archives are others. The sender transmits compact bytecode and the
receiver renders it at any resolution from assets it already holds ("most of the complexity is on the ground"). This directory covers the
encoding only, not a modem or mode (see `../quill/` for the QUILL design study).

## Install the reference CLI

From the repository root, activate a Python 3.12+ virtual environment and run `python -m pip install .`. On Debian or Ubuntu, building Pycairo requires `libcairo2-dev`, `pkg-config` and Python development headers. Run `scribe --help` for the CLI, or `scribe render input.sbrd card.png` to render a card. The wheel includes the standard libraries, baseline maps and versioned dictionaries for offline use.

* `SPEC.md`: the open format specification (opcodes, chunking, CRC, curves, templates, animation, audio)
* `results.md`: measured sizes, raster/SVG comparisons, airtime on real links, spline study
* `comparison_chart.png`: one-page summary chart
* `samples/`: rendered PNGs, `.sbrd` streams, SVG exports, animation GIF and frame strip,
  template and field messages, lost-chunk and partial-reception demos
* `samples/xmas.*`: rotating tree + Jingle Bells demo (`.sbrd`, `.wav`, `.mp4`, `xmas_notes.mid`,
  frame strip, plus Opus 6k and Codec2 700C versions for listening comparison)
* `samples/p2/`: phase 2: 3D tree (`tree3d.gif/.mp4/.wav`) and tower (`tower3d.gif/.mp4`), station
  records, map overlay, orbit ground track, chart, QR card, feature sheet, schematic, 3-page
  document (`multipage_p*.png`, `multipage.html`), extension-reject demo, signed QSL, `qsl.scribe-asm`,
  library-mismatch notice (`lib_mismatch.png`)
* `samples/p3/`: phase 3 maps: SAR/ARES map with WMM2025 declination diagram and SRTM contours (`sar.png`, `sar.sbrd`, `sar.gpx`, `sar.kml`),
  azimuthal-equidistant ham map centred on FN42ab (`ham.png`, `ham.sbrd`, `ham_before_after.png`), `maps_results.json`
* `samples/qr/`: QR codes of the samples at every ECC level, a multi-QR sequence, a QSL card carrying the rig-schematic QR (`qsl_card_with_rig_qr.png`), `qr_results.md`
* `samples/schematic/`: SCHEM netlists, wires and placeholder demos, `bench.md`

## Code
* `scribe/format.py`: bytecode, varints, chunk framing, CRC-16, encoder and decoder
* `scribe/builder.py`: Python builder API (absolute coordinates in, compact bytecode out)
* `scribe/render.py`: reference interpreter and Cairo PNG renderer
* `scribe/svgio.py`: SCRIBE → SVG writer, plus an SVG-subset → SCRIBE compiler with S/T and Catmull-Rom detection
* `scribe/geom.py`: normative curve math (Catmull-Rom, B-spline, smooth reflections)
* `scribe/hershey.py`, `scribe/stdlib.py`: receiver-side fonts and the standard symbol library
* `scribe/audio.py`: u-chunk (audio) builder, timing and reference synth (GM families, drums, CW, tone, chirp)
* `scribe/midi.py`: Standard MIDI File import/export
* `scribe/libs.py`: versioned standard-library registry, library sets, hashes, fallback rules
* `scribe/textcode.py`: STX1 short-text arithmetic coder (model in `lib/stx1.bin`, built by `tools/build_stx.py`)
* `scribe/records.py`: typed records (geo/grid, APRS, vCard, ADIF QSO, schedule, dataset, TLE + sgp4, Ed25519)
* `scribe/r3d.py`: low-poly 3D: lathe, extrude, mesh, camera, Lambert/wireframe painter renderer
* `scribe/asm.py`: SCRIBE ASM assembler/disassembler (exact round trip)
* `scribe/geodesy.py` (Karney ellipsoidal geodesics via geographiclib, datums, AEQD), `scribe/magnetic.py` (WMM2025 declination), `scribe/layers.py` (receiver-side map layers, DEM contours)
* `scribe/qr.py`: QR export (byte mode, smallest version per ECC level, multi-QR sequences from chunks) and scan-back
* `scribe/maps.py`: waypoint/route/track/area records (length-prefixed ops AB-AE, B0-BF), precision selector, UTM/MGRS/Maidenhead,
  track simplification, `MapBuilder`, GPX and KML import/export; `scribe/mapdraw.py` draws them (projections, rings, grids,
  scale bar, north arrow, legend, label collision avoidance); `scribe/mapsyms.py` is symbol library 10 (49 waypoint symbols,
  APRS codes + GPX names)
* `samples3.py`, `phase3.py`: map demos and their measurements (GPX/KML comparison, airtime)
* `samples2.py`, `phase2.py`: phase-2 samples and their measurements; `tools/build_basemap.py` builds `lib/ne110_land.sbrd`
* `audio_demo.py`: renders the xmas WAV/MP4/.mid and measures audio sizes vs .mid/Opus/Codec2
* `samples_gen.py`: the samples (QSL, ICS-213, map, animation, SVG diagram) and random variants
* `spline_bench.py`: the same curves in every spline form
* `measure.py`, `report.py`: regenerate all numbers, `results.md` and the chart
* `scribe.py`: CLI (`encode in.svg out.sbrd [--robust|--compress dict]`, `pack in.sbrd out.sbrd --robust`,
  `render [--page N] [--best-effort]`, `svg`, `dump`, `disasm`, `asm`, `info`, `gpx2sbrd`, `sbrd2gpx`, `kml2sbrd`, `sbrd2kml`, `geo2sbrd`, `qr`, `qr-decode`; `vr1.py` is a shim for the old name)
* `tests/`: round-trip and robustness tests (`python -m pytest -q tests`)

## Run
```
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest -q tests
python measure.py && python audio_demo.py && python phase2.py && python phase3.py && python report.py
python scribe.py disasm samples/qsl.sbrd
python scribe.py info samples/p2/ext_demo.sbrd
python scribe.py gpx2sbrd track.gpx track.sbrd --simplify 5 --robust
python scribe.py qr samples/p3/ham.sbrd              # QR version needed at each ECC level
python scribe.py qr samples/p3/ham.sbrd ham_qr.png --ecc Q
python scribe.py qr-decode ham_qr.png ham_back.sbrd
```
