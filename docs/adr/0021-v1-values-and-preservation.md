# 0021. Canonical authored values, exact legacy values

**Status:** proposed for Phase 2 checkpoint.

## Context
The wire has multiple time conventions and accepts bounded historical non-minimal bytes. Without explicit canonical-vs-preserve behavior, a decoder could change an existing identity just by normalizing UTF-8 or integer widths. §15.8 also leaves display conversions vulnerable to differences among runtimes if used as normative byte math.

## Decision
- Newly introduced absolute times: signed seconds from 2025-01-01T00:00:00Z; relative durations/ticks name units separately. Legacy A0/A6, A5, forms/slots and §15 retain their exact epochs/units. No reinterpretation of an old field. Candidate detail: use POSIX-style UTC seconds, no distinct leap-second code; time zone and formatting are presentation, never inferred from sender position. Confirm sentinel/missing-time rules field by field.
- Newly authored numeric fields use shortest ULEB128; signed fields zigzag before ULEB128. Parse only bounded integer widths and lengths. Accepted bounded non-minimal legacy octets are preserved in preserve mode including framing, not normalized; invalid overflow/truncation must yield defined incomplete/reject behavior. A parsed IR value is not the raw bytes.
- §15.8 unit/precision conversion uses exact integer or rational arithmetic, never floats for the normative conversion. Keep known coordinate datum/units as such rather than coercing an unknown datum to WGS84. **Proposed:** if a target must round, specify one round-to-nearest/ties-to-even step at a named precision; renderer-only floats never feed wire decisions. Range and overflow reject before narrowing. Temperature/pressure schema conversions must distinguish multiplicative scale from affine offset.
- Newly authored human text NFC; exact received UTF-8 bytes remain unchanged in decode, identity, preserve, and verified replay. [UBA](https://www.unicode.org/reports/tr9/) controls display order, not storage or field order. Explicitly bound unsupported glyph/shaping cases and isolate display of untrusted field values. Exact legacy text and verbatim interchange syntax (e.g. METAR) use separate preservation paths; no implicit rewriting of an existing message.
- Editable source covers named objects, data/labels, transmitted LaTeX/diagram text/keys and opaque op bytes. Keep source-only state out of wire by default. Do not reconstruct authorship from pixels; keep raw frames alongside the editable IR; canonically edited output is a new object.

## Alternatives rejected
- **Rebase old timestamps or infer time zone:** rejected; old bytes must keep old meaning. Unix time on every new field is rejected in favor of the selected 2025 epoch; adapters can convert outward.
- **Normalize text or LEB bytes on receipt:** rejected; would change object/digest or external source representation. Authored values can use canonical bytes without modifying existing streams.
- **Normative host-float math:** rejected for §15.8; platform rounding and repeated conversion are not a stable wire definition.

## Wire layout, byte costs and budget-gate impact
New absolute time fields use signed seconds from 2025-01-01T00:00:00Z, encoded zigzag then ULEB128; durations state their unit, not a second time origin. Legacy A0/A6/GROUNDTRACK Unix minutes, A5 days since 1970 + minutes-of-day, ext 68 legacy 2020 forms/slots, §15 geo signed 2025 seconds or explicit precision ticks remain unchanged. Shortest unsigned width `max(1, ceil(bit_length(x)/7))`; signed zigzag `2v` for v≥0, `-2v-1` otherwise. Exact examples: `u127=7F`, `u128=80 01`; epoch, −1 s, +64 s encode `00`, `01`, `80 01`. If accepted in a bounded legacy context, zero `80 00` stays 2 B preserve mode, never newly authored. Signed domains/max widths/sentinels per field **UNDECIDED**, not inherited by host integer size.

Existing §15.8 precision selector +1 B when present, plus `V(datum)` if b6; no extra byte absent. Coordinate scales 10⁻⁵..10⁻⁸ degree, elevation 0.1/0.01/1/0.001 m, time 1/0.1/0.01/0.001 s. Exact example: −125 × 1/100 m = −5/4 m. Proposed one ties-to-even step at output only if narrowing; target rule **UNDECIDED**. Raw text `tstr` uses `u(n<<1)` plus n byte payload (compressed flag in low bit for STX1). Example newly authored raw `e`+acute is 3 payload B before NFC, 2 B after; 4→3 B including one-byte length, not a universal compression claim. No new tier/epoch metadata in legacy streams and no assumed savings; run the same-input gate on all 1,281 slots and track any authored-field changes explicitly.

## Core, Standard and Full degradation
**Core** displays known typed raw/exactly converted value and explicit unavailable shaping/interpretation, not guessed units. **Standard** and **Full** share scalar semantics/encoded bytes, add richer types and editing only; bidi and visual layout don't mutate glyph source bytes, textual order, object IDs or numeric semantics. Keep original byte provenance separate from canonical edits.

## Required conformance vectors (planned, not built)
- `uleb127_128_and_signed_limits`: short boundary, negative and positive extrema/overflow as declared.
- `legacy_nonminimal_preserved`: retained `80 00` survives; authored zero emits shortest.
- `legacy_epoch_and_2025_seconds`: exact instant across UTC boundaries and predecessor encodings; missing not inferred.
- `rational_precision_cross_decoder`: exact output for −5/4 m and conversion ties checked per approved precision.
- `nfc_bidi_literal_storage`: authored NFC, wire preservation of decomposed import/opaque text, isolation/no reordering stored text.
- `editable_opaque_sibling`: no raw loss on preserved unknown; changes in an authored field produce distinct full object identity.

Additional source/evidence gate: Exact round trips at shortest/non-minimal boundaries and valid suffix after unknown bounded op; UTC date crossing and old/new epochs; rational ties, signed extreme and negative temperatures; combining characters and bidirectional text; named objects/unknowns survive preserve mode in all implementations. Reference [#60](https://github.com/mattdrum/Scribe/pull/60) and [#62](https://github.com/mattdrum/Scribe/pull/62).

## Security, privacy and Part 97
Never treat text formatting controls as protocol delimiters, issue commands based on display order, or trust malformed Unicode because bytes were retained. Bound limb/field widths and samples; not a decoder vulnerability reproduction.

## Open questions
**UNDECIDED:** hard widths/limits per field, leap seconds/sentinels and invalid text behavior; implement exact import vs human-field NFC eligibility; approve integer target and rounding policy with Unicode version, shaping and bidi isolation.

## Release-notes line (when implemented)
Canonicalizes newly authored V1 times, bounded integers and Unicode without rewriting received wire bytes.
