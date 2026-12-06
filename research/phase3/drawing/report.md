# Phase 3: drawing runs and compression

Research only; no new opcode, codec, registry entry, or accepted wire change. Baseline is SCRIBE main `8f76abfec1c27b409e74d3259644c4fde3b1384c`; comparison is against the [Phase 3 gates in #64](https://github.com/mattdrum/Scribe/blob/22511c5/SPEC_V1.md#14-named-phase-3-measurement-gates-all-tbd).

## Decision summary

| Gate | Recommendation | What would reopen it |
|---|---|---|
| P3-DRAW-RUNS | **No opcode in V1 on this evidence.** Stock pen/POLYLINE for already-connected strokes and existing per-path multi operators when their rendering/semantics match. Retain independent native ops otherwise. | A realistic cold/recovery corpus shows material additional savings after stock robust compression, costs independent fallback, and proves byte-exact source, rendering and immutable REF/modifier `(run,index)` behavior across viewers. |
| P3-COMPRESSION | **Keep existing per-chunk raw/robust selection and STX1.** Leave standard-dictionary zstd as an existing opt-in only for exact preinstalled dictionary, not a new required dependency; avoid requiring it for independent fallback. Do not add text preset or whole-stream mode. Existing encoder choices are distinct from format changes. | Gain after framing, cold dependencies, and matched recovery outweighs portability costs. Show actual V1 fixtures and approved ADR for any new coding. |

## Method and results

Sixteen entirely fictional, deterministic scenes exercise QSL, check-in, ICS-213-style message, damage assessment, spotter report, weather/station plots, map, schematic, chart, math, diagram, bulletin, a connected track, far deltas in two D chunks, and clipped/transformed path/curves. They are the complete corpus **of this drawing probe**; they use ordinary stock core drawing, not new typed domain encodings or official production form layouts. All main results include SCRIBE file magic, stream header, chunk headers and CRCs; `results.json` contains per-scene figures and loss cases. No private captures or project customer content.

| Encoding | Total (bytes) | Evidence |
|---|---:|---|
| Stock chunks, forced raw draw text | 3,295 | Actual SCRIBE `RawStr`; rejects no content |
| Stock chunks, normal raw/STX1 choice | 2,881 | Actual SCRIBE |
| Stock robust per-chunk raw/plain-zstd minimum | 1,828 | Actual SCRIBE |
| Stock dict per-chunk raw/plain/dictionary-zstd minimum | 1,809 | Actual SCRIBE; cold dictionary adds ≥4,096 B when not installed |
| Generic same-op candidate without outer compression / with robust candidate chunk compression | 2,362 / 1,792 | Measured isolated lab bytes; **not SCRIBE wire** |
| Purpose-built per-op candidate without / with robust | 2,428 / 1,809 | Measured isolated lab bytes; **not SCRIBE wire** |
| Whole-file deflate, no preset / fixed text preset | 1,813 / 1,877 | Actual deflate bytes plus hypothetical tag/length/CRC overhead; **not SCRIBE wire**; preset adds ≥188 B when cold |

Normal raw/STX1 cuts 414 B (12.6%) from forced-raw text files. Existing robust compression cuts 1,053 B (36.5%) from the normal raw baseline with no extra install. Dictionary mode gains only 19 B over robust when warm; one cold dictionary acquisition would bring the total to at least 5,905 B excluding the manifest/link. The whole-file plain deflate control is only 15 B smaller than robust and changes the recovery unit from chunk to file. The preset loses 49 B to robust even warm and 237 B cold; its fixture vocabulary is fixed, not an optimized corpus dictionary.

The exact lab run envelope prices one notional format marker, a length, generic repeated-op tag, row count, shared-operand mask, common values once and nonshared values. Coordinates use signed row deltas relative to the current pen and then each previous row; other varying fields measure signed row-to-row deltas. It never moves operations across a state change or CRC boundary. It optimizes adjacent top-level stock `P` + scalar drawing operations only; unrelated and unsupported operations remain stock. Comparison dedicated variants let some shapes imply shared dimensions without a generic tag/mask and forgo variable-dimension cases. They are candidates, not existing shape-specific multi opcodes. Real current `P_LINES` and `P_CUBICS` are separate controls: for 64 matched segments, 223→97 B and 479→226 B respectively.

Uncompressed candidate generic wins 519 B (18.0%) on tested sources over raw; p50/p95 absolute case savings 24.5/75 B. After applying the same raw/plain-zstd selection to candidate chunks it wins just 36 B (2.0%) over stock robust, and some scenes individually lose. With 64 connected, shallow points, stock POLYLINE costs 161 B against 222 B successive native LINE and 164 B lab generic LINE; large horizontal deltas cost 225/286/228 B. Those paths share coordinates but not automatically join/cap, object identity, or editor anchors. No bulk replacement of independent strokes with POLYLINE is proposed.

## Vectors and reproduction

From repository root after installing repository Python dependencies (tested with Python 3.12.16, zstandard 0.25.0, zlib 1.3.2):

```sh
PYTHONPATH=scribe python research/phase3/drawing/benchmark.py
# Refresh the checked-in deterministic research outputs, only if intended:
PYTHONPATH=scribe python research/phase3/drawing/benchmark.py --write
```

The runner checks actual stock raw, robust and dict semantic round trips across every scene, STX1 vs stock forced-raw text, lossless experimental deflate payload, generic lab exact operand expansion, local row address and successor pen, and actual native POLYLINE/per-op control decoding. `vectors.json` includes exact deterministic fictional native file and lab record bytes, indexed operand oracles and an independent later D chunk that survives an ordinary bad CRC in a sibling. That corruption vector checks the existing outer boundary only; it is not evidence that a future run is old-viewer-safe. Candidate framing is not emitted as a SCRIBE file and no parser is installed.

Skipped: Rust/WASM or pixel equivalence and full editor/REF/modifier integration; nested/unknown candidate bodies, held-out general template corpus, compressed-candidate optimization by stock-vs-run choice, independent required fallback/registry allocation cost, and device time/memory. Do not read the lab size as an adoption result or as a replacement for the separate 1,281 slots-only budget.
