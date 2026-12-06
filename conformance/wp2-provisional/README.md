# Provisional WP2 vectors

Run `python conformance/wp2-provisional/check.py` from the repository root.
This is an independent, offline checker for [draft ADR 0051](../../docs/adr/0051-versioned-form-records.md),
not a production parser or an assigned ext-68 revision.

The literals cover: empty versus explicitly unchecked fields; multi-selection;
typed declarant and figure; tables and drill; epoch and dated-label boundaries;
distinct 64/65 units; missing form, unknown edition and preserved unknown type;
boundary-local malformed values and retained siblings; required outer framing;
and proposed REF field selectors plus unchanged 12-byte legacy ACK framing.

Pending implementation evidence: complete valid/invalid legacy/v2 streams and
Python/Rust/WASM parity; label table lookup with distinct installed editions;
verified dictionary binding and missing-pack fallback; independent fallback
with no double paint; declaration vs verified approval role and authoritative
target binding; all ledger limit/reset vectors; optional signatures only after
the separate authority approval. No alpha budgets are replaced or relaxed.
