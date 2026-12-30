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
| [0052](0052-malformed-card-fields.md) | Field-local errors, prefix recovery and verification of a partially readable card | Decided by Matthew | §§19, 31 |
| [0055](0055-bundled-art-styles-by-reference.md) | Bundled Art Studio style library by reference | Proposed | §31 (extends ADR 0013) |

## Typography under review

[Outline fonts (48 bundled families, FONT 20–211, library 11)](proposed-outline-fonts.md) proposes pinned, open-licensed receiver-side families so new text can use real bold and italic without shipping font data on the air. Hershey ids 0–19 stay as they are and remain the fallback for tiny viewers. Nothing is allocated on the wire until Matthew confirms the recommended IDs.

## Shared board under review

The [shared board proposal](proposed-shared-board.md) applies the decided eight-byte REF width to new turns and snapshots. Sparky assigned hide relation 10 under Matthew’s delegation on December 6. Matthew decided author-or-host hide authority, host-designated snapshots, numbered membership with a host-assigned join sequence (lowest live join number succeeds the host) and the ten-minute timeout.

## Phase 4 defensive review (draft)

These notes address the independent review before further manifest execution. They do not freeze V1 or allocate wire values.

| Note | Scope |
|---|---|
| [0040](0040-untrusted-corrections.md) | Treat all received corrections as proposals until an authority model exists. |
| [0041](0041-identity-admission.md) | Validate framing and chunk CRCs before complete-object identity admission. |
| [0042](0042-checked-uleb128.md) | Check ULEB128 overflow before shifts and host-width conversions. |
| [0043](0043-capability-identity.md) | A content ID never substitutes for the received capability interpretation. |
| [0044](0044-shared-reference-receipt.md) | Use validated Rust/WASM receipt identity and proposal classification in the browser. |
| [0045](0045-grid-and-core-casts.md) | Bound template grid decoding and deny unchecked cast hazards throughout the core crate. |
| [0046](0046-decoder-arithmetic-and-table-work.md) | Check decoder arithmetic and bound cumulative TABLE work. |

## Client behaviour under review

[Local exchange state and reply selection](proposed-exchange-client.md) covers occurrence identity, reply targeting, local progress, logging and queued or parked conversations in the exchange editor.

- [ADR 0014 amendment](0014-log-database-amendment.md) adds the private-note companion table and the duplicate filing rule.
- [Hand-raise priority decision](proposed-hand-raise-priority.md) records Matthew’s December 6 adoption of Choice A for a short version-0 request.
- [Forwarding and history proposal](proposed-forwarding-history.md) prices a named relay wrapper and proposes one REF convention for conversations, marker and track updates, and compiled positions. Matthew decided on eight bytes for all new REF entries on December 6. That day he also adopted an optional wrapper origin, omitted by default and included when an owner must be shown.

## Animation

[0053. Color and progressive path reveal tracks](0053-animation-color-and-path-reveal.md) reserves the two property IDs and defines their static fallback.

[0054. Chunk A shape, paint and transform morphing](0054-chunk-a-shape-morph.md) adds `MORPH`/`PMORPH` and TRACK properties 11–18. Property 9 stays dash-phase.

## Flag command under review

[Parametric FLAG command](proposed-flag-command.md) places a national, state, maritime, status, weather or symbolic flag by a kind byte and a code, with a text-in-a-box fallback. Matthew approved this direction on 7 Dec 2026 and later that day decided `XOP` 71, library 13, hoist size, centre anchor, kind 4 held, optional `TEXT` stand-in off by default, and the Red Cross and Olympic exclusions. He later decided yes on the advisory capability bit 2^22. Flags are the revisioned exception to the permanent-library rule. Nothing is allocated on the wire until the ADR is accepted.

## Geographic marker proposal

[Marker objects and source-preserving summaries](proposed-map-marker-objects.md) is a draft for a format decision. The offline registry and vectors carry proposal values only.

[Draft QUILL object-integrity options and current cumulative ACK semantics](proposed-quill-object-integrity.md)

## 0.2 reorganization (draft)

The [0.2 reorganization drafts](v02-reorganization/README.md) collect the 0.2 ADR draft with its decision list, numbering plan, size study, Lite profile and test vectors. Docs only; for review.
