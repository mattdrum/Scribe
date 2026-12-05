# Phase 4: receive arithmetic scope

Historical scoped-lint checkpoint. For the subsequent module-level enforcement,
shared work budget and input caps, see [the ADR 0033 addendum](adr-0033-receive-work-addendum.md).

This is an implementation review, not a V1 wire decision. Native and browser
receive paths use the same Rust crate. The CI Clippy commands exercise the
scopes below on native and wasm32; the separate cast lints remain crate-wide.

| Admission path | First-party receive path brought under the arithmetic lint |
|---|---|
| Native document decode / WASM `scribe_doc` | Whole `decode` and `read` modules; STX `decode`, `decode_checked`, `cum_of` (the encoder and loader for the compiled-in STX table are not wire parsing). |
| Native receipt inspection / WASM `scribe_refs` | Whole `refs` module and `scribe_refs` wrapper; signature framing and verification in the whole `sig` module and the renderer's `signature_badge`. Cryptographic and decompression dependencies are not linted by the application crate. |
| Native rendering / WASM `scribe_view` and `scribe_app_view` | Host wrappers and input/output length gates, `render_doc`, `render_with`, and `render_with_opts`; hex rehydration, timeline conversion, palette references, covered signature offsets, orbit timing/TLE/point-work admission, and pattern/operation work counters. |
| Template reference | `starter::decode_ref`, scalar and keyed value decoding, raw text and hex admission, grid/date/RST conversions, template expansion and scoped fallback; the receive helpers in `keyed_slots`, `short_slots`, and `compact_slots`. |
| Dimension and schematic bodies | `dims::decode` with its coordinate, options and parameter helpers; `schem` wrappers, body expansion and packed/pin/coordinate helpers. On a dimension arithmetic error, the receiver stops the affected item list and keeps earlier items. |
| Optional received map packs | `nebase::set_basemap`, cursor and parser; `region` installation wrappers and REB1 parser, including cursor reads for counts, coordinates and names, use checked boundaries. |
| Native chunk byte accounting | `encode::chunk_account`; authored encoding remains outside this receive pass. |

The lint is lexical, not transitive. This table names admitted paths, not a proof
that every transitive call is covered. Compiled-in asset setup, local editing
and authored encoding, and post-admission rendering/projection are tracked
separately in #68. That includes visual path/text/QR geometry, chart drawing,
map/tile projection, schematic autorouting after admission, orbital propagation
after admission, and output SVG identifiers. Successful parsing is not a proof
of downstream renderer/resource safety; #68 must verify those assumptions
before alpha. No workspace dependency is exempted from the security review
merely because Clippy cannot lint it from this crate.

The two shared TABLE admission fixtures in
`conformance/security/table-admission.json` are deliberately bounded. One has
one empty row and zero columns; the other has an oversized declared work count
but no cell bodies. Rust and Python both omit the affected chunk, report the
same reason, and keep the independent sibling. Path, animation, schematic and
timeline overflow remain covered by scalar/typed boundary tests rather than
per-site wire payloads. This patch does not add crash-reproduction files or
claim full coverage of every malformed-wire case.
