# Glossary

Part of the [[Home|SCRIBE 1.0 draft]]. 

**Chunk.** A typed frame: type byte, length, payload, CRC-16. A bad CRC drops that frame only.

**File form.** The stream with the eight-byte magic `89 53 43 52 42 0D 0A 1A` in front. Extension `.sbrd`.

**Stream form.** The on-air bytes. Version byte, capability varint, library-set varint, then chunks. No magic.

**Paint.** 0 means none. Otherwise the palette slot is one less than the paint number.

**Pen.** The last point an operator used. The next point is a delta from it.

**Profile.** viewer-minimal, full, mesh, or QR. A claim about what an implementation supports. See [[Getting-Started]].

**PARTS.** The packet transport: one-byte overhead for a message that fits, Reed-Solomon for one that does not. See [[Transport]].

**Message ID.** The first 4 to 8 bytes of a SHA-256 over a message's canonical bytes. Computed by the receiver, never sent for the message itself. See [[References-and-Threads]].

**REF chunk.** The ancillary `p` chunk that names an earlier message and says how: reply, quote, annotate, supersede, ack, forward or root. See [[References-and-Threads]].

**QUILL.** Quiet Universal Instruction Link Layer. A companion weak-signal design. Not built. See [[QUILL-HF]] and [[QUILL-V]].

**STX1.** The short-text coder (library 6). Printable ASCII and newline. Anything else is raw UTF-8.

**Must-understand.** An upper-case chunk, or a capability bit marked that way. A same-version decoder that lacks it rejects, unless it is in best-effort mode.

**Ignorable.** A lower-case chunk, or an ignorable capability. Skip it and say so when a person would care.
