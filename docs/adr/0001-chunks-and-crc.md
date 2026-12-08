# 0001. Chunks with a per-chunk CRC-16

**Status:** accepted. **Spec:** §3.

**Context.** SCRIBE travels over QR, mesh radio, HF/VHF modems and email. Links lose and flip bits.
A radio message that is 90% intact should still show 90% of the picture, and the header must cost
almost nothing (the whole point is bytes on a slow link).

**Decision.** A stream is a 3-byte-ish header followed by chunks: `typ`, varint `len`, payload,
big-endian CRC-16/CCITT-FALSE over `typ + len + payload`. Bit 7 of `typ` marks a compressed payload.
The type letter's case says what to do with a type you do not know: upper case = must understand,
lower case = skip. A chunk whose CRC fails is skipped and the rest renders. The 8-byte PNG-style
magic exists in the file form only and is never sent on the air.

**Pre-alpha amendment for nested extensions.** The same boundary principle applies inside lexicon segments (sub 7+), dimension items (kind 7–14) and numeric PARAM keys (27–127), and equipment escape form 3. Each reserved value carries its byte count as specified in §§13.1, 29.3 and 30.3. Existing high-bit PARAM string overrides already have a tagged length. Compare the successor item after each unknown value in `conformance/freeze/skip.json`. A truncated slice ends at its enclosing payload’s error boundary. Existing assigned encodings keep their bytes.

**Consequences.** Damage is local to a chunk. A length field that is damaged ends parsing at that
point and keeps what came before (conformance vectors `bad_length_*`, `truncated/*`). Two bytes of
CRC per chunk is the price; a one-chunk message pays it once. The CRC detects but does not correct;
forward error correction belongs to the transport.
