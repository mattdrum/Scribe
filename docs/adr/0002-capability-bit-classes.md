# 0002. The class of a capability bit is its position

**Status:** accepted. **Spec:** §3.1.1.

**Context.** The first decoders treated every capability bit they did not know as must-understand.
A sender that set a bit for content every v1 decoder could skip by length was rejected by those
decoders. A decoder that has never heard of a bit cannot look up its class.

**Decision.** The class is fixed by the bit's index: 0-13 as listed in the table, **14-29
ignorable**, 30 and up must-understand. A feature a v1 decoder can skip by length takes the next free
bit in 14-29; a feature that changes what the rest of the stream means takes 30 or above. Bits are
never reused. Bits that merely announce skippable content (8192 to 262144) are *advisory*: encoders
leave them out by default, and a gateway can strip them with `set_caps` because `caps` is not in the
chunk CRCs or the message ID.

**Consequences.** A rule cannot fix decoders already deployed; the fix for them is on the sending
side. Only 16 ignorable bits remain, so new features should use registered extension ids and spend a
cap bit only when naming the skipped content helps the user. Conformance vectors:
`must_understand_cap_bit30`, `ignorable_cap_bit20`.
