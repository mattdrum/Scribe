# 0023. Hash-pinned semantic resources and optional OTA enrichment

**Status:** proposed for Phase 2 checkpoint.

## Context
Versioned tables affect meaning (symbols, units and schema) or merely appearance. #62 showed immediate decoding can use local type info but cannot count on an OTA response; smallest modeled exchange averaged around 155 s HF, 33 s hypothetical VHF.

## Decision
- For each immutable semantic table, the manifest records canonical bytes' full SHA-256, version, length, provenance/license and generator. Classes: semantic must match, else raw typed data/placeholder and explicit notice; cosmetic may use a local rendering replacement with notice, never change meaning. Separate mixed resources into semantic IDs/metrics and cosmetic data where necessary. Two-byte hints, CRC-16 and eight-byte hints are not integrity checks.
- For a card fetching a schema/fallback, the **32 B content hash in the object** is the integrity pin. Unsigned replies matching it are valid; bad hash/unsupported algorithm/oversize never install. A content match does not establish publisher authority. Keep custom hash-pinned material separate from canonical defaults, and never reinterpret old content with a newest-by-name table. Cache by immutable feature + full hash, retaining verified bytes side by side; provisional content cannot overwrite authoritative registries.
- Reuse ext 69 only, following [ADR 0004](0004-versioned-dictionaries-signed-manifest.md), [ADR 0008](0008-publishing-vs-distribution-authority.md) and [ADR 0013](0013-template-registry-v1.md), with r3 trust correction: reserve one optional later signature slot, no manifest/reply signatures pre-alpha. Future signatures establish authorship, never a hash override. Failures/late replies leave original object unchanged and readable at its immediate fallback rung. No card-issued requests. Allow a viewer/operator to request under the separate OTA policy; no automatic TX approved by this ADR.
- Common damage assessment, ICS-213, check-in candidates: freeze versioned schemas/labels as independently licensed, full-hash-pinned table entries, use compact references instead of repeatedly sending full forms (399 B research case). Phase 3 compare cold acquisition, verified cache hit, missing schema, license clearance, human fallback and same-input payload budgets; never hide one-time install/manifest cost. No bundling before rights review.

## Alternatives rejected
- **Short hash/CRC/newest-name substitute:** rejected; no semantic match proof, can corrupt an older record’s meaning.
- **Signature required before a matching fetch is useful, or signature bypasses mismatch:** rejected for pre-alpha; one optional future slot proves authorship only. Match the exact full object pin, do not confuse it with global publisher authority.
- **Separate OTA mechanism/required fetch before first render:** rejected; ext 69 is the only path and reception is optional.

## Wire layout, byte costs and budget-gate impact
An explicit full content pin is **32 B**, excluding discriminator/selector and boundary growth; known fixed approved registry identities need no repeated field if they map immutably. No signature/request data if unused. #62 used ext69 x chunk with 3 B default stream + 5 B short x/CRC framing + 7 B body = **15 B request**; alg + 8 B hint → 24 B, not an integrity substitute. Its reply base: 8 B envelope + 7 selector/control + 1 alg + 32 digest + 1 length = **49 B** plus compiled bytes (4/58 B → **53/107 B**). At compiled 220/580 B, both lengths grew, producing 271/631 B. These are exact lab results, no assigned production schema-kind/ID pin carrier, no signature/ACK/FEC. Smallest exchange 68 app bytes; lab one req/reply fragment at 112 B apiece, 2×124=248 padded link-information B before FEC; no RF qualification. Production ext69 field scope/default/bounds and future signature slot carrier are **UNDECIDED**. Warm hash-pinned common forms should be tested against inline forms (399 B research survey); include cold acquisition/manifest and independent fallback. 0 B unused and unchanged 1,281 old slot ceilings.

## Core, Standard and Full degradation
**Core** renders known local typed data/registry message or honest ID-only fallback immediately; wrong semantic table never substitutes. **Standard** may explicitly use verified ext69 cache with authorized inputs, never waits to display or transmits for RX-only. **Full** may expose provenance/cosmetic substitution details without changing object bytes or semantic hash rules.

## Required conformance vectors (planned, not built)
- `ota_unsigned_exact_pin`: matching bytes accepted for scoped object use, not canonical publisher trust or overwrite.
- `ota_corrupt_crc_valid_wrong_digest`: digest mismatch fails despite valid frame/CRC; no rerender with wrong asset.
- `ota_unknown_oversize_ambiguous_hint`: unsupported alg/limit rejects and collision cannot choose.
- `ota_late_and_rx_only_immediate`: local typed/notice first, optional later enrichment leaves SCRIBE-ID1 intact; no action from unopened card.
- `ota_version_immutable`: old/new exact entries coexist, historic table still displays original meaning.
- `ota_historic_semantic_vs_cosmetic`: missing semantic shows bounded data/notice; agreed cosmetic replacement does not alter meaning.

Additional source/evidence gate: Cold/warm/RX-only/late cache behavior, valid unsigned hit, mismatch/unknown digest algorithm/status stays unresolved, binding to one known manifest item and stable rerender, radio-free ext 69 lifecycle and operator confirmation. Lifecycle is not proven end to end; don't promote the offline 15 B request/53 B reply size model into an RF qualification.

## Security, privacy and Part 97
Hash verification is not remote authority. Keep canonical and scoped fetched entries separate; bound decompress/cache/manifest and never execute data or let cards issue requests. Any future transmission needs independent authorization and station ID / automatic control review; no TX. Bundle only licensed exact data.

## Open questions
**UNDECIDED:** version/feature ID ext69 mapping, pin carrier and signature slot (no mandatory bytes), lifecycle/coalescing/eviction, provenance and license manifests, hardware/transport timing and short-hint resolution. Test lifecycle before release and pin catalog source versions.

## Release-notes line (when implemented)
Pins semantic schemas by full SHA-256 and accepts unsigned matching ext 69 enrichment without altering the original object.
