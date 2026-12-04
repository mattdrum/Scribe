# Format reference

Start with the [ADR index](../adr/README.md) for accepted design decisions and their rationale. The permanent `SPEC_V1.md` has not been published; this wiki does not define bytes. For the current implementation baseline, use:

- [Draft wire specification](../../spec/scribe-1.0.md): file signature, stream header, chunks, drawing ops, typed records, and decoder limits.
- [Allocation registry](../../spec/registry.md): capability and extension identifiers, libraries, and allocation policy.
- [Conformance corpus](../../conformance/README.md) and [spec vectors](../../spec/vectors/): pinned framing and feature tests. A file-size or checksum check is not cross-decoder semantic conformance.
- [PARTS transport draft](../../spec/transport.md): a separate link adapter, not the SCRIBE file syntax or QUILL.
- [V1 gap audit draft](https://github.com/mattdrum/Scribe/pull/60): design gaps and verification targets awaiting the next checkpoint. Draft proposals are not allocations or shipped behavior.

For the plain-language model, see [Concepts](Concepts.md).
