# Provisional WP2 vectors

Run from the repository root, with the production Python package installed
or on PYTHONPATH:

```sh
python conformance/wp2-provisional/check.py
PYTHONPATH=scribe python conformance/wp2-provisional/legacy_check.py
python conformance/wp2-provisional/schema_check.py
```

These are offline review tools for [draft ADR 0051](../../docs/adr/0051-versioned-form-records.md),
not a production parser, emitted feature, allocated type, or acceptance of
any new wire encoding. Relation numbers 7/8 appear only as reserved unknowns.

- The shared [dictionary binding vectors](../freeze/form-dictionary-bindings.json) pin the original hash-free form and exercise a later core dictionary against matching and conflicting files with the same ID and version.
- Literal cases cover absent/unchecked values, multi-selection, a declarant,
  table and drill values, enum version known/unknown, uninstalled/mismatched
  pins, edition mismatch, unknown types and ignored bits, shortest v2
  varints, and the difference between an isolated bad cell, degraded table,
  and rejected outer record. The schema-property pass exercises accepted
  combinations and complete-body consumption without assuming malformed
  receiver input is ever passed to an encoder. Generated boundary tests
  exercise 65,536/65,537 record bytes and 8,192/8,193 UTF-8 string bytes,
  with a sibling kept on isolated string degradation. Held figure and
  quantity values are opaque, not available to v2 authoring.
- The production cross-check calls `forms.py` for v1 and verifies that it
  doesn't interpret the unassigned revision. Complete review envelopes
  prove the old Python renderer still shows the drill drawing and independent
  sibling (known, unavailable builder, mismatch, missing adjacent chunk).
  This is not a claim that all old viewers show an “Incomplete” flag; Python
  at the pinned baseline shows a warning without setting that flag. The
  offline v2 policy never hides a D based on adjacency alone.
- The production REF reader round-trips the original 12 B ACK, ignores
  unassigned relation/selector meaning, and finds a unique vs ambiguous
  prefix in a synthetic local cache. The offline selection check also
  disallows table/repeated targets and mismatched editions.
- The separate [legacy-reader preview](../../docs/review/wp2/legacy-fallback.png)
  is rendered from the matching case. To recreate it, add
  `--write-preview` to `legacy_check.py`.
- Exact size breakdown for this fictional ICS 213: **85/146 B** v1/v2 bodies,
  **90/152 B** if ext framed, and **417 B** for the two framed chunks with
  the 265 B fallback. This is a different fixture from the independent
  S2 report's **78/137/~707 B**, which remains labeled as review evidence.
  The same message is 65 B literal and 30 B as the v1 lexicon segment body.

Pending: exact Rust/browser behavior, a pinned real-corpus fallback builder
and lexicon costs, document-global work and cross-record recovery, and any
approval implementation only after a separate authority ADR. No alpha
budgets are replaced or relaxed. No WP3 or production changes.
