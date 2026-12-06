# Phase 1 editor review

The Pages editor and the web, desktop and Android versions of the #78 shell now use one editing session. A received document has two representations: its original bytes and a working Pages object model. Saving an untouched document returns a copy of the receipt. Undoing the first edit restores those same bytes. [Draft #99](https://github.com/mattdrum/Scribe/pull/99) · [Accepted baseline #92 at 7b856900](https://github.com/mattdrum/Scribe/pull/92) · [Shell #78](https://github.com/mattdrum/Scribe/pull/78)

## The six review items

| Item | Result and evidence |
|---|---|
| 1. Encoder differences and saves | **Pass.** Of the 49 differences, 38 are unsupported inputs, nine are intentional normalizations and two were encoder bugs. Re-encoding a template could deactivate a valid field binding or activate a stale one. The plain encoder now refuses both changes. On an untouched receipt, the regression makes both the plain encoder and the frame patcher throw if called. All 516 receipts still save byte-identically through each shipping codec. On an edit, the engine copies unchanged frames and preserves untouched operations, including differently encoded equal siblings, nested operations and unknown trailing bytes. [All 49 classifications](PLAIN_ENCODER_CASES.md) · [Corpus regression](audit-scripts/roundtrip.mjs) · [Frame splice and unit tests](../../app/core/src/encode/editor.rs) |
| 2. Shared engine and signatures | **Pass.** Both editors route document saves, byte exports and edit history through the same session. The packaged assets also serve desktop and Android. Cancel preserves the signed receipt. Confirm creates an unsigned edit and leaves the verified receipt available to save. Undo restores the signed receipt. Tests open an Ed25519-signed document, take both paths and verify the downloaded original again. [Session](../../app/web/document-session.mjs) · [Host regressions](../../web/smoke/shared-editor.spec.js) |
| 3. Visible mesh | **Pass.** The receiver draws mesh faces and reports projected bounds. Tests drag the visible mesh, change a vertex and check the new receiver geometry, delete the placement, then undo each step back to the original bytes and rendered SVG. All four host configurations run the same sequence. The readiness fix already in the accepted stack waits for the receiver SVG. [Receiver](../../app/core/src/r3d.rs) · [Readiness commit 93b271d](https://github.com/mattdrum/Scribe/commit/93b271da7947f0cc39775084a8958c49d390363a) |
| 4. Form data entry | **Pass.** “Fill form data” uses the shipped dictionary and revision 1 of extension 68. The test fills an ICS form, saves and reopens its value, checks the layout chunks, and saves it again byte-identically. One codec interface owns revision handling. A provisional WP2 revision-2 record opens with a newer-version, read-only notice. Its entire frame survives an unrelated mesh edit byte for byte. [Record adapter](../../app/web/form-record.mjs) · [Coordination on Niko’s #93](https://github.com/mattdrum/Scribe/pull/93#issuecomment-7451637377) |
| 5. Symbol stroke and size | **Pass.** Changing the placed symbol’s stroke from 0.5 to 3 grid units keeps the SVG line endpoints and the instance scale. Resizing to 150% changes V1 USE scale from 16 to 24 and keeps WIDTH at 6 half-units. Both edits retain the definition. The C2 art and stroke groups stay with their existing owners. [Placement inspector](../../app/web/placement-properties.mjs) · [Wire and SVG assertions](../../web/smoke/shared-editor.spec.js) |
| 6. Exchange and threading | **Pass.** The two screenshots below show the existing #78 reference controls. Exchange and threading development awaits its separate corpus and ADR. |

## Before and after

The left image in each pair comes from the accepted Phase 0 head. Desktop captures are 1440 × 900 and phone captures are 390 × 844. Both sides use the same input and theme.

| Item and action | Before | After |
|---|---|---|
| 1. Save the 110-byte receipt as a new file, Pages, desktop light | [124-byte download](phase-1-shots/01-receipt-before.webp) | [110-byte download](phase-1-shots/01-receipt-after.webp) |
| 2. Edit a signed file, desktop dark | [Edit on the baseline](phase-1-shots/02-signature-before.webp) | [Confirmation](phase-1-shots/02-signature-confirmation.webp) · [Unsigned edit and original-save control](phase-1-shots/02-signature-after.webp) |
| 3. Open the same triangular mesh, desktop light | [Baseline receiver](phase-1-shots/03-mesh-before.webp) | [Rendered mesh](phase-1-shots/03-mesh-after.webp) |
| 4. Enter an incident name, phone light | [Document details](phase-1-shots/04-form-before.webp) | [Revision-1 data entry](phase-1-shots/04-form-after.webp) |
| 4. Open a provisional revision-2 record, phone light | [Baseline details](phase-1-shots/04-newer-form-before.webp) | [Read-only version notice](phase-1-shots/04-newer-form-after.webp) |
| 5. Adjust the stroke of a symbol at 100% size, desktop dark | [Original stroke](phase-1-shots/05-symbol-before.webp) | [3-grid-unit stroke](phase-1-shots/05-symbol-after.webp) |
| 6. Inspect the existing Thread section, phone dark | [Baseline controls](phase-1-shots/06-references-before.webp) | [Review head controls](phase-1-shots/06-references-after.webp) |

For item 1 the downloaded file’s SHA-256 is `07221c021a3ab5d741abec3ae4d047024f120849bffec943afb959be568b4321`, identical to the received file. The baseline download’s SHA-256 was `552f8b9dc050174cd6e9db21530674b0478ab7215cf4bc112432479a985671ed`.

## Verification

| Suite | Passed | New since #92 |
|---|---:|---:|
| Template and input budgets | 1,281 | 0 |
| Python | 1,078 | 0 |
| Rust core, native | 128 | 3 |
| Rust, web/scribe-wasm | 6 | 0 |
| Playwright Chromium | 143 | 20 |

The 20 new browser tests cover five workflows on each of Pages, packaged web, desktop and Android. The last two use Chromium with the packaged assets and a simulated Tauri bridge, including Android’s native-save return. These tests exercise the host paths. The Android file-reopen regression also delays WASM startup and selects the saved receipt while the startup example is pending. Physical-device interaction was outside this run. The Pages build also compares native and WASM pixels and SVG, and the browser WASM passed the pinned reproducible-build check. The draft’s [Checks tab](https://github.com/mattdrum/Scribe/pull/99/checks) identifies the exact commit for the hosted jobs.

Each shipping WASM adapter passed 230 scoped edit/save/reload cases over 46 placed-object kinds, 225 direct object edits, 20 additional 3D projection edits and five shared-definition edits. The 75-byte custom symbol, compressed frames, unknown neighbours and signature decisions also run through both adapters. [Engine proof](audit-scripts/engine-proof.mjs)

## Editing boundary

- The session owns the receipt, the current revision, its selection and history. Shells obtain a working copy via `model`. Selection is a Pages object path within a revision. `command` or `update` accepts an edit, reads back the encoded result and records a successful transaction. Undo and redo restore the corresponding bytes and selection. [Session](../../app/web/document-session.mjs) · [Model and selection](../../app/web/editor-model.mjs)
- `original()` returns the received bytes. `encode()` returns the active revision. `preview()` produces transient output for an unfinished interaction. Wire provenance follows decoded chunks and operations through model copies, so unchanged material can be copied from the corresponding source. Unsupported receipts can be copied intact. [Frame encoder](../../app/core/src/encode/editor.rs)
- The form panel calls one adapter for dictionary lookup, creation, reading and writing. It uses the receiver to reopen revision-1 output. A version newer than 1 is opaque to the writer, and the session protects its frame. [Form codec](../../app/web/form-record.mjs)

## Fixture sizes and airtime

These are file sizes and mode-16 estimates from the editor’s existing airtime function. The device test and browser tests use the same checked-in [signed mesh receipt](../../web/smoke/fixtures/W1QTH-signed-mesh.sbrd). Its [SHA-256 checksum](../../web/smoke/fixtures/W1QTH-signed-mesh.sbrd.sha256) is `4af39c991ca59ff8e5f2406e594cfe557cf728dca407f8c1e02dcefcf38ee1eb`. After **Save received original**, compare the saved file with this checksum. [Fixtures](../../web/smoke/shared-editor-fixtures.js) · [Airtime calculation](../../app/web/editor-model.mjs)

| Document | Bytes | Estimated airtime |
|---|---:|---:|
| Mesh | 54 | 1.62 s |
| Signed mesh | 164 | 2.88 s |
| Symbol placement | 50 | 1.62 s |
| Received template-binding vector | 110 | 2.88 s |
| Mesh with a filled revision-1 form | 88 | 2.88 s |
| Mesh with a provisional revision-2 record | 64 | 1.62 s |

This checkpoint uses the existing V1 grammar and opens no protocol ADR. The larger shell redesign remains a separate review decision.
