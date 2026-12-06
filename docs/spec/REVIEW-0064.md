# #64: decisions to approve before freezing SCRIBE and QUILL V1

**Review only.** Compared draft `22511c5`, the [post-#67 implementation](https://github.com/mattdrum/Scribe/tree/c08b82e913a17b97684d767e1d1bb92bf159bc38), #63's ADRs and the #60 census. The specs now distinguish the implementation checkpoint from intended V1 rules. Neither passing CI nor merging main into a draft changes bytes or closes a TBD. Phase 5 still requires explicit freeze approval.

**Disposition:** Matthew ratified the original directions on review of 431b467 and subsequently approved both A2 follow-ups. The options table is preserved as review history; the [approved dispositions](#approved-draft-dispositions) and revised draft specify the result. Evidence holds remain active.

## Decisions, most expensive to get wrong first

| ID | What is being approved | Options and recommendation | What a wrong choice forecloses |
|---|---|---|---|
| R64-01 | **Carried identity and authority**: hash the exact verified byte-01 frame preimage after length/CRC, exclude wrapper/caps/CRCs, keep original library bytes. | Ratify carried-byte SHA-256, not canonical IR/transport or mandatory-cap-dependent IDs; verify mandatory semantics and caps per receipt, never borrow authorization. Confirm only known advisory bits 13–18 can be rewritten under #67's verified unsigned rule; display corrections as proposals, reserve post-alpha trust separately. | A different hash breaks stored links, REF, caches, signatures or forwarding; interpreting same-ID bytes as trusted can make immutable originals silently change. |
| R64-02 | **Wire primitives and defaults**: magic, byte 01, exact tables, scalar domains, CRC and supported historical values. | Keep pinned byte tables and additive approved overlays; shortest new uLEB, preserve accepted non-minimal bytes, actual BE CRC over carried framing, exact signed/rational domains. Resolve the width **1 published vs 2 implemented** conflict explicitly; prefer published 1 if approved, after render goldens and compatibility review, not in this PR checkpoint. Do not independently advance 0015–0017 sketches to allocations. | A different boundary, field order/default or meaning can make existing bytes unparseable or change old drawings without changing IDs. |
| R64-03 | **Extensibility and versioning**: E0–E7 skip vs E8–EF must-understand, XOP/XOPM, scope, ranges and ignore-only padding. | Approve bounded envelopes in byte 01 for newly recognized features, no reuse of old raw spaces/padding or byte 02 as a staging gate. Require old-decoder tests and choose exact fallback association before any affected encoder emits; hold CDIV, math/diagram assignments and unknown unframed suffix if no safe scope. Adopt a literal registry reconciliation, not allocation from holes. | Silent suffix execution can corrupt a card; spending unskippable raw values now or reinterpreting reserved bits strands future receivers. |
| R64-04 | **Core/Standard/Full** are presentation levels, with bounded mandatory scope, truthful fallback and good siblings. | Ratify profiles without on-wire tier headers. Read safe independent approximation before permitted strict rejection, no interpretation of dependent bytes; complete-but-unsupported still has identity. Core IMAGE always gets placeholder, with or without cap 128; defer bound ALT to #69 and exact attachment to its ADR. | Declaring global reject or guessed rendering forever makes small Core receivers unusable and blocks honest future approximations. |
| R64-05 | **Template/form identity and semantic tables**: raw T CRC at fill time, separate immutable full hash pins for nonlocal resources. | Ratify #67's exact logical T payload checksum and matched FIELD/TABLE-only scope (not re-encoded or substitute-by-ID); separately require full hash for semantic tables, hint-only prefixes, optional cosmetic substitution, and immediate RX-only fallback. Keep OTA ext69 end-to-end unqualified; no implicit fetch/install or signed manifest in pre-alpha. | A stale same-ID form could mislabel a value; choosing CRC/short hints as semantic authentication permanently weakens composition and forwarding. |
| R64-06 | **Receive limits and exhaustion**: pre-admission, bounded reassembly, single ledger, render transaction, partial notice and hard host isolation. | Adopt #67 protections as current baseline, not a frozen cost formula. After P3-BOUNDS/P4, set interoperable mandatory minimum ceilings separately from receiver-local limits and calibrated prices; require at-limit/one-past, failed-work debit, scoped rollback and terminal refusal. Require max-memory WASM in a terminable worker but do not claim it exists everywhere yet. | Freezing an implementation price rejects future legitimate inputs or opens an amplification loophole; treating rollback as a refund defeats the limit. |
| R64-07 | **QUILL structure**: bootstrap vs selected profile, HF map index, VHF reserve, echo, DATA/ACK whole-object gate. | Ratify intent only: HF 8 B reserved-only grant and map index; VHF no actionable grant; future 9 B discriminator only; tagged 12 B echo disabled; final completing ACK only after whole-object check, no retirement on failure. Leave profile numbers, negotiated binding, clear restart/expiry, scheduling, PHY/timing and RF safety UNQUALIFIED. | Reusing an ambiguous profile or ACK can issue false grants or discard undelivered objects; pinning measured-only numbers locks in bad operation. |
| R64-08 | **Interactive modifiers and answers**: ordinary L1 objects with bounded logic; user intent and latest confirmed local tally. | Keep 0 B static fallback; no new widget kind, ambient I/O, implicit TX or privacy inference. Require an exact preview for location and other values; latest confirmed valid revision changes only viewer tally. Leave anchors, event/gesture/timeline bounds, revision/restart and compact envelope to tests/ADRs. | Making controls mandatory or auto-acting makes old readers lie, and freezing an ambiguous revision scheme loses audit history. |
| R64-09 | **Value semantics and source round-trip**: legacy clocks, new epoch, numeric classes, Unicode and preserved editable source. | Keep legacy date/units, proposed 2025 UTC seconds for new values, scaled integer/rational by default, floats only as explicit typed opt-in; maintain raw bytes and stable editable IR. Approve exact epoch/units/rounding, NFC/bidi version and fallback, and invalid UTF-8 handling only with per-field evidence. | Silent rounding, normalization, or flattening destroys repeatable identity and makes a second editor unable to recover an old object's meaning. |
| R64-10 | **Form dictionaries, nested composition and optional rendering codecs**. | Keep legacy flat/exact keyed slots, review three descriptor hashes as provenance rather than active allocations; permit future hash-pinned composition only with namespace/cycle/child-failure evidence. Approve no Standard photo codec or bound ALT here, and no native draw-run opcode; keep future adaptive layout possible without changing fixed coordinates. | Wrong short IDs or edition semantics break offline forms; an early codec/run assignment may make tiny viewers permanently expensive. |
| R64-11 | **New typed domains, optional records and allocation discipline**. | Ratify optional-only intent for logbook ext70 (AB/AC remain WPT/ROUTE), TELEM, APRS/weather, forms and station profiles; reserve future extensions rather than polish unapproved layouts. No numeric candidates 73/74 or implicit location, no guessed quality/authority; retain representation and source residuals. | Reusing existing IDs or demanding cold resources defeats backward compatibility and makes future data opaque or wrong. |
| R64-12 | **Proof before V1**, including every carried legacy rule. | Require exact fixture/expected-output traces and scoped outcomes, Phase 4 clean-room, independent differential and device tests, full unknown-skip, reproducible binary and 1,281 budget checks, ADR dispositions and FROZEN.md. Stay draft where qualification is missing. | Green regression CI alone can freeze behavior only one implementation happens to share. |

## A2 follow-up decision record

### R64-A2a: Text repertoire and glyph fallback

**Decision:** Define which text each field can encode and preserve separately from the glyph repertoire a conforming viewer can reliably display.

**Options:** Require rendering of every encoded character; freeze a larger bundled glyph set now; or qualify a small baseline and allow visibly degraded rendering outside it.

**Recommendation:** Start qualification with printable ASCII (U+0020–U+007E), and exercise line breaks separately wherever the pinned field grammar permits them. Keep the field encoding and exact received text independent of font coverage. Render the original character when a supported fallback font has it; if the glyph is still unavailable, show a recognizable missing-glyph marker and a visible notice rather than silently transliterating, substituting a look-alike, or dropping text. Keep the original available to preserve and copy wherever that action is supported. Choose any larger baseline with cross-device evidence; Unicode version, normalization, bidi and invalid-byte behavior remain R64-09 evidence gates.

**What it forecloses:** Tying accepted text to a font would reject otherwise valid documents, while requiring all encoded characters to render on all devices would overpromise support. Silent transliteration would obscure data loss in identifiers, location labels and form answers.

**Qualification evidence:** For each relevant field and target, check baseline characters, supported non-baseline glyphs, an unavailable glyph, and allowed multiline text. Assert original text and preserved bytes independently of the displayed fallback.

### R64-A2b: Per-feature capability claims

**Decision:** Record capabilities per feature, app/platform and, where relevant, export format or transport. They are independent claims, not an all-or-nothing support label or new wire flags.

| Capability | Evidence needed for a complete claim |
|---|---|
| Preserve | Open, save and reopen without dropping or altering the received feature data, even when it cannot be rendered or edited. |
| Display | Show all in-scope labels, values, ordering and semantics; visible fallback, omission or truncation means partial display. |
| Edit | Apply a supported change, then save and reopen with the intended result and untouched feature data intact. |
| Export | The artifact actually delivered by the app preserves the semantics promised for that target format; verify by parsing the downloaded artifact. |
| Transmit | Independently qualify the specific transport and operator confirmation flow. A transmit claim does not follow from export or preservation, and approval of this review does not authorize transmission. |

**Options and recommendation:** Use the five separate axes rather than one supported tick or a ladder that implies one capability grants another. Record complete, partial, unsupported, or unqualified per axis. Apps must never present partial display or export as complete: show a visible incomplete notice and its scope, and disable an export that cannot be offered with a truthful, actionable warning before download. An app may preserve content it cannot display, and transport of opaque bytes does not imply the app can edit or render them.

**What it forecloses:** A single support label can conceal missing pages, form fields, routes or schematic connectivity. An evidence-backed matrix keeps those app gaps visible without making them part of the wire format.

**Qualification evidence:** Use semantic content assertions for each capability advertised, including negative cases for partial and unavailable operations. Section E (app completeness) addresses F01–F04 separately without changing the wire format.

## Remaining choices and evidence

- SCRIBE §14: **P3-BASELINE-PRESERVE, P3-COMPRESSION, P3-DRAW-RUNS, P3-TEMPLATE-COMPOSITION, P3-CORE-LINK, P3-OTA-TABLES, P3-RASTER-BASELINE, P3-INTERACTIVE, P3-FORM-REPLY, P3-LOGBOOK, P3-WEATHER-APRS, P3-TELEM-SERIES, P3-TIER2, P3-BOUNDS**. Apply #65 evidence only after a separate review; a measurement or proposal does not allocate production bytes or close a gate. The proposed ≤10 B includes the application reply only; 9 B is a warm-body target, not a completed result.
- QUILL §7: **P3-Q-BOOT, P3-Q-FIT, P3-Q-RESERVE, P3-Q-AUTH, P3-Q-ECHO, P3-Q-OPAQUE, P3-Q-RF-SAFETY**. Separately decide control-tail/selector counts and byte order, time units/lease/wrap etc., complete-only reassembly/dedup/binding and offline qualification. No hardware, signing, or TX in this review.
- The [historical discrepancy register](REVIEW-0064-DRIFT.md) records the original comparison, not outstanding votes on the approved dispositions. [ADR, MUST and test-gap crosswalk](REVIEW-0064-COVERAGE.md) records coverage and unresolved rows; it does not certify that every legacy operand has a byte-level asserted vector.

- **P4-ENGINEERING-GLYPHS (open):** Qualify the optional presentation supplement `°` (U+00B0), `±` (U+00B1), `µ` (U+00B5), `Ω` (U+03A9), and `Δ` (U+0394). Use shared fixtures with each symbol in representative dimension labels, units, and form text where the field encoding permits it (e.g. `23 °C ± 1 °C`, `10 µF`, `50 Ω`, `ΔV`). Compare Python, native Rust, and browser/WASM outputs with the bundled fonts, including offline and missing-glyph cases. Assert that every claimed glyph is recognizable and unclipped, that an unavailable glyph yields both a marker and a visible notice, and that the original decoded text and preserve-mode bytes stay exact. Do not substitute `u` for `µ` or treat U+03BC as U+00B5. Record the renderer, font, platform and outcome per glyph. Do not advertise the supplement as qualified until the evidence agrees; this does not alter field encodings or the ASCII baseline.

## Approved draft dispositions

- **R64-01**: Approved exact carried SHA-256 admission, advisory-only forwarding edits and proposal-only corrections.

- **R64-03**: Approved E0–E7/E8–EF design, not production emission. Registry, fallback association and old-reader evidence are required.

- **R64-04**: Approved scoped fallback and suffix suppression. Exact association and cross-runtime complete-stream tests still gate implementation.

- **R64-05**: Approved raw logical T CRC plus tid, matched-only fields, version/full hash for nonlocal resources, and no wait for ext69.

- **R64-06**: Approved admission and cumulative rollback semantics; compatible ADR 0009 limits carry forward and new numeric minima wait.

- **R64-07**: Approved reserved-only HF, inert VHF, disabled echo and whole-object ACK; no PHY, timing, expiry or binding qualified.

- **R64-08**: Approved 0 B static fallback and local tally only; preserve both replies. Encoding, event bounds and restart rules wait.

- **R64-09**: Approved legacy values, signed 2025 UTC seconds for new absolute times, exact preserve and explicit-only float.

- **R64-10**: Approved three provenance hashes, flat forms and exact keyed slots; hold composition, photo codec and draw-run.

- **R64-11**: Approved optional domain semantics and ext70 only; AB/AC remain WPT/ROUTE, 73/74 unallocated, source and consent preserved.
  - **Mode follow-up (Matthew):** QUILL belongs in the native operating-mode enumeration. Keep existing codes immutable and keep record/schedule and template-slot namespaces separate. SPEC_V1.md §5 records proposed ordinals, literal fallback, byte cost and the old-reader/ADIF qualification gate. No allocation, registry edit, or encoder emission is approved by this addition alone. ADIF 3.1.8 also has no QUILL mode or MODE_STR field. The current ADI serializer leaks that internal key if given the native literal, so native storage and ADI interoperability have separate tests. Older positional and keyed template readers need distinct fallback coverage.

- **R64-12**: Approved per-rule evidence/tracked gaps and separate explicit FROZEN.md signoff; nothing frozen by this review.

- **R64-02**: Approved implicit WIDTH 1, pinned existing wire tables and preserved bytes. Current width-2 runtimes untouched. The stock Python baseline, modeled Python candidate, native Rust baseline and corpus impact are recorded; cross-renderer candidate goldens remain an implementation gate.

- **R64-A2a**: Approved printable ASCII (U+0020–U+007E) as the baseline rendering repertoire, separately from each field's encoding and exact preservation guarantees. Use a supported fallback font if available; otherwise show a missing-glyph marker plus a visible notice. Never silently transliterate. The engineering-symbol supplement remains unqualified pending **P4-ENGINEERING-GLYPHS**.

- **R64-A2b**: Approved as written: report independent preserve, display, edit, export, and transmit capabilities per feature and applicable app, platform, format or transport. Never present partial display or export as complete. Label the affected scope and disable export if it cannot be offered with a truthful, actionable warning. This is not a wire change or transmit authorization.
