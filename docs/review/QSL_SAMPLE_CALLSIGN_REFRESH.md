# Canonical QSL callsign maintenance

This draft applies to the requested recipient example and its existing derivatives.
K2XYZ is used only as the explicitly approved replacement in that example family;
it is not a fictional callsign or a precedent for other samples. Other refreshed
identity fields are clearly synthetic (Demo Ops, Demo Cay, W1QTH, N4SOS and
other approved examples). W1AW is the existing allowed institutional call.
No registry, decoder, transport, or dictionary behavior changes. Nothing is
transmitted.

## Before and after

| Native sample | File form (B), prior → current | Stream (B), prior → current |
|---|---:|---:|
| Canonical drawn QSL | 496 → 496 | 488 → 488 |
| Canonical field-only QSL | 51 → 51 | 43 → 43 |
| Cached QSL template | 461 → 461 | 453 → 453 |
| Demo-signed QSL | 582 → 582 | 574 → 574 |
| Library mismatch QSL | 541 → 545 | 533 → 537 |
| Ham map (unchanged) | 456 → 456 | 448 → 448 |
| Gallery print-friendly QSL | 271 → 271 | 263 → 263 |
| Gallery contest log | 466 → 453 | 458 → 445 |
| Gallery station card | 548 → 544 | 540 → 536 |

The starter measurements and rendered matrices are regenerated from the six
affected starter layouts. Refer to [starter cost measurements](../../spec/starter/COSTS.md)
for their current filled, referenced and slots-only sizes. The average for the
26 starter examples is 973 B filled and 225 B by reference (was 226 B).
The existing comparison and transport benchmark reports, including the
legacy reference’s [starter example table](../../spec/scribe-1.0.md#318-byte-cost),
remain historical; the current [starter cost measurements](../../spec/starter/COSTS.md)
are authoritative for these samples. The README file-form caption and both
browser smoke expectations remain 496 B.

## Regeneration and checks

The canonical art and demo-signed file come from `app/tools/export_assets.py`.
The previously realistic-looking canonical identity is replaced in the source,
both the static and cached drawing, the demonstration signature, featured
renders and regression derivatives. The separate library-mismatch example
uses a dedicated N4SOS / Demo Radio Team / Fictional Island fixture; its library
requirement, degraded notice and strict exact round-trip are unchanged.
The demo signing key is the existing public test key, not signing an actual
contact or creating a trust assertion.

`conformance/build.py` refreshes existing cases, expectations and SHA256SUMS.
Gallery and packaged artwork, thumbnails, starter matrices, browser expectations,
CRC-framed templates, transport streams and QR versions are derived from those
sources. The QR scan-back recovered the updated template and full QSL at every
available ECC level, and the composite card still recovered its original rig
schematic. Starter registry, dictionary, browser WASM and protocol fields are
not modified.

Unrelated legacy examples, diagrams, source functions and benchmark descriptions
are not retitled or regenerated; the maintenance scope is the old recipient
and its direct derivatives. The privacy gate, all 1,281 budget cases, checked
starter/cost artifacts and conformance outputs passed locally.
