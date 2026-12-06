# ADR 0045: Bounds before grid conversion and core-wide cast lints

**Status:** Phase 4 hardening; no new wire values, freeze, or deployment.

The template grid scalar has a finite wire domain: 32,400 four-character
codes followed by 32,400 × 576 six-character codes. Reject values outside
that interval before transforming the components into characters; Rust
uses checked integer conversion and Python enforces the same range. This
does not change any valid representation. The shared grid test vectors
cover the ends of both groups and the first out-of-domain scalar.

Deny possible truncation, sign loss and wrapping at the Rust core crate
root, not just at the reader's entry points. CI runs Clippy with the
same three denied lints against both native and wasm32. Wire integers
and ABI sizes use checked conversions. Fixed-width arithmetic and
bit extraction express their actual domain rather than relying on an
implicit change of type.

Rendering sometimes needs to quantize floating-point coordinates or
channels. The deliberately narrow exceptions live in tested conversion
helpers and document range, rounding/clipping, and non-finite behavior.
This is local rendering policy, not a rule for accepting wire integers.
Existing encoder vectors and slot budgets remain the regression gates;
the packaged browser binary must match a fresh pinned build.
