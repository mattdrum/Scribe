# HF250 protected header word

**Status.** Proposed for the V1 alpha freeze. This amends the protected-length decision in the HF250 receiver design. It applies to the existing 440-symbol HF250 GMSK header.

The historical word stores only the information-block byte count. That permits capture replay with an externally selected decoder, but a new frame type could have the same size as an ACK. Use the existing 16 bits for a revision, a frame profile and an information length. The largest defined block is 134 bytes. Eight length bits suffice. The compact application header retains its full eight-bit type hint, including zero. The profile adds zero bytes to a fragment and zero symbols to its burst.

The word is transmitted most-significant byte first. Bits 15–12 are revision 1, bits 11–8 select the profile, and bits 7–0 give the padded information-block size in octets, including its frame CRC. The following table is exhaustive for revision 1.

| Profile | Kind | Information bytes | Word (hex) |
|---:|---|---:|---|
| 1 | compact DATA, existing session/source binding required | 124 | 117c |
| 2 | selective bitmap ACK | 15 | 120f |
| 3 | original explicit DATA | 134 | 1386 |
| 4 | compact discovery heartbeat | 16 | 1410 |
| 5 | full discovery heartbeat | 28 | 151c |

Compute CRC-16/CCITT-FALSE (initial ffff, polynomial 1021, no reflection or final xor) over both word bytes and append it big-endian. Feed all 32 bits, most significant bit first, to the existing terminated convolutional header encoder, repetition, interleaver and pilot layout. Use the declared information length when selecting the existing body code. Keep the body CRC, session binding, fragment validation and padding checks for the selected kind.

Check header CRC before using any field. Dispatch only by a supported (revision, profile) pair and then validate its length. A mismatched grant kind or length, undefined profile, unknown revision, or failed CRC yields no admitted frame, ACK, delivery or peer-history update. Do not try another kind on the same bytes. A grant may narrow the search but cannot supply a replacement for a failed protected header.

Revision zero with profile zero identifies the historical length word. For old files and an explicitly agreed legacy session, select the legacy frame kind from capture metadata or the session/grant, then require its exact old length and its own integrity checks. A bare length without that context stays unclassified. Other revision-zero words are unassigned. A sender MUST use a revision-1 header only for a peer known to support that revision. Use the agreed legacy profile for a legacy session. Historical captures MUST remain playable using their recorded context and the original integrity checks. The short and full heartbeat profiles select different protected words even when the body exposes a redundant discriminator.

The sample-header vectors cover both supported and reserved tuples and the historical words with and without binding context. They are file-only conformance data. [Protected-header vectors](../../conformance/freeze/hf250-header.json) · [HF250 reference header encoder](../../quill/research/drift/framing.py)
