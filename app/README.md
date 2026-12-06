# SCRIBE viewer and editor

One codebase for the web, Windows, Linux, macOS, Android, and iOS. The decoder, encoder and renderer are Rust (`app/core`) and compile to WebAssembly. The page in `app/web` is the interface everywhere, with a View/Edit switch. View opens a file, drops one, pastes base64, scans a QR code, plays the timeline and the audio, and exports PNG, SVG, GPX or SPICE. Edit draws on the same document: line, polyline, rect, ellipse, arc, text, arrow, icon, map pin and path, chart, QR, image, and dimension annotations whose labels are measured from the geometry. Selection moves those marks. Layers, the 16-colour palette, undo, redo and grid snap are in the toolbar. Reply and Annotate save a child `.sbrd` with a REF chunk and list the thread. Save, share and the on-air counter use the encoder, so a file that was not edited comes back byte for byte. The dictionary box searches the equipment list and the lexicon as you type. An exact or alias match that is shorter on the air replaces the wording; a close match is only a suggestion; your own wording is kept when you ask for it. Check for updates fetches the dictionary manifest, verifies each file's size and SHA-256, and keeps every version offline. The starter pack (extension 67) has a template picker, a theme picker and an accent override. Send by reference names the template and the slots; send filled bakes the card into ordinary drawing ops. A receiver with the pack draws a by-reference card the same way as the filled card. Without the pack it lists the slots as text. Blocks drop in as their own layer.

The Examples browser is part of the page. It lists the gallery in `samples/gallery` (bundled under `app/web/examples`) by category, with the byte size and the description from that gallery's README. A click renders the file with the WASM core. Thumbnails are only for the grid. The service worker caches the core, the catalog, every `.sbrd`, and every thumbnail, so the PWA works offline after the first load. The Tauri bundles ship the same files, so desktop and mobile are offline too.

Field-only examples (`qsl_fields`, `winlink_fields`) are drawn with the matching template from the gallery. That is the receiver's template cache. A sample the core only partly understands still opens: the notice banner names what is missing.

## Using the workspace

The **Editor**, **Templates**, **Forms**, and **Radio** destinations are available across phone and desktop layouts. The workspace opens files, starts drawings, filters the bundled examples, and offers a single picker for saved and favorite templates and form versions.

- **Templates** searches the 26 bundled designs. Fill the contact fields, change station details or style, and check the live preview. **Save setup** keeps a named copy on the device. **Favorite** moves it into the favorites group. Open it in the editor or choose **Review & send**.
- **My station** saves the callsign, operator name, location, and grid on this device. New template setups and matching text fields in forms use these details. A form can also remember answers as defaults for its exact version.
- **Forms** keeps design and filling separate. Preview the answers, then **Save in SCRIBE** to reopen them from **Saved responses**. **Review & send** builds the document from native UTF-8 text, including international answers. **Read document text** shows characters the drawing font may omit. Prefer native text, drawing operations, and symbols whenever they can represent the content. Reserve raster images for material that needs them, such as photographs.
- **Radio** has independent **Listen**, **Send**, and **Chat** views. Send opens a final review of the station, document or message, and transmission details. **FM / Rattlegram** uses the existing FM transport. **QUILL** offers a local replay with sample conversations and simulated sends.
- **Appearance** offers system, light, and dark modes with Forest, Marine, Plum, and Amber palettes. The preference applies across the app on this device. The public web editor has the same controls under **Menu**. Each browser origin and native app stores its own preference.

### Desktop station workspace

Windows, macOS, and Linux open a station monitor alongside the send pane. The monitor shows received data, station conversations, and net statistics. Open an incoming card there while keeping a different document or form in the send pane. To try this layout in a browser, open `/?desktop=1` on the packaged app server.

Drag the **Send pane** title to a window edge or choose an edge under **Dock**. Drag the divider to resize. A focused divider also responds to the arrow keys, Home, and End. **Hide** and **Show send pane** preserve the current draft. The dock position, size, and visibility persist on this device.

The QUILL modem indicator stays disconnected in this milestone. **Start replay** streams prerecorded demonstration events into the monitor. The station counts, lanes, SNR, and incomplete transfers describe that replay. Choose a station in **Conversations** for a simulated chat, or select **QUILL** in **Send via** to review a simulated card. **Simulate send** records the result in the local session. Restarting the app opens a disconnected session. Live FM/Rattlegram is available separately in the radio controls.

## Send preview and animation playback

Choose the animation playback in the sending workspace before opening the preview. The preview replaces the composer until you go Back or confirm. Both the preview and SCRIBE recipients show **Plays once**, **Plays N times**, or **Continuous loop**. **Appearance → Autoplay animations** controls automatic playback on the viewing device.

One play and continuous looping use the existing TIMELINE flag. For two through 65,535 total plays, SCRIBE writes a once-only timeline and a namespaced private META string in the outgoing document. Its key is 193 (private index 96 with the string bit set) and its value is `org.scribe.animation.plays/1=N`. Older receivers that ignore this advisory field play one pass. SCRIBE preserves the playback of signed and integrity-checked documents.

## Listening and chat

In **Listen via**, choose **Audio device · HF (mono SSB)** for the audio output of an SDR or SSB receiver. Choose the audio input and tap **Listen to HF audio**. The defaults are USB with a 1,500 Hz audio center. HF tuning also accepts LSB and the session/source binding for compact DATA. Enter your callsign in **My station** to see directed text addressed to you. The receiver requires no callsign for unaddressed traffic.

SCRIBE runs QUILL's existing M2 decoder locally in a worker. The installed app includes the runtime. On the web, first use loads about 30 MiB from the app's own origin and caches the runtime on supported hosts. The receiver reports availability before opening the input. Leave the app active during capture. A transport interruption closes the input and reports the interruption.

**Audio device · FM / Rattlegram** uses the existing FM transport. **QUILL modem** shows the external modem connection state. **Start replay** provides recorded events and reviewed, simulated sends. In **Conversations**, use **All channels** for the combined timeline, **Public messages** for a channel, or **Direct messages** for a station. Message headers identify replay and audio traffic.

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

For a source checkout, run `python quill/modem/browser/build.py` from the repository root before serving `app/web`. The web and Tauri builds also run this step. It verifies pinned runtime hashes and packages the current QUILL source. Repeat builds reuse verified local assets.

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

iOS is configured only. Signing, the development team, and the Xcode archive are left for later (`cargo tauri ios init` on a Mac). The file association is in the shared bundle config, so it applies when that project is generated. The FM bulletin is not built for iOS.

## FM bulletin

The editor can send the open document as a VHF/UHF FM bulletin and listen for one. The waveform is Rattlegram; the framing is SPEC section 33. Desktop audio uses the system sound devices. Android uses a small Kotlin plugin (`app/fm-plugin/android`) so the microphone code survives `cargo tauri android init`, which regenerates `gen/android`. A C++ compiler is required (`g++` on Linux). `cargo test` in `app/fm` is the modem, the channel, and the interop check against the Rattlegram harness.

For a two-handheld test of the native apps or website, see the [pre-alpha FM test steps](fm-browser/README.md).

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
| Schematics (SCHEM) | Parts are placed from library 9. A netlist is routed with the same costs as the reference autorouter (step, bend, crossing, clearance). On the QRP netlist, 17 of 22 wires match that router exactly; the other five take an adjacent corridor because label boxes are not soft obstacles yet. SPICE export lists each part and its value. |
| Audio | The chunk is handed to WebAudio (sine, square, saw, triangle, noise-like drums, CW, chirp). It is not a full General MIDI sample set. |
| QR opcode | A real QR symbol (ISO byte mode, the error level in the opcode), with the quiet zone. Camera scan of a QR that contains a `.sbrd` uses jsQR. |
| CHART opcode | Line, bar, and scatter, including the grid bit. Pie samples are `PIE` primitives. A sparkline is a short line chart. |
| SGP4 ground track | Propagated with the `sgp4` crate and drawn on the map. The `sat_pass` sample starts at the pass over EM86; the old start sat on the TLE epoch, when the ISS is outside that map. |
| WMM2025 declination diagram | Computed at the map centre and date. Checked against all 100 NOAA WMM2025 test rows, within 0.01°. |
| Basemaps | Natural Earth land, boundaries and places ship with the app. Regional U.S. views also include state and county outlines and place labels. On rectangular map views the app adds online USGS topo detail when available. The source selector also offers USGS imagery, OpenStreetMap, OpenTopoMap, and the built-in map alone. **Save this area’s detail offline** saves up to 40 USGS tiles per map view. Source credits appear on the About screen (ADR 0012). |
| SRTM contours | MLAYER contours use the EM86 1-arcsecond crop, 3×3 smoothed, at the interval in the opcode. Levels match the reference crop. |
| IMAGE and PATTERN | IMAGE is embedded (PNG, JPEG, WebP, AVIF bytes). PATTERN repeats its tile from the canvas origin. |
| Ed25519 verify | A signature that carries the 32-byte public key is checked. The picture gets a verified or unverified badge. An 8-byte key id, with no key to look up, stays unverified. |
| Dictionary chunks (`x` ext 65 equipment, 66 lexicon, 68 form records) | Not decoded yet: skipped by length like any ancillary chunk, so the rest of the picture draws. The Python reference (`scribe/scribe/equip.py`, `lexicon.py`, `forms.py`) is the model for a port. |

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

QSL cards in the gallery and in `scribe/samples` use callsign K4MBD, name Matthew, Chuckey, Tennessee, grid EM86.

### Installing the pre-alpha test builds

Download the artifact for your platform from a completed **SCRIBE viewer** workflow. Each pre-alpha artifact contains an installer and `SHA256SUMS`. The arm64 Android pre-alpha APK is signed with one reusable TEST-ONLY key supplied by GitHub Actions secrets: `ANDROID_TEST_KEYSTORE_B64`, `ANDROID_TEST_KEYSTORE_PASSWORD`, `ANDROID_TEST_KEY_ALIAS`, and `ANDROID_TEST_KEY_PASSWORD`. That key is not a production or Play Store key, and it is not stored in the repository. The application id stays `org.scribe.viewer`. `versionCode` is 1000 plus the workflow run number, so a newer pre-alpha APK installs over an older one signed by the same key. The debug APK artifact uses Android's debug certificate instead; do not use it to upgrade the pre-alpha install. These workflow artifacts are for testing.

A phone that already has a build signed by the old disposable per-run key cannot take this upgrade in place. Uninstall that one build, then install the stable-key APK. Before uninstalling, open each saved response and use **Save .sbrd** if you want a readable copy of the answers; this build does not export the editable form file. Answers kept only inside the app are removed with the uninstall. After that one uninstall, later pre-alpha APKs install over the stable-key build and keep the responses stored in the app.

On Android, **Save .sbrd** opens the system document provider. SCRIBE reports success after the provider closes the output stream. Use **Open file** to reopen the exported document. **Save in SCRIBE** continues to store form responses on the device with no picker.
