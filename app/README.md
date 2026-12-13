# SCRIBE viewer and Designer

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/scribe-icon/icon-192.png" alt="SCRIBE logo" width="72" height="72">

[Download the SCRIBE logo source](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/scribe-icon/scribe-icon.sbrd).

[Project guide](../docs/wiki/Home.md) · [Quick start](../docs/wiki/Getting-Started.md) · [Designer and export scope](../docs/wiki/Editor.md)

The platform notes below describe development and test builds. They are not a guarantee of feature parity or a release announcement.

One codebase for the web, Windows, Linux, macOS, Android, and iOS. The decoder, encoder and renderer are Rust (`app/core`) and compile to WebAssembly. The page in `app/web` is the interface everywhere, with a View/Edit switch. View opens a file, drops one, pastes base64, scans a QR code, plays the timeline and the audio, and exports PNG, SVG, GPX or SPICE. Edit draws on the same document: line, polyline, rect, ellipse, arc, text, arrow, icon, map pin and path, chart, QR, image, and dimension annotations whose labels are measured from the geometry. Selection moves those marks. Layers, the 16-colour palette, undo, redo and grid snap are in the toolbar. Reply and Annotate save a child `.sbrd` with a REF chunk and list the thread. Save, share and the on-air counter use the encoder, so a file that was not edited comes back byte for byte. The dictionary box searches the equipment list and the lexicon as you type. An exact or alias match that is shorter on the air replaces the wording; a close match is only a suggestion; your own wording is kept when you ask for it. Check for updates fetches the dictionary manifest, verifies each file's size and SHA-256, and keeps every version offline. The starter pack (extension 67) has a template picker, a theme picker and an accent override. Send by reference names the template and the slots; send filled bakes the card into ordinary drawing ops. A receiver with the pack draws a by-reference card the same way as the filled card. Without the pack it lists the slots as text. Blocks drop in as their own layer.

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

`cargo test` checks four things: decoded documents match the Python reference on every file in `scribe/samples`, encoding those documents matches the file bytes and the Python encoder, rendered pictures stay within a documented pixel tolerance of the reference PNGs, and every bundled gallery example decodes and renders.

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
python3 tools/apply_android_night_field.py
cargo tauri android build --debug --apk
```

Launcher icons are regenerated from `docs/media/night-field/identity/scribe-icon/design.svg` with `python3 tools/render_night_field_icons.py` (needs `rsvg-convert` and Pillow). Tauri bundle PNGs are opaque RGBA. iOS PNGs stay opaque RGB. The adaptive foreground and the white monochrome themed icon scale that tile so the nib stays inside the 66/108 circle. `apply_android_night_field.py` copies those resources and the splash theme into `src-tauri/gen` after init. It does not change the Gradle signing config or `versionCode`. The Android 12 splash and the pre-12 `splash_legacy` drawable both use that foreground. The phone startup PNG is the first page the WebView paints, and it leaves as soon as the SCRIBE WebAssembly module has instantiated.

iOS is configured only. Signing, the development team, and the Xcode archive are left for later (`cargo tauri ios init` on a Mac). The file association is in the shared bundle config, so it applies when that project is generated. The FM bulletin is not built for iOS.

## FM bulletin

The Designer can send the open document as a VHF/UHF FM bulletin and listen for one. The waveform is Rattlegram; the framing is SPEC section 33. Desktop audio uses the system sound devices. Android uses a small Kotlin plugin (`app/fm-plugin/android`) so the microphone code survives `cargo tauri android init`, which regenerates `gen/android`. A C++ compiler is required (`g++` on Linux). `cargo test` in `app/fm` is the modem, the channel, and the interop check against the Rattlegram harness.

For a two-handheld test of the native apps or website, see the [pre-alpha FM test steps](fm-browser/README.md).

## Coverage

The core handles the supported baseline opcodes, both header forms, CRC-16, plain zstd, and dictionary zstd (library 4). An unqualified capability is not promised for every document or runtime. Structural tests compare the decoded document with the Python reference for every file in `scribe/samples`. Rendering is drawn to SVG. Pixel tests rasterise that SVG and compare it with the reference PNG. Mean channel error on the checked pictures is under the tolerance in `app/core/tests/render_smoke.rs`.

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
| Schematics (SCHEM) | Parts are placed from library 9. A netlist is routed with the same costs as the reference autorouter (step, bend, crossing, clearance). On the QRP netlist, 17 of 22 wires match that router exactly; the other five take an adjacent corridor because label boxes are not soft obstacles yet. SPICE export lists each part and its value. |
| Audio | The chunk is handed to WebAudio (sine, square, saw, triangle, noise-like drums, CW, chirp). It is not a full General MIDI sample set. |
| QR opcode | A real QR symbol (ISO byte mode, the error level in the opcode), with the quiet zone. Camera scan of a QR that contains a `.sbrd` uses jsQR. |
| CHART opcode | Line, bar, and scatter, including the grid bit. Pie samples are `PIE` primitives. A sparkline is a short line chart. |
| SGP4 ground track | Propagated with the `sgp4` crate and drawn on the map. The `sat_pass` sample starts at the pass over FN42; the old start sat on the TLE epoch, when the ISS is outside that map. |
| WMM2025 declination diagram | Computed at the map centre and date. Checked against all 100 NOAA WMM2025 test rows, within 0.01°. |
| Basemaps | Natural Earth land, boundaries and places ship with the app. Regional U.S. views also include state and county outlines and place labels. On rectangular map views the app adds online USGS topo detail when available. The source selector also offers USGS imagery, OpenStreetMap, OpenTopoMap, and the built-in map alone. **Save this area’s detail offline** saves up to 40 USGS tiles per map view. Source credits appear on the About screen (ADR 0012). |
| SRTM contours | MLAYER contours use the FN42 1-arcsecond crop, 3×3 smoothed, at the interval in the opcode. Levels match the reference crop. |
| IMAGE and PATTERN | IMAGE is embedded (PNG, JPEG, WebP, AVIF bytes). PATTERN repeats its tile from the canvas origin. |
| Ed25519 verify | A signature that carries the 32-byte public key is checked. The picture gets a verified or unverified badge. An 8-byte key id, with no key to look up, stays unverified. |
| Typed forms and dictionaries | The browser app-completeness tests exercise ext 68 form labels, values, and missing or mismatched dictionary behavior. This does not establish parity for every dictionary, editor, or device; see the [acceptance scope](../docs/spec/APP-COMPLETENESS.md). |

## Dictionary updates (SPEC section 32.3)

A viewer that decodes the dictionary chunks keeps its dictionaries current like this:

1. At start-up, and then at most once a day, GET `https://raw.githubusercontent.com/mattdrum/Scribe/main/spec/dictionaries/manifest.json`
   with `If-None-Match` (the stored ETag) and `If-Modified-Since`. A 304 ends the check.
2. If the viewer ships a trusted Ed25519 public key, GET `manifest.json.sig` and verify it over the manifest bytes;
   reject a manifest that does not verify and keep the old one.
3. For each dictionary version the viewer does not have, GET its raw URL and keep it only if the size and SHA-256
   match the manifest.
4. Store every version side by side (the PWA uses the Cache API or IndexedDB, keyed by file and version); never delete
   one, because older messages name older versions.
5. Decode with the newest installed version. Codes beyond it show as placeholders with *Upgrade recommended*; they
   show in full after the next update. Offline, the installed versions are used and nothing fails.

The bundled copies under `spec/` are version 1 of each dictionary and are always available.

For new QSL examples, use an approved fictional station call such as **W1QTH**. Older gallery files are kept as published until their source and previews can be regenerated together.

### Installing the pre-alpha test builds

Download the artifact for your platform from a completed **SCRIBE viewer** workflow. Each pre-alpha artifact contains an installer and `SHA256SUMS`. The arm64 Android pre-alpha APK is signed with a disposable CI test key. Check the package ID, version, and signing certificate before attempting an in-place update. A build signed by another disposable key is not an update to the installed copy. Do not uninstall an installation with saved forms just to get past a signing conflict. Preserve it and use a spare device or a separately identified test build. These workflow artifacts are for testing.
