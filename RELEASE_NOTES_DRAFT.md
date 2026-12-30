# SCRIBE alpha 1: release notes (draft)

This draft describes main after the #147 alpha batch and the #149 REPEAT reader fix. Nothing here is
tagged or published.

SCRIBE is a compact binary format for pictures, forms, maps and drawings that fits on QR codes, mesh
radio, Winlink/VARA and any other slow link. Ham radio is the first use; the format is general.

## Under review

- Proposed outline fonts (library 11, advisory bit 2^21): 48 pinned OFL/Apache families with real bold and italic, all bundled with every receiver that draws outlines (FONT 20–211; about 4.3 MiB of subsets). The ten families with Reserved Font Names ship under SCRIBE-only names that contain no RFN: SCRIBE Hand (based on Dancing Script), SCRIBE Serif (Lora), SCRIBE Book (Merriweather), SCRIBE Sans (Source Sans 3), SCRIBE Code (Source Code Pro), SCRIBE Round (Comfortaa), SCRIBE Script (Lobster), SCRIBE Stencil (Allerta Stencil), SCRIBE Pixel (Press Start 2P) and SCRIBE Tech (Orbitron). The original names and author credits stay in the licence notes and the ADR. Hershey ids 0–19 and the decoder default are unchanged; unknown ids, pin failures and Lite receivers fall back visibly to Hershey. [ADR draft](docs/adr/proposed-outline-fonts.md).
- Docs only: library numbers settled — 11 outline fonts, 12 stickers (ADR 0017, was 11), 13 flags, 14 tunes, 15 3D objects, 16 math (ADR 0017, was 12). ADR 0017 text updated on `docs/adr0017-library-renumber`; the FLAG ADR note updated to match.

- Lexicon subs 7+, reserved dimension kinds and PARAM keys, and equipment form 3 carry skippable lengths. Receivers can resume at the next segment, dimension or item.

- A [draft geographic marker object](docs/adr/proposed-map-marker-objects.md) prices scattered points, native track/area bindings, and both attributed and source-linked summaries using the Exchanges REF proposal. The four receiver styles have offline review sheets. Wire adoption awaits an approved ADR.

- Label boxes are implemented (`XOP` 70 in alpha; native `0xD1` in 0.2; advisory bit 2^20, unset by default): one skippable style that draws rounded, pill, circle, tag and callout labels sized to their text, on the canvas and on map labels. A callsign pill drops from 23.1 B to 9.0 B. Older receivers skip it and draw the same text without the box. Approved package: `docs/adr/proposed-label-box.md` (PR 160).

## Proposed for review

- Art Studio proposes 40 bundled styles across five card stages. The ten measured cards take 48–69 bytes each when sent by reference. [ADR 0055](docs/adr/0055-bundled-art-styles-by-reference.md).

- Animation can morph most shapes, colours and gradients. Chunk A `MORPH` (`0x84`) stores compact target geometry for lines, rectangles, rounded rectangles, circles, ellipses, polylines, polygons and paths. `PMORPH` (`0x85`) morphs fill and stroke paints, including matching linear and radial gradients. New tracks cover morph, independent `scale_x`/`scale_y`, skew, stroke width, fill morph and stroke morph. Dash-phase remains property 9. Unknown track properties are skipped. Static receivers still draw the base picture. [ADR 0054](docs/adr/0054-chunk-a-shape-morph.md).

- A parametric `FLAG` command (`XOP` extension 71, decided) would place a national, state, maritime, status, weather or symbolic flag by namespace and code in 9 bytes, with a text-in-a-box fallback when the receiver does not know the code. Artwork would be frozen per (kind, code, revision) so a later change of a country's flag does not rewrite old cards. Draft ADR: `docs/adr/proposed-flag-command.md`. Not allocated and not implemented until the ADR is accepted.

- HF station draft adds a versioned local rig library and an operator-armed Python console for conducted qualification.

## What you get

- The desktop, Android, iOS, and browser apps use the Night Field SCRIBE mark, and show its startup artwork only while the window loads.
- A card that nests REPEATs into more steps than the render budget allows is now refused up front, with the usual safety-limit notice, instead of spinning until the budget runs out (PR #149). A REPEAT that still fits the step budget can draw up to the 100,000-command cap, which takes about 3 s in the Python renderer; a REPEAT also stops turning once that drawing limit is reached. This is a reader change only; no card or wire format changes, and existing cards render the same.

- Form revision 2 uses a dictionary binding and length-delimited keyed fields and columns. The same bytes fit ext 68 and type 41. Existing core forms retain their exact hash-free bytes. Later core dictionaries require their version and full SHA-256. A mismatched dictionary is rejected before its labels are used.

- Template-card writers measure plain keyed fields, compact groups and short tags and send the smallest encoding. All 26 starter references are smaller than alpha, and CI checks sparse cards against the same-input alpha size. Python, native Rust and the browser still read historical alpha cards.

- The web editor can fill, theme, save, and reopen QSO cards from the deployed starter pack. Operators can place library symbols over the locked layout or open the artwork in the editor.
- The app-bundled art library includes the official Night Field SCRIBE and QUILL logos. The editor can insert either mark into a card (503 B and 661 B). They are ordinary drawings, not V1 symbol IDs, and can be revised in a later app update without a format change.
- A [real-world conversions gallery](samples/conversions/) collects independent redraws of publicly sourced images as SCRIBE cards. The first two are the AMSAT SO-131 status chart (600 B vs a 52,576 B JPEG) and the WA7JHZ QRP 75 m SSB transceiver schematic (1,785 B vs a 69 KB JPEG). Original images are not in the repo.
- The Python builder and `scribe encode`/`asm`/`info` warn when a looping timeline would jump: a cycling track whose period does not divide the loop length (within one 10 ms tick), or a non-cycling track whose last key value does not match the first. This is authoring-only; decode and render are unchanged.
- New `scribe geo2sbrd` command imports GPX 1.1, KML 2.2 or GeoJSON into an auto-fitted map card using only existing V1 primitives: waypoints become labeled markers, tracks/routes become Douglas-Peucker-simplified polylines (default tolerance 8 m), polygons become area outlines; unrepresentable features are skipped and reported. No wire-format changes (`scribe/geo_import.py`).
- Interactive maps use online detail when available. The apps include Natural Earth and labeled U.S. state and county boundaries and cities for offline use. Operators can save the current USGS map area for additional offline detail.
- The Pages editor and standalone browser receiver can play a card as FM audio and listen through the microphone. Desktop and Android provide native FM controls. Embedded music and Morse playback are separate from sending a bulletin.
- V1 reserves animation track 9 for color and 10 for progressive stroke reveal. Alpha readers show the original colors and full stroke while other animation tracks continue. [ADR 0053](docs/adr/0053-animation-color-and-path-reveal.md)
- Key-timed audio and repeated musical patterns play in both frontends. Animated WebM exports include the embedded score.
- `scribe spice2sbrd in.cir out.sbrd [--png out.png]` imports a SPICE netlist (`.cir`/`.net`/`.sp`) as a library-9 schematic that the receiver autoroutes. No format change.
- A format that renders the same on the Python reference and the Rust core. 57 conformance vectors
  (valid, invalid, truncated) check both; their SHA-256 sums are in `conformance/SHA256SUMS`.
- FM bulletins over a VHF/UHF radio with the phone's speaker and microphone (SPEC §33): the
  Rattlegram waveform, about 508 bit/s net in the default mode (a station card in 9.18 s), optional
  Reed-Solomon parity frames, Rattlegram text interop and automatic CW identification.
- Templates and themes (QSL cards, ICS forms), maps with a built-in basemap, schematics, charts, 3D
  and animation.

## Safer by default

- Starter archives admit up to 4,096 entries and 4 MiB of decoded body.
- Local template and pack references require hash pins. Caches retain distinct versions by namespace, scoped object ID and full digest.

- Boxed forms visibly mark answers cut short by the 64-line display cap. The decoded answer remains intact.

- QR and packet reassembly reject over-limit part counts or reconstructed sizes before staging. The browser checks the size of offline examples before caching them.

- Receivers validate timeline and schematic data before rendering, share a work budget across receive stages, and cap allocations at browser and compressed-frame boundaries. No wire-format changes.

- V1 readers must mark malformed fields in place and show “some fields could not be read”. Broken framing ends the card at its readable prefix with “damaged card”. Unknown framed fields skip silently. A malformed protected card is shown as unverified. [ADR 0052](docs/adr/0052-malformed-card-fields.md)

Both decoders enforce resource limits and have regression tests for issues found by fuzzing. The limits (per-chunk and per-stream decompression,
chunk count, nesting depth, allocation, render steps, drawing commands and call depth) are part of the
spec, enforced in both implementations, and tested by vectors. What is not bounded yet (input length,
wall-clock time, embedded raster size) is listed in `docs/adr/0009-decoder-resource-limits.md`.
Fuzzing is evidence of resilience, not proof of security.

## Changes visible to implementers

- Template IDs 27–255 accept v1.x additions. Frozen block generics also cover unknown one-byte IDs.
- Ext 67 carries the minimum template library version only above v1. Dictionary 7 retains the starter lineage. Alpha app updates deliver its unsigned inventory and bundled resources together.
- Cached images identify their digest algorithm. New slot type variants use versioned class 3 until their ordinary encoding has a reviewed vector.

- Decoded template JSON and conformance references include `tcrc`, the CRC of the received T payload. A form renders only when both its template ID and CRC match. No wire-format change.

- Pre-alpha correction to opcode 1A (ALPHA). Each value sets the opacity in its scope and POP restores the parent value. Cards authored for the earlier multiplicative rule can render differently.

- The starter v1 preview manifest was reissued pre-alpha with fictional examples. Older SHA-256 pins to that JSON are invalid. The compiled template pack retains its published checksum.

- The native and WebAssembly renderers now use each Hershey glyph’s left bearing, matching the
  Python reference. Existing cards can show corrected letter spacing. This intentionally supersedes
  the SVG snapshot from `90618e8` used by PR #20 with automatic map label placement disabled.

- SPEC §21: decompression is capped per chunk at `min(1 MiB, max(64 KiB, 64 x compressed size))` and
  per stream at `max(1 MiB, 64 x stream length)`; at most 16 384 chunks and 32 nested op lists; render
  limits of 5 000 000 ops, 100 000 drawn shapes and 32 nested calls.
- `spec/registry.md`, SPEC §24, §32.3.1: namespaces reserved for local/experimental and third-party
  extension ids and dictionaries; publishing authority (the registry) is separate from distribution
  (any channel, RF included, as a non-authoritative contingency); a resource that matches a trusted
  manifest can be canonical however it arrived. The alpha template library accepts only its app-bundled copy. Other unverified resources are at most provisional and isolated.
- The alpha freeze is a compatibility freeze; the permanent 1.0 freeze waits for the SMPL research
  (ADR 0010, 0011).
- Rust decoder: warns about unknown optional capability bits, as the Python decoder did.
- Credits and licences are on the app's About screen, never in cards or transmissions (ADR 0006,
  0012). The native core returns them as `credits` instead of painting them; the Python reference
  renderer still paints them.
- Docs: `ROADMAP.md`, `BASELINE.md`, `docs/adr/` (0001-0012), `conformance/README.md`.

- Proposed QUILL Testing-mode announcement for standalone IDs only, at contact end or the ten-minute interval. Settings show the complete duration for the local call, including the default Morse project address and matching ASCII record. Traffic bursts skip it silently. An over-budget standalone ID sends its ordinary call and logs the skip. [Draft ADR](docs/adr/proposed-quill-id-announcement.md)

## Alpha caveats

- HF250 V1 identifies DATA, ACK and heartbeat profiles in the protected 16-bit PHY word. The coded header stays at 440 symbols. Senders use revision 1 only for peers known to support it. Historical length-only captures remain playable using their recorded profile context.

Experimental sections may change between alphas (see `ROADMAP.md`). The FM bulletin is tested on
simulated FM and acoustic channels, not yet on a real radio. QUILL and dictionary/regional-pack
expansion are not in this release. Decoder-parity tests (PR #142), the sample-identity refresh
(PR #140) and WP2 (PR #93) are also not in this alpha. Reference-map place labels on zoomed-in
template maps can be oversized (they are sized in map units). The v0.1.0-alpha binaries still
have this limit; it is fixed on main in PR #152 and will ship in the next build. The SCRIBE viewer
workflow produces checksummed test installers for Windows, Linux, Apple silicon and arm64 Android.
Android test builds use a new signing key per workflow run.

## Under review for V1

- The alpha template library is **unsigned, app-bundled only**. App updates deliver library changes. Alpha receivers must refuse hot-loaded and OTA objects, including signed replies, and continue decoding the card.
- V1 freezes ext 69, advisory capability 524288, and the manifest’s rollover and revocation formats. Signed manifest updates begin with a later app release that ships the pinned primary and backup public keys.

- Matthew adopted hand-raise Choice A on December 6, 2026. Version-0 byte 5 b0 is an advisory hint for short chat or recovery requests. The request still costs 8 B. [Decision and compatibility vectors](docs/adr/proposed-hand-raise-priority.md)

**Draft for review.** A shared-board ADR and offline vectors demonstrate bundled marks, deterministic forks, reversible display-only hides and epoch repair. Board hide is allocated extension relation 10 (offset 3). The 14 B entry and 39 B erase-only turn retain their original prices. Matthew’s December 6 rules allow the item author or board host to hide it and log rejected hides. Operators join with their full callsign. The host assigns a short board number and a never-reused join sequence in a 28 B quote+TEXT object; later board turns use the short number, alongside regular station ID. After ten minutes unheard the board number is freed. When the host goes, the live member with the lowest join sequence takes over and designates the late-join snapshot sender. [Board proposal](docs/adr/proposed-shared-board.md)
