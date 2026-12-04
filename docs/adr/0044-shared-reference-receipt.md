# ADR 0044: One admission path for browser references

**Status:** implementation hardening for Phase 4 review; no freeze, wire addition, or new authority.

The browser must not derive a SCRIBE-ID1 or parse REF entries independently.
Use the native Rust/WASM receipt inspection API before enabling Reply or Annotate:
it requires delivery completeness, checks exact stream framing and every carried
CRC, and hashes the original bytes under the existing `SCRIBE-ID1` tag.
The transport must supply completeness: a completely missing chunk cannot be
inferred from the surviving complete frames. A QR sequence part marked with
q carries explicit evidence that it has not been assembled. A damaged or explicitly partial
document may remain a preview; it cannot be turned into a reply target by editing
or re-encoding that preview. A user deliberately creating/exporting a distinct
document does not rehabilitate the original receipt.

The core returns the existing 4-byte reference target and classifies entries
in order across all readable p chunks. Classification never applies a correction.
Supersede is a proposed correction regardless of a signature or an origin claim.
The original is kept; verified signature display remains independent. A truncated
entry is not invented, and a bounded compressed reference that cannot be decoded
can be reported separately from the outer identity result.

The shared fictional vectors compare Python receipt admission, native Rust and
the production browser WASM for plain and file-wrapped objects, accepted
non-minimal library bytes, advisory metadata, multiple entries and multiple
chunks, compressed REF, a test-signed proposal and ordinary delivery failures.
The browser smoke exercises the actual packaged UI with the same vectors.
The reader follows ADR 0042: checked width before interpretation and
diagnostic rejection instead of silent narrowing of decoder fields. CI runs
Clippy on native and wasm32; the decoder paths deny truncation/sign-loss casts.
No feature layout, REF encoding, identity domain, signature rule or slot budget
changes.
