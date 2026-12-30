# 0032. Tier 2 designs and reserve-only domains

**Status:** proposed scoping record. Tier 2 detailed design follows Tier 1 review and precedes freeze. No Tier 2 wire freeze or allocations.

## Context
Matthew prioritized full Tier 1 designs first. Tier 2 is approved to design afterward, not to allocate now. A scoping ADR prevents new raw primitives, registry reservations or bundled datasets being mistaken for an approved wire layout.

## Decision
- **ASTRO:** candidate framed L2 observer/time/view/catalog/points, optional catalog suffixes and RA/Dec 16 vs 24 bits. Choose reference frame/epoch, RA wrap, declination endpoints, projection/FOV and a recoverable text fallback. Prefer sampled positions before deterministic propagator is verified; only hashed verified/cleared catalogs, trajectories and lookups. Preserve orbital and authoring data, not drawing pixels.
- **Spacewx/propagation:** separate TELEM schema for time/source, indices, solar wind and G/R/S; include explicit unit/quality and validity. Candidate band-condition matrix and ionosonde points; keep advisory observation separate from prediction, unknown is not “quiet.” Pin versions/provenance before bundling.
- **Spots:** one typed bounded spot record and compatible batch form reusing column encoding. Preserve legacy SOTA/POTA template 69, timestamps and original modes. Distinguish quoted reports, duplicates and receiver identity; no automatic lookup or forwarding.
- **Satellite:** keep ORBIT encoding; pair time systems and coordinate conventions with ASTRO, pin exact SGP4 and test pass/Doppler against independent references before using them as displayed facts. Transponder descriptions are hash-pinned optional receive/display data only after per-source rights review. Missing table gives labels/codes rather than putative frequency values.
- Everything outside approved tiers stays reserve-only (e.g. sampled audio codecs, unapproved domains and general patch behavior, further graphics styles). No new raw opcodes for these domains in this phase; names, slot and schema windows to be checked without committing implementations. Do not bundle tables before license review; maintain an auditable per-table source/version/digest/license record.

## Alternatives rejected
- **Promote each Tier 2 visualization to raw native ops or flatten every object:** rejected; existing L1 paths can render lowered geometry and preserve source/typed values without a second permanent grammar.
- **Default catalog/lookup/network updates embedded or fetched per object:** rejected; non-repeatable, licensing and privacy unresolved, mandatory cost on unrelated content. Use immutable exact pinning only after rights review and explicit source selection.
- **Use active predictions as factual results without pinned model/time assumptions:** rejected. A bounded sampled ephemeris with provenance can display without embedding unknown algorithms. Unapproved new domains remain reserve-only.

## Wire layout, byte costs and budget-gate impact
No new Tier 2 bytes, IDs, slots or allocations are approved in this ADR; 0 B absent. Field layouts, length framing inside each optional domain body, enum ranges and width limits **UNDECIDED**. Byte hypotheses, not measurements or assigned layout:

| Domain | Candidate record surface | Ledger / known budget effect |
|---|---|---|
| ASTRO | observer/time/view, object catalog/number/suffix, typed positions, points/prediction | Two fixed 16/24-bit axes would cost **4/6 B per point** before flags/times; step sizes about 19.8″/0.077″ across 360° RA and half those for 180° Dec. Candidate one catalog selector + u(number) → **2 B** through 127, **3 B** through 16,383, excluding component suffix and outer framing. Price M31 and ten-night path including recoverability, full table identity and ALT separately. |
| Spacewx/propagation | TELEM series/risk and propagation observations with units/uncertainty, band-condition view | Current proposed shared TELEM field/header/mask budget, no assigned new quantity/schema numbers. Existing objects pay no cost. Price missing/sparse states and bounded matrix. |
| Spots | reporter/target, time/mode/frequency, comment, optional metrics and batch | Keep template 69 unchanged. Reusing event-column packing vs one framed record remains unmeasured. Explicit origin and scope are not implicit bytes from a cache. |
| Satellite | retain existing ORBIT; optional transponder description and pinned model/data | 0 B change to ORBIT, full digest **32 B** if explicitly used as a resource pin before framing; constrained rich prediction input costs are not yet specified. |

**Budget gate:** compare any proposed body with a faithful typed rendering and inline vs pinned resource costs, count cold install and per-object costs, maintain same-input 1,281 legacy slot ceilings. No invented “0 B” for optional content that is present; limit extra candidate bytes to measured workloads. Generic experiments do not spend AF or raw opcodes.

## Core, Standard and Full degradation
**Core** shows typed points, raw IDs/enum codes, time/ranges and notice for unknown information rather than a guessed projection or resource. **Standard** keeps bounded known stack and falls back to informative ALT/typed data for unsupported Tier 2 domains. **Full** can lower a verified domain/table/model locally; missing catalog/propagator/coordinate context gets the same conservative fallback independent of capability tier.

## Required conformance vectors (planned, not built)
- `astro_catalog_unknown_and_wrap`: RA wraps exactly, declination endpoint within bound, unknown catalog/component preserves ID with fallback, missing model cannot fabricate a position.
- `astro_trajectory_costs_and_old_viewer`: same fictional ten-night points/time across both precision candidates and ALT; unknown optional record does not consume next draw chunk.
- `spacewx_unknown_versus_zero`: missing input/hazard code clearly distinguish unknown, alert freshness and data provenance; legacy TELEM schemas unchanged.
- `spot_batch_and_origin`: duplicate vs distinct station reports with same time, expiry and mode, unchanged legacy template and retained unknown data.
- `sat_model_version_determinism`: same pinned TLE/Sat propagation edition yields independent checked results for an inert test; wrong/missing table triggers notice; legacy ORBIT exact bytes untouched.
- `reserve_only_traffic`: unassigned/private or unknown bounded schema receives no implicit mandatory behavior, and no unused metadata goes onto existing frames.

Additional source/evidence gate: After Tier 1 decisions, choose individual Tier 2 layouts/ADRs as needed before consolidation signoff. Compare measurements with fictional captions and native typed fallbacks, precision/license/source limits and versioned registries. No results beyond #60/#62 are asserted.

## Security, privacy and Part 97
No implicit catalog fetch, authority or recurrence from a card; no remote actions/rig control. Tables must pass per-item licensing, provenance, stale-data policy and bounded memory/compute review. Data/estimates not instructions to make station-control or safety decisions. No TX.

## Open questions
**UNDECIDED:** Tier 2 review order after Tier 1, individual record/enum/layout and budget choices, deterministic propagation frames/rounding, exact table/licensing inventories, interoperability scope and reconciling legacy reserve windows. No reserve-only domain is admitted merely by being named.

## Release-notes line (when implemented)
Documents the V1 Tier 2 design boundary and preserves space for future typed domains without altering current records.
