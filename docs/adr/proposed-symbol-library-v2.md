# Proposed release plan for schematic and map symbol artwork

[Issue #195](https://github.com/mattdrum/Scribe/issues/195) · Draft for review. No registrations, default changes or release authorization.

## Compatibility decision

Publish a second version of each affected library. Keep the existing bodies available alongside the new ones. Keep the meaning, placement, scale, waypoint index, aliases and on-air number of each symbol. In particular, a schematic junction stays distinct from a circuit component in library 9.

| Library | Frozen v1 hash4 | Proposed version | Legacy USE → 0.2 global ID | Artwork and acceptance check |
| --- | --- | --- | --- | --- |
| 5 schematic | `8fc6ef9f` | 2 | 277 → 7061 | Fill the existing radius-3 junction with line ink. Keep its centre on the wire. Verify joined wires and an unjoined crossing side by side. |
| 10 map-symbols | `e76b2226` | 2 | 544 → 5129 | Draw the dish rim, feed and mast with theme ink. Keep the bowl visible on dark paper. [Review sheet](../review/map-site/sheets/marker-544.png) |
| 10 map-symbols | same | 2 | 547 → 3210 | Separate the fire engine's cab, ladder and two wheels. Check recognition without the red accent. [Review sheet](../review/map-site/sheets/marker-547.png) |
| 10 map-symbols | same | 2 | 555 → 1564 | Separate the fork tines, stem and knife silhouette. Check the space between utensils at the smallest size. [Review sheet](../review/map-site/sheets/marker-555.png) |

The [library registry](../../spec/appendix-libraries.md) and [0.2 crosswalk](../../spec/v02/use-legacy-remap-0.2.json) supply the identities above. The [field icon proposal](proposed-field-icon-families.md) and map review sheets show candidates. Their embedded drawing costs do not predict the cost of a registered USE.

## Current compatibility evidence

The [eight v1 compatibility cards](../../conformance/app/v1-symbols.md) cover ordinary USE, waypoint records, both grammars, both header styles and both paper colours. Python, Rust and browser tests check them before any v2 artwork is registered. The checks preserve existing v1 rendering, including the original contrast problems.

## Candidate review

The [comparison drawing and measurements](../review/symbol-library/README.md) use only local definitions for the four candidates. On plain dark paper the proposed dish ink raises the solid colour contrast ratio from 1.32 to 13.22. Over maps, page colours alone left 30 of 72 placements without a single pixel reaching 3 to 1 contrast. Choosing between two inks using the local background avoided that result across these samples.

The [receiver comparison](../review/symbol-library/README.md#when-the-receiver-has-different-map-tiles) holds the sender's paints fixed. Single ink lost all qualifying pixels in 166 of 432 placements. A two-tone casing retained contrast for every tested standalone use and waypoint, but a 13 px face took 16 px. The first compact white-on-navy candidates were hard to recognize. The [redrawn dish, fire engine and utensils](../review/symbol-library/README.md#revised-13-px-artwork) passed the actual-size recognition review. Use these three 13 px designs as the compact reference for library 10. At pixel centres, each revised mark occupied 13 × 13 px in both placement paths and retained at least 62 qualifying pixels on these backgrounds.

The [off-centre waypoint trials](../review/symbol-library/README.md#waypoint-alignment) preserved the 13 × 13 footprint in all 144 cases after aligning only the artwork. Keep geographic coordinates unchanged. Evaluate alignment at the final display scale before adopting any placement rule. The trial covers a fixed 1× canvas.

Keep the casing in the placement design. Verify plain USE without a casing, the junction at wire crossings, and the 26 and 44 px map outlines separately. Final approval of both library versions and release timing remains open.

## Implementation sequence

1. Freeze byte and render fixtures for set 1, explicit v1 headers, standalone USE and map waypoint references. Capture both grammars, the four symbols and at least one unchanged neighbour in each library. Preserve the original template pack and its CRCs.
2. Separate version selection from symbol lookup. Resolve by document, library ID and version in Python, Rust, browser WASM and editor previews. Key cached definitions by version too. Preserve user definitions and all existing crosswalk entries. Test alternating v1 and v2 documents in one receiver session.
3. Start v2 from the v1 definitions. Change only the four bodies. Use the existing theme's chosen foreground for the dish and junction, and the fire apparatus and service candidates in [mapmarkers.py](../../scribe/scribe/mapmarkers.py) for the two silhouettes. Pin how inherited ink resolves for plain USE and waypoint renderers. Test a document with custom palette slots. Avoid dependencies on unannounced colours.
4. Generate the candidate digests after artwork review. Library 5 hashes sorted, encoded schematic definitions in [libs.py](../../scribe/scribe/libs.py). Library 10 uses the registered symbol table hash in [maps.py](../../scribe/scribe/maps.py). Store both versions separately and compare independently rebuilt digests before updating the registry, generated receiver tables and chooser. Never overwrite a v1 pin.
5. Ship dual-reading receivers first. Enable explicit opt-in for new drawings only after the compatibility checks pass. Use `libset = 0` and list every required library with its version and two-byte hash prefix. Keep set 1 and the implicit default on v1. Preserve four-byte REQLIB pins where used. Do not silently upgrade a received card on edit, copy or save. An explicit upgrade must preview all affected uses in the document together.

## Release checks and rollback

- Compare v1 bytes and render goldens with the frozen baseline. Check explicit v2, mixed library versions, missing v2 and wrong-prefix fixtures. A v1-only reader uses its local art and shows the [library mismatch notice](../../spec/scribe-1.0.md#19-mismatch-algorithm). Preserve the unknown-symbol placeholder rule.
- Compare both themes at 13, 26 and 44 px on plain paper and the four map backgrounds in the [review gallery](../review/map-site/MAPS.md). Check grayscale, contrast, clipping, anchor position and recognition. Require visual sign-off on the four final candidates. Record before/after images, explicit-header overhead, receiver bundle growth and unchanged template budget results.
- Publish the final hashes, fixture results and a release note together. If a regression appears, disable v2 authoring, keep both readers and ship a subsequent version for any changed published bytes. A rollback must still open already-issued v2 cards.

Proposed release note — Explicit v2 schematic and map libraries improve junction and dish contrast and redraw fire engine and restaurant symbols. Existing cards keep their original artwork on receivers with both versions.
