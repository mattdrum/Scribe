# 0003. REF chunk and a content-derived message ID

**Status:** accepted. **Spec:** §28 (28.2 message ID, 28.3 REF chunk).

**Context.** Replies, annotations, corrections and acknowledgements need to point at an earlier
message across links with no shared server and no clock. IDs must cost almost nothing on air.

**Decision.** A message's ID is the first 4, 5, 6 or 8 bytes of
`SHA-256("SCRIBE-ID1" || version || libset || every chunk as framed, compressed or not)`. The file
magic, the `caps` field and the chunk CRCs are left out, so a file and its stream form share an ID
and a gateway rewriting `caps` does not change it. The REF chunk (`p`) is an ordinary chunk, so a
child's ID depends on its parent's. A reference is resolved by prefix; an ambiguous prefix counts as
not found. The key of a message is (originator, ID). An ID is not a signature.

**Consequences.** A message with a missing chunk has no ID and cannot be referenced until whole.
Compressing the same drawing two ways gives two messages. The sender picks the ID length per
reference, trading bytes against collision odds (§28.2 gives the figures). Known answer: `id_kat`.
Threading display is experimental; a viewer shows a REF'd message on its own with a notice.
