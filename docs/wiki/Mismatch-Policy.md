# Mismatch Policy

Part of the [[Home|SCRIBE 1.0 draft]]. [[File-Format]] [[Security]] [[Getting-Started]] [[References-and-Threads]]

## 19. Mismatch algorithm

This is the reference decoder. A receiver MAY present the same outcomes with different words. It MUST NOT invent geometry for a feature it skipped.

The procedure applies to one buffer.

1. If the caller asked for a header and the first byte is `0x89`, require the eight-byte magic. If the magic does not match, fail the buffer as transfer damage (CRLF translation or a stripped high bit). Otherwise strip the magic and remember that the form was a file. Any other first byte is a stream.
2. Read `version` (one byte), `caps` (varint) and `libset` (varint). If `libset` is 0, read the explicit library list.
3. If `version` is greater than 1, record *Core version N (this decoder: 1). Some content may be missing. Upgrade recommended.* Force best-effort for the rest of this buffer. Unknown opcodes are then skipped as `code`, varint `len`, `len` bytes.
4. If `version` is less than 1, record the version and continue. Version 1 is a subset of what this decoder implements.
5. For each capability bit set in `caps` that this decoder's supported mask does not include:
   - If the bit is a known must-understand bit, or it is not a bit defined in section 3.1, and the policy is `reject`, and step 3 did not force best-effort: raise a rejection naming the capability.
   - Otherwise record *This receiver does not support … Upgrade recommended.* and continue.
6. Compare `libset` and any `REQLIB` operators with the local registry. A missing library, a different version, or a different hash prefix NEVER rejects. Record *Library mismatch: NAME vX required, vY installed. Upgrade recommended.* Render with the local library. An unknown symbol id draws a labelled box.
7. For each chunk, read the type byte, the length varint, the payload, and the CRC-16. If the CRC does not match, skip the chunk and continue. A lost chunk loses only its own drawing.
8. If bit 7 of the type byte is set, the payload is `cmode`, then a dictionary version if `cmode` is 2, then a zstd frame.
   - `cmode` 1 decompresses with no dictionary.
   - `cmode` 2 decompresses with standard library 4 at that version. If the dictionary is not available, skip the chunk, list it as undecodable, and record the library-mismatch notice.
   - Any other `cmode`, or a zstd failure, skips that chunk with a notice. It does not reject the buffer.
   - The reference decoder does not cap the decompressed size. Section 21 says what a receiver SHOULD do.
9. If the type letter is not one this decoder knows:
   - A lower-case letter (including `q`, which the core table does not list) is ancillary. Skip it. The QR profile parses `q` before this step.
   - An upper-case letter, under `reject`, and not forced to best-effort: reject.
   - An upper-case letter under best-effort: keep a placeholder so the picture can be marked incomplete.
10. Parse operators. On core version 1, an opcode this decoder does not define (including `0xE0`–`0xEF`) makes that chunk's parse stop. Chunks already accepted are kept. The reference decoder does not raise rejection for this case and does not record the "Skipped" notice; that notice is only for a newer core version that used the length-prefixed form. A report list, if the caller passed one, receives an error. A strict product MAY treat the stop as failure of the whole buffer.
11. On a newer core version, an unknown opcode is skipped by its length. If the length overruns the chunk, the rest of the chunk is abandoned and the skip is still recorded.
12. A length-prefixed operator whose body this decoder cannot parse (`SCHEM`, the map operators) is skipped by its length. The picture continues.
13. `XOP` and `PRIV_xx` are skipped. `XOPM`, and an `X` chunk, reject under policy `reject` on a same-version stream. Best-effort keeps the picture and records an incomplete notice.
14. A `D` chunk paints from the default state, then its operators. Pass numbers stack later passes on top.
15. After the buffer, the renderer draws the notices from steps 3–8 as a banner. It still paints every operator it understood.

`policy="best-effort"` skips steps that would reject (unknown must-understand capabilities, unknown critical chunks, unknown `XOPM`). Library mismatch, a missing dictionary, and a newer core version never reject under either policy.

## 23. Versioning and extension policy

The core grammar version is a single byte, currently 1, and it MUST be less than `0x80`. Version 2 is reserved for a change that a version-1 decoder cannot skip safely. From version 2 on, every opcode that version 1 does not define MUST be encoded as `code`, varint length, body, so a version-1 decoder can skip it.

Until that day, a new feature arrives as one of:

- a registered extension operator, `XOP` (ignorable) or `XOPM` (must-understand),
- a registered chunk, `x` (ignorable) or `X` (must-understand),
- a new library version, detected by `REQLIB` or by an explicit library list,
- a new symbol index inside an append-only library.

A must-understand extension sets capability bit 2048. An ignorable one does not. Senders SHOULD prefer an ignorable extension, a library, or a record. A must-understand bit is how a sender says "do not pretend you drew this."

Libraries are append-only inside a version. Removing or renumbering a symbol is a new library version, not a silent edit. The hash changes when the canonical bytes change, and receivers notice.

### Capability bits: the position decides the class

An unknown capability bit is **ignorable** when it is one of bits 14 to 29 and **must-understand** from bit 30. The first v1 decoders treated every bit they did not know as must-understand, so a sender that set an ignorable bit for a feature added later would be rejected by them under policy `reject`. The class is now readable from the bit's position, and the encoder leaves the *advisory* bits (8192 dimensions, 16384 refs) unset by default. A gateway can remove them from an old file with `set_caps`. See the File-Format page, section 3.1.1.

A reference to a message the receiver does not hold is the same kind of mismatch: the message is drawn on its own, with an "original not received" notice. See [[References-and-Threads]].
