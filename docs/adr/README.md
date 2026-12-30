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
| [0033](0033-hostile-input-and-resource-isolation.md) | Hostile-input resistance, resource budgets, and isolation | decision draft; required Phase 4 gate | not written |
| [0034](0034-template-composition-and-local-library.md) | Hash-pinned template composition and local editor library | proposal; Phase 3 gate | no wire layout approved |

**Check before approving consolidation:** confirm the mandatory L1 approximation scope and packed-schema recoverability, the interactive event/revision limits (including ambiguous survey responses), TELEM keyframe lifetime/source/restart binding and NA semantics, QUILL profile/bootstrap/echo timing gates, and the Tier 1 schema/legacy-interop boundaries. Numeric gates from #60 are Phase 4 candidates, not current pass/fail. Tier 2 designs follow Tier 1; neither specification is written at this checkpoint. Accepted format changes later need conformance vectors and their own release-notes line.

Phase 3 also benchmarks the generic same-op draw run under ADR 0020 against per-op multi variants and existing pen/POLYLINE. It allocates no opcode and must beat measured byte/complexity tradeoffs and the budget gate before adoption.

## Phase 4 quality gate: hostile input and resource bounds

Added by [ADR 0033](0033-hostile-input-and-resource-isolation.md); these are **required V1 sign-off items**, not completed results. This augments the existing Phase 4 gate and does not authorize specification writing, implementation, or TX.

- [ ] Reconcile all hard per-unit and cumulative file/stream/render/interactive limits in Rust, Python, WASM and the reference model. Record applicable worker wall-time and memory profile; time and memory externally enforced, including timeout/recovery behavior.
- [ ] Run bounded CI coverage-guided Rust cargo-fuzz and Python Atheris with Hypothesis structured properties. Start from approved conformance vectors with governed access to eligible #41 regression materials; no copying them into a public corpus. Report fixture provenance, runs/coverage, and maximum charged work per validated input byte.
- [ ] Differential Rust/Python accept/reject/incomplete, reason codes, surviving sibling semantics, complete identities and work-counter comparisons; independent oracle for invariants. Block gate on unresolved divergence, unexpected panic, hang or exceeded bound.
- [ ] Verify at-limit and one-past tests for every hard limit and each cumulative work dimension, malformed framing/type/UTF-8/coordinate cases, bounded inflate/cycles, worker-stop and protected OTA global/per-source quotas. Good independent siblings remain when boundaries and reserve permit; preserve prior safe output when the total cap is exhausted.
- [ ] Permanently record safe regression tests for all discovered failures, with restricted artifact custody and no published reproductions of security defects. Publish measured work/memory/time and amplification budgets by head, implementation and device/profile; retain corpus and methodology without publishing sensitive crash material. Keep the 1,281 template-gate comparisons separate. No unmeasured limit is recorded as a pass.

## Consolidated UNDECIDED list (0020–0033)

All rows below are **open** unless the source ADR explicitly states the underlying rule is already settled. “Recommend” is a proposed answer, not implementation or approval. Related width/bounds questions are grouped in one row where they must be decided together. V(n) is minimal ULEB128 width; examples are either existing framing arithmetic or identified lab figures, not new allocations. 0 B means no additional wire bytes, not zero host/processing cost. Resolve grammar/compatibility, identity/authority and safety prerequisites first; bench, budget and license gates remain evidence gates. SPEC_V1 and QUILL_SPEC_V1 stay unstarted pending Matthew’s explicit approval.

### ADR 0020: [decision source](0020-v1-layering-and-extension-classes.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0020.1 E assignments, reserved space and legacy readers | Inventory raw assignments; give E8–EF only to genuinely state-changing accepted work, leave spare IDs unassigned and use XOP/M for registered features. Test pre-freeze readers separately. | Spend native E codes for both classes or defer a feature lacking safe bounded semantics. | 8 values per E class. E 1+V(len)+body; XOP/M adds V(ext ID). Keep byte 01 and current op meanings; old pre-freeze behavior is not guaranteed. |
| 0020.2 Exact mandatory scope, selector/link, fallback precedence | Use an independently bounded affected chunk/section and another independently readable approximation tied to its exact subject. Known semantics first; then matching approximation, text/notice, never guessed old geometry. | Bound a smaller explicit scope for finer recovery, or defer the state-changing feature without a valid approximation. | Registry message 0 B for preknown features; actual linkage + approximation bytes and any length growth UNDECIDED. ALT optional, not an approximation substitute. |
| 0020.3 Malformed length and late/opaque spans | Keep previously committed content, stop at lost boundary, use only independently validated siblings, retain bounded raw bytes/positions. Late complete objects resolve only after validation. | Abandon whole object on critical damage or hold late opaque spans until full receipt; safer than inferred resync but less display. | 0 B with existing trusted boundaries; recovery index/frame costs its own length/payload. Partial stays without full ID. |
| 0020.4 Packed Core descriptor, type width and recoverable unit | Keep bounded packed known types within an independently recoverable object; amortize only with explicit unit scope/loss rules. Unknown width stops the affected field/object per known boundaries; raw only where safe. | Field tags for heterogeneous data; independently length-delimited fields for unknown types; no types means honest ID notice. | 16-case lab +57 B packed vs +91 B tagged. Actual count/types/lengths and optional labels UNDECIDED; no header bytes for viewer levels. |
| 0020.5 Phase 3 run opcode, row widths, reset/unknown, address and caps | Benchmark full corpus first: same-op rows/count, deltas and optional shared operands, no earlier op context reset silently, same (run,index) logical targets and one CRC chunk, include damaged/broken-frame costs. | Existing multi-op/pen-only encoder improvements, or a narrower bounded run if only one family pays. | Compare run header/shared/sum rows vs each single op (short LINE 3n) and equivalent nibble POLYLINE 1+V(2n+1)+n. No opcode or reference allocation until savings, compatibility and vectors justify. |

### ADR 0021: [decision source](0021-v1-values-and-preservation.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0021.1 Per-field widths/limits, invalid numeric and preserve handling | Publish width/range per field and checked conversion, cap reads before narrowing, preserve only bounded legacy nonminimal forms under known framing. | Common 64-bit scalar ceiling plus narrower length/count fields; reject entire affected scope vs retain opaque bytes for independent scopes. | Minimal ULEB128 V(x) and zigzag; legacy 80 00 still 2 B, authored zero 1 B. Widths/sentinels UNDECIDED. |
| 0021.2 Leap seconds, missing time, and export/display | Signed 2025 UTC seconds using POSIX-style convention, no distinct leap tick for new fields; use optional presence for missing. Keep legacy units/epochs, explicitly state zone/display policy. | Explicit leap representation; verified out-of-domain sentinel; timezone metadata only where used. | V(zigzag(seconds)) plus on-use flags/metadata; 0 B global time header. Choose exact per-field missing/zone behavior. |
| 0021.3 Integer/rational precision, range and target rounding | Keep exact rational until a named target requires a single ties-to-even rounding; checked range first. Unknown datum/precision stays explicit. | Exact/raw presentation without narrowing, or a documented field-specific directional rounding only with evidence. | Existing §15.8 optional precision byte + V(datum) when selected; no rounding bytes or retroactive data rewrite. |
| 0021.4 NFC eligibility and malformed text behavior | Name eligible newly authored human fields; never normalize preserved imports, IDs, or exact wire bytes. Render safe notice/raw for invalid bytes under trusted outer framing. | Reject whole affected text object or substitute display glyphs only while preserving original bytes. | Raw tstr length+UTF-8; raw illustrated 4→3 B with NFC only on eligible newly authored text; no new global flag. |
| 0021.5 Unicode/UBA version, repertoire and isolation | Pin Unicode/UBA baseline, logical storage order, isolate displayed fields, keep exact export and explicit unsupported shaping. | Restricted visual repertoire with full inert UTF-8 export and known notice. | 0 B either way, but rendering and conformance coverage differ. |

### ADR 0022: [decision source](0022-content-identity-corrections-and-delta-reservation.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0022.1 Patch reserve ID, carrier and skip class | Check and reserve candidate ext 74 as a bounded optional no-op in V1. Future patches must not be assumed by old viewers. | Other unused ID or future required carrier with independent fallback; no active patch today. | 0 B to reserve, on-use future framing and body UNDECIDED. A required future patch cannot silently be treated as operative. |
| 0022.2 Post-alpha verification keys/full-ID carrier | Defer authority/trust lifecycle, use a new bounded complete-ref carrier instead of reinterpreting legacy REF. | Scoped short handle resolving a unique verified full ID, with conservative miss/collision/expiry behavior. | Explicit full digest ≥32 B before framing; current REF stays 4/5/6/8 B, never automatic authority. Post-alpha costs unmeasured. |
| 0022.3 Late, missing, duplicate and ambiguous reference handling | Bound per-scope retention; visible unresolved/ambiguous notice, optionally re-resolve unique complete target without replacement. | No automatic re-resolution or longer cache window with bounded privacy limits. | 0 B local policy; broader cache increases RAM/privacy burden, not object digest fields. |
| 0022.4 Preserve and canonical export boundary | Hold exact validated raws; preserve output uses originals; canonical export marked distinct; partial never gets object ID. | Canonical-only product may export but cannot offer preserve promise. | 0 B wire policy; local raw retention costs memory. Existing fixture 144→118 B under canonical re-encode changed identity, not savings. |

### ADR 0023: [decision source](0023-schema-hashes-and-ota-enrichment.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0023.1 Ext 69 mapping, compile/body and bounded resource identity | Reconcile ext 69 kinds; specify feature/object/version/full hash mapping and exact bounded selectors/known-default rules before enabling. | Key via existing library+object tuple instead of feature-only ID; same ext 69 path, no duplicate OTA protocol. | 15/24 B requests and 53/107 B smallest replies were lab cases; actual selector and length widths plus resource limits UNDECIDED. |
| 0023.2 Full pin placement, unsigned replies and future optional signature slot | Explicit 32 B pin for a fetched instance; omit repeated wire pin only with an approved immutable version→hash mapping. Reserve optional length-framed authorship slot, do not enable now. | Body-local or top-level framed pin; no implicit canonical publisher status from hash match. | Explicit digest ≥32 B plus selector/length and boundary growth; absent 0 B. Signature has no pre-alpha cost or mismatch override. |
| 0023.3 Request hints, collisions and exact lookup | Match exact version/full pin; short hint only narrows lookup. On ambiguity disambiguate or don't request/install. | Always full selector or no hint with exact pinned version mapping. | 8→32 B is +24 B before lengths if a future format permits that field; no production structure assigned. |
| 0023.4 Cache/expiry/coalescing, pending work and lifecycle | One in-flight per feature+pin, enforce scoped/global caps, exact versioned retention with bounded unreferenced eviction, separate pending and negative TTLs; never block initial render. | Different TTL units or no negative cache; offline preprovisioned packs first. | 0 B local controls; retries/ACK/version announcements priced separately. Late or RX-only still gets immediate fallback. |
| 0023.5 Publisher manifest, licenses and common form pins | Track source revision/generator/hash/size/license; canonical publication separate from scoped object matching; pin damage assessment/ICS-213/check-in only after rights cleared. | Independently typed inline fallback and reserve license-blocked IDs; keep old versions side by side. | Separate cold install/manifest vs warm reference in Phase 3; 399 B toy form is not a pinned result. No growth when absent. |
| 0023.6 Transport fit and authorized use | No operational approval; later qualify ext 69 request/reply, ID policy and shared reply lifecycle under separately approved profiles. | Offline/provisioned packs only, defer RF extension qualification. | Smallest lab 68 app B and 248 padded model bytes, modeled HF/VHF not RF proof. |

### ADR 0024: [decision source](0024-interactive-modifiers-and-replies.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0024.1 Modifier/logic carrier scope, flags and selection | Use optional framed modifiers on known base anchors and exactly one per-card logic block; hash/scope link immutable parent positions. Ignore unrecognized modifier, not base drawing. | Explicit smaller independently bounded logic scopes or defer unsupported interactions. Reject new whole-card wrapper that hides ordinary drawing. | 0 B static fallback and unused features; positive logic/anchors/framing on use; exact ID/widths/flags UNDECIDED. |
| 0024.2 Resource ceilings, numeric model and seeded randomness | Start from reviewed candidate caps and enforce shared meter with ADR 0033; pin checked deterministic arithmetic/seed and fail to static with stable notice on errors. | Smaller Core-only ranges or stronger bounded expression types; saturating math only if specified and evidenced. | No wire increase for runtime policy; on-use tag/count/seed encodings and limit widths pending. Never infer lab cap safety. |
| 0024.3 Gesture/geometry and event ordering, timeline cancellation | Define logical coords and deterministic visible topmost hit, quantization/path ties; trusted viewer orders input and one transition per accepted event. Use monotonic bounded timelines with cancel on state exit or reopen. Include keyboard/touch equivalents and deterministic focus order with no required extra wire. | Restrict to discrete inputs initially or fixed hit geometry; avoid relying on host event order; document accessible UI equivalents. | 0 B when unused; timing/directive widths and optional overrides cost on use. Stateful mandatory draw not shipped without independent approximation. |
| 0024.4 Revision/visibility/tally, restart, duplicate and conflict scope | Confirm exact visible preview; viewer resolves current station+full survey, use scoped monotonic revision and immutable baseline, ignore late/duplicate and report same-rev conflicts; no auto-apply of remote changes. | Bounded explicitly reset new instance or longer explicit full reply when context lost; not wall time/hash order. | Revision/session width and cache lifecycle UNDECIDED; on-use bytes count toward ≤10 B app target. No immutable object rewritten. |
| 0024.5 Compact handle and forms/reference economics | Use a verified unique scoped handle only if receiver can resolve full parent; otherwise decline or use explicit longer verified reference. Test packed three small values and cold/warm common form pins. | Full-digest reply or longer explicit encoding on loss; retain descriptive text/independent fallback. | Toy 1+2+1+3=7 B before revisions/outer framing; measured toy 22 B, target ≤10 B not demonstrated. Hash pin/full form setup and gate separately. |

### ADR 0025: [decision source](0025-logbook-extension.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0025.1 Body version/subtype/unknown-row behavior | Versioned bounded ext70 body; candidate explicit minimal version and kind with independently qualified records, unsupported opaque unknowns retain and notice. | Packed version/kind octet saves 1 B typical but constrains ranges, or row-count unified type reduces single overhead. | Ext 70 is settled; type/version values UNDECIDED. Legacy AB/AC, A5 and ext67 unchanged. |
| 0025.2 Batch count, row boundary and limits | Bound count and rows; give batch rows explicit length and type where needed so unsupported row does not reinterpret later rows. Define incomplete-tail policy before build. | Fixed rows only with fully known schema, or unified length per object and whole-batch fallback. | Short raw body N≤126 costs N+8 B standalone including ext/chunk/base; row prefix + optional type adds per-row bytes, 0 B absent. |
| 0025.3 Field IDs, enum aliases, ADIF, QSL defaults and source retention | Pin distinct station/contact and two confirmation directions, explicit unknown/missing and signed 2025 time for new fields; choose canonical ADIF mapping plus optional retained literal residual when needed. | Canonical-only with non-lossless marker, or raw-only when unknown, no automatic import. | Tag/length+raw bytes optional; compare A5/ADIF on matched records. Exact field widths and semantic conflict rules UNDECIDED. |
| 0025.4 Viewer fallback and log behavior for unsupported rows | Registry summaries and independently typed/ALT when present, opaque notice otherwise; local explicit import/export only. | Standard-only richer row interpretation or require supported Core schema under approved typed promise. | 0 B local policy. Packed Core descriptor costs feature budget if promised. No new data on legacy unrelated cards. |

### ADR 0026: [decision source](0026-quill-reservation-echo-and-opaque-transport.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0026.1 Bootstrap/profile IDs, headroom and discovery/reacquisition | Pin distinct backward-readable control bootstrap; advertise bounded known profiles and reserve flutter-capable IDs without length inference. | Externally configured profiles or an additional versioned negotiation; less interoperable or more control airtime. | No codepoints/cadence assigned; count every added descriptor/framing. Unknown is receive-only. |
| 0026.2 VHF waveform and all profile resource limits | Defer waveform selection until offline time-only scheduling/FER/fit tests. Define explicit count/gap/grant/clock limits independent of field capacity. | Reserve VHF profile without enabling; stricter schedule may reduce options but avoids false support. | Research timing is not measured hardware; no claimed slots or data/control FER. Larger frame sizes never waive air window. |
| 0026.3 9 B grant discrimination and invalid scope | Prefer separately signaled ninth absolute-lane field only when genuine out-of-map need; if committed schedule ambiguous, no authorization. | Other 9 B registered layout that preserves priority/PHY, or never need unreserved grant. | +1 B/grant; 126→132 B modeled example before discriminator. Exact placement/type/limits UNDECIDED. |
| 0026.4 Generation/cycle continuity, restart, takeover and expiry | Require full context for grants; conservative expiry, bounded wrap comparison and independently established epoch after ambiguous restart. | Persist state or force full rejoin/resynchronization; retain no authorization across uncertainty. | Existing gen u32/cycle u16/map u16. Additional lineage/lease bytes unassigned; c+3 research map lease is not grant validity. |
| 0026.5 Tagged echo code, hidden RX and timing | Pin qualified tag only after recognized profile and independent authority context; if hidden cannot establish it, default ignore; any bounded hidden avoidance is receive-only, expires and cannot grant. | Separate receive-only hidden context design or disable echo if qualified bounds fail; do not assume 11 B fixes flutter. | 12 B held conditional, low octet is not full generation. 1.184 s total transition+uncertainty budget, 184 ms spare with assumed 1 s only. Tag code/expiry timing UNDECIDED. |
| 0026.6 Opaque binding, ACK peer, dedupe/retry and caps | Use explicit layout until negotiated compact scope, then bind net/session/source/transfer and bounded restarts, peers, limits and retry. | Explicit-only costs 10 more B/frag, or preconfiguration only in lab. | Research 22/12 B overhead and 15 B ACK, up to 16×112 B. Exact binding/setup/retry/expiry framing not set. No SCRIBE budget change. |
| 0026.7 CCA/clock/de-key/guard/ID and FER qualification | Qualify receive-only behavior on unknown clock/control, publish independent offline measurements plus separately approved operations review. | Keep an unqualified echo/profile disabled; don't borrow guard. | No current PHY fit, TX authority or measured thresholds; budget control signaling separately from application stream. |

### ADR 0027: [decision source](0027-telem-keyframes-and-deltas.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0027.1 Carrier/cap/slot, version, flags/order/defaults and widths | One bounded optional ancillary body usable unchanged in TPLREF, require seq/base when delta and source binding as needed. Reconcile candidate ext73/cap20 with registry and settle known/unknown modes. | Fixed fields larger common path; or separate framed body versions vs explicit mode markers if robustly skippable. | Top-level short default envelope 8 B before body (advisory cap may widen), 0 B absent; toy key/delta 15/17 B omit explicit NA and station costs. |
| 0027.2 Station/source/hash binder, seq/restart/wrap and expiry | Scope keyframe by station/schema/version/hash/session+seq. Periodic independently decodable keyframes, reject ambiguous base, bounded retention and no view rewind. | Larger sequence, explicit boot token or existing exact transport bind only for truly nonportable data. | Boot/sequence widths add bytes; transport-only shortcut not sufficient for forwarding. Missing dependency gives incomplete, no fabricated values. |
| 0027.3 NA, observed/changed/inherited/default states | Distinguish observed/change and validity explicitly, use schema-reserved sentinel only where no valid-value conflict. Inherit solely from named usable keyframe. | Extra validity/NA mask or per-field sentinel; a single presence mask can't distinguish all states. | A fixed additional F-field mask costs ceil(F/8) B, plus framing/variant flags if needed; order/ranges unassigned. |
| 0027.4 Registry fields/units, encoding classes and six Tier 1 schema contracts | Pin field IDs, exact scale/offset, bounds/time, six built-ins and known-width fallback. Prefer scaled integers/rationals and retain legacy aliases/source. | Explicit finite fixed-width floats only when necessary with canonical endian/reject rules; inline bounded schema when required, preserve legacy bridge as reserve-only. | Potential IEEE 4/8 B/value vs varied integer widths; inline descriptors/labels cost on use, known exact schemas 0 additional. Bridge/source tags remain reserved unless approved. |
| 0027.5 Series gaps, packing, chart behavior and repeated body recovery | Start independently framed regular n,dt series with explicit gaps; benchmark nibble/delta-of-delta within usable reset/unit. Known values/ALT for chart fallback, A3/A7 unchanged. | No batching or simple deltas; use repeated self-framed bodies only if loss/restart cost pays. | Header n,dt, gap mask and framing added; packing savings/limits UNDECIDED. No cross-body intermediate-delta dependency. |
| 0027.6 Field/body bounds and measured late/cold/amortized tradeoffs | Measure max fields, qualified resource limits, initial keyframe and schema, no-base recovery and bytes per delivered reading at loss and cold join. | Smaller caps, periodic more frequent keyframes, no repeated batching until suitable. | Weather/HAB sizes hypotheses only, compare app/link costs and immutable byte outcomes. No growth in 1,281 legacy cases. |

### ADR 0028: [decision source](0028-weather-records.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0028.1 Shared carrier, exact discriminators, field/row order, masks and defaults | Use separately bounded typed METAR/TAF/forecast schemas in shared optional L2; specify exact field types/ranges/count/defaults. | One ad hoc text record or variant parser, less framing but worse typed recovery. No new raw draw op. | Old A3/dictionary 5 unchanged, 0 B absent. Illustrative N=26 plus 8 B short default x=34 B; no assigned carrier. |
| 0028.2 TAF tri-state and order, qualifier/enum/unit registry and forecast bounds | Bound explicit present/unchanged/missing, zero is a value; record qualifier/unit and exact overlapping group order, unknown code raw. | Sentinel-only (range/collision issues), arbitrary text or collapse ordered overlaps (lossy). | Preset unchosen mask/enum widths; optional values charge only present widths plus mask. Legacy units unchanged. |
| 0028.3 Timestamp source/day ambiguity, malformed and typed-vs-source disagreement | Pin time basis; no guessed day, show exact inert source and notice on semantic conflict; retain raw residual only if reconstruction differs, bound lengths/rows, invalidate claim after edit. | Raw-only, always duplicate, or patch residual with more complexity. | 58 B source adds 59 B if independently length-prefixed; example 93 B vs 34 B typed only. Real reports may be cheaper raw. |
| 0028.4 Station/weather table rights, digest, and graphics reservation | Require license, full hash and snapshot before bundling; otherwise literal station/type with notice. Leave fronts/contours/radar reserve-only. | Inline ID/name or pinned exact table mapping without pretending local match. | Literal costs V(n)+n and selector if any, pins/cold bundles separately; 0 B for reserves. |

### ADR 0029: [decision source](0029-aprs-objects-and-bulletins.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0029.1 Carrier/classifiers, exact widths and metadata caps | Bound Object/Item/Bulletin under typed L2 and explicit origin claim, status, position/ref, names/group/comment limits. | Raw draw opcode or reinterpret WPT/A3 (reject compatibility break); generic text when unknown. | 0 B absent; illustrative 21 B body/29 B stream before status/mask/ref. Keep old A3/WPT/REF. |
| 0029.2 Source lexemes, exact bridge mapping and rights | Retain bounded original native IDs/type/lexemes where a typed reconstruction differs; transport provenance separate, rights/parity before calling it interop. | Raw only or canonical-only with visible loss warning. | V(n)+n for retained text plus optional type/length growth. No additional APRS PHY. |
| 0029.3 Time/TTL tolerance, Item with no timestamp, seq/conflicts and history | Use exact known issue time + bounded duration; expiry purely local, unknown time unknown. Keep independent objects of distinct IDs; detect seq reuse, never refresh on duplicates or enact attributed kill. | Receipt-time countdown only if explicitly named nonportable local metadata; different history/seq windows. | TTL900=2 B ULEB; local UI 0 B. Seq/epoch/status widths and tolerance not chosen. |
| 0029.4 Reserved query/capabilities behavior | Reserve bounded inert schema shape without assigned code or responder; future human-confirmed reply uses existing REF. | Defer reserve entirely or add optional request after evidence; never auto-reply, delete or relay. | 0 B reserved, new type/fields only after separate approval. |

### ADR 0030: [decision source](0030-emcomm-forms-and-triage.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0030.1 Licensed form editions/rights, IDs and canonical tables | Pin exact vetted FEMA/RTLT edition/version/hash, reuse ICS-205/213 published schemas, registry review first. | Inline safe typed rows/schema, or no bundle for unavailable rights; notice, never substitute different edition. | 0 B absent. Inline schema and cold table acquisition billed separately; code/pack widths unassigned. |
| 0030.2 Carrier/version, row identity/order/limits/tri-state and optional privacy states | Choose separately bounded typed new form/slot representation, preserve old ext68 v1 unknown whole-record skip, define checked/unanswered/unknown/NA distinctly. | Use new ext68 version only if existing readers skip it safely; reuse v1 known field shapes only for existing actions. | 4 B legacy empty form body→12 B stream/20 B file; toy typed slot 10 B for 5 B value. Actual field, row and cap widths not fixed. |
| 0030.3 Inventory units, MAREA cell selector and status/POD | Use exact quantities and declared units/status; relative cell indices only under validated same-object grid data, no nearest-cell guessing; pin quantity/range/missing semantics. | Full per-cell geometry or independently bound external reference, both cost more and need trust/fallback. | Unchanged MAREA. Selector and units unassigned; future authoritative cross-object IDs need full 32 B, not a default cost. |
| 0030.4 Privacy, omission/location, consent and printable/Core preview | Default omit location and destination; explicit coarse opt-in, site-scoped token; preview exactly reported fields, no invented triage category or dispatch. | Typed local-only records or raw local text; mandatory on-wire preview rejected. | 0 B local preview, position/ALT bytes only when used. Preserve view at missing edition without adding duplicate art. |

### ADR 0031: [decision source](0031-station-profiles-and-heartbeat.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0031.1 Template slot registry, jurisdiction enum, services and units | Optional keyed slots on template 215, verified jurisdiction table plus literal Other, preserve unknown service bits inert, reuse modes/bands. | Literal-only or new opcode (cost/risk); do not treat fixed unknown mask as capability. | Existing unchanged/0 B absent. 215 two-byte ID; illustrative empty body 4 B. Class-0 back-up in candidate range 5 B for 21,600 s if widths stable. |
| 0031.2 Station identity claim, precise locality and outbound consent | Treat provenance as claim unless validated; omit precise QTH/elevation/county by default; opt in and preview exact outward values. | Coarse opt-in only or typed local/private profile; never fill from external identity lookup. | 0 B consent policy; actual value keys+bytes on use, no implied permission/freshness. |
| 0031.3 Antenna units and reference semantics | Pin rationals and exact unit/ref basis; prefer inert target link and no fetched or full embedded picture unless needed. | Bounded inline typed pattern (more bytes), text only (less machine readable). | 0 B absent; selector/hash/precision cost unassigned. Don't silently change dBd/dBi. |
| 0031.4 Heartbeat boot/seq/uptime and clock freshness | Separate TELEM identity, signed 2025 sample clock, explicit reset and known stale/unknown policy; no receipt-time assertion unless labeled local. | Conservative no portable freshness, or adapter-only local status; do not embed heartbeat in immutable profile. | Field widths plus optional metadata; A6 Unix minutes/profile unchanged; exact range/window dependent on TELEM. |

### ADR 0032: [decision source](0032-tier2-domain-boundaries.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0032.1 Tier 2 sequencing and interop perimeter | After Tier 1, propose spacewx on TELEM, spots on shared columns, then joint ASTRO/satellite frame/model design; define read-only import/export each. | Lead with ASTRO/satellite if licensing/independent reference evidence ready; defer unqualified domains. | 0 B now; no raw opcode or claim of interoperability. |
| 0032.2 Common typed carrier, per-domain fields/enums, exact bounds and reserve windows | Use length-bounded optional records and review append-only independent IDs; no reuse of raw, TPLREF or slot numbers. | Known TPLREF-only if genuinely sufficient, or reserve and defer until corpus/license justification. | On-use carrier+id+body unmeasured; 0 B absent and no wire allocation. Existing and untouched 1,281 gate. |
| 0032.3 ASTRO frame/time/coords/view, catalog selections and precision | Specify observer frame/epoch, RA wrap/Dec bounds, time/FOV and fallback. Benchmark 16-bit default vs optional 24; catalog+varint with exact suffix if justified. | Single fixed precision or typed coordinates/text only initially. | Two axes 4/6 B per point before attributes. Catalog candidate 2/3 B for short number before suffix; widths and budgets UNDECIDED. |
| 0032.4 ASTRO/satellite deterministic models, propagation frames and rounding | Start sampled positions with provenance/error, then pin SGP4/version/time/coordinate/range and compare independent results; preserve existing ORBIT. | Pin elements and model first vs sample-only typed data when independent model unavailable. | 0 B to legacy ORBIT; extra sampled count×coords+cadence/provenance or model descriptors only on use, accuracy/rounding unmeasured. |
| 0032.5 Spacewx fields, units/source/quality and freshness | Bound TELEM schema; distinguish observations/predictions, missing values not quiet; add matrix/ionosonde only with evidence. | Plain typed time/source observations first, derive matrix locally. | Fields + optional masks/series/matrix; enum cardinalities and costs unmeasured. |
| 0032.6 Spots typed and batch grouping/identity/expiry | Preserve existing template 69; compare bounded single vs common-column batch with exact reporter/source/receiver and duplicate/quoted distinction. | Standalone-only if batch doesn't pay or complicates expiry and recovery. | Sum framed records vs batch header/shared fields and rows. Exact cool-down/expiry/interop cost open. |
| 0032.7 Licensed snapshot/bundling and model/reference budgets | Exact cleared source revision and full hash/size, resource caps, missing data typed/notice, separate cold acquisition and on-object pin costs. | No bundle or opt-in exact verified table; sampled-only or typed basic fallback. | Full explicit pin 32 B before framing, table cost not charged on unrelated cards; licensing and budgets unmeasured. |

### ADR 0033: [decision source](0033-hostile-input-and-resource-isolation.md)

| Decision | Recommend | Alternatives | Byte and compatibility impact |
|---|---|---|---|
| 0033.1 Complete hard-limit table, per-field size/varint and cross-decoder limits | Keep compatible ADR0009 baseline as documented, add absolute raw/staged/combined/decompressed/canvas/strings/nesting/op/object/run/animation/card bounds only after corpus and worker calibration. Define exact counters and reproducible at-limit outcomes. | Smaller per-device capability or shared conservative absolute ceiling with transparent fallback. Do not pretend relative inflate alone bounds peak memory. | 0 B local; legitimate extreme content may degrade, so require parity, report changed compatibility and do not quietly remove already valid behavior. |
| 0033.2 Cumulative meters by unit, scope, rounding and resets | Precharge checked counts, filled pixels, path length, glyphs, template depth/count, decompression and lookups; cumulative file and stream including nested ops/cache work, only actual scoped reset; stable caps shared across decoders. | Per-resource independent caps plus optional total weighted metric vs single work score alone (hard to calibrate). | 0 B; numeric bounds and primitive units UNDECIDED. Meter prework itself is bounded and comparable. |
| 0033.3 Amplification coefficients/startup/eligible denominator | Independent absolute cap + validated-byte-scaled work with bounded startup floor; gather p50/p95/max benign and defensive isolated stress before choosing ratio. Exclude duplicates, padding, rejected data. | Fixed absolute work cap alone (hard memory safe but tiny inputs can cost too much), unified measured unit or vector per resource. | 0 B; selected ratio and digest scope may affect optional compactness versus valid fallback, no new credit fields. |
| 0033.4 Geometry, cycle policy and failing-unit vs sibling recovery | Validate checked transform/canvas and reject unsafe semantic state, allow only explicit benign clipping. Active path cycles with depth/visit budgets; trusted boundary sibling recovery within remaining bounded reserve. | Whole-object abort for unknown boundary, independently bounded smaller regions where proven; reserve diagnostic cost and preserve previous output. | 0 B; must never guess lost boundary or claim unconditional rendering after global resource exhaustion. |
| 0033.5 Worker isolation, hard wall time and peak memory profiles | Require externally enforced stop and memory caps on native/Python/WASM and bounded IPC; if platform cannot meet it, restricted safe fallback or don't claim qualification. Measure p95/max separately. | Native subprocess vs stronger platform sandbox; browser worker alone inadequate for hard memory promise. | 0 B; QoS/memory overhead on device only; exact per-profile budget, clocks and recovery timing UNDECIDED. |
| 0033.6 OTA source accounting, quotas, dedupe/retention and evictions | Per-source buckets plus finite global caps and single in-flight digest; hostile claimed identity cannot mint resources. Keep canonical/pinned cache separate, charge provisional bytes then validate. | Global-only cap as conservative floor (no sender fairness) or smaller managed caches and earlier eviction, no fallback waiting on fetch. | 0 B quota policy; fetch/cold misses remain separate price. Bucket key, limits and eviction priority UNDECIDED. |
| 0033.7 Differential oracle, CI coverage and sensitive regression handling | Pick common accept/reject/incomplete notice classes, surviving semantic units/IDs/meter values; combine Rust coverage-guided and Python coverage/property jobs in isolation with agreed vectors. Run Phase 4 scheduled/admission jobs after profile choices, track every failure safely and permanently. | Short bounded per-PR runs plus larger scheduled coverage, or platform-specific isolated job if telemetry differs; don't require equal pixel timing. Controlled legacy inputs only as authorized, public safety assertions without reproductions. | 0 B. CI corpus provenance, custody, duration/coverage thresholds, metric export and disposition on disagreement UNDECIDED; no claim of robustness from docs alone. |

### ADR 0034: [composition and local editor library](0034-template-composition-and-local-library.md) (new proposal)

Added after Matthew’s review of the 72 prior decisions; the proposal does not reopen their accepted outcomes or approve a carrier. **TBD**: nested hash/path binding and block fallback, meter limits and boundary, retention and cold/warm cost. Prefer exact scoped pins, bounded path/DAG expansion and independently recoverable blocks *if* the same-content full-form and fictional spotter benchmark justifies the wire overhead; alternative is local authoring composition and flat wire. Local editor features add 0 wire bytes. Legacy main and #44 do not decode nested child templates. See the Phase 3 composition/survey gate in ADR 0034; the fictional exercise adds no registry assignment.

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
