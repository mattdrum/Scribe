# 0029. APRS-style objects, items and bulletins
**Status:** proposed for Phase 2 checkpoint, Tier 1 objects/bulletins.

## Decision
- New typed, optional L2 schemas on existing location/record primitives; no A3/WPT opcode or RF protocol change. Candidate immutable Object/Item fields: kind, asserted origin, local display name, optional timestamp and bounded unsigned TTL, live/tombstone, position/symbol/comment and optional SCRIBE reference. Preserve native IDs for bridge conversion; namespace display names by asserted origin without treating a claim as authorization. Separate transport provenance from content.
- TTL changes local visibility of that observation only, not its object ID, authorization or another station's content; no expiry inferred from absent/unknown time. “Kill” is an attributed report in pre-alpha, never an automatic deletion or authorized replacement. Future trusted behavior uses verified authority and full SCRIBE-ID1 under ADR 0022. Unknown symbols display identifiers without inventing names.
- Bulletin candidate: origin claim/group/sequence/issued time/expiry and typed text/ref. Deduplicate identical complete objects by full ID; sequence reuse/mismatch is ambiguity, not authority. Recognize existing messages/ACKs unchanged. Reserve a query/capabilities shape as an inert advisory request only; no auto-reply, auto-forward or new APRS PHY. Nothing extra when absent; mark provenance as unverified.

## Evidence
Fictional same-name origins, sender sequence conflict/replay and out-of-order events, tombstone rejection as mutation, TTL boundary and unknown base time, unknown table/class and exact text/legacy ID preservation. APRS bridge parity and reuse/license review are separate from these drafts.
