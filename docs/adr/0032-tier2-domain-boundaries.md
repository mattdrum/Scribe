# 0032. Tier 2 designs and reserve-only domains
**Status:** proposed scoping record. Tier 2 detailed design follows Tier 1 review and precedes freeze. No Tier 2 wire freeze or allocations.

## Decisions
- **ASTRO:** candidate framed L2 observer/time/view/catalog/points, optional catalog suffixes and RA/Dec 16 vs 24 bits. Choose reference frame/epoch, RA wrap, declination endpoints, projection/FOV and a recoverable text fallback. Prefer sampled positions before deterministic propagator is verified; only hashed verified/cleared catalogs, trajectories and lookups. Preserve orbital and authoring data, not drawing pixels.
- **Spacewx/propagation:** separate TELEM schema for time/source, indices, solar wind and G/R/S; include explicit unit/quality and validity. Candidate band-condition matrix and ionosonde points; keep advisory observation separate from prediction, unknown is not “quiet.” Pin versions/provenance before bundling.
- **Spots:** one typed bounded spot record and compatible batch form reusing column encoding. Preserve legacy SOTA/POTA template 69, timestamps and original modes. Distinguish quoted reports, duplicates and receiver identity; no automatic lookup or forwarding.
- **Satellite:** keep ORBIT encoding; pair time systems and coordinate conventions with ASTRO, pin exact SGP4 and test pass/Doppler against independent references before using them as displayed facts. Transponder descriptions are hash-pinned optional receive/display data only after per-source rights review. Missing table gives labels/codes rather than putative frequency values.
- Everything outside approved tiers stays reserve-only (e.g. sampled audio codecs, unapproved domains and general patch behavior, further graphics styles). No new raw opcodes for these domains in this phase; names, slot and schema windows to be checked without committing implementations. Do not bundle tables before license review; maintain an auditable per-table source/version/digest/license record.

## Next evidence
After Tier 1 decisions, choose individual Tier 2 layouts/ADRs as needed before consolidation signoff. Compare measurements with fictional captions and native typed fallbacks, precision/license/source limits and versioned registries. No results beyond #60/#62 are asserted.
