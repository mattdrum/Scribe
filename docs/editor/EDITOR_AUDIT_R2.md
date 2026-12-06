# SCRIBE designer audit · Phase 0 decision

**Matthew’s decision is needed on the editing engine.** Keep the #78 shell and Git base. I propose using the existing Pages object model for selection, transforms and symbol instances inside that shell, with one set of schematic editing functions from the Rust core. The branch-base check in §3.1 calls for a pause here. This is an interim audit.

## The file that exposes the difference

1. On Pages main, choose New, draw an ellipse from (160,128) to (288,224) and choose Make symbol. Save it. The 75-byte V1 file contains a symbol definition and an instance at local (0,0), translated to (224,176). The meter reads 1.62 s, one frame in mode 16.
2. Reopen it on Pages and click the ellipse. Change the scale to 32 and rotation to 256. Saving and decoding gives the same symbol ID, a doubled scale and a quarter turn. The merged Pages build also passes.
3. Open the original 75 bytes in the #78 App. The ellipse appears in the same place. Click its centre with Select. Delete stays disabled. Drag by (50,30). Undo stays disabled and Save returns the exact original bytes. Place a fresh Icon at (440,344) on the same canvas. Selecting it enables Delete.
4. Repeat on the merged App. The imported instance and positive control behave the same way. App main also saves the original bytes after the drag. Its enabled buttons alone do not establish a successful move.

[Reproduction script](audit-scripts/selection.py) · [Pages properties](audit-shots/pages-main-desktop-light-02-symbol-properties.png) · [#78 reopened ellipse](audit-shots/app-78-desktop-light-02-reopened-symbol.png)

The App picks an object by drawing-chunk index and flat opcode index. Its USE hit test compares the pointer with the local point in the opcode. It never applies the enclosing translation. In this file those positions are 224 units apart horizontally and 176 vertically. Pages retains the scope in the command tree and measures geometry under its current transform. Moving the App hit box for this one case would still leave nested groups, repeated instances and component selection to reconcile. [App hit testing](../../app/web/editor.js) · [Pages object model](../../web/model.js)

The Pages circuit builder depends on four functions to list parts, create a schematic, inspect it and apply changes. The browser probe found all four on Pages and none in the shipped App WASM exports. The App does expose dimension movement. The underlying schematic operations already exist in Rust. An implementation can share them while keeping a single selection model and the current V1 encoding. [Pages bindings](../../web/scribe-wasm/src/lib.rs) · [App bindings](../../app/core/src/lib.rs) · [Rust schematic editor](../../app/core/src/schem/editor.rs)

## Layout and appearance

Measurements are CSS pixels from the top of the document after New. Desktop was 1440 × 900 and phone was 390 × 844. Each cell was checked with Dark, Light and System, using OS emulation where the editor has no appearance picker. Pages desktop has a separately scrolling tool column. Its tool position is measured before scrolling that column.

| Target | Canvas top, desktop | Canvas top, phone | Tool controls top, desktop | Phone document height | Fresh appearance |
|---|---:|---:|---:|---:|---|
| Pages main | 65 | 3,279 | 1,251 | 4,541 | Fixed dark |
| App main | 465 | 878 | 67 | 3,428 | Fixed dark |
| App #78 | 373 | 189 | 220 | 1,424 | System |
| Pages after merge | 65 | 3,338 | 1,309 | 4,600 | System |
| App after merge | 373 | 189 | 220 | 1,424 | System |

On #78 the phone canvas fits above the fold and the compact tool chooser is visible. The desktop inspector separates Details, Insert and Dictionary. Both Apps expose 16 tools, including Pan and Dim. Pages exposes 16 with Schematic in place of Pan. On #78 both explicit modes survived reload and System followed a change from light to dark on both viewports. The sampled animation frames around first paint agreed with the settled body colour on reload. These samples cannot detect a flash between frames. The 30 local layout runs produced no console errors or uncaught page exceptions.

[Layout script](audit-scripts/layout.py) · [Pages main phone](audit-shots/pages-main-phone-dark-01-new.png) · [App main phone](audit-shots/app-main-phone-dark-01-new.png) · [#78 phone, Light](audit-shots/app-78-phone-light-01-new.png) · [#78 desktop, Dark](audit-shots/app-78-desktop-dark-01-new.png)

## Findings in priority order

| Priority | Reproduce and observe | Suggested change |
|---|---|---|
| P0 | Open the Pages-made symbol in #78 and drag its visible centre. The saved bytes are unchanged. | Share transformed selection, object identity and mutation across both surfaces. |
| P0 | Open New on a phone. Pages main places the canvas at y=3,279. App main puts it at y=878. | Carry forward #78’s canvas-first phone layout. |
| P0 | On main, switch the OS scheme to Light. Both editors remain dark. Open Appearance on a clean #78 profile with a light OS. It selects System. | Retain #78’s picker and four palettes. Change the fresh default to Dark in Phase 1. |
| P0 | Select the ellipse on Pages. Rotation is labelled “1/1024 turn” and scale “16 = 1×”. | Show degrees and percent in the main inspector. |
| P0 | Choose Schematic on Pages. Inspect the App toolbar and the two actual WASM interfaces. The App lacks the four builder operations. | Share the Rust functions and the component-selection contract before moving the inspector. |
| P1 | Open New on Pages desktop and look for Draw. It starts below the 900 px viewport inside the left column. | Give draw tools a visible dock. |
| P1 | Run the merged smoke suite. The multipage form test stops while waiting for a 497-byte landing sample. The served file is 496 bytes. | Wait until the receiver has loaded a document. Check the form's bytes after opening the form. |

The remaining workflows, including map construction and the full line-and-stroke inventory, need further hands-on testing. A taxonomy proposal from the measured workflow is to keep Make symbol discoverable from the selection as well as under Symbols. Reusing a drawing starts on the canvas. The map and circuit taxonomy walks are pending.

## Coverage and verification

[Coverage matrix](COVERAGE_MATRIX.md) inventories 186 rows and distinguishes observed results from pending cells for each editor. The field grammar was compared with the local Python registry. Full family gap counts, the ten-issue checkpoint ranking and a performance budget are pending the remaining exercises.

| Local check on the merged revision | Result |
|---|---|
| Pages builds, main and merged | Both completed with wasm-bindgen 0.2.100. Optional wasm-opt was absent. |
| pytest | 1,078 passed, four warnings |
| Rust core | 125 passed across unit and integration binaries |
| Rust web/scribe-wasm | 6 passed |
| Template budgets | 1,281 of 1,281 passed |
| Chromium smoke, tracked suite | 120 passed, 1 failed |
| Isolated smoke diagnostic | The failing test passed with its landing readiness assertion changed in a temporary copy. The tracked suite retains the failure. |
| New audit checks | 30 viewport/scheme runs. Cross-editor selection replay on five surfaces. No new production-suite tests. |

The landing sample was 497 bytes in #78 and is 496 bytes on main. The failing assertion is in [workspace.spec.js](../../web/smoke/workspace.spec.js). It runs before the generated form is loaded on Pages. The temporary diagnostic used the same form, receiver and downstream assertions. A tracked test fix needs a separate scope decision under the docs-only rule for Phase 0.

## Reproduce the runs

Check out main at `3f04a45f1cf2e580756030aa5191664c5f8bf0ba` and #78 at `1f9ccefe274fd9bc20605c7b53d590f1de3211b2` in separate directories. The audit merge is `9d3819731d3300618f461cdd4a01639e2a57c109`. Build main and merged Pages with `node web/build.mjs --skip-test`. Serve these directories on loopback.

| Port | Directory |
|---:|---|
| 4173 | Merged web/dist |
| 4174 | Main web/dist |
| 4187 | Merged app/web |
| 4188 | Main app/web |
| 4189 | #78 app/web |

From the audit checkout, run the two scripts below with Python Playwright installed. Set `CHROME` to a Chromium executable if using a system browser. The scripts print JSON lines and write the screenshots under `docs/editor/audit-shots`. Screenshots use a blank drawing or the synthetic ellipse. Gray blocks conceal existing sample tiles and station fields while preserving their space in the layout.

```sh
python -B docs/editor/audit-scripts/layout.py
python -B docs/editor/audit-scripts/selection.py
```

The forward merge kept #78’s HTML shell byte-for-byte, including its empty station fields. The FM preview conflict retained #78 navigation and the incoming placeholder. The audit changes after the merge are confined to this documentation, its measurement scripts and screenshots.

**Decision requested on the draft PR.** May Phase 0 continue on #78 with the Pages object model evaluated as the shared editing engine inside its shell? The smoke readiness assertion also needs a separate test-only correction before Checkpoint 0 can be green.
