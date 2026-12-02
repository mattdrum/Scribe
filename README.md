# SCRIBE

**Symbolic Compact Radio Instruction-Based Exchange**: an open, ultra-compact format for pictures, schematics, maps,
animation, audio and typed records. A whole QSL card is about 500 bytes. A transmitter schematic is about 300. A map
with a 540-fix GPS track is about 2 KB.

> **Like stage 0 for the Starship: most of the complexity is on the ground.**
> The receiver already holds the libraries, fonts, symbols, dictionary, renderer and synthesizer.
> The over-the-air payload is only the *instructions*, so it stays tiny.

A SCRIBE message does not carry pixels, glyph outlines, component drawings, coastlines or sound samples. It says
"fill this, draw that curve, put symbol 73 here, label it, play these notes", and every receiver draws it at its own
resolution from assets it already has (§3.2 of the spec). Maps send waypoints and a reference to a contour layer, not the
contours. A schematic sends a netlist, not a drawing, and the receiver lays it out.

## Who it is for

SCRIBE is a **general-purpose ultra-compact multimedia format for anyone** who has to move a rich document over a very small channel.
**Amateur radio is the flagship and the natural fit**, because there airtime is counted in bytes per minute: VARA, ARDOP, PACTOR, AX.25,
M17, D-STAR slow data, KG-STV, HamDRM/EasyPal, Winlink attachments, even base64 typed over JS8Call. But the same bytes also fit:

* a **QR code** (`scribe qr`): a printed QSL card whose QR is the rig schematic, a field log on paper
* **LoRa / Meshtastic** packets (a SAR map in a handful of frames)
* **satellite, IoT and other low-bandwidth links**
* an **NFC tag**
* an **offline paper archive**

## What is in it

* **Vector pictures**: lines, arcs, Catmull-Rom and B-spline curves, fills, gradients, Hershey stroke fonts, 16-colour palette, sticky state,
  1-byte-per-point delta coding, a standard symbol library. Progressive, chunked, each chunk CRC-checked, so a lost chunk loses only its own drawing.
* **Templates and fields**: a QSL card or an ICS-213 form is sent once and cached; each message is only the field text (43 B for a QSL).
* **Animation, simple 3D and audio**: timelines, a low-poly 3D renderer, and a receiver-side synthesizer (GM instruments, drums, CW, tones, chirps).
  A 20-second Jingle Bells clip with its picture and rotating tree is about 1.4 KB.
* **Schematics**: send the netlist (SCHEM op); the receiver places and routes it with IEC or IEEE symbols and draws it. 305 B for a 31-part QRP transmitter.
* **Maps**: waypoints, routes, tracks, areas, range rings, great-circle lines, grids (lat/lon, Maidenhead, UTM, MGRS), scale bar, north arrow, legend, GPX/KML in and out.
  * **WGS84 ellipsoidal geodesics** (Karney) for distance, bearing, great circles, rings and area; sphere and rhumb only on request.
  * **Selectable precision** per record: about 1.1 m (default, free), 11 cm, 1.1 cm, 1.1 mm for coordinates; elevation and time likewise; a datum code (WGS84, NAD83, NAD27, ETRS89, GDA2020, OSGB36, ED50, JGD2011).
  * **Magnetic declination** computed at the receiver from WMM2025 for the map's place and date; declination diagram; bearings labelled true or magnetic. The sender sends one flag.
  * **Receiver-side layers**: contours, land, coast, roads and so on are referenced by id, never sent. A missing layer gives a grid and a notice.
* **Typed records**: APRS, vCard, ADIF QSOs, schedules, datasets, TLEs, Ed25519 signatures.
* **Per-chunk compression** (zstd, optionally with a published standard dictionary), an ASCII assembly language (`.scribe-asm`) with an exact round trip, SVG in and out.
* **QR export and scan-back**: byte mode, smallest version for the ECC level, automatic multi-QR sequence built from the stream's chunks when it will not fit.

## Sizes (measured, `scribe/results.md`)

| Item | SCRIBE | Alternatives |
|---|---|---|
| QSL card | 488 B raw; 198 B with a standard dictionary trained on similar cards (382 B if the dictionary never saw that layout) | SVG+brotli 1,108 B; PNG 640x496 113,403 B; AVIF q40 10,664 B |
| ICS-213 form | 786 B | SVG+brotli 932 B; PNG 640x800 103,138 B |
| QSL by template | 43 B per message | field text alone 36 B |
| 3-second animation (30 frames) | 408 B | animated WebP 52,478 B; GIF 190,091 B |
| QRP transmitter schematic (31 parts) | 305 B | SVG+brotli 1,328 B; PNG 8,195 B; SPICE text 406 B |
| SAR map: 9 waypoints, route, 540-fix track | 2,061 B data, 2,378 B with the drawing | minified GPX 54,345 B; GPX+zstd 4,546 B |
| Ham map (azimuthal equidistant, 7 great circles) | 450 B | |
| Tree animation + Jingle Bells audio | about 1.4 KB | Opus 6k about 17.5 KB |

Header: 3 bytes on the air, 11 bytes in a file. Precision selector, 540-fix track: 2.2 B per fix at the default, 3.9 B at 11 cm, 5.4 B at 1 cm.
Airtime on real links is in `scribe/results.md` section 5.

## The mismatch policy: never reject, always render what you can

A receiver that lacks a library, a dictionary, a map layer, a capability bit or the newest core version **never refuses a message**.
It renders what it understands, overlays a notice suggesting an upgrade, and draws a placeholder where something is missing
(a labelled box for a schematic, a grid for a map layer). Only the one thing that would be dangerous to guess, a must-understand
extension a sender declared, can stop a decode, and `--best-effort` overrides even that.

## File identity

* File form: an 8-byte PNG-style magic `89 53 43 52 42 0D 0A 1A` (high bit, `SCRB`, CR LF, ^Z), then the stream. Extension `.sbrd`, media type `application/vnd.scribe`, assembly text `.scribe-asm`.
* Stream form (on the air): the same bytes without the magic, starting with a version byte under 0x80. A decoder tells them apart by the first byte.
* Signatures and hashes cover the stream form, so they verify either way.

## QUILL: the companion mode

**QUILL (Quiet Universal Instruction Link Layer)** is the companion transmission mode that carries SCRIBE messages as single LDPC blocks on HF and VHF/UHF.
It lives in [`quill/`](quill/) as a **design and feasibility study** (capacity limits, LDPC and FSK/PSK simulations, link budgets).
It has not been built or tested on the air, and SCRIBE does not depend on it.

## Try it

```
cd scribe
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
python -m pytest -q tests
python scribe.py render samples/qsl.sbrd qsl.png
python scribe.py qr samples/schematic/qrp_tx_schem_netlist.sbrd rig.png --ecc Q
python scribe.py qr-decode rig.png rig.sbrd
python scribe.py info rig.sbrd
```

## Viewer

`app/` is the cross-platform SCRIBE viewer: a Rust core (decoder and renderer) compiled to WebAssembly, a web app that is also a PWA, and a Tauri 2 shell for Windows, Linux, macOS, with Android and iOS project config. The same page is the desktop and mobile UI.

The **Examples** browser bundles the 59-file gallery in `samples/gallery` (and a copy under `app/web/examples` for offline use). Each card shows the name, category, file size, a one-line description, and a thumbnail. Opening a card decodes and draws that `.sbrd` in the viewer. Field-only messages use the matching template from the gallery, which is what a receiver does once it has cached the template. Anything the core does not draw yet is named in the notice banner instead of rejecting the file. Save `.sbrd` writes the bytes back out; PNG, SVG, GPX, and SPICE export the rendered or decoded views.

Build and run steps, and the coverage matrix, are in [`app/README.md`](app/README.md).

```
cd app/core && cargo test
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/scribe_core.wasm ../web/
python3 -m http.server 4173 -d ../web
```

## Layout

| path | what |
|---|---|
| `scribe/` | the format: package `scribe/scribe/`, CLI `scribe.py`, `SPEC.md`, tests, samples, measurements |
| `samples/gallery/` | the 59-example gallery (source). The viewer bundles a copy for offline use |
| `app/` | the viewer: Rust/WASM core, web PWA, Tauri 2 shells |
| `quill/` | the QUILL design and feasibility study (REPORT.md, simulations, plots) |
| `LICENSE` | Apache-2.0 |

Status: prototype draft, December 2026. The format is open and documented so that any station can decode it
(FCC Part 97.113(a)(4)): `scribe.py dump` prints a readable disassembly of any stream.
