# Format reference

The wiki is a guide, not a wire specification. Use the source documents below rather than copying opcodes or layouts into wiki pages.

| If you need… | Go here |
|---|---|
| Implemented SCRIBE baseline | [Draft format specification](../../spec/scribe-1.0.md) and [allocation registry](../../spec/registry.md) |
| Design decisions and why they were made | [ADR index](../adr/README.md) |
| Proposed permanent V1 definitions and open review items | [SCRIBE and QUILL spec draft, PR #64](https://github.com/mattdrum/Scribe/pull/64) |
| Known-answer and compatibility evidence | [Conformance corpus](../../conformance/README.md), [spec vectors](../../spec/vectors/), and [Phase 3 measurement draft](https://github.com/mattdrum/Scribe/pull/65) |
| Opaque payload framing for QUILL | [QUILL payload framing](../../quill/PAYLOAD.md) and [receiver contract](../../quill/RECEIVER.md) |
| Separate PARTS adapter | [PARTS transport draft](../../spec/transport.md) |

A merged implementation, accepted ADR, proposed allocation, and frozen wire rule are not interchangeable. Nothing in this guide approves a new opcode or declares a freeze. Start with [profiles and compatibility](Profiles-and-Compatibility.md) for the non-normative explanation.
