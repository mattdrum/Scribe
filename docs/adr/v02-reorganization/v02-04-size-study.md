# Size study for the 0.2 package

Source: `scripts/size_study.py` (rerun it to rebuild `data/size_study.json`). Corpus: the 189 real cards of the alpha repo (main at e59c8c43), decoded with the alpha reference decoder, re-encoded with the 0.2 reference model (`scripts/v02_model.py`), and decoded back with an exact inverse. The corpus is project-authored, not captured from users: read the numbers as a ranking, not a forecast. Sizes are stream form (no file magic).

## 0. Final efficiency run on the finished 0.2 design (Dec 7, 2026)

This section is the efficiency run Matthew asked for **before** the breaking change. It measures the final design (full re-sort, PINSIZE, TUNE/TUNEX, 3D reservations, one-time migration output) on the migrated corpus: the 0.2 cards in `migration-0.2/converted/` against their alpha originals in the backup. **341 distinct content cards** (Matthew's 6 private cards included); the 40 decoder-test fixtures under `conformance/` are reported apart because they are not real cards. Scripts: `efficiency/eff_final.py` (`run2`, `run3`), `efficiency/eff_dict.py`; data: `efficiency/eff_raw_results.json`, `eff_ws_results.json`, `eff_dict.json`. Sections 1 to 5 below are the earlier per-feature study on 189 cards; their ranking still holds.

**Measurement fix.** The first pass measured "raw" sizes by re-encoding with `compress=None`. The alpha encoder then keeps each chunk's received compression, so some "raw" cards were still compressed. Fixed by clearing the per-chunk compression mode first. All numbers here use the fixed run.

### 0.1 Headline: alpha vs 0.2, same content

| form | alpha total | 0.2 total | saving (total) | median card saving |
|---|---:|---:|---:|---:|
| **stored as each format ships it** (alpha as committed; 0.2 robust per chunk, CRC on) | 183,392 B | 141,937 B | **−22.6 %** | **23 B (12.3 %)** |
| raw (no compression, CRC on) | 230,529 B | 215,651 B | **−6.5 %** | 25 B (8.9 %) |

340 of 341 content cards get smaller raw and all 341 get smaller stored. The one raw exception is `docs/review/map-site/parts.sbrd` (+16 B raw, −1,020 B stored). Decoder-test fixtures: −19.3 % raw, −36.9 % stored.

Per category (content cards):

| category | cards | raw alpha → 0.2 | raw saving | stored alpha → 0.2 | stored saving |
|---|---:|---|---:|---|---:|
| templates / starter pack | 112 | 54,085 → 49,452 | 8.6 % | 53,189 → 40,323 | 24.2 % |
| other | 108 | 39,859 → 37,184 | 6.7 % | 40,112 → 30,727 | 23.4 % |
| schematic | 24 | 6,867 → 5,964 | **13.1 %** | 6,675 → 5,881 | 11.9 % |
| readme / showcase | 24 | 72,599 → 68,437 | 5.7 % | 26,198 → 24,988 | 4.6 % |
| map | 22 | 29,715 → 28,847 | 2.9 % | 29,805 → 18,224 | **38.9 %** |
| animation / 3D | 22 | 10,308 → 9,828 | 4.7 % | 10,549 → 8,211 | 22.2 % |
| QSL | 11 | 4,135 → 3,835 | 7.3 % | 4,047 → 3,440 | 15.0 % |
| ICS forms | 9 | 4,207 → 3,975 | 5.5 % | 4,135 → 3,671 | 11.2 % |
| Matthew private | 6 | 7,878 → 7,338 | 6.9 % | 7,830 → 5,734 | 26.8 % |
| audio | 3 | 876 → 791 | 9.7 % | 852 → 738 | 13.4 % |

The stored saving is larger than the raw saving because many alpha cards are committed uncompressed, while 0.2 compresses by default (robust: per chunk, only when it saves). Maps gain most from that.

### 0.2 Where the bytes come from (ranked, from sections 1 to 5)

| rank | feature | median saving per card | status |
|---:|---|---|---|
| 1 | compression on by default (robust per chunk) | about 24 B on top of the grammar; large on maps and big cards | in 0.2 (decided) |
| 2 | 12 fused ops | 15 B (5.6 %) raw | in 0.2 (decided) |
| 3 | framing diet (folded canvas header, `D`/`L` letters, 2-byte header) | 5 B with CRC | in 0.2 |
| 4 | SCHEM v2 packing | 3 B overall, 10 % on schematics | in 0.2 |
| 5 | CLASS symbol ids | ≈0 on today's corpus (catalog-sized ids) | in 0.2, for the catalog |
| 6 | trained 4 KB dictionary (library 4 v2) | −11.1 % of chunk payload bytes (below) | in 0.2 as an option (decided) |
| – | opcode re-sort | 0 B (logic and headroom only) | in 0.2 (decided) |
| – | NOCRC | 3 B per card | option, CRC stays on by default (decided) |

### 0.3 General-purpose compressors vs SCRIBE (whole card, content cards)

| compressor on the whole raw card | alpha total | 0.2 total | 0.2 median card |
|---|---:|---:|---:|
| **SCRIBE robust per chunk (stored 0.2)** | | **141,937** | 246 |
| raw deflate (RFC 1951) | 148,782 | 142,473 | 240 |
| zlib (deflate + header) | 150,828 | 144,519 | 246 |
| zip container | 188,338 | 182,029 | 356 |
| zstd −19 | 148,974 | 142,491 | 248 |
| zstd −3 | 153,421 | 146,338 | 248 |
| brotli −11 | 144,774 | **138,747** | 255 |
| lzma −9e | 161,952 | 156,248 | 304 |

Reading: SCRIBE's own robust mode is on par with the best general compressors on whole cards, and equal or better on the **median** card (246 B), because small cards do not compress and robust leaves them raw. Brotli is 2.2 % smaller in total, but only on large cards, and it needs a 120 KB built-in dictionary at the receiver. The 0.2 grammar also helps any general compressor by 3.3 to 4.6 %. Zip and lzma are worse than doing nothing on small cards.

### 0.4 Whole-stream compression mode ("compress only when it saves")

Mode tested: header plain; everything after the header as one compressed blob with one mode byte; the encoder picks the smallest of per-chunk robust, raw, and whole-stream.

| whole-stream codec | extra saving over robust per chunk (341 content cards) | cards where it wins | median gain when it wins |
|---|---:|---:|---:|
| raw deflate | **2,103 B (1.5 %)** | 169 | 10 B |
| zstd −19 | 917 B (0.6 %) | 69 | 4 B |
| zstd −3 | 552 B (0.4 %) | 33 | 7 B |

**Recommendation: do not add a whole-stream mode to 0.2.** It saves 1.5 % at best (raw deflate), and it costs what per-chunk compression was chosen for: a lost or damaged byte loses the whole card instead of one chunk, and a receiver without the codec cannot show anything. The bigger, safer gain is the trained dictionary (§0.5). If Matthew still wants it, the only variant worth having is raw deflate (it also serves Lite, see `v02-08-lite-profile.md` §6); then it should be a per-chunk `cmode` 3, not a whole-stream wrapper, so chunks stay independent.

### 0.5 Dictionary on the final corpus

Per-chunk payload bytes of the 341 content cards, leave-groups-out cross-validation (5 folds, cards grouped by file-name stem):

| mode | payload total | vs robust, no dictionary |
|---|---:|---:|
| robust, no dictionary | 135,476 | |
| + trained 2 KB | 123,193 | −9.1 % |
| **+ trained 4 KB (recommended)** | 120,504 | **−11.1 %** |
| + trained 8 KB | 115,515 | −14.7 % |

The 4 KB dictionary keeps its recommendation (decided Q4). 8 KB adds 3.6 points at twice the receiver footprint on a project-authored corpus; revisit at the freeze.

### 0.6 Lite vs Full

256 of the 341 content cards are Lite-compatible as they stand (no 3D/animation, audio, gradients/textures, images, stream symbol definitions or references). For those cards: 0.2 raw 92,698 B, Full stored (robust zstd) 77,774 B, raw deflate 77,045 B. A Lite receiver that reads raw only receives cards about 19 % larger than Full; with raw deflate it matches Full. Details and ESP32 estimates: `v02-08-lite-profile.md`.

### 0.7 Decisions for Matthew from this run (plain English)

- **E1. Whole-stream compression:** don't add it (saves 1.5 % at best, loses per-chunk damage isolation). *Recommend: no.*
- **E2. Raw deflate as a per-chunk mode (`cmode` 3):** only needed for Lite receivers without zstd. *Recommend: yes, for Lite only.*
- **E3. Dictionary size:** 4 KB (−11.1 %) vs 8 KB (−14.7 %). *Recommend: 4 KB now, retrain at the freeze.*
- **E4. Size history:** encoding did not regress over the git history (`history/SIZE-HISTORY.md`); add the no-growth ledger test. *Recommend: yes.*

## 1. What each step saves, in order

| step | total bytes (189 cards) | change from the step before | median saving per card from the alpha raw encoding |
|---|---:|---:|---|
| alpha, raw (today) | 177,262 |  |  |
| opcode renumber only | 177,262 | +0 | 0 B (0.0%) |
| + 12 fused ops | 168,241 | -9,021 | 15 B (5.6%) |
| + CLASS symbol ids | 168,226 | -15 | 15 B (5.6%) |
| + SCHEM v2 packing | 167,749 | -477 | 18 B (5.9%) |
| + framing diet, CRC kept | 166,893 | -856 | 23 B (7.0%) |
| + framing diet, CRC dropped (NOCRC) | 166,307 | -586 | 26 B (7.9%) |

Notes: the CRC-dropped line is measured against the CRC-kept total, not the line above it (the two framing lines are alternatives). Renumbering costs and saves nothing, as predicted. CLASS saves little on today's corpus because only 36 of its 207 USE ops use ids of 128 or more; it is for the catalog.

## 2. With compression on by default

| encoding | total bytes | median saving per card, against the alpha *robust* encoding | against the alpha raw encoding |
|---|---:|---|---|
| alpha, raw | 177,262 | | |
| alpha, robust (min of raw and zstd per chunk) | 104,431 | 0 | 24 B (6.3%) |
| 0.2, robust, CRC kept | 100,290 | 20 B (5.1%) | 48 B (14.3%) |
| 0.2, robust, NOCRC | 99,704 | 23 B (6.5%) | |

p90 saving of the 0.2 robust encoding against alpha robust: 33 B. Small cards (under about 400 bytes) do not compress at all; the gain there is entirely from the 0.2 grammar.

## 3. Per card type (medians, bytes)

| type | cards | alpha raw | 0.2 raw (CRC) | alpha robust | 0.2 robust | 0.2 robust NOCRC | 0.2 raw saving | 0.2 robust saving |
|---|---:|---:|---:|---:|---:|---:|---|---|
| QSL | 7 | 323 | 300 | 323 | 300 | 298 | 23 B (5.1%) | 23 B (5.6%) |
| ICS-213 | 5 | 482 | 449 | 418 | 402 | 400 | 33 B (5.1%) | 16 B (3.0%) |
| map | 10 | 274 | 256 | 274 | 256 | 252 | 19 B (6.7%) | 19 B (6.7%) |
| schematic | 23 | 250 | 224 | 250 | 224 | 222 | 26 B (10.4%) | 24 B (10.3%) |
| holiday | 5 | 1037 | 969 | 744 | 712 | 710 | 68 B (6.7%) | 30 B (3.9%) |

Types are picked by file name from the real tier (QSL: qsl*; ICS-213: ics213*; map: *map*; schematic: *schem*; holiday: holiday and xmas cards). Schematics gain the most because SCHEM packing applies on top; the holiday cards gain the least after compression because zstd already removes most of the repeated state ops.

## 4. Dictionary choice

The alpha standard dictionary (library 4 v1, 4 KB) was trained on alpha opcodes. Applied to 0.2 chunks it still helps but by less than a dictionary trained on 0.2 chunks. Leave-groups-out cross-validation (cards grouped by file-name stem so that theme siblings never sit on both sides) at three sizes:

| mode | total bytes | median saving against alpha raw | against alpha robust |
|---|---:|---|---|
| 0.2 robust, no dictionary | 100,290 | 48 B (14.3%) | 20 B |
| 0.2 + old standard dictionary (v1) | 97,085 | 61 B (16.1%) | 25 B |
| 0.2 + trained 2 KB | 92,881 | 77 B (20.6%) | 40 B |
| **0.2 + trained 4 KB (recommended)** | 91,516 | 78 B (22.9%) | 43 B |
| 0.2 + trained 8 KB | 89,839 | 89 B (24.1%) | 51 B |

(The earlier alpha-only study gave robust 24 B, standard dictionary 40 B, trained 56 B, all against alpha raw.) Random-fold cross-validation gives noisier answers (4 KB 71 B, 8 KB 88 B) because near-duplicate cards leak across folds; the grouped numbers are the cautious ones.

**Recommendation.** Default `robust` for every chunk (any receiver can read it; the encoder never picks a larger form). Ship one new 4 KB dictionary ("library 4 v2"), trained on 0.2-encoded cards, and use it when the receiver is known to hold it. 8 KB adds 11 B at twice the footprint on a small corpus, so wait for a larger corpus. Retrain at the freeze. Retire library 4 v1. Dictionary use is an encoder option that never limits content: a chunk may always be sent raw or robust.

## 5. Fused ops: why 12, not 16

Median saving per card after compression (robust), greedy card-weighted picks:

| fused ops | unconstrained (any length) | limited to 3 base ops per fused op |
|---|---:|---:|
| 4 | 8 B (2.5%) | 8 B (2.5%) |
| 8 | 13 B (3.9%) | 13 B (3.9%) |
| 12 | 17 B (4.5%) | 15 B (4.4%) |
| 16 | 19 B (4.6%) | 16 B (4.6%) |

The unconstrained top 16 includes long project-specific macros (5 to 13 base ops each) that exist because the sample cards repeat the same long runs, so they may not carry over to real cards. With a 3-op limit, going from 12 to 16 ops adds 1 B. So 12 codes are used and four stay spare. This differs from the "16 pairs" in the request; Matthew decides (Q5).

Uses per fused op are in `v02-01-numbering-plan.md`.

## 6. How to rebuild

```
cd <0.2 study folder>/scripts
<python env>/bin/python size_study.py          # data/size_study.json
<python env>/bin/python make_size_md.py        # this file
```
