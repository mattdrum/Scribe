# 0029. APRS-style objects, items and bulletins

**Status:** proposed for Phase 2 checkpoint, Tier 1 objects/bulletins.

## Context
APRS-style Object/Item records and group bulletins provide geographic/organizational data. A lock on asserted origin, source call, TTL or seq would make replays or unrelated senders look authoritative. V1 must keep observations separate from remote state mutation.

## Decision
- New typed, optional L2 schemas on existing location/record primitives; no A3/WPT opcode or RF protocol change. Candidate immutable Object/Item fields: kind, asserted origin, local display name, optional timestamp and bounded unsigned TTL, live/tombstone, position/symbol/comment and optional SCRIBE reference. Preserve native IDs for bridge conversion; namespace display names by asserted origin without treating a claim as authorization. Separate transport provenance from content.
- TTL changes local visibility of that observation only, not its object ID, authorization or another station's content; no expiry inferred from absent/unknown time. “Kill” is an attributed report in pre-alpha, never an automatic deletion or authorized replacement. Future trusted behavior uses verified authority and full SCRIBE-ID1 under ADR 0022. Unknown symbols display identifiers without inventing names.
- Bulletin candidate: origin claim/group/sequence/issued time/expiry and typed text/ref. Deduplicate identical complete objects by full ID; sequence reuse/mismatch is ambiguity, not authority. Recognize existing messages/ACKs unchanged. Reserve a query/capabilities shape as an inert advisory request only; no auto-reply, auto-forward or new APRS PHY. Nothing extra when absent; mark provenance as unverified.

## Alternatives rejected
- **Repurpose A3/WPT or create new plot op:** rejected; legacy semantics must survive and drawing is separate.
- **Mutable object keyed by asserted name or accepted solely by newest seq/TTL:** rejected; conflicts and unauthorized kill can hide unrelated records.
- **Require APRS RF/link, convert every received item to gateway traffic:** rejected; presentation is transport-independent and never forwards on receipt.

## Wire layout, byte costs and budget-gate impact
Use bounded length-delimited candidate L2 schemas; absolute timestamp signed 2025 seconds, TTL u seconds. Example **not assigned** body with 1 kind + (1+5) origin + (1+7) name + 1 near-epoch time + 2 TTL=900 + 2 one-byte zero-coordinate varints + 1 symbol = **21 B** before status/presence/ref; one-byte ext/type-length-CRC + default stream → 29 B illustrative. Older WPT/A3/REF unchanged. 4 B human reply and ≥8 B human-visible correction/base follow ADR 0022, no automatic authority from them. TTL part of an immutable observation’s data when used there; any link TTL stays outside identity. No wire changes or same-input overhead for absent feature. **UNDECIDED:** carrier, discriminator, field widths/masks/type ranges, source format and expiry tolerances; compare actual formats against exact equivalent source with 1,281 legacy budgets intact.

## Core, Standard and Full degradation
**Core** literal origin claim/name/known fields/raw symbol and status; cannot invent icons or deletion. **Standard** known Object/Item L1 styling and local bulletin grouping, retains immutable past observations. **Full** can show source lexemes/explicit adapter preview, but even Full does not accept spoofed kill or revise historical identity.

## Required conformance vectors (planned, not built)
- `aprs_same_name`: separate claims with same local name, no cross-origin substitution.
- `aprs_kill_untrusted`: retain original, attributed tombstone only.
- `aprs_ttl_900`: t+899 visible, t+900 expired for known issue time; unknown time yields unknown, not guessed latest.
- `aprs_seq_reuse_and_duplicate`: equal complete ID deduped; different object with same seq kept/flagged and no expiry refreshed.
- `aprs_query_inert`: no output/ingress side effect; raw references and unknown symbol remain safe.

Additional source/evidence gate: Fictional same-name origins, sender sequence conflict/replay and out-of-order events, tombstone rejection as mutation, TTL boundary and unknown base time, unknown table/class and exact text/legacy ID preservation. APRS bridge parity and reuse/license review are separate from these drafts.

## Security, privacy and Part 97
CRC, radio metadata and caller string are not verifiable authorship. No relaying, auto-contact, database deletion or transmission from content. Protocol term “bulletin” does not determine regulatory permission; Part 97 bridge review deferred.

## Open questions
**UNDECIDED:** exact use of Item absent timestamp and expiry origin, full field/canonical lexeme mapping, limits/sequence conflicts, reserved query carrier and rights. No new APRS PHY or automatic bridge.

## Release-notes line (when implemented)
Defines optional transport-independent APRS-style observations and bulletins with inert tombstones and scoped expiry.
