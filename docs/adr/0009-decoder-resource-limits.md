# 0009. Decoder resource limits are normative

**Status:** accepted. **Spec:** §21.

**History.** Revised before the alpha merged (Matthew, review of PR #16). The first draft claimed that
"a whole stream cannot expand past 64 times its own size". That was false: the 64 KiB per-chunk floor
let 16 384 tiny chunks inflate to 1 GiB from about 300 KB. The audit also found a symbol that uses itself
(and a pattern filled with itself) overflowing the Rust viewer's stack, nesting that overflowed the
decoders, and no step budget at all in the Python renderer. All are now enforced and have vectors.

**Context.** A decoder reads untrusted bytes. Fuzzing found panics, out-of-memory aborts and
multi-minute hangs from files a few hundred bytes long. Fuzzing is evidence of resilience, not proof of
security: it finds what its mutations reach. The limits below are the guarantee, and the list of what is
*not* bounded is part of the record.

**Decision.** Both reference implementations (Python `scribe/scribe/format.py` and `render.py`; Rust
`app/core/src/decode.rs` and `view.rs`) enforce the same numbers. Each limit is exercised by a vector in
`conformance/invalid/`.

**Starter pack admission amendment (§31.4).** Set the SBTP entry ceiling to 4,096 and the decompressed body to 4 MiB. The 364-entry reference body measures 265,120 bytes. Adding 18 themes to 14 across 26 aliases needs 832 entries, about 606 KiB at that density. The new ceilings provide 4.9× the projected entry count and 6.9× the projected byte size. These are admission maxima; each entry and render still spends the applicable work budget.

Decoding (per stream):

| limit | enforced value | when exceeded | vector |
|---|---|---|---|
| one chunk's inflated size | `min(1 MiB, max(64 KiB, 64 x compressed payload))` | chunk undecodable, notice | `zstd_bomb_64mib` |
| all chunks of one stream, inflated | `max(1 MiB, 64 x stream length)` in total | that chunk and later compressed chunks over the budget undecodable | `zstd_stream_budget` |
| chunks read | 16 384 | the rest ignored, notice | `too_many_chunks` |
| nested op lists in one chunk | 32 (the chunk's own list counts as 1) | chunk undecodable, the next chunk still decodes | `nesting_at_limit`, `nesting_too_deep` |
| pre-allocation from a count in the stream | at most 4 096 entries; storage grows only as data arrives | n/a | `oversize_count_in_payload` |

So the worst case for a stream of *L* bytes is `max(1 MiB, 64 x L)` of inflated payload plus the *L*
raw bytes themselves. "64 times" alone is not a guarantee: a 2 KB stream may legitimately inflate to
1 MiB (512 times).

Rendering (per render, shared by every pattern tile and symbol call):

| limit | enforced value | vector |
|---|---|---|
| ops executed (every REPEAT turn and symbol call counts) | 5 000 000 | (all render vectors) |
| shapes and text runs drawn | 100 000 | `render_repeat_fanout` |
| nested op bodies being executed (USE, REPEAT, PATTERN tile) | 32 | `render_symbol_recursion`, `render_pattern_self_reference` |
| turns of one REPEAT | 100 000 | |
| 3D: lathe segments 3-720; M3_REPEAT 10 000 copies; 200 000 flattened primitives; group nesting 16 | as stated | |
| satellite ground track | 20 000 points per track, 50 000 per render; a longer track is not drawn | |
| map range rings | 1 000 per MRINGS | |
| map grid (MGRID) | Python: 6 000 cells; Rust: 2 000 lines a side and 100 000 cells. Either way a denser grid is skipped | |
| basemap tiles | 40 per render | |
| schematic autorouting | 600 grid cells a side, 120 000 cells, 4 000 000 search steps | |
| canvas (Python renderer) | 16 384 px a side, 100 million pixels | |

Each render limit stops drawing and shows "this picture is larger than the viewer's safety limit";
nothing is rejected.

**Known gaps (not bounded by SCRIBE in this alpha).**

- **Input length.** Neither decoder caps the length of the stream it is handed, and uncompressed
  chunks are not subject to the inflate budget. Decoded ops cost about 60 bytes of memory per op in
  Python (measured: 1 MiB of one-byte ops, 58 MiB peak, several seconds). Callers SHOULD cap input
  size; the PARTS reassembler already does (32 KiB of shard bytes).
- **Wall-clock time.** Limits count operations, not seconds. At the 5 000 000-step limit the Rust
  viewer finishes in about a second (measured 0.5-1 s); the Python reference takes about 8 seconds.
  **Note (6 December 2026, PR #149).** A REPEAT whose worst-case expansion would exceed the step
  budget is refused up front. A REPEAT that still fits that budget can draw up to the
  100,000-command cap, which takes about 3 s in the Python renderer.
- **Embedded raster images (Phase 4 update).** The reference receive gate now caps and meters
  source pixels before passing a still `IMAGE` to Pillow or the webview. See the
  [ADR 0033 raster admission addendum](../phase4/adr-0033-raster-admission.md).
  Native codec isolation and wall-clock qualification remain separate work.
- **Per-op work in charts and tables** is bounded by the data in the stream and by the drawing limit,
  not by a separate budget.
- **Threads and references.** REF walks in `scribe.refs` detect cycles and are bounded by the messages
  a node holds (its cache budget); there is no separate limit.
- **SMPL** does not exist yet. Its interpreter will need its own normative limits (ADR 0011).

**Consequences.** A hostile file costs bounded memory and operations and yields a notice, not a crash,
within the gaps above. Legitimate files are far below every limit (the largest bundled example draws
under a thousand shapes). Limits may be raised in a later version; they will not be lowered. A claim in
the spec or the docs about a limit must name the code that enforces it.
`app/core/tests/malformed.rs`, `tools/fuzz_decoder.py` and the conformance vectors keep testing them.
