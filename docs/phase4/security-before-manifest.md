# Phase 4 entry gate: defensive fixes before manifest execution

This is a separate draft from main. It takes priority over using the [first Phase 4 manifest](https://github.com/mattdrum/Scribe/blob/86e6d64/research/phase4/P4-VECTORS.md) as an acceptance suite. It does not approve a freeze, merge, operational profile, TX or hardware. This partition does not reopen any wire assignments or promote Phase 3 candidates.

| Independent review item | Priority | Evidence to require before advancing |
|---|---|---|
| Corrections and authority | REF-02 | Proposed edits stay visible without changing the original view, newest head, availability or retention. A SIG record is not verification; verification by itself is not authorization. V1 has no trust scheme for applying replacements. |
| Identity admission | ID-01, ID-02 | Validate full wrapper/framing and chunk CRC before received object admission. Valid unsupported presentation can have the carried ID; damaged/truncated/partial preview cannot. Validate the [independently produced minimal/non-minimal carry-through KATs](../../conformance/security/identity-kat.json) before judging an implementation. |
| Checked integer decoding | VAL-01, BND-01 | Use checked integer accumulation and checked length conversions. Compare safe, bounded scalar and field-boundary cases on Python/native Rust and freshly built WASM. An out-of-domain integer is not an accepted shorter value. |
| Capability vs content identity | FMT-02, FMT-07, ID-02 | Same ID does not reuse a previous interpretation verdict. Only documented unsigned advisory metadata rewrites may be made under the existing rules. Keep received mandatory interpretation context; conflicting copies can't silently downgrade or borrow trust. |

The [docs-only hypermedia check](hypermedia-non-foreclosure.md) keeps post-alpha options open without adding them to V1.

Release discipline: the viewer/Pages pipelines build WASM from source. Do not serve or package a prebuilt static WASM from an older revision as evidence that the fix is present. Rebuild any checked-in/direct-static distribution from the patched source and validate it before shipping; no generated binary or deployment is authorized by this draft. Existing outcomes for independently unsupported formats may still be incomplete until the rest of Phase 4 is implemented.
