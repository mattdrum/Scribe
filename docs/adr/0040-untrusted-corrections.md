# ADR 0040: Received corrections are proposed replies

**Status:** Matthew's Phase 4 decision; defensive implementation draft. No wire or allocation change.

The original correction policy used claimed origin and presence of a signature
record as proxies for authorization. Identity claims and signature records are
not authority: even cryptographic verification identifies a signing key, not
whether that key can replace this particular document.

A received `REF supersede` is retained verbatim and displayed as a **proposed
correction**, a separate reply (or standalone proposal when its parent is
missing). Neither matching or missing claimed identities, presence of SIG,
successful verification, digest ordering, arrival order, a selector, nor
receipt of a formerly missing parent grants authority. A stream reference is
not an authorization grant. Readers must not rewrite the original, show a
patched version as accepted, mark the original superseded, or lower the
original's cache priority merely because a proposal arrived. Refetch policy
continues to treat a referenced unavailable parent as missing. Local editing
helpers are not receive-path permission checks.

V1 does not define trusted object-specific correction authority. A later
authority model would require a separately reviewed decision and vectors; it
must not be inferred from legacy SIG or short identity prefixes. Kept wire
bytes and relation codes (0 B churn), existing references and old originals.
No new signature suite or signing policy.

**Vectors:** [correction policy cases](../../conformance/security/correction-policy.json)
and `scribe/tests/test_refs.py`. Exercise matching, missing and different
claimed origins, presence and separately verified authorship, late parent,
multiple proposals, a range edit proposal and ordinary cache pressure. Each
proposal remains viewable without changing the original or its authority.

**Release note:** Received corrections are clearly marked proposals and never
replace or supersede the original in V1.
