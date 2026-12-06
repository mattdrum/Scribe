# SCRIBE designer audit · Phase 0 decision

Matthew approved keeping the #78 shell and evaluating the Pages object model at `d4f2d997`. **The model meets the tested V1 persistence and transaction requirements with the receipt-preserving adapter. Adopt it as the one engine for both entry points.** The shipping editors still need to be connected to it. Phase 0 ends here for Matthew’s second review.

[Engine contract and proof](ENGINE_EVALUATION.md) · [186-row coverage matrix and family counts](COVERAGE_MATRIX.md) · [13 stroke groups](STROKE_INVENTORY.md)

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

## Ten issues in review order

| Priority | Reproduce and observe | Proposed change and evidence |
|---|---|---|
| 1 · P0 | Open the signed vector on Pages main and change an object. The production writer removes SIG when constructing the edited document. There is no confirmation at that edit boundary. | Route all writers through the shared signed transaction. The candidate now verifies both answers and keeps the original. [Verification status](audit-shots/pages-main-desktop-dark-08-signature-status.png) · [Regression](../../web/smoke/phase-zero-engine.spec.js) |
| 2 · P0 | Open the 75-byte custom symbol on #78. Drag the ellipse at its displayed centre. Save returns the exact imported bytes. | Adopt Pages selection and command resolution inside #78 and retire the flat App writer after both entry points pass. [Reopened symbol](audit-shots/app-78-desktop-light-02-reopened-symbol.png) |
| 3 · P0 | Choose New on a 390 × 844 phone. The Pages main canvas begins at y=3,279. On desktop the tool controls begin below the initial tool-column viewport. | Keep #78’s canvas-first layout and visible tool access. [Pages phone](audit-shots/pages-main-phone-dark-01-new.png) · [#78 phone](audit-shots/app-78-phone-light-01-new.png) |
| 4 · P0 | From New, look for path splines, audio notes, animation tracks or 3D geometry. The receiver can preview many imported examples. None of the three tool palettes offered a complete workflow for creating and explaining these families. | Retain the proposed family flyouts and dedicated editors. Give each tool a plain-language topic and a working example. [#78 workspace](audit-shots/app-78-desktop-dark-01-new.png) · [Counts by family](COVERAGE_MATRIX.md) |
| 5 · P0 | Select a Pages-made ellipse or chart. The popover says PUSH and covers the selected object. Properties asks for rotation in units of 1/1024 turn. | Put plain names, degrees and scale percent in the docked inspector. Keep raw V1 fields in Advanced. [Symbol properties](audit-shots/pages-main-desktop-light-02-symbol-properties.png) · [Chart popover](audit-shots/pages-main-desktop-dark-03-chart.png) |
| 6 · P1 | Draw the three MLINE modes through the same endpoints. Modes 1 and 2 follow the same curve. A synthetic PATTERN used only for a stroke is invisible and several hatch variants coincide. A mesh produces a diagnostic. | Track these as receiver correctness issues. Gate each affected swatch on a discriminating pixel or geometry test. [Map lines](audit-shots/pages-main-desktop-dark-06-map-lines.png) · [Stroke paints](audit-shots/pages-main-desktop-dark-07-stroke-paints.png) |
| 7 · P1 | Place two resistors and connect their pins in Pages. It takes a separate circuit, part, coordinate and connection flow. In either App, the integrated Schematic tool and the four builder exports are absent. | Share the Rust circuit operations and put part selection, repeated placement and wiring together in Circuit. [Two-part circuit](audit-shots/pages-main-desktop-dark-05-circuit.png) |
| 8 · P1 | Place a pin and path in a new map. They create the default regional frame. In both Apps, dragging either saved geographic object failed to change its target operands at the placement points. | Make region and projection the first Map choices. Pick objects and edit positions relative to that frame. [Current tool surface](audit-shots/app-78-desktop-dark-01-new.png) · [Map exercise](audit-scripts/workflows.py) |
| 9 · P1 | Place Chart from blank. Saving yields a generated six-point series. Repeating the tool repeats the preset data. | Put a series table and data editing beside the chart preview. [Chart](audit-shots/pages-main-desktop-dark-03-chart.png) |
| 10 · P1 | Open a fresh #78 profile on a light OS. It defaults to System. Both main editors ignore the light OS preference. | Use Dark on first load and retain #78’s explicit Light and System choices and four palettes. Keep application appearance separate from card palette policy. [#78 Light](audit-shots/app-78-desktop-light-01-new.png) · [Pages on a light OS](audit-shots/pages-main-desktop-light-01-new.png) |

Lower priority, the Pages export/reset controls and several tools share crowded panels. Give Export visual priority and place reset behind an explicit destructive action when the shell is integrated. [Desktop layout](audit-shots/pages-main-desktop-dark-01-new.png)

## Authoring exercises

Starting from New, the probe drove Text, Line, Polyline, Rectangle, Ellipse, Arc, Arrow, Icon, Chart, QR, Image, Dimension, Pin and Path on each of the three editors. It decoded downloads and exercised Select on the saved App objects. The target moved and could be deleted in 12 of 14 App cases. Pin and geographic Path failed those checks. Pages changed text in Properties. All three restored text with undo/redo, reopened the downloaded text file byte-for-byte and exported a file with a PNG signature. The three complete runs reported zero uncaught page errors. [Workflow script](audit-scripts/workflows.py)

| From a blank document | Pages main | App main | App #78 |
|---|---:|---:|---:|
| Outlined QSL card with W1QTH, W4XAB and report 599 | 148 B · 2.88 s | 89 B · 2.88 s | 89 B · 2.88 s |
| Text only | 67 B · 1.62 s | 43 B · 1.62 s | 43 B · 1.62 s |
| Map with pin and path | 103 B · 2.88 s | 88 B · 2.88 s | 88 B · 2.88 s |
| Two 1 kΩ resistors with one pin-to-pin net | 67 B · 1.62 s | No Schematic tool | No Schematic tool |
| Pages-made custom ellipse | 75 B · 1.62 s | Renders the import | Renders the import |
| Reply to the new card | Outside the Pages drawing workflow | 37 B · 1.62 s | 37 B · 1.62 s |

Airtime uses the shared mode-16 calculation. On these examples 1.62 s is one frame and 2.88 s is two. The compact card workflow also emitted extension 67 through each surface. Both Apps inserted dictionary equipment and term extensions 65 and 66, added a second D pass through Layers and inserted a block. On Pages, two taps reused symbol 128. The App Icon tool cycled 128–135 and returned to 128 only on tap nine. The App native text tool uses a placement prompt. Pages has a dedicated existing-text field. [Secondary UI checks](audit-scripts/secondary.py) · [QSL from scratch](audit-shots/pages-main-desktop-dark-04-card.png)

**What works well.** #78 puts the canvas high enough on the phone, remembers the appearance selection and separates Details, Insert and Dictionary. Pages can select transformed objects and manipulate their properties in the command tree. Its circuit builder preserved actual electrical connectivity. The common receiver and byte/airtime calculation made the two editors’ outputs directly comparable.

## Coverage, taxonomy and performance

The matrix contains 2,232 ratings. Browser evidence includes **1,116 file opens**, one witness and one control per row per editor. Pages exposed 48 numeric property edits whose changed operands survived a download. The matrix reports partial coverage when only some fields or modes worked. In particular, “no preview” for a private opcode or isolated capability mask can be correct behavior. [Full inventory, methods and family gap counts](COVERAGE_MATRIX.md)

- **QSL and symbols.** Keep Make symbol accessible from a canvas selection. Add the created definition to the same searchable picker used for subsequent placements. The operator who just drew a card should be able to choose that same symbol twice.
- **Map.** Enter Map through frame and region selection, then choose marks, paths or labels. Keep great-circle, rhumb, route, track and range rings in that context. A navigation line needs a map-aware preview.
- **Circuit.** Enter through part selection or connect pins. Place rail glyphs with power parts. Put junction/hop display and explicit/free wires with connections. Leave a bus out of the V1 wire picker.
- **Common stroke controls.** Offer colour, width, dash and ends first. Leave raw lengths, cap/join, dash offset and paint type in Advanced. Acknowledge line-paint receiver gaps in the picker until the receiver implements them. Object naming, connector glue and other changes to V1 remain ADR proposals for the phases that need them.
- **Phase order.** In Phase 1, wire the shared transaction, selection and confirmation into both entry points before porting more tools. Exercise both entry points against the same regression suite before retiring the second writer. Keep visual mesh editing contingent on a working renderer. No template, style or format change is needed for this evaluation.

**Proposed interaction budget.** On the largest bundled example by byte count, target p95 under **50 ms** from an input or drag event to the second animation frame, with a saved edit at the end. In 1440 × 900 headless Chromium, Pages’ 1,007-byte hero yielded 31.5 ms for 17 input events and 16.7 ms for 22 drag events. App main and #78 used the 813-byte tower drawing and yielded 16.6 and 16.7 ms for 22 drag events each. The App text prompt accepted and saved a placement, but its native dialog does not expose per-keystroke browser events. Pages timing used the Draw label input. This is a local desktop baseline. Measure real inspector typing, low-end phone latency and large history memory in the integration. [Benchmark](audit-scripts/secondary.py)

## Verification and reproduction

| Local gate on the Phase 0 stack | Result |
|---|---|
| Template and input budgets | 1,281/1,281 passed |
| Python reference and transport tests | 1,078 passed, four warnings |
| Rust core / web WASM | 125 / 6 passed |
| Pages parity build | Completed, native and WASM pixel and SVG comparisons passed |
| Chromium smoke | 123 passed, including the corpus/edit regression and native signature dialog |
| Phase 0 readiness fix | Separate commit `93b271d` waits for the rendered receiver SVG. It carries no sample-size constant. |

Use main `3f04a45f1cf2e580756030aa5191664c5f8bf0ba`, #78 `1f9ccefe274fd9bc20605c7b53d590f1de3211b2` and the Phase 0 stack based on forward merge `9d3819731d3300618f461cdd4a01639e2a57c109`. Build the two Pages checkouts with `node web/build.mjs --skip-test`; use `--parity` for the native comparison. Serve merged Pages on 4173, main Pages on 4174, merged App on 4187, main App on 4188 and #78 App on 4189. The App document roots are the respective `app/web` directories. The Pages roots are `web/dist`.

From the merged checkout, with web’s Playwright dependency, Python Playwright, Chromium and zstd installed, the audit scripts can be replayed as follows. Set `CHROME` to the system Chromium path when using a system browser. The workflows stay on loopback and use file or offline audio output. Gray blocks in the original layout screenshots mask stock sample tiles and station fields.

```sh
mkdir -p /tmp/scribe-editor-review
export AUDIT_OUT=/tmp/scribe-editor-review
python -B docs/editor/audit-scripts/layout.py
python -B docs/editor/audit-scripts/selection.py
python -B docs/editor/audit-scripts/workflows.py > "$AUDIT_OUT/workflows.jsonl"
python -B docs/editor/audit-scripts/secondary.py > "$AUDIT_OUT/secondary.jsonl"
python -B docs/editor/audit-scripts/receiver-shots.py
for editor in Pages App App-78; do
  node docs/editor/audit-scripts/browser-matrix.mjs "$editor" "$AUDIT_OUT/$editor.json"
done
node docs/editor/audit-scripts/strokes.mjs > "$AUDIT_OUT/strokes.json"
python docs/editor/audit-scripts/matrix-report.py "$AUDIT_OUT"
node docs/editor/audit-scripts/roundtrip.mjs
node docs/editor/audit-scripts/engine-proof.mjs
```

**Checkpoint 0 is ready for review.** The draft stays stacked on #78. Phase 1 begins only after Matthew’s written approval on the PR.
