# Phase 3: records, telemetry and Tier 2

Baseline `8f76abfec1c27b409e74d3259644c4fde3b1384c` and fictional data only. [Gates](https://github.com/mattdrum/Scribe/blob/22511c5/SPEC_V1.md#L198-L218) · [ADR decision source](https://github.com/mattdrum/Scribe/tree/d19a136d9470372c11efcefed86d8b63bd05709d/docs/adr).

Run from repository root after installing SCRIBE's existing Python dependencies:

```sh
PYTHONDONTWRITEBYTECODE=1 python research/phase3/domains/measure.py --check
```

[Exact vectors](vectors.json) are deterministic. Drop `--check` to print them. Stock codec measurements use uncompressed SCRIBE streams including header and CRC unless stated; file form adds eight bytes. Stock cases round-trip their exact encoded bytes. Lab bodies are emitted and measured experimental serializations, **not production wire or allocations**; outer framing, manifest setup and RF are excluded unless separately identified. Semantic labs exercise selected cases only, not the complete gate coverage or Python/Rust/WASM agreement.

## P3-LOGBOOK

| Case | Stock A5 stream / file | External ADIF | Lab rich body |
|---|---:|---:|---:|
| One contact | 46 / 54 | 141 | 42 |
| Six contacts | 244 / 252 | 846 | 257 |
| One with alternate source spelling/whitespace | 46 / 54 (lexemes not retained) | 141 | 185, including 143 literal residual |

Six individually framed A5 chunks total 260 B without stream header, vs 241 B for one shared chunk. Lab bodies add separate directional confirmation state and row framing to the A5 payload. Vectors pin AB/AC to existing WPT/ROUTE, prove opaque x70 and good sibling survive stock round trip, recover a known row after an unknown lab row, and assert lossless source retention when needed. The opaque x70 control proves its **carrier only**, not a deployed logbook codec.

**Recommendation:** keep A5 unchanged for its supported subset. Use bounded, versioned ancillary ext70 for rich rows only after an ADR defines exact fields, defaults, caps and invalid-tail behavior. Explicit row lengths for a batch, separate directions, source residual only when exact reconstruction differs; test an inert literal-only alternative before choosing the residual path. No width or batch limit chosen on six closely matched contacts.

## P3-WEATHER-APRS

| Case | Source | Stock exact-text ext66 stream | Lab typed / with required residual |
|---|---:|---:|---:|
| Canonical METAR | 50 | 52 | 17 / 17 |
| Same METAR with punctuation | 51 | 53 | 17 / 69 |
| TAF ordered FM/TEMPO/PROB30 | 105 | 96 | 62 / 62 |
| Forecast period | 53 | 54 | 25 / 25 |
| APRS object/item/bulletin/tombstone | 35–53 | 45–61 | 25–33 / 62–87 |

Stock positioned A3 weather is 52 B stream / 60 B file vs 67 B source. Labs reconstruct exact canonical weather strings from the tested bodies and preserve ordered TAF groups; independent semantic checks distinguish present-zero, unchanged and missing. No month/year guessed for METAR/TAF. APRS source retention is priced conservatively as exact literal because no general canonical APRS reconstruction was proven. A timestamp-less item has unknown freshness; when time is known, the expiry control exercises exactly issue + TTL. No action from a tombstone.

**Recommendation:** keep ext66/A3 unchanged. For optional bounded typed records, prefer canonical only when exactly reconstructible; on residual-heavy messages keep an inert literal, with typed enrichment only when it buys semantics. No guessed TAF/ISSUE dates, no guessed freshness/expiry. Leave actual carriers, complete TAF precedence/fields, station/code-table rights, APRS bridge behavior and numeric TTL defaults TBD.

## P3-TELEM-SERIES

| Fictional schema | Eight independent lab keys | Key + seven deltas | Seven unbatched / matched batch | Cold labels + 32 B pin |
|---|---:|---:|---:|---:|
| wx-basic | 175 | 142 | 125 / 135 | 80 |
| wx-full | 223 | 155 | 137 / 147 | 126 |
| HAB | 211 | 149 | 132 / 142 | 82 |
| Power | 181 | 144 | 127 / 137 | 79 |
| Heartbeat | 143 | 137 | 120 / 130 | 66 |
| Station-status | 151 | 138 | 121 / 131 | 79 |

Savings are 6–68 B warm before framing; conservative independently framed batch is **+10 B** at equal observations. Lab checks prove missing/zero distinction, dropped-middle recovery without previous delta, no-base late join, no cross-boot inference and no recovery after base eviction without a new key. Exact vectors price hypothetical binary32 widths for the same input integer values, not a type proposal. Stock A7 scalar controls are 34–44 B per stream but not equivalent typed data. Stock ext67 keyed controls for station 215 are 21 B without location / 25 B with a fictional grid; pinned starter pack does not compile 215. Separate heartbeat does not change profile bytes. The supplied labels are not a full schema; exact manifest, binding and RF costs remain absent.

**Recommendation:** scaled integers/rationals, independent keys first and opt-in deltas only with exact immutable keyframe and station/schema/session binding. Keep location omitted by default and heartbeat separate. Do not choose batch or assign ext73/cap20 here. Rate, expiry, full schema hash placement, serial widths/wrap and field limits remain TBD pending same-meaning all-in loss/cold tests.

## P3-TIER2

Fictional A8 ORBIT is 60 B stream / 68 B file (exact two 69-character TLE lines reconstruct); with stock GROUNDTRACK it is 73 / 81 B. Five stock Python SGP4 reference points cost 20 B at 16-bit/axis or 30 B at 24-bit/axis as experimental samples. Max absolute axis quantization errors were 0.002629982° and 0.000008394° **relative to that same model**, not independent propagation error. A6, A8 and GROUNDTRACK stay untouched. Six laboratory spot bodies are 258 B separately or 110 B shared. Empty ext67 template 69 ref is 11 B but there is no compiled template 69 in the baseline pack, so it is not a functional spot comparison. Inert space-weather ext66 is 60 B; lab scalar with provenance/status costs 16 B before framing; no matrix or matched semantic corpus.

**Recommendation:** maintain Tier 1 first; measure provenance-bearing scalar space weather before matrices, and scoped spot batching before assigning any subtype. Reserve 16-bit for candidate coarse display and 24-bit when needed, not fixed default choices. Evaluate ASTRO/satellite jointly with an independent orbit reference using pinned time/model and licensed data before selecting precision; no catalog snapshot or new Tier 2 body allocated.

No production codec, conformance harness, existing vector, registry, historical capture, on-air/hardware operation or wire change was performed here. Global same-input budget/CI is tracked separately.
