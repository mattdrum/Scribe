# ADR 0033 implementation addendum: receive work and input caps

Status: implementation checkpoint, not a wire-format decision or alpha freeze.
This supplements ADR 0033's hostile-input requirement. It does not change any
opcode, field encoding, or preserve-mode object identity.

- **Lifetime.** Each independent receive request opens a monotonic ledger.
  Nested parsing, expansion and rendering borrow that ledger rather than
  replenishing it. Python retains the post-decode remainder for each
  independent render. A receipt/identity inspection uses its own request scope.
- **Charges.** Start with 16,777,216 implementation units. Charge received
  bytes, CRC/framing work, TABLE widths/rows/cells, interpreter visits and
  repeat iterations, attempted schematic routing and 3D visits, and reserve the
  bounded decompression allowance before calling the library. A failure never
  refunds work. Existing tighter structural limits still apply. A zero
  balance stops admission; keep completed independent work and report a
  receive-work notice. The existing TABLE cap is 1,048,576 structural units
  shared across chunks.
- **Allocation caps.** The browser document, supplemental template, and
  regional-pack input buffers each admit at most 4 MiB before reservation.
  The browser screens local files before reading their contents. A reservation
  failure returns a null pointer that the browser treats as rejection. Compressed
  chunks retain their per-chunk and per-stream output limits; a declared
  content length must fit the current output allowance and a zstd window must
  not exceed 1 MiB before opening the decoder.
- **Degradation.** Schematic and timeline admission runs at decode rather than
  relying on renderer error recovery. A correctly framed chunk that fails
  these checks is omitted and the independent siblings can survive. A global
  work limit can stop processing of later chunks.
- **Open qualification.** Cost coefficients are implementation guards, not
  frozen interoperability constants. Exact cross-runtime exhaustion parity,
  full vector coverage, isolated heap/time limits, and metering of code inside
  external libraries still need qualification before alpha. Do not interpret
  this checkpoint as proof that every backend instruction is charged.

## Enforcement and checks

The native and WASM builds deny arithmetic side effects and unchecked indexing
in the decode, view, 3D, schematic, route, REF, starter, and WASM entry modules.
Schematic local editing is explicitly outside that enforcement; it calls the
checked receive code, not the reverse. Third-party code has its own boundaries.

The Rust, Python and packaged WASM suites share bounded TABLE rejection cases and
an empty compressed body with a valid sibling. The WASM suite also checks all
three input reservation limits and recovery after rejection. These are not
substitutes for a complete Phase 4 rejection and resource-qualification matrix.
