# 0047 — Reconcile the V1 default stroke width

Status: R64-02 spec decision and compatibility plan; receiver and writer
migration pending a separate implementation change. No freeze or runtime
change in this spec commit.

## Context and decision

The published D state in [legacy §3](../../spec/scribe-1.0.md#3-stream-and-chunks)
says default width `1`. The WIDTH operand is measured in half grid units
(`0x12 || u width`); this value means **0.5 grid units**, not 1 grid unit.
The existing Python `DEFAULT_STATE` and Rust `St::fresh` initialize width to
`2` (1 grid unit). Existing outputs depend on that mismatch.

V1's initial D stroke width is operand **1**. Explicit `WIDTH 1` and
`WIDTH 2` retain their old meanings; PUSH/POP saves and restores the current
value, and every fresh D restarts its defaults. No new opcode, version, cap,
padding or discriminator is allocated. This changes the expectation for a
missing operand, not the bytes read when an operand is present; the draft
implementation checkpoint still uses its old default. No legacy display
mode or byte rewrite is specified.

The alternative is to codify historical implementation default 2, which
preserves shipped appearance but contradicts the published half-grid default.
Guessing an initial width from source, file age or application profile would
make the same byte stream render differently without an independent selector.
Adding a selector or rewriting existing cards would also affect edition
identity or overhead. Under the decision chosen, preserving the rendered
width of a legacy stroke has to use an existing explicit WIDTH 2 where
appropriate; rewriting a stored stream is optional, never automatic, and
may produce a new SCRIBE-ID1.

## Compatibility evidence

[Exact bytes and width oracle](../../conformance/review/width-default-r64-02.json)
pin one fictional line scene, including initial implicit width, explicit 1
and 2, both implicit and explicit PUSH/POP restoration, and the fresh D reset.
The expected values are numeric grid widths at identity transform, not
anti-aliasing or a byte-for-byte SVG formatting requirement. Native Rust
tests current output, and Python tests both current output and a one-setting
in-process candidate. The candidate column is a migration acceptance oracle,
not a claim that native or WASM uses the new default yet.

[Shipped-preview census](../../conformance/review/width-default-impact.json):
169 tracked `.sbrd` files in `scribe/samples`, `samples/gallery` and
`app/web/examples`; **117** Python SVG previews changed, **51** did not, and
**one** could not be assessed under strict decode. Repeated deployments are
counted by pathname rather than distinct object ID. The pinned JSON lists every
affected path in that scope, not a claim about every historical document.
It compares page 0 at time zero, not later pages/frames, every backend,
or bitmap pixel deltas. It changes only the Python initial D stroke width,
not the builder or wire, and does not replace a future native/WASM/date-of-use
compatibility review.

Reproduce from the repository root with the Python reference and its
dependencies available:

```sh
PYTHONPATH=scribe python conformance/review/check_width_default.py --census
cargo +1.100.1 test --locked --manifest-path app/core/Cargo.toml --test width_default_review
```

## Implementation gate and release note

Before activation: check every inherited/default state entry point against
its normative role (D scope, H/T handling, nested symbols and rendering-only
local paint state are not interchangeable); pass the candidate oracle and
regenerated affected renderer goldens in Python/native/WASM, independently
check explicit widths and any builder/default-elision changes, and rerun
the 1,281-case same-input budget without growth. The initial width itself
adds 0 wire bytes; an explicit WIDTH 2 costs 2 B on the wire (`12 02`)
before chunk/container size differences. V1 identity is still computed on
carried bytes and does not depend on either renderer policy.

Release-note candidate, when activated: “Drawing chunks without an explicit
WIDTH now use the published half-grid stroke width. Explicit strokes keep
their encoded width; add WIDTH 2 to retain a one-grid stroke when authoring
or intentionally migrating an older drawing.”
