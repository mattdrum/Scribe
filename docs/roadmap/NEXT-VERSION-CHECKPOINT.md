# Next-version checkpoint

Items deferred from the current release (0.2). New deferrals get appended here, under the matching area.

## Tunes library

Source: draft [#164](https://github.com/mattdrum/Scribe/pull/164), [CHECKPOINT](https://github.com/mattdrum/Scribe/blob/proposal/tunes-library-0.2/proposals/tunes-0.2/CHECKPOINT.md)

- Tunes expansion: parked. 100 tunes are in, including Happy Birthday, with occasions tags.
- Funeral March of a Marionette (Gounod, 1872): left out because its melody was not checked against a score; re-add only after verifying.
- Scotland the Brave, bars 9–10: library has "A4 G4 F#4 E4 | E4 D4 E4"; check against the thesession setting (expected A B A F# E | D D E).
- Brahms' Lullaby, bars 5–8: filled in at a glance from the Commons score; recheck.
- Londonderry Air: not compared with the 1855 Petrie print; verify.
- Bluegrass fiddle tunes: not individually checked against a score.

## App signing and store distribution

Source: draft [#165](https://github.com/mattdrum/Scribe/pull/165), [CODE_SIGNING.md](https://github.com/mattdrum/Scribe/blob/feature/free-code-signing/docs/distribution/CODE_SIGNING.md)

- Signing and store work: parked. No release, tag, Store submission or SignPath submission until Matthew says so.
- SignPath Foundation application: not submitted.
- MSIX EntryPoint fix: not yet through CI.
- Licence for the 48 ARRL numbered radiogram texts and 4 Red Cross Safe and Well messages: unknown (no open licence stated).

## Deferred from 0.2: format

Source: draft [#168](https://github.com/mattdrum/Scribe/pull/168), [vectors list](https://github.com/mattdrum/Scribe/blob/docs/adr-v02-reorganization/docs/adr/v02-reorganization/v02-06-test-vectors-and-release-notes.md)

- ADR #160 (label boxes) is still open. The other 0.2 format PRs and the card conversion are on main.
- Vectors to write: CANVAS with `npal` = 0, and H not first.
- Vectors to write: symbol page resets (chunk start, inside SYMDEF, not saved by PUSH/POP).
- Vectors to write: waypoint table (index 0 to 48 gives the same symbols as before).
- Vectors to write: SCHEM flags (hot-type value kinds, ESC forcing, IEC/NOREF/NOVAL/NOEXT).
- Vectors to write: 3D M3_PRIM face order.

## Label boxes

Source: [#166](https://github.com/mattdrum/Scribe/pull/166), [CHECKPOINT](https://github.com/mattdrum/Scribe/blob/feature/label-box-0.2/CHECKPOINT.md)

- Native 0xD1 emission and decoding: the 0.2 grammar is on main (spec/v02/opcode-map-0.2.csv lists 0xD1 LBOX), but the core still decodes 0xD1 as IMAGE and LBOX rides XOP ext 70 for now. ADR #160 is open.
- Shape-0 halo: not drawn.
- Icon in a label: drawn with the symbol's own paint, not the ink.
- Tail: the box outline is stroked across the base of the tail.
- Editor Label Box tool: no pointer drag or restyle.
- One-shot map-label groups: not unioned.
- Rust/Python map-label placement may differ (collision, multi-line MWPT).

## Fonts

Source: draft [#161](https://github.com/mattdrum/Scribe/pull/161), [CHECKPOINT](https://github.com/mattdrum/Scribe/blob/docs/adr-outline-fonts/CHECKPOINT.md), [ADR §14](https://github.com/mattdrum/Scribe/blob/docs/adr-outline-fonts/docs/adr/proposed-outline-fonts.md)

- Rust and WASM now render filled outlines for all 18 font IDs used by the 40 Art Studio styles. The full app bundles 17 pinned TTF files across nine catalog families. IDs 188 and 189 share VT323 Regular. Bundling faces from the remaining 39 of 48 families is deferred. Lite builds and unbundled IDs use the catalog’s Hershey fallback.
- Library 11 hash (§14 item 10): covers only the original 5 families, not all 48.
- `tools/build_outline_font_packs.py`: still writes the old `packs` catalog layout; a rebuild must be followed by `tools/update_outline_catalog.py`.

## Editor

Source: draft [#158](https://github.com/mattdrum/Scribe/pull/158)

- Tiled PATTERN as a fill (custom tile): no picker yet; it is only addable through "Any command…". Hatch and texture fills are built.
- Editing an existing Bézier pen path's anchors and handles: not built.
- SPICE export: not built.
- Template definition editor for new T/F chunks from scratch: not built (FIELD placement and the bundled templates work today).
- Align/distribute: not built (V1 has no align op; a UI convenience that writes TRANSLATE).
- Library 5 circuit symbol gaps (SA602, LM386, BS170, 2N2222, multi-crystal filter, logic gates, FETs, measurement instruments): pending a V1 library revision.
- Tester clip pass planned before the 0.2 tag.
- Desktop station layout (`desktop_workspace`) in the Tauri apps: deferred. The desktop, Android and iOS apps now embed the website editor (`web/dist`, #158); it has the OS open-file and Android save hooks, and the Examples gallery and custom forms, but not the desktop station layout.
- Custom forms page in the new editor (#158): deferred. It is the old Workspace page copied as is, so its header still says "Workspace" and links to the old #editor/#templates/#listen views.
- Two-file examples `qsl_fields` and `winlink_fields` (#158): deferred. The new editor opens only the main file, not their separate template file.

## ADIF to QSO report

Source: draft [#167](https://github.com/mattdrum/Scribe/pull/167), [CHECKPOINT](https://github.com/mattdrum/Scribe/blob/feature/adif-qso-generator/CHECKPOINT.md)

- LBOX labels on ADIF report cards: plain MTEXT labels by default until LBOX lands.
- Import ADIF in the editor: not added.

## 3D import and object library

Source: [CHECKPOINT](https://github.com/mattdrum/Scribe/blob/draft/import3d-library/research/import3d-draft/CHECKPOINT.md) (branch `draft/import3d-library`)

- 3D import and object library: waits on Steward.
- Library paint plans with named groups: TODO.
- Compound costs and explode: TODO.
- Contact sheets (library, primitives, glass/glow): TODO.
- Design record: TODO (a draft exists).
- Draft branch push: TODO.

## Branding (Night Field)

Source: draft [#79](https://github.com/mattdrum/Scribe/pull/79)

- Pen fix (middle stroke of the S passes in front of the pen barrel): in progress; Matthew to approve previews first.
- Regenerate every platform's icons and splash after the pen fix lands: waiting on the fix and approval.
- Deferred from the #79 main merge (Dec 8, 2026):
  - `.sbrd` / `.scribe-asm` exports of the SCRIBE icon, mark, lockup and startups still use the old art (the SVG importer drops the weave's clip paths).
  - Shipped `-light` mark and lockup files are stale (light mode is dropped; remove or regenerate).
  - README "Project media" showcase section from #79 was not carried over.
  - iOS splash wiring not checked (icon set only).

## Sample forms

- Distinct layouts for the three custom forms (Field Day log, Weather spotter, Net check-in) from closed #140.
- Starter-pack ideas from closed #140: a time-capsule card, a Field Day handoff card, and a logo slot on starter templates.

## Wiki publish

- Preserve old wiki section links when the wiki is next published: alias unchanged headings, add pointer pages for moved sections, and CI-check the legacy link set. Redo against current pages; the method and the 201-link map from closed #122 are on branch docs/live-wiki-publish-readiness (see LIVE_WIKI_PUBLISH_READINESS.md).

## Map page

- Offline Map page for web and Android from closed #105: plot received waypoints, routes, tracks, areas and form locations with receipt history; forward originals byte for byte or send a summary card linking to sources. Proposal and its five open questions: docs/editor/MAP_PAGE_PROPOSAL.md on branch of #105. A per-entry source link in summary cards, if needed, is an additive ADR. Starting to retain received cards verbatim earlier keeps history available.

## Send/Reply follow-ups

- Designer photo size presets: default ~1 KB AVIF (144x172), tiny ~400 B WebP (88x105), from the Dec 13 photo ladder test.
- Update the starter cost generator to respect the published Starter-Pack wiki redirect so the pack check passes.
- Send and reassemble multiple QR codes for cards larger than one 2,953-byte level-L code when the Rust core supports §17 sequences.
- Add a “please repeat” reply listing the missing pieces of a partial receive.
- Store received SNR per card so the existing Reply report hook can use it.
- Add the one-tap Received acknowledgement button.
- Add a received-card store in `web/` (`web/history-threads.mjs` already groups cards into threads).
- Normalize grid or latitude/longitude input in the Fill location field.

## Deferred from 0.2: conversion leftovers (Slice 5)

- Gallery cards holiday_qsl and pota_spot embed time-dependent data, so their generators do not reproduce the committed cards. They were converted by the migrator, not regenerated. Make the generators deterministic.
- The sfsim sample outputs were converted but not regenerated.
- README cost baselines still quote the old LZHUF sizes (no LZHUF tool on the build box); re-measure them where the tool exists.
- The gallery hero generator text (Demo Ops) differs from the committed hero (Michael), and the schematic.png and schematic.svg gallery outputs drift between machines (these were already so on main).
- `tools/build_starter.py` deletes samples/starter/art and regenerates the badge even when nothing changed, and docs/wiki/Starter-Pack.md is a stub on main.
- Turn on `reject_alpha` once nothing should read 0.1 cards.


## Deferred from 0.2: Slice 6c status (Dec 13, 2026)

Done in 6c: custom-form app UI for ext 68 rev 3 (role picker, record sent with the drawing at Review & send, receive/reopen/reply/export CSV and JSON) and regeneration of the samples, ids and signatures with the trims (tools/trim_samples.py).

Still deferred:
- Compression option (a), next version: C zstd in the core with Python/native/WASM byte parity (spike and go/no-go).
- Station groups and state for To-you matching are stored in the station profile but have no editor UI yet.
- Android WebView check on a device (empty card, custom-form receive/export through the native file picker); the debug APK and adb were not available locally.
- Desktop (Tauri) open of `.scribe-bundle` is unverified: the Tauri crate cannot build offline here, so it needs a desktop CI or device check.
- Tester clip of the custom-form flow and the regenerated samples.


## Deferred from 0.2: Slice 7 (Dec 14, 2026)

- HATCH style 9 (stipple hatch); stipple stays TEXTURE 58 with a seed.
- Texture ids above 127 (2-byte ids) and the candidate later rows listed in v02-09 section 5.1.
- M3PAINT (0xDB), 3D texture mapping, face groups and the painter's-sort tie-break (Slice 8).
- Weak library rows: map-inundation vs map-water, section-liquid. Texture TFX motion beyond the stored speed field.
- Lite: texture and conic flat-average fallback is the only Lite behaviour built; native Lite family T is not.


## Deferred from 0.2: Slice 7b (Dec 14, 2026)

- Value-map sources 2 and 3 for line styles: they parse and round-trip but do not drive drawing in 0.2.
- The animation track override of line-style properties (TRACK property 9) is not built.
- Slice 7b is complete (7b-1 to 7b-4).
- Line-art library 17 size: many recipes store traced, flattened outlines as expressions (1.31 MB raw, about 110 KB compressed in the core). Re-authoring them as compact procedural recipes would shrink the library and speed up expression evaluation.
- Resolved in Python and Rust. Paint splits preserve sharp rail joins (#264), and filled road gradients follow the selected direction and start point on closed paths (#265).

## Deferred from 0.2: design cleanup (Dec 14, 2026)

- 3D authoring (SPA-78): no editor tools for the nine 3D commands (M3_LATHE, M3_EXTRUDE, M3_MESH, M3_WIRE, M3_PLACE, M3_REPEAT, M3_CAMERA, M3_LIGHT, M3_DRAW). There are no editor tools for them yet.
- Full tune editor: not built; there are no editor tools for the audio and tune commands beyond step 5's library tunes and tones.
- Pattern along a path (ADR 0016 section 5): not built as an editor tool.
- Map pin size: the editor's pin size controls were disabled placeholders and have been removed. The planned PINSIZE drawing state (0x1D) is not decoded or drawn by the core yet, so pin size needs that first.
- SHIFT auto-pick: skipped in #269 because it made 4 cards larger after zstd (the guard compares only against the untrimmed document); revisit by comparing against the previous trim.
- Map region picker (#221, step 3, PR #272): the region can be set by dragging a rectangle on the map and zoomed with + and − buttons, and the map-tool drag still pans it. Panning and zooming the region with the selection handles is not built yet.

## Decisions (Dec 14, 2026)

- The "Any command…" inserter stays as a hidden Advanced fallback after step 5, for the leftovers (3D and full tunes until next version) (Matthew, Dec 14, 2026).
- The visual map region picker (#221) is part of 0.2 step 3, with the map add-ons picker (#222, the basemap dropdown, also folds into step 3).
- Designer field placeholders (each field shows its name as faded text in the Designer only; never saved or sent) are part of 0.2 step 4. They are not the template editor above.

## Deferred from PR #272 (Dec 15, 2026)

- #273: remaining cosmetic map-label differences between the editor preview and the Python renderer.
- #274: adding a map add-on to a map inside a PUSH group uses absolute indices instead of PUSH-relative ids (Codex 4933244090, web/app.js:7044).
- #275: enclosing transforms are applied more than once across nested PUSH paths (Codex 4933244100, app/web/editor-model.mjs:1265).
- #276: inherited map options are not kept across maps that have no MOPT (Codex 4933244114, web/map-addons.mjs:266).

## Art Studio

- Vary the rigs on the holiday and newer Art Studio cards (e.g. handheld on Easter, boatanchor on Christmas, SDR on New Year's).

## Art Studio picker (Dec 30, 2026)

- The browser preview now draws card lettering, including callsigns in Roboto Slab Bold (font 105), with the same filled glyph paths as the native renderer.
- Two #316 render nits were rechecked on current main and no longer reproduce: the fallback notice "Shown with the default style." sits above the callsign without overlapping it, and the Field Day radio frequency has a clear gap from the S-meter.
