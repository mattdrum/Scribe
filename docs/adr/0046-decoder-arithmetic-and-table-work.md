# 0046 — Check decoder arithmetic and precharge table work

Status: implementation hardening for PR #67. No wire change or freeze.

Coordinates, accumulated keyframes, geographic deltas/timestamps, schematic
pin indices, and other scalar combinations must not depend on Rust build-mode
overflow behavior. Reject arithmetic outside the supported integer range before
updating state. A failure inside a CRC-validated payload drops that payload with
a notice; independently framed siblings remain eligible. Rendering-only
failures omit the affected object or metadata; a trusted boundary is never
inferred from the failed payload.

For TABLE, reject rows with no columns. An empty table with zero rows needs no
row work. In both decoders, charge one unit per width, row, and cell against a
single ledger before allocation or iteration. The ledger is shared by the
stream, including nested op lists. Checked multiplication and addition precede
the budget debit in Rust. The provisional implementation ceiling is 1,048,576
units per stream; it does **not** settle ADR 0033's normative numbers or the
full renderer work budget. There are no new bytes.

Schematic IC dimensions from the packed layout are computed as exact bounded
integers. Renderer-only viewport rounding clamps to the positive i32 pixel
range before rounding; schematic grid rounding rejects out-of-range coordinates.
Timeline milliseconds must fit the shared exact JavaScript integer range.
Chart evaluation rejects a non-finite scale or range. Ground tracks retain the
existing sample-count limits. They also share a provisional propagation
allowance of 200,000 estimated resonance integration steps per render, before
orbit evaluation (Python conservatively meters all deep-space orbits).

Shared Rust/Python scalar helper cases cover representable limits and checked
rejection. Table helper tests cover dimensions, cumulative charging and
zero-column rejection. The tested maximum packed IC is a renderer unit test;
no decoder crash captures are part of this change.

The arithmetic lint is enforced on the Rust decoder, byte reader, reference
inspection, and specific schematic functions. Crate-wide enforcement is
still open; no blanket allow was added. Existing cast lints remain crate-wide.
The full hostile-input quality gate, including cumulative render/worker
budgets and fuzz coverage, is not completed here.

Release notes: SCRIBE now bounds table decode work and reports out-of-range
arithmetic without wrapping or changing the V1 encoding.
