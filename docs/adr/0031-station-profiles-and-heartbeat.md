# 0031. Station profile and independent heartbeat
**Status:** proposed for Phase 2 checkpoint, Tier 1.

## Decision
Extend template 215 with optional keyed fields: country + license class scoped to jurisdiction (literal other), advertised services (iGate/digi, Winlink RMS/P2P, repeater/link, EOC/shelter, SKYWARN, ARES/RACES), existing modes/bands, power/backup duration, site type, optional elevation/county, bounded antenna gain/pattern ref. Operating hours reuse A6 SCHED; do not reset its epoch. No new mandatory data in existing layouts. Advertised capability/owner text is a claim, not enrollment or permission to transmit.

Use separate TELEM heartbeat for seq, uptime, battery, neighbor count and queue depth; heartbeat updates do not mutate profile identity or certify station availability. Attributed station identities and exact schema/time freshness need viewer context; absent optional values shown unknown, no substitution. Freeze enums/units as new registry rows only after review; preserve unknown bounded slots in raw form. Reserve actual ID windows, never allocate a code already used by a template.

## Evidence
Minimal/complete fictional profile, no growth existing cases, unknown service bit/other license, absent time/power, schedule/heartbeat independent recombination, signed-time/legacy conversion, missing tables, raw preservation, explicit UI for sharing optional location and profile updates.
