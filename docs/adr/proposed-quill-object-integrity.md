# Proposed QUILL whole-object integrity and existing cumulative feedback

**Status.** Draft for Matthew’s review. No allocation or wire change is proposed for adoption in this PR. This concerns the QUILL M2 opaque-object service. SCRIBE V1 file and chunk encodings have their own integrity rules.

## What receivers verify today

| Delivery surface | Checks at acceptance | Guarantee about a trusted SHA-256 |
| --- | --- | --- |
| M2 compact or explicit DATA, including arbitrary binary, SCRIBE cards and empty bodies | Frame IEEE CRC-32, consistency of fragment metadata, complete bitmap and IEEE CRC-32 of the concatenated body | None. The type hint is advisory. A single transfer holds 0–1,792 payload bytes. Both CRCs use the same polynomial. |
| 2 KiB research object | The application splits the body into 1,792 B and 256 B transfers. Each passes its own checks | Neither transfer binds their concatenation, ordering or common logical object by a cryptographic digest. |
| ACK and discovery | Control-frame CRC and grammar, binding/bitmap checks at the station | Control frames carry no resource manifest and are not reassembled objects. |
| SCRIBE file or stream handed to a decoder | Wrapper/chunk integrity and typed boundaries as applicable. A SCRIBE-ID1 identifies scoped content. Optional signatures have their own policy. | Computing an identity from received bytes alone supplies no independently obtained expected digest. |
| Registry dictionaries and their companions | The dictionary updater compares length and SHA-256 with the manifest when installing or using cached versions. Manifest authority depends on its trusted origin or configured signing keys | Applies to the listed resource and ingestion route. A matching size, type hint, basemap name, template reference or opaque transfer alone does not invoke it. Unknown resources follow ADR 0008. |

These checks are independent of whether the body is 200 B or 500 B. Opaque ACKed delivery is distinct from installation of a canonical resource. A checksum over payload errors divisible by the common generator can pass both M2 checks. Neither CRC authenticates the sender. [M2 fragment encoder and inbox](../../quill/research/net/transport.py) · [Opaque service](../../quill/PAYLOAD.md) · [Dictionary updater](../../scribe/scribe/dictupdate.py) · [Resource authority](0008-publishing-vs-distribution-authority.md) · [Identity admission](0041-identity-admission.md)

## Options for a future decision

Costs below count information bytes beyond the present format. Current M2 repeats the four-byte object CRC in **every** fragment. Let N be the number of fragments across all parts. For the 200 B, 500 B and 2,048 B examples N is 2, 5 and 19. Airtime can jump by an entire fragment when a new field crosses the 112 B boundary.

| Option | Additional bytes | Legacy interoperability and trade-offs |
| --- | --- | --- |
| A. Require an independently trusted expected SHA-256 before final acceptance | 0 on air for an already provisioned, unambiguous manifest entry. Otherwise at least 32 B once per logical object for a digest, plus binding, authentication, negotiation or manifest distribution. A raw inline hash alone does not establish publishing authority. | Local strict acceptance can keep V1 wire bytes and label manifest-less legacy objects unverified. Making such objects unacceptable changes delivery semantics and prevents arbitrary offline messages unless a trust/bootstrap mechanism exists. A new envelope or profile needs capability negotiation. Bind the full logical length, order, identity and digest across multipart delivery. |
| B. Keep the frame CRC and change the reassembly check | Replacing the repeated IEEE CRC-32 with a different 32-bit generator such as CRC-32C costs 0 net bytes. Replacing it with SHA-256 in the same position adds 28N B (56, 140, 532 B) before fragmentation effects. A once-per-object SHA-256 trailer would add 32 B with the existing fields retained, plus cross-part framing. | Silent polynomial replacement causes legacy peers to reject otherwise valid objects. Negotiate a distinct version/profile or an upper-layer envelope. A second polynomial changes the undetected-error set. Its dependence on the first needs joint analysis for supported lengths, including shared factors. Neither CRC yields authenticated origin. A digest carried alongside the bytes is useful for random corruption, with separate trust requirements for authenticity. |
| C. Keep current M2 semantics | 0 B. Existing and legacy deployments interoperate immediately. | Document shared CRC coverage, retain byte limits and quarantine, and use trusted resource digests where provided. Arbitrary and multipart deliveries still have no guaranteed independent whole-object check. |

**Review questions.** Does “accepted” mean transport delivery, exposure to a caller, or installation/promotion? Which callers need authenticated origin versus accidental-error protection? Who supplies the expected digest offline for ad-hoc objects? How should one logical object bind multiple transfers, lengths and ordering? What do mixed-version peers do when strict policy cannot be satisfied? Compare the resulting fragment count, recovery behavior after a lost digest and actual joint-error coverage before allocating V1 bits. The existing receipt and resource rules continue to apply during review.

## Cumulative ACK already exists

Both compact and explicit transfers use a 16-bit cumulative receipt bitmap in a 15 B protected ACK. The receiver sets the fragment bit, retains earlier bits and replies with the current mask. The sender validates binding and bit width, accumulates confirmed bits and repeats only unconfirmed eligible fragments. One later ACK can cover several lost replies. This costs **0 new bytes** and needs no format proposal. Covering multiple transfers in one ACK would require different semantics and is outside this proposal. [Transport implementation](../../quill/research/net/transport.py) · [M2 behavior](../../quill/modem/M2.md)
