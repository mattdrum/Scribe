# 0028. METAR, TAF and structured forecasts

**Status:** proposed for Phase 2 checkpoint, Tier 1.

## Context
Existing A3 and dictionary 5 weather should remain byte-identical. METAR/TAF are structured measurements and forecasts with important ordered/qualified source text; the project wants reuse without silently dropping imported lexical details.

## Decision
- Use three bounded typed L2 schemas with independent record lengths (prefer compatible shared carriers, no fresh raw opcode). METAR order candidate: station identity, observation time, wind direction/speed/gust/variability, visibility/qualifier, ordered weather and cloud rows, temperature/dewpoint, altimeter/units, remarks. TAF adds issue/validity and ordered FM/BECMG/TEMPO/PROB intervals carrying explicit override masks; preserve order/overlap and distinguish unchanged, missing and zero. Forecast: zone or position, issue time, ordered periods, high/low, precipitation probability, sky/wind and hazard/VTEC ref. Absolute times use signed 2025 seconds; no guessed day rollover.
- Preserve exact source text when imported. Proposed: generate canonical text, omit raw residual only if byte-identical; otherwise keep length-delimited inert original text or opaque report when no trustworthy parse. A changed typed field invalidates any exact-original claim. Keep source qualifiers and unit/range mapping; unknown codes remain raw/numbered, no fake official alerts, stations or values. Known typed data + text/registry fallback, at no extra cost when unused.
- [NOAA Aviation Weather Center](https://aviationweather.gov/data/api/) station data is a source candidate, not a redistribution license claim. Verify and hash-pin exact tables, keep optional literal ID and provenance where missing. Preserve existing dictionary 5, A3 legacy weather and slots. Optional newer fronts, contour/radar graphics reserve-only under the approved domain priorities.

## Alternatives rejected
- **Copy-only reports:** rejected as sole encoding; no usable typed values/query. **Always duplicate full source:** rejected by default; unnecessary when reconstruction is byte-identical. **Canonical-only:** rejected when losing spacing, qualifiers, unknown tokens or remarks.
- **Forecast-specific native drawing ops or unverified station tables:** reject; preserve semantic fields, choose local L1 rendering and exact licensed pinning, with source remaining inert.

## Wire layout, byte costs and budget-gate impact
Existing A3/dictionary 5 unchanged. Under Decision order, new absolute times are s seconds from 2025, durations u seconds and exact scaled/rational conversions; masks distinguish untouched, explicit missing and zero. Candidate raw x with one-byte ext ID and 26 B **hypothetical** typed body: 3 B default header + 1 type + 1 length + 1 ext + 2 CRC + 26 = **34 B**. Raw fictional example `METAR ZZXX 010000Z 27012G18KT 6000 -RA BKN012 09/04 Q1005=` is 58 ASCII bytes; carrying as one length-prefixed residual adds **59 B** (93 B modeled total if envelope length width stays 1). Compare byte-identical canonical case vs residual+typed case; source text may be smaller for some reports. Carrier/codepoints, exact masks/order of all bounded field variants and forecast enum/qualifier values, sparse defaults and residual limit **UNDECIDED**. 0 B absent; no incumbent slots increase; report complete stream sizes and the same-input 1,281-case gate.

## Core, Standard and Full degradation
**Core** displays known numbered/typed values, raw code/ID and notice for missing semantics, independent ALT where sent. **Standard** renders matched versioned station and weather tables into L1 reports; absent field cannot become zero. **Full** adds exact untouched source view and ordered changes without treating unknown words or conflicts as forecast truth.

## Required conformance vectors (planned, not built)
- `wx_canonical_vs_residual`: byte-exact same original including spacing, remarks and unknown tokens; structured edit invalidates original exactness unless reconciled.
- `wx_taf_order_override`: retain FM/BECMG/TEMPO/PROB ordering/overlaps; absent wind override independent from explicit missing/zero.
- `wx_unknown_station_or_code`: typed data/raw identifiers and notice, no invented or locally substituted airport.
- `wx_epoch_rollover_missing`: ambiguous source day cannot silently assign wrong time; enforce explicit basis and safe malformed input behavior.
- `wx_cost_identity`: exact complete stream with/without residual, ticker and unchanged old A3 in all viewers.

Additional source/evidence gate: Canonical/import byte equality including spacing/remarks and unknown tokens; TAF change groups; missing-vs-zero/unknown station/table and extreme times; DST display without on-wire rewrite, Core fallback and template budget. Compare complete file/stream cost with source text per fixture; raw retention may cost more, never promise compression by dropping semantics.

## Security, privacy and Part 97
Treat attributed reports as data, not official warnings, clinical or dispatch instruction. No external lookup, auto-forward or TX by content. Part 97 policy and licensing separate before deployment/redistribution; no assumption that available station snapshots are cleared.

## Open questions
**UNDECIDED:** legal station snapshot and hash, field/code/quality registry, tri-state masks, framed carrier, dimension/row caps, exact malformed/source conflict and explicit missing policy. Confirm unapproved graphic/front variants stay reserve-only.

## Release-notes line (when implemented)
Adds typed METAR, TAF and forecast decision records with exact source preservation and truthful fallback.
