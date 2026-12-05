# ADR 0048: Reserve bounded extension classes in byte 01

**Status:** accepted direction for draft #64; not a Phase 5 freeze.

**Decision (R64-03):** E0–E7 skip a bounded body; E8–EF carry must-understand bounded bodies. One code octet, unsigned LEB128 body length, then that many body bytes. Cost is one byte plus length field and body, zero when unused. No individual allocation or encoder emission is approved. Preserve existing XOP/XOPM semantics and ignore-only padding.

**Alternatives:** raw unframed holes cannot be safely skipped, byte 02 is not a staging gate for compatible additions, and padding reuse changes old meanings. Reject all three.

**Qualification:** exercise first/last code in each range, known/unknown and bounded-length behavior, independently readable approximation and healthy siblings, and old-reader scope loss. No body bytes or fallback encoding are assigned; tests that depend on an allocation stay open. See the #64 coverage crosswalk.
