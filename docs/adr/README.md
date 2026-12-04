# Architecture decision records

One short file per decision that other parts of SCRIBE depend on. Format: context, decision,
consequences. Once merged, a record is never edited to change the decision; a later record supersedes it.
(0008 and 0009 were revised before the alpha merged; each says so in its History line.)

| # | Decision | Status | Spec |
|---|---|---|---|
| [0001](0001-chunks-and-crc.md) | Chunks with a per-chunk CRC-16 | accepted | §3 |
| [0002](0002-capability-bit-classes.md) | The class of a capability bit is its position | accepted | §3.1.1 |
| [0003](0003-ref-chunk-and-message-id.md) | REF chunk and a content-derived message ID | accepted | §28 |
| [0004](0004-versioned-dictionaries-signed-manifest.md) | Immutable versioned dictionaries, signed manifest | accepted | §32 |
| [0005](0005-template-by-reference.md) | Template-by-reference (ext 67) | accepted | §31 |
| [0006](0006-receiver-side-basemap.md) | The basemap lives on the receiver | accepted | §15 |
| [0007](0007-fm-bulletin.md) | FM audio bulletin (Rattlegram waveform, bulletin framing, data rate) | accepted | §33 |
| [0008](0008-publishing-vs-distribution-authority.md) | Publishing authority is separate from distribution authority (OTA is a non-authoritative contingency) | accepted | §24, §28.9, §32.3.1, registry |
| [0009](0009-decoder-resource-limits.md) | Decoder resource limits are normative (enforced values and known gaps) | accepted | §21 |
| [0010](0010-alpha-compatibility-freeze.md) | The alpha freeze is a compatibility freeze, not the 1.0 architectural freeze | accepted | §3, §9, §23 |
| [0011](0011-smpl-foundational-research.md) | SMPL: composable protocol definitions, investigated as a foundation | proposed (research) | none yet |
| [0012](0012-acknowledgements-outside-cards.md) | Credits and licences live in the app, not in cards or transmissions | accepted (Python renderer follow-up) | §15.10 |
| [0013](0013-template-registry-v1.md) | Template, style and theme registry v1 | Accepted | §31, §32.6, §30, §3.1.1 (proposed §31.10–§31.16) |

## Phase 2 decision checkpoint (before SPEC_V1)

These expanded ADRs record Matthew's approved directions and label unresolved implementation/wire candidates UNDECIDED. Each ADR covers alternatives, concrete known byte costs vs candidate/undecided layouts, budget-gate impact, three conformance levels, planned vectors, release-note text, and remaining safety questions. The [gap audit #60](https://github.com/mattdrum/Scribe/pull/60) and [research #62](https://github.com/mattdrum/Scribe/pull/62) remain independent review evidence; this draft is based on main and does not stack either PR. Draft numbers 0020 onward avoid the existing, unmerged 0014–0017 series. No code, registry edits, vectors, radio operations or V1 spec consolidation.

| # | Decision | Status | Spec |
|---|---|---|---|
| [0020](0020-v1-layering-and-extension-classes.md) | Byte 01, layered viewers, and bounded extensions | decision draft | not written |
| [0021](0021-v1-values-and-preservation.md) | Canonical authored values, exact legacy values | decision draft | not written |
| [0022](0022-content-identity-corrections-and-delta-reservation.md) | Authoritative identity, corrections, and reserved patches | decision draft | not written |
| [0023](0023-schema-hashes-and-ota-enrichment.md) | Hash-pinned semantic resources and optional OTA enrichment | decision draft | not written |
| [0024](0024-interactive-modifiers-and-replies.md) | Interactive modifiers, local state and confirmed replies | decision draft | not written |
| [0025](0025-logbook-extension.md) | Logbook records in the ext 70 namespace | decision draft | not written |
| [0026](0026-quill-reservation-echo-and-opaque-transport.md) | QUILL reserved grants, tagged echo and opaque transfer | decision draft | not written |
| [0027](0027-telem-keyframes-and-deltas.md) | Immutable TELEM keyframes and schema-relative deltas | decision draft | not written |
| [0028](0028-weather-records.md) | METAR, TAF and structured forecasts | decision draft | not written |
| [0029](0029-aprs-objects-and-bulletins.md) | APRS-style objects, items and bulletins | decision draft | not written |
| [0030](0030-emcomm-forms-and-triage.md) | Versioned EmComm forms, inventories and triage reports | decision draft | not written |
| [0031](0031-station-profiles-and-heartbeat.md) | Station profile and independent heartbeat | decision draft | not written |
| [0032](0032-tier2-domain-boundaries.md) | Tier 2 designs and reserve-only domains | decision draft | not written |

**Check before approving consolidation:** confirm the mandatory L1 approximation scope and packed-schema recoverability, the interactive event/revision limits (including ambiguous survey responses), TELEM keyframe lifetime/source/restart binding and NA semantics, QUILL profile/bootstrap/echo timing gates, and the Tier 1 schema/legacy-interop boundaries. Numeric gates from #60 are Phase 4 candidates, not current pass/fail. Tier 2 designs follow Tier 1; neither specification is written at this checkpoint. Accepted format changes later need conformance vectors and their own release-notes line.

Phase 3 also benchmarks the generic same-op draw run under ADR 0020 against per-op multi variants and existing pen/POLYLINE. It allocates no opcode and must beat measured byte/complexity tradeoffs and the budget gate before adoption.
