# 0031. Station profile and independent heartbeat

**Status:** proposed for Phase 2 checkpoint, Tier 1.

## Context
Template 215 already represents a station profile; schedules and live heartbeat have different expiry and identity. Keeping all metadata mandatory—or all telemetry in one profile—would burn air bytes, change identity on every sample, and leak unnecessary optional location.

## Decision
Extend template 215 with optional keyed fields: country + license class scoped to jurisdiction (literal other), advertised services (iGate/digi, Winlink RMS/P2P, repeater/link, EOC/shelter, SKYWARN, ARES/RACES), existing modes/bands, power/backup duration, site type, optional elevation/county, bounded antenna gain/pattern ref. Operating hours reuse A6 SCHED; do not reset its epoch. No new mandatory data in existing layouts. Advertised capability/owner text is a claim, not enrollment or permission to transmit.

Use separate TELEM heartbeat for seq, uptime, battery, neighbor count and queue depth; heartbeat updates do not mutate profile identity or certify station availability. Attributed station identities and exact schema/time freshness need viewer context; absent optional values shown unknown, no substitution. Freeze enums/units as new registry rows only after review; preserve unknown bounded slots in raw form. Reserve actual ID windows, never allocate a code already used by a template.

## Alternatives rejected
- **New native station profile opcode:** rejected; use optional keyed slots in compatible template 215.
- **Embed heartbeat in profile or infer live state from claims:** rejected; freshness and identifiers differ and changing a heartbeat must not rewrite the profile or A6 schedule.
- **Unconditional location or capabilities imply radio configuration/identity:** rejected; unverified capability is just a claim and location needs explicit opt-in.

## Wire layout, byte costs and budget-gate impact
Existing ext67 body one-byte flags, u(template ID), optionally pack/theme/overrides and keyed/compact slot list. ID 215 is **2 B** ULEB128; a default empty counted-envelope example 1+2+1=**4 B body**, 12 B default stream / 20 B file if outer x ext/length widths stay one, a floor not a valid complete profile claim. Plain keyed `key=(slot_id<<2)|wire_class`; candidate class-0 slot in 200–511 gives 2 B key + 3 B u(21,600 s)=**5 B** if no boundary crossing; compact alternatives measured, not assumed. Source schema licenses/hash when used counted separately. A6 keeps its Unix-minute scale; only new absolute heartbeat timestamps use 2025 seconds; uptime is a duration. Unknown service bits do not imply services. New slot/service/antenna assignments **UNDECIDED**. No extra fields for profiles omitting them. Zero same-input increases; measure actual optional-tail size and full header width.

## Core, Standard and Full degradation
**Core** known values or numeric fields and literal Other; unsupported service bits are inert. **Standard** renders profile and a separate stale/unknown heartbeat indicator; no assumption of availability. **Full** may present scoped history or expanded comparisons, never converts a claim into admin/control authority; immutable profile/A6 bytes unchanged.

## Required conformance vectors (planned, not built)
- `profile_alpha_exact`: original template 215 encodes identically when no optional fields selected.
- `profile_other_license`: unknown enum/table does not invent class, literal Other is preserved.
- `profile_reserved_service_bit`: unknown data retained/ignored, no declared service inferred.
- `heartbeat_profile_schedule_independent`: heartbeat ID may change, profile and A6 same bytes/IDs.
- `profile_heartbeat_stale_or_unknown`: absent/expired/restored sequence and epoch correctly indicate unavailable; malformed location discarded separately.

Additional source/evidence gate: Minimal/complete fictional profile, no growth existing cases, unknown service bit/other license, absent time/power, schedule/heartbeat independent recombination, signed-time/legacy conversion, missing tables, raw preservation, explicit UI for sharing optional location and profile updates.

## Security, privacy and Part 97
Publish optional QTH/precise location/preferences only by explicit user choice. No auto lookup or radio/relay/power controls derived from an advertisement. Part 97 eligibility and station-ID remain transport policy; not granted and no TX here.

## Open questions
**UNDECIDED:** service bit/range, identity/read-only consent and locality default, jurisdiction table rights/schema, antenna units/refs, freshness/counter bound and exact byte allocation after corpus results.

## Release-notes line (when implemented)
Extends optional station profiles with independent telemetry heartbeats and unchanged schedule semantics.
