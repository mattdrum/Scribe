# Proposed release plan for schematic and map symbol artwork

[Issue #195](https://github.com/mattdrum/Scribe/issues/195) · Draft for review. No registrations, default changes or release authorization.

## Compatibility decision

Publish a second version of each affected library. Keep the existing bodies available alongside the new ones. Keep the meaning, placement, scale, waypoint index, aliases and on-air number of each symbol. In particular, a schematic junction stays distinct from a circuit component in library 9.

| Library | Frozen v1 hash4 | Proposed version | Legacy USE → 0.2 global ID | Artwork and acceptance check |
| --- | --- | --- | --- | --- |
| 5 schematic | `8fc6ef9f` | 2 | 277 → 7061 | Use the wire ink at the intersection. Select B at 13 px (radius 5 in symbol units). Keep radius 3 at 26 and 44 px. |
| 10 map-symbols | `e76b2226` | 2 | 544 → 5129 | Use the revised dish with a single feed arm, two signal arcs and a stand in theme ink at 26 and 44 px. |
| 10 map-symbols | same | 2 | 547 → 3210 | Retain the open ladder, cab window, beacon and separate wheels at 26 and 44 px. |
| 10 map-symbols | same | 2 | 555 → 1564 | Keep the three fork tines, curved knife blade and separate handles at 26 and 44 px. |

The [library registry](../../spec/appendix-libraries.md) and [0.2 crosswalk](../../spec/v02/use-legacy-remap-0.2.json) supply the identities above. The [field icon proposal](proposed-field-icon-families.md) and map review sheets show candidates. Their embedded drawing costs do not predict the cost of a registered USE.

## Current compatibility evidence

The [eight v1 compatibility cards](../../conformance/app/v1-symbols.md) cover ordinary USE, waypoint records, both grammars, both header styles and both paper colours. Python, Rust and browser tests check them before any v2 artwork is registered. The checks preserve existing v1 rendering, including the original contrast problems.

The [reference check](../review/symbol-library/check_approved_artwork.py) replaces the four explicit v1 pins (libraries 1, 3, 5 and 10) with set 1 in memory. Re-encoding reproduces the matching original byte for byte on both papers. Explicit headers add 17 bytes in grammar 1 and 18 bytes in grammar 2 for these cards. Measure again with the final library list before release.

## Candidate review

The [comparison drawing and measurements](../review/symbol-library/README.md) use only local definitions for the four candidates. On plain dark paper the proposed dish ink raises the solid colour contrast ratio from 1.32 to 13.22. Over maps, page colours alone left 30 of 72 placements without a single pixel reaching 3 to 1 contrast. Choosing between two inks using the local background avoided that result across these samples.

The [receiver comparison](../review/symbol-library/README.md#when-the-receiver-has-different-map-tiles) holds the sender's paints fixed. Single ink lost all qualifying pixels in 166 of 432 placements. A two-tone casing retained contrast for every tested standalone use and waypoint, but a 13 px face took 16 px. The first compact white-on-navy candidates were hard to recognize. The [redrawn dish, fire engine and utensils](../review/symbol-library/README.md#revised-13-px-artwork) passed the actual-size recognition review. Use these three 13 px designs as the compact reference for library 10. At pixel centres, each revised mark occupied 13 × 13 px in both placement paths and retained at least 62 qualifying pixels on these backgrounds.

The [off-centre waypoint trials](../review/symbol-library/README.md#waypoint-alignment) preserved the 13 × 13 footprint in all 144 cases after aligning only the artwork. Keep geographic coordinates unchanged. Evaluate alignment at the final display scale before adopting any placement rule. The trial covers a fixed 1× canvas.

The [junction and larger outlines](../review/symbol-library/README.md#junction-and-larger-outlines) show the selected bold dot beside a crossing and the earlier fine dot. All three revised outlines passed recognition review at 26 and 44 px on light and dark paper. Use the New 26 and New 44 columns as the large references for library 10.

The [new map trials](../review/symbol-library/README.md#larger-outlines-on-maps) favour a two-tone casing and wider strokes for waypoint artwork. Test 1.25 px strokes at 26 px and 2 px strokes at 44 px in the versioned design. Verify recognition inside the frame separately. A contrasting frame can surround a barely visible symbol.

## Proposed size selection

Resolve the document's library version first. Leave v1 and document-local definitions alone. For a v2 symbol use its nominal box after authored transforms and placement scale, before viewport zoom or device scaling. Use the shorter side for a nonuniform scale. Keep the anchor fixed. Opening a drawing at a different zoom must not switch its artwork.

Use the [8 px Draft column](../review/symbol-library/README.md#default-8-px-waypoints) for the three map symbols at the default waypoint size. All three passed recognition review at 8 px on both papers. The [scale check](../review/symbol-library/README.md#scope-of-the-recognition-decision) confirms that GEOMARK maps the existing 32-unit box to 8 units at quarter scale. Preserve that footprint. Keep explicit marker sizes and frames in the placement layer.

Use the 13 px map tile at 13 units. Test both compact designs between 8 and 13 before choosing a transition. Scaling down the 13 px artwork merged fork tines in the aligned samples. Above 13, try the larger outlines. For the schematic junction, try B through 13 and radius 3 above it. Review sizes below 8, intermediate sizes, fractional offsets, rotations and nonuniform placements before generating hashes. The transition rules are proposals. The map reviews cover 8, 13, 26 and 44 px on a 1× canvas. Library registration and release timing remain open.

## Implementation sequence

1. Freeze byte and render fixtures for set 1, explicit v1 headers, standalone USE and map waypoint references. Capture both grammars, the four symbols and at least one unchanged neighbour in each library. Preserve the original template pack and its CRCs.
2. Separate version selection from symbol lookup. Resolve by document, library ID and version in Python, Rust, browser WASM and editor previews. Key cached definitions by version too. Preserve user definitions and all existing crosswalk entries. Test alternating v1 and v2 documents in one receiver session.
3. Start v2 from the v1 definitions. Limit changes to the four symbols above. Use the [8 px waypoints](../review/symbol-library/waypoints.py), [13 px references](../review/symbol-library/small_symbols.py) and [junction and larger artwork](../review/symbol-library/large_symbols.py). Pin how inherited ink resolves for plain USE and waypoint renderers. Test a document with custom palette slots. Avoid dependencies on unannounced colours.
4. Generate the candidate digests after artwork review. Library 5 hashes sorted, encoded schematic definitions in [libs.py](../../scribe/scribe/libs.py). Library 10 uses the registered symbol table hash in [maps.py](../../scribe/scribe/maps.py). Store both versions separately and compare independently rebuilt digests before updating the registry, generated receiver tables and chooser. Never overwrite a v1 pin.
5. Ship dual-reading receivers first. Enable explicit opt-in for new drawings only after the compatibility checks pass. Use `libset = 0` and list every required library with its version and two-byte hash prefix. Keep set 1 and the implicit default on v1. Preserve four-byte REQLIB pins where used. Do not silently upgrade a received card on edit, copy or save. An explicit upgrade must preview all affected uses in the document together.

## Release checks and rollback

- Compare v1 bytes and render goldens with the frozen baseline. Check explicit v2, mixed library versions, missing v2 and wrong-prefix fixtures. A v1-only reader uses its local art and shows the [library mismatch notice](../../spec/scribe-1.0.md#19-mismatch-algorithm). Preserve the unknown-symbol placeholder rule.
- Compare both themes at 8, 13, 26 and 44 px on plain paper and the four map backgrounds in the [review gallery](../review/map-site/MAPS.md). Check grayscale, contrast, clipping, anchor position and recognition. Require visual sign-off on the four final candidates. Record before/after images, explicit-header overhead, receiver bundle growth and unchanged template budget results.
- Publish the final hashes, fixture results and a release note together. If a regression appears, disable v2 authoring, keep both readers and ship a subsequent version for any changed published bytes. A rollback must still open already-issued v2 cards.

Proposed release note — Explicit v2 schematic and map libraries improve junction and dish contrast and redraw fire engine and restaurant symbols. Existing cards keep their original artwork on receivers with both versions.
