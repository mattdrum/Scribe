# ADR 0049: Require verified fallback before strict semantic rejection

**Status:** accepted direction for draft #64; not a Phase 5 freeze.

**Decision (R64-04):** do not reject from a required header bit alone. Check bounded framing for associated readable fallback, suppress dependent operations and keep proven siblings. Core IMAGE placeholder behavior does not depend on cap 128; bound ALT stays separate. There is no new header or raster operand, so no byte cost for this decoder policy.

**Alternatives:** early strict rejection hides valid fallback; running a known-looking suffix may give a wrong result; unverifiable approximations do not satisfy strict mode.

**Conformance to build:** identical complete Python and Rust streams with unknown required capability, E8–EF, X or XOPM; associated fallback, absent or ambiguous fallback, dependent suffix that never draws, healthy sibling, and IMAGE cap 128 on/off. Verify both policies, actual fallback, and committed outcomes. Exact association remains a blocker; do not invent wire bytes for those cases.
