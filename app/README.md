# SCRIBE viewer

One codebase for the web, Windows, Linux, macOS, Android, and iOS. The decoder and renderer are Rust (`app/core`) and compile to WebAssembly. The page in `app/web` is the interface everywhere: open a file, drop one, paste base64, scan a QR code, play the timeline and the audio, zoom and pan, and export PNG, SVG, GPX, SPICE, or the original `.sbrd`.

The Examples browser is part of the page. It lists the gallery in `samples/gallery` (bundled under `app/web/examples`) by category, with the byte size and the description from that gallery's README. A click renders the file with the WASM core. Thumbnails are only for the grid. The service worker caches the core, the catalog, every `.sbrd`, and every thumbnail, so the PWA works offline after the first load. The Tauri bundles ship the same files, so desktop and mobile are offline too.

Field-only examples (`qsl_fields`, `winlink_fields`) are drawn with the matching template from the gallery. That is the receiver's template cache. A sample the core only partly understands still opens: the notice banner names what is missing.

## Build the core

```
cd app/core
cargo test
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/scribe_core.wasm ../web/scribe_core.wasm
```

`cargo test` checks three things: decoded documents match the Python reference on every file in `scribe/samples`, rendered pictures stay within a documented pixel tolerance of those reference PNGs, and every bundled gallery example decodes and renders.

## Web

```
python3 -m http.server 4173 -d app/web
```

Open `http://127.0.0.1:4173`. `?example=qsl_card` opens that gallery item. The page registers a service worker (`sw.js`) and `manifest.webmanifest` (`application/vnd.scribe` is declared on the file control). QR scan uses the vendored jsQR build in `app/web/vendor`.

Regenerate the offline gallery copy after `samples/gallery` changes by copying each `*.sbrd` and `thumb.png` into `app/web/examples/<id>/` and rewriting `catalog.json` from `samples/gallery/README.md`.

## Desktop (Tauri 2)

The shell is `app/src-tauri`. It wraps `app/web`, registers `.sbrd` and `application/vnd.scribe` for open-with, and passes a launched file into the page.

```
cargo install tauri-cli --version "^2.1" --locked
# wasm copied into app/web first, as above
cd app && cargo tauri build
```

Linux needs the system webkit packages (`libwebkit2gtk-4.1-dev` on Debian/Ubuntu). Windows and macOS builds are the GitHub Actions matrix in `.github/workflows/viewer.yml`.

## Android and iOS

`tauri.android.conf.json` and `tauri.ios.conf.json` set the application id `org.scribe.viewer`. Android debug:

```
cd app && cargo tauri android init   # once, with the Android SDK installed
cargo tauri android build --debug --apk
```

iOS is configured only. Signing, the development team, and the Xcode archive are left for later (`cargo tauri ios init` on a Mac). The file association is in the shared bundle config, so it applies when that project is generated.

## Coverage

The core decodes every v1 opcode, both header forms, CRC-16, plain zstd, and dictionary zstd (library 4). Structural tests compare the decoded document with the Python reference for every file in `scribe/samples`. Rendering is drawn to SVG. Pixel tests rasterise that SVG and compare it with the reference PNG. Mean channel error on the checked pictures is under the tolerance in `app/core/tests/render_smoke.rs`.

| Area | In this viewer |
|---|---|
| File magic, 3-byte stream header, chunks, CRC, caps, library-set mismatch | Decoded. Mismatch is a notice, never a hard reject in the viewer (best-effort). |
| zstd robust and dictionary modes | Decoded with the published 4 KB dictionary. |
| STX1 strings | Decoded. |
| Lines, polygons, rectangles, ellipses, arcs, pies, splines, smooth curves, fills, gradients, hatch, clips, dash, markers | Drawn. |
| Hershey text, tables, templates and fields, symbols (libraries 2, 5, and 10) | Drawn. A degree sign is a small circle. Other characters outside the font are skipped and named in the notice. |
| Transforms, repeat, animation tracks, timeline playback | Drawn. Playback re-renders from the core. |
| 3D lathe, extrude, wire, place, repeat, camera, light, Lambert shaded draw | Drawn. |
| Maps: Mercator, equirectangular, azimuthal equidistant, Natural Earth land, waypoints, routes, tracks, areas, range rings, great-circle lines, rays, Maidenhead and lat/lon grids, scale bar, north arrow, legend | Drawn. |
| Schematics (SCHEM) | Parts are placed from library 9, explicit wires are drawn, and a netlist is hooked up with orthogonal runs. SPICE export lists each part and its value. The reference autorouter's exact geometry is not reproduced. |
| Audio | The chunk is handed to WebAudio (sine, square, saw, triangle, noise-like drums, CW, chirp). It is not a full General MIDI sample set. |
| QR opcode | A labelled box, plus the notice. Camera scan of a QR that contains a `.sbrd` uses jsQR. |
| CHART opcode | A frame and the notice. Pie samples are `PIE` primitives and do draw. |
| SGP4 ground track | Notice. The map frame still draws. |
| WMM2025 declination diagram | Notice. |
| Contour and OSM tile layers | Notice, and a grid or a labelled tile placeholder. |
| IMAGE and PATTERN | Notice. |
| Ed25519 verify | The signature chunk is kept. The viewer does not check it. |

QSL cards in the gallery and in `scribe/samples` use callsign K4MBD, name Matthew, Chuckey, Tennessee, grid EM86.
