# 0020. Byte 01, layered viewers, and bounded extensions

**Status:** proposed for Phase 2 checkpoint. Maintainer directions cited below are settled design inputs; this ADR does not implement a wire change.

## Context
The two-phase freeze described by ADR 0010 is superseded by permanent byte-01 V1 at alpha. Old pre-freeze decoders only skip certain known carriers; a body length by itself does not give an unknown raw opcode a boundary. The typed fallback and local lowering evidence comes from [#60](https://github.com/mattdrum/Scribe/pull/60) and [#62](https://github.com/mattdrum/Scribe/pull/62).

## Decision
- One byte-01 V1 grammar, including accepted ADR 0015–0017 work. Do not introduce a byte-02 gate for accepted features. Old pre-freeze readers may stop an affected chunk and are not frozen-V1 conformance oracles. Keep deployed raw code assignments/meanings; E0–E7 and E8–EF carry `code u length body`. Unknown E0–E7 skip one bounded body. Unknown E8–EF marks the containing dependent scope incomplete, stops interpreting that scope and presents independently readable fallback. XOP/XOPM remain the registered-extension routes. Never resynchronize by guessing a new op boundary after a lost length. Unknown mandatory selectors differ from padding: padding is sent zero and ignored on receive; known semantic inputs retain strict validation.
- A freeze-known mandatory feature has a built-in feature-ID fallback message (0 B); ALT remains optional. A state-changing E8–EF feature (including CDIV if it changes later parsing or geometry) **must** carry a real independently bounded L1 approximation, or is deferred from V1. Critical markers never authorize a decoder to continue reading changed state under old rules. Pin exact approximation scope, linkage and precedence; the independently readable alternative must not itself depend on the feature.
- L0 framing and identity, L1 minimal draw/presentation, L2 semantic data and registry-defined lowering, and L3 immutable tables are decoder/spec boundaries, not wire sections. Core/Standard/Full introduce no header bytes; Standard provides raster and supported rich/temporal media, Core inert placeholder with ALT if present. Known semantic content wins over any opt-in attached preview. For an unknown feature, valid typed data where independently available, otherwise a truthful feature/unsupported notice, not a guess.
- Existing and unused features add 0 B. A future feature that promises typed offline display pays for a bounded packed schema of frozen Core types within the object (or once per specified independently recoverable unit); names optional. Values without independently known types remain raw/inert. `#62` measured +57 B packed vs +91 B tagged across 16 toy cases, not production bytes. Unrecognized value representation is not equivalent to an optional flag.

## Alternatives rejected
- **Byte 02 feature gate:** rejected for accepted V1 features; it permanently splits one intended grammar. Existing pre-freeze builds are not V1 conformance oracles.
- **Append a length inside an unallocated legacy raw opcode:** rejected as a post-freeze growth mechanism; an old decoder does not know to read it. Preserve exact existing assignments.
- **Only XOP/XOPM or replace them with native opcodes:** neither by itself covers the chosen split; retain registry extensions alongside bounded E classes. Do not spend a new native opcode per feature.
- **Always attach a second drawing or require ALT:** rejected; adds bytes even when known meanings are already available locally. For a new state-changing mandatory draw feature a real independent approximation is nevertheless required on use, or defer.

## Wire layout, byte costs and budget-gate impact
Let `V(n)` be minimal ULEB128 width. Chosen native extension grammar: one code octet followed by `u body_len` then exactly that body; **1+V(body_len)+body_len B** (2 B framing through 127 B body, 3 B at 128). E0–E7 optional, E8–EF mandatory. Existing XOP/XOPM carrier is `1+V(ext_id)+V(body_len)+body_len` (small ID/body: 3 B framing). An enclosing chunk length prefix, CRC-16 and compression are additional. Default base stream remains 3 B; file magic +8 B; no tier byte. Reserved padding is sent zero and ignored, not permission to interpret an unknown mandatory selector. Registry fallback for a known feature is 0 B per use; independently attached ALT/approximation and on-use packed schema are not free. Lab had +57 B packed vs +91 B tagged over 16 fictional payloads. Exact E opcode assignments, TLV linkage of approximation and schema layout **UNDECIDED**. No changes to the 1,281 legacy cases expected; preserve all same-input ceilings before freeze.

### Phase 3 experiment only: generic draw-op runs
Measure a generic **same-op run** applicable to any draw-op family, without approving every operand or state case in advance. Candidate shape: a single opcode/header identifying the repeated draw operation, one count, same-type operand rows; test deltas between consecutive rows and optional shared operands (radius/length). Compare equally rendered, equally editable inputs to existing per-op multi variants and incumbent pen/POLYLINE across the full Phase 3 corpus, not just homogeneous art. For LINE with short one-byte signed dx and dy, repeated records cost `3n` B; a nibble-fit POLYLINE with n points is `1+V(2n+1)+n` B (n≤63: n+2), but compare only if join/cap/clip/state/REF semantics actually match. Candidate generic cost: header/op/type + count + shared/mask fields + Σ row bytes, including feature discriminators and exact CRC-chunk boundary. Test non-nibble operands, first item basis, signed range, mixed state, worst-case expansion, clip/transform and split curves. A run stays within **one CRC chunk**, never makes a row a separate recovery boundary; measure damaged-chunk and progressive receive costs. The `(run, index)` tuple preserves individual addressability for editor, REF corrections and modifiers within the immutable parent; test new object IDs and ambiguous/ref-to-old indices after edit, not by shifting verified references. Compare per-case sizes plus p50/p95/worst and decoding/resource cost. **UNDECIDED:** opcode, carrier, type and count width, reset and unsupported-op rules, bounds and reference encoding. Adopt only for measured worthwhile savings with separate approved ADR, conformance evidence and zero budget-gate regressions.

## Core, Standard and Full degradation
**Core:** L0 boundaries/ownership, minimal L1, values or raw notice; never guesses geometry after unknown mandatory semantics. **Standard:** supports agreed typed L2 handlers/raster plus the same safe fallback. **Full:** richer handlers/tables only when exact meanings known; never executes unsupported content or substitutes semantic assets by appearance. Independently readable sibling chunks survive all tiers subject to framing and integrity.

## Required conformance vectors (planned, not built)
- `e0_known_unknown_known`: framed optional body skipped, exact retained raw bytes preserved, known suffix interpreted.
- `e8_independent_approx`: mandatory unknown marks dependent scope incomplete; show approved independent approximation, never run dependent suffix under old state; unrelated valid siblings remain.
- `e8_missing_approx`: safe notice for received stream, nonconforming for a new state-changing feature's encoder.
- `known_registry_text_alt`: registry-defined text at 0 added bytes, supplied ALT enriches only when independently available.
- `schema_recoverable_unit`, `unknown_feature_opaque`, `semantic_hash_mismatch`, and `reserved_padding_nonzero`: known typing preserved, opaque only notice when needed, exact mismatched semantic data not substituted, padding ignored. Truncated framing stops at trusted outer boundary, never guessed.
- Run vectors are not yet scheduled for build: only if adopted, require operation-order equivalence, state differences rejected, immutable run-index references, CRC-damage scope, skip unknown run and exact preserve parity.

Additional source/evidence gate: Known→unknown→known, nested scopes, missing ALT, absent and incompatible L3 semantics, missing compressed dependency, wrong length with good sibling chunk, independent approximate geometry, exact preserved opaque bytes, static Core image/media fallback and no dynamic code. Measure Core/Standard and qualify reference devices. No enum or opcode is allocated beyond approved classes here.

## Security, privacy and Part 97
Bounds and independent scope precede interpretation; do not execute unknown operations, text, links or scripts. A feature or hash is not authority. Never let a mandatory state change leak stale state into unrelated scopes.

## Open questions
**UNDECIDED:** exact E code assignments for accepted work, mandatory fallback scope/selector/linkage and malformed length recovery; packed Core schema and recoverable unit definition; late opaque content handling; future additive extensions exhausting existing space. Generic run remains a Phase 3 experiment only.

## Release-notes line (when implemented)
Keeps V1 on byte 01 and defines bounded optional and mandatory extensions with truthful viewer fallback.
