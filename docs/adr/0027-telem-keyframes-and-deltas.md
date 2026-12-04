# 0027. Immutable TELEM keyframes and schema-relative deltas

**Status:** proposed for Phase 2 checkpoint. TELEM is in V1; carrier code and physical fields are candidates until reviewed.

## Context
Timed observations can be compact without risking stale dependence on a lost intermediate update. The Phase 1b checkpoint included TELEM while reserving general content patching. Candidate Tier 1 schemas and the unchanged A3/A7 need exact compatibility.

## Decision
- One optional, length-delimited TELEM body in an ancillary extension; TPLREF may embed the same body as a framed typed slot, never another dialect. Candidate ext 73 and advisory cap bit 20 require registry review, not allocations. Candidate header b0 delta, b1 inline schema, b2 ident, b3 series, b4 delta-of-delta, b5 seq, b6–7 reserved send-zero/ignore. Proposed field order: flags, schema ID/version, optional station ID, optional seq, signed absolute time, optional base seq, presence/change masks, bounded values. Define widths, minimum presence and backwards skip before SPEC. A delta-of-delta flag is meaningful only for an independently interpretable bounded series; a DELTA must identify its keyframe and sequence, and a missing/unsupported dependency does not produce guessed output. Preserve existing A7 DATASET and A3 bytes; charts read compatible typed values and fall back to data/ALT on missing style. Candidate repeated records within one framed carrier are subject to independent recovery/size analysis.
- Deltas describe **new immutable observations**, relative to a known keyframe, never the preceding delta or a SCRIBE object patch. Bind keyframe lookup to station + schema ID/version/hash + agreed stream/session + sequence. Require an explicit or independently trusted source binding for store-forward. A missing/ambiguous/expired base gives incomplete raw/summary, not fabricated values or implicit zero. Propose separate observed/missing and changed/inherited semantics (including explicit NA); must not confuse no observation, unchanged, and zero. Ordinal wrap/restart needs explicit instance rules; duplicate deliveries idempotent and missing one delta cannot poison the next. New absolute times are signed 2025-epoch seconds.
- Freeze known unit/quantity IDs, scale and offset exact rational, bounded encoding classes and field limits in immutable hashed schemas. Propose canonical SI-style units by quantity (e.g. °C, Pa, m/s, mm, V) with exact aliases preserving A3 °F/0.01 in and existing slot semantics; affine and APRS EQNS conversion need independent known answers. Unknown quantity with known class renders raw value/unit code; unknown encoding or mismatched semantic table goes to independent fallback, never reads through unknown-width data. Inline typed fallback uses ADR 0020; optional labels, no payload code.
- Tier 1 schema set: wx-basic, wx-full, HAB, power, heartbeat and station-status. Use TELEM series where it pays; propose bounded common `n, dt` plus explicit gaps and optional nibble/delta-of-delta for eligible fields, not another general patch system. HAB gets current position/status and a reference to unchanged GTRACK data; no raw RF protocol additions. Tier 2 spacewx is covered separately; external legacy source tags and opaque bridge bytes are reserved unless the scope is approved.

## Alternatives rejected
- **Chain each delta to the previous delta:** rejected; one erased update would poison every subsequent one.
- **Overload general object patches, mutate observations, or duplicate a separate TPLREF dialect:** rejected; TELEM creates immutable observations and embeds the same bounded typed body when appropriate.
- **Missing base acts like zero or last live reading:** rejected; truthful incomplete must distinguish not observed, inherited, changed and explicit NA. A single presence bit alone cannot represent these states.

## Wire layout, byte costs and budget-gate impact
Logical draft TELEM flags/order in Decision is a candidate; ext/cap/slot allocations and count/NA masks **UNDECIDED**. With a 3 B default stream, short x header/type/length, single-byte ext and CRC cost **8 B before body**; payload ≥128 B widens the outer length, optional advisory cap may grow its varint. Using illustrative 1 B each flags/schema/version/near-epoch time/seq/mask/scalar → 7 B body / **15 B stream**; adding base seq and change-mask byte → **17 B** before explicit NA/ident, only a toy assumption. A real timestamp farther from epoch needs wider minimal signed encoding. Per-field classes include fixed representations, logical enum, bytes, potentially finite IEEE formats only if explicitly accepted, exact scaled integer/rational by default; widths/byte order/NaN sentinel **UNDECIDED**. Budget embedded TPLREF framing once. New wx-full ~40 B key / 47 B with ident / 22 B delta; HAB ~31/17 B are earlier hypotheses, not a measurement. Preserve 1,281 baseline budgets, no costs when absent; new TELEM compare complete stream, schema warming, independently lost keyframes, restart/NA and chart fallback first-use costs.

## Core, Standard and Full degradation
**Core** presents independently typed SI/legacy-unit values or code/notice on missing type/base; no invented RH/temp points. **Standard** adds stable Tier 1 keyframe-aware timelines and read-only dashboard binding. **Full** may expose decoded series, uncertainty/provenance and optional future schemas; does not rewrite original observations, turn live data into actions, or regress across replays.

## Required conformance vectors (planned, not built)
- `telem_key_delta_independent_loss`: base seq1=20 °C/RH50, seq2 lost, seq3=base+2; expect 22 °C and explicit inherited RH only.
- `telem_explicit_na_no_observation_zero`: distinguish NA, no observation, inherited and valid zero; no false readout.
- `telem_no_base_expiry_restart_wrap`: no inherited values across missing/expired/ambiguous station/hash/boot or unsigned frame rewind; preserve exact received bytes.
- `telem_rational_units`: 32 °F→0 °C; 0.01 in→0.254 mm exact, once-rounded if approved; new/old times stay distinct.
- `telem_unknown_quantity_encoding_and_hash`: raw value/unit code when framing permits, truthful incomplete otherwise, no guessing or semantic table replacement; six Tier 1 built-ins and gap handling require separate exact test vectors.

Additional source/evidence gate: Missing middle delta/keyframe, wrong schema or stale base, seq wrap, NA vs inherit, bounds, canonical exact rational math, preserve and optional compressed table absence in all viewers. Analyze one card plus N updates, first acquisition and late/offline cache loss, independently receivable keyframes/batched bodies, weather ~40 B key/~22 B delta and HAB ~31/~17 B as prior hypotheses, not measurements or gates. Verify old 1,281 same-input budgets separately.

## Security, privacy and Part 97
Only bounded inert typed data; hide no meaning and expose no implicit sensor, station-control, logbook persistence or card-originated remote requests. Mark stale and unverified bits; any unattended RF use requires separate Part 97 control/ID review. No TX qualification here.

## Open questions
**UNDECIDED:** registry assignments and public scope/authenticity, enum IDs and exact class/scale/NA representation, keyframe/sequence widths and expiry/restart, bounded series and optional floats, measured resource and late-join limits.

## Release-notes line (when implemented)
Defines immutable typed TELEM observations with keyframe-relative deltas and explicit fallback when dependencies are missing.
