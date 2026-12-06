# Provisional WP1 vectors (not production inputs)

Run `python conformance/wp1-provisional/check.py` from the repository root.
The hex values are literal expected byte encodings at field/operand level
for the proposed [ADR 0013a](../../docs/adr/0013a-template-registry-addendum.md),
not full SCRIBE files. The independent checker verifies the positive bytes,
rejects truncation and malformed data, and checks the intended names of all
26 aliases against the draft style-set tables, applying only the seven
ratified numeric corrections. It does not exercise the production decoders.
Unknown received net flag bits are ignored; the writer never sets them.
Legacy preserve-mode semantics are out of scope of this strict proposal checker.

Before any activation: add cross-runtime full-file vectors with healthy
siblings for unknown IDs/classes, valid and malformed typed escapes,
oversize/deep/cyclic art references, hash/algorithm mismatch, disallowed
frame, incomplete form dictionary, drill omission versus valid explicit
choice, display-only date, every empty art behavior and Core raster
fallback. Verify original alpha behavior and the same complete TPLREF
budgets. S1 approves a proposed allocation, not a release.

Palette addendum: `python conformance/wp1-provisional/check_palette.py`
checks the isolated policy-selection cases, independent contrast anchors
and all 19 candidate theme pairs using the twelve starter roles. It does not qualify a real palette renderer,
unbounded image backing, exact pin verification, or older app UI behavior.

`node conformance/wp1-provisional/check_sample_wasm.mjs` checks that the
current packaged browser core draws all 16 review files with no notice.
It does not claim pixel parity or ship any theme change.
