# 0009. Decoder resource limits are normative

**Status:** accepted. **Spec:** §21.

**Context.** A decoder reads untrusted bytes. Fuzzing the Rust and Python decoders found panics,
out-of-memory aborts and multi-minute hangs from files a few hundred bytes long: a 2 KB chunk that
inflates to 64 MiB, a count of 2^60 in an array header, a schematic spanning a million grid cells, a
map extent that asks for a billion graticule lines.

**Decision.** Both decoders enforce, and the conformance vectors check:

- **Decompression:** one chunk may not expand past 1 MiB or 64 times its compressed size, whichever
  is smaller, with a 64 KiB floor. The chunk is skipped and listed as undecodable. Because every
  chunk obeys the ratio, a whole stream cannot expand past 64 times its own size.
- **Chunks:** at most 16 384 chunks are read from a stream; the rest is ignored with a notice.
- **Allocation:** an element count from the stream is never trusted as a pre-allocation size
  (capped at 4096 entries; the vector grows only as data actually arrives).
- **Rendering budgets:** at most 100 000 drawing commands and 5 000 000 interpreter steps per
  render; schematic autorouting limited to 600 grid cells a side, 120 000 cells and 4 000 000 search
  steps; 3D lathe 3-720 segments, repeat count and flattened primitives capped; map graticules, grids,
  range rings and ground tracks capped; canvas of at most 16 384 px a side and 100 million pixels in
  the Python renderer.

**Consequences.** A hostile file costs bounded time and memory and yields a notice, not a crash.
Legitimate files are far below every limit. Limits may be raised in a later version; they will not be
lowered. `app/core/tests/malformed.rs` and `tools/fuzz_decoder.py` keep fuzzing them.
