# Forwarding an original and reconstructing its history

**REF width decided December 6, 2026. Forwarding wrapper remains proposed.** Matthew’s decision was “Adopt 8-byte IDs for new REF entries”. This applies to every newly authored REF across activities and relations. The wrapper-origin choice here and hand-raise Choice A in #102 remain open. The proposal adds a named relay path outside an intact SCRIBE object and defines how a compiler orders existing source references. The identifier, relations, signature format and missing-object request already exist. The wrapper below is a costed candidate with no assigned discriminator. The companion traces contain ordinary SCRIBE streams and simulated routing records. [X2 corpus and replay](../research/exchanges-x2/README.md)

## What crosses a hop

A relay keeps the exact, complete SCRIBE stream received. It changes only the outer transport framing, including any transfer identifier. It may inspect framing, references, author and signature on a read-only copy. Its outbound payload is the saved byte slice, even if its own decoder could produce an equivalent drawing. This rule covers compression, library encodings, caps, CRCs, unknown ancillary chunks and the signature record itself. A partial or damaged receipt is ineligible. An original without an embedded origin remains available locally under legacy rules. The named-path service requires an origin claim in the original (META AUTHOR in the fixtures) and a matching wrapper origin. A relay cannot supply missing authorship on someone else's behalf. [§28.2](../../spec/scribe-1.0.md#282-message-id) · [§28.8](../../spec/scribe-1.0.md#288-relation-between-parts-and-scribe-ids) · [ADR 0041](0041-identity-admission.md) · [ADR 0043](0043-capability-identity.md)

A human receipt is a new SCRIBE object from the receiving operator. Its `ack` REF names the admitted original. If signed, the author, receipt statement and REF must be within the signed prefix for the UI to describe those fields as verified. Preserve the complete bytes of the receipt on its own return route. At any permitted number of hops the end verifier gets exactly the same signed prefix, signature and reference. Display the key verification result separately from any local trust in the claimed author. A QUILL fragment bitmap ACK or PARTS DONE reports delivery on one link. Neither creates a human receipt. A hop does not vouch for the signer, and its route record does not prove final delivery. [Signature definition](../../scribe/scribe/records.py) · [Signed outbound and return example](../research/exchanges-x2/x2-01-forwarding.md)

## Identity, duplicates and queue entries

Reuse `SCRIBE-ID1` from §28.2. Compute the full SHA-256 over its specified domain, version, library-set encoding and chunks as originally framed, excluding file magic, caps and chunk CRCs as specified. Every newly authored REF entry MUST use the first **8 bytes** of the target’s admitted digest. This covers ordinary replies, quotes, annotations, correction proposals, receipts, forwards, roots and any authorized extension. A new reply to an old object uses that object’s eight-byte prefix. A shorter unresolved incoming prefix cannot be widened by padding or guessing. Keep it unresolved until the complete target is admitted. The X2 FETCH examples separately use eight-byte IDs under existing transport rules. The outer wrapper carries no duplicate ID. Readers still accept 4, 5, 6 and 8 bytes from existing senders. For 10,000 different objects in one search scope, the approximate probability of at least one accidental collision is 1.16% with 4 bytes and 2.71 × 10⁻¹² with 8 bytes. At one million objects it is about 2.71 × 10⁻⁸ with 8 bytes, using the birthday estimate `1 − exp(−n(n−1)/(2 × 2ᵇ))`. These estimates assume unrelated inputs. A short ID supplies neither authentication nor resistance to a deliberate collision. [ADR 0003](0003-ref-chunk-and-message-id.md)

### REF byte table

Unscoped `quote` with no selector, raw framing and a three-byte stream header. The twenty-row column includes the REF chunk length and CRC once.

| Width on receipt | Policy | One entry | One framed chunk | REF-only stream | 20 quotes, one framed chunk |
|---:|---|---:|---:|---:|---:|
| 4 B | Legacy read | 5 B | 9 B | 12 B | 104 B |
| 5 B | Legacy read | 6 B | 10 B | 13 B | 124 B |
| 6 B | Legacy read | 7 B | 11 B | 14 B | 145 B |
| **8 B** | **All new entries and existing reads** | **9 B** | **13 B** | **16 B** | **185 B** |

Read older entries at their encoded width, including optional scope and selector. Resolve uniquely or keep a gap. Forward old objects byte-for-byte, including any short references inside their signed prefixes. The existing X2 totals already use eight bytes throughout. For example, the 723 B signed summary, 862 B form repair and 765 B chat repair retain their reviewed prices. The earlier X1/X1b byte budgets describe the recorded legacy streams. [Four-width reference vectors](../research/exchanges-x2/ref-widths.json) · [Symbols proposal at cecb37f](https://github.com/mattdrum/Scribe/blob/cecb37f/docs/adr/proposed-map-marker-objects.md)

1. Confirm complete delivery and validate boundaries and CRCs before admitting identity. Keep the origin, full SCRIBE digest, original bytes or their exact-stream digest, carried caps and local receipt context. A short prefix indexes candidates. Resolve only a unique compatible candidate in scope. Inspect ambiguous copies individually. A conflicting mandatory/non-advisory capability declaration blocks unqualified resolution even if the SCRIBE digest agrees.
2. Within the bounded payload cache, admit a byte-identical copy once for display, and retain its additional arrival, transmitter and route as independent evidence. For one forwarding opportunity, key the pending delivery by admitted object identity and outbound destination/service. Coalesce arrivals while held, granted or retrying. An explicit delivery to a different destination has its own queue item. Keep retries on the same immutable bytes. Different bytes with the same prefix require disambiguation. A conflicting representation never inherits a previous verdict or displaces a valid copy.
3. Cap the seen ledger by count and age, persist recent admissions across a restart, and expire old entries first. A compact prefix-only seen entry can suppress a redundant announcement, but cannot verify a receipt, discard a requested repair as already stored, or settle a collision. Keep a longer fingerprint for suppression that must distinguish two candidates. A solicited copy may refill an evicted payload without re-announcing it. Preserve independent local exchange occurrences, filters, logs and private notes even for identical transmitted content. [§28.9](../../spec/scribe-1.0.md#289-store-and-forward) · [Exchange client ADR](proposed-exchange-client.md)

## Named forwarding wrapper for Matthew's review

A participating link would select a separately recognized, length-delimited object service. Its proposed envelope, once per object, is as follows (one octet per fixed field).

```text
service discriminator (unassigned)
limit << 4 | count
origin length, origin ASCII
repeat count times: relay length, relay ASCII
original SCRIBE stream to the end of the containing object
```

Calls use the complete canonical uppercase station identifier, including a permitted portable suffix. Each length is a byte count in the range 1–15, additionally subject to the carrying service's callsign grammar. An unrepresentable call makes this service unavailable. Validate all lengths against the received extent before consuming any bytes. Require a nonempty admitted stream, agreement with its embedded author, distinct stations throughout origin and path, and `0 ≤ count ≤ limit ≤ 15`. On originating, set count zero and choose the limit (default 6, maximum 15). On forwarding, require count below limit and the local call absent, append the local call once in journey order and increment count. At equality the destination may still receive and verify the object. Reject a malformed envelope as a forwarding candidate. The next gateway preserves the original limit and the accumulated count. An unknown discriminator cannot be treated as a bare SCRIBE stream.

| Named relays already traversed on this transmission | Original sender's call | Calls appended | Wrapper bytes | 165 B signed card plus wrapper |
|---:|---:|---:|---:|---:|
| 0 | 1 + 6 | 0 | 9 | 174 |
| 1 | 1 + 6 | 7 | 16 | 181 |
| 2 | 1 + 6 | 14 | 23 | 188 |
| 3 | 1 + 6 | 21 | 30 | 195 |

The price is `2 + Σ(1 + call length)` including the origin. Three named relay stations require four physical transmissions in the example, costing **78 wrapper bytes plus four copies of the original**. The total through those four legs is 738 B for the card and 806 B for the 182 B signed receipt. These are service bytes. Link headers, ID transmissions, grants, retries and any link ACKs are additional. Existing PARTS RELAY carries TTL and hops in 2 B **per packet** or uses the link's own hop information. It cannot name each relay. Keep that link accounting separate and avoid running two independent hop budgets. Where a carrier has its own remaining-hop limit, obey the stricter remaining allowance. Transparent mesh routing underneath a named relay can leave individual routers unknown. [§28.9](../../spec/scribe-1.0.md#289-store-and-forward) · [PARTS transport §8](../../spec/transport.md)

With six-character calls, the largest origin-carrying envelope at 15 relays is **114 B**. The full 15-character field bound would cost 258 B. Matthew may instead omit the repeated origin and read META AUTHOR after admission. That variant costs **2 / 9 / 16 / 23 B** for 0 / 1 / 2 / 3 relays. It loses cheap origin filtering before payload inspection and the independent wrapper/embedded disagreement check. Both variants require an admitted embedded origin. The original prices above use the origin-carrying option. Neither layout has an allocation.

Path and count are unsigned claims. Compare the claimed last hop to independently observed carrier evidence where available. Reject inconsistent counts or repeated calls and hold suspect routes for operator inspection. Exhaustion before the destination stops forwarding. An internally consistent invented upstream path can evade those checks. Show upstream stations as claimed and never grant authority from them. The embedded signature key proves integrity of the signed prefix under that key. A callsign-to-key binding requires independent local trust. The checker pins two public exercise keys and exercises wrong and unknown mappings independently of mathematical verification.

The route is an unsigned claim outside the author's signature. Show received-from evidence separately from the claimed upstream path. On a link with no named-path support a peer can still receive ordinary existing-format traffic. Display unavailable path segments as unknown. Do not strip the wrapper and resume path-aware forwarding with a fresh limit. An operator may deliver the bare original as a terminal legacy delivery where the selected link permits it.

## A common parent and source list for Exchanges and Symbols

| Operator action | Existing SCRIBE representation | Receiver |
|---|---|---|
| Reply to a chat, card or form | New object with `p / reply` to the chosen parent | Attach to that item. An optional `root` helps group a tip while its parent is absent. |
| Annotate a card, add a fix to a marker, or extend a track | New object with `p / annotate` to the item actually updated | Show the overlay with its parent, retain the original and siblings, and expose author and local receipt time for each. |
| Propose a corrected field, location or other replacement | New object with `p / supersede`, optionally using an existing selector | Label as a proposed correction. Arrival, matching calls or a valid signature cannot apply it. |
| Enclose or comment on an earlier message as a new author | A `forward` cover carries a copy. A `quote` references the source without carrying a copy | Identify the author of the cover separately. X1-26's re-authored forms belong here. A transparent transport hop adds only route evidence. |
| Compile received positions into a new map | New object under the compiler's call with ordered `p / quote` entries | List sources row by row. Show compiler attribution on the summary and verify each retrieved original independently. |

**Proposed joint convention.** A compiled object's visible list or numbered plot establishes stable source-row order (1 through N). Put exactly one ordinary `quote` per numbered source row in that order across all `p` chunks in stream order, skipping other relations and continuing the row number across chunk boundaries. One row describes one source observation. Repeat the same ID if an author deliberately gives the same source two rows. Extra non-source relationships use other relation kinds. No sorting or deduplication on receipt. With the decided eight-byte width and no optional scope, each entry is `38` followed by eight raw ID bytes. Twenty entries take **180 B**. Their uncompressed framed chunk takes **185 B** (type `70`, length `b4 01`, 180 bytes, two CRC bytes). The fixture's complete signed summary including the drawing is 723 B. Count entries from the length. There is no additional list count, parent key, marker-specific update pointer or new opcode. [§28.3–28.5](../../spec/scribe-1.0.md#283-ref-chunk-p) · [Twenty-position example](../research/exchanges-x2/x2-02-compiled-positions.md)

The compiler admits each complete source before summarizing it. It can sign what it compiled under its own call. It makes no signature claim for the sources. Carry origin whenever an owner must be shown. Use the existing same-origin elision (I) for adjacent equal origins within a chunk, and restart with explicit origin at each chunk boundary. The existing explicit origin field costs 7 B for a six-character call (`O=1`). It also helps prevent cross-origin ambiguity. If the same prefix still has conflicting candidates, leave the row unresolved. Keep unmatched rows or unusable references visible as gaps and disable their source actions. Never shift later row assignments to fill a missing row. A malformed or unparseable source list cannot support row-level provenance. This convention aligns with [Symbols #106 at cecb37f](https://github.com/mattdrum/Scribe/blob/cecb37f/docs/adr/proposed-map-marker-objects.md). Matthew decided the new REF width on December 6 in alignment with #106 at cecb37f. The remaining format proposals await his decisions.

### Send summary or forward twenty originals

On X2-02, the twenty admitted payloads total **2,310 B**. An originating direct send of each would cost 2,490 B. The desk forwarding them with itself as one named relay costs **2,630 B** (twenty transfers). Sending the compiler’s signed 723 B source-linked summary directly costs **732 B** (one transfer, 1,898 B saved). Its twenty unscoped quotes identify observations. A late desk shows **owner unknown** until an individual source arrives. The row/call crosswalk in the fixture is oracle data.

Two independently encoded alternatives in the same fixture price attribution. An unsigned 427 B drawing (436 B direct) shows twenty claimed calls and times without recoverable source IDs. The 757 B owner-and-source variant (766 B direct) shows both and carries one explicitly scoped quote per row across two chunks. Calls alternate in this example, so no adjoining pair qualifies for elision. A receiver with only either attributed summary labels the calls as compiler claims. The source-linked 723 B baseline and all original hashes stay pinned in the replay.

## Local history and priced repair

Cards, forms, chats and map objects share one history view. Show the original, then indented children by relation, with the author and signature status per object. Keep sibling branches distinct. Expand a delivery to see the locally observed sender and reception time, each reported relay and any other paths. Expand a compiled row to see the source original when held. Arrival order is separately available. Bound graph walks with a visited set and per-view work limit. A cycle, absent original or ambiguous ID yields a terminal placeholder for that edge. A path, timestamp or matching calls alone cannot manufacture a parent. A missing parent stays visible under its prefix and optional origin. On valid arrival, attach the child in place and preserve focus, draft, scroll and open branches. [Orphan handling in §28.7](../../spec/scribe-1.0.md#287-missing-parents-orphans) · [ADR 0040](0040-untrusted-corrections.md)

Rebuilding from the local store costs **0 on-air bytes**. Sending an update sends only the new object, including any references it carries. A late station sees what it actually copied. **Request missing item** issues existing PARTS FETCH over a supported link, for known missing IDs only. Cache hits and overheard repairs cancel pending requests. Do not attach a thread transcript or replay an ancestor chain in response to a tip. A locally authorized catch-up operation may advance a bounded number of requests, discovering each immediate parent only after its child arrives. Let the operator pause, cancel or defer for the next grant. If the link cannot carry FETCH, leave the gap available for local import or a later compatible contact.

| Repair control with one-byte sender tag | Bytes |
|---|---:|
| One 8 B ID | 11 |
| Two known 8 B IDs sharing a scope | 19 |
| Extra explicit six-character origin for the group | +7 |

FETCH carries 1–32 same-width IDs. Form its header from the existing subtype and origin flag. A known responder answers with the selected original only. The proposed path service wraps each returned original when the link supports it. Limit replies to four per request and one per ID per 10 s. Use §28.9 suppression and random 0–30 s broadcast listening before requesting. Its default orphan hold is one hour, with backoff after 3, 6, 12, 24 and 48 minutes, then 60-minute intervals if that hold is extended. A persistent log can keep its missing-parent placeholder after the active repair timer expires. A busy net may defer catch-up throughout. [Wire encoder](../../scribe/scribe/transport/wire.py) · [§28.9](../../spec/scribe-1.0.md#289-store-and-forward)

| Authored history | Original sizes in order (B) | Originals | Direct, including wrapper | At last leg after 1 / 3 relays | All four legs via 3 relays | Repair from tip only |
|---|---|---:|---:|---:|---:|---:|
| Five ICS-213 steps | 134, 205, 205, 210, 213 | 967 | 1,012 | 1,047 / 1,117 | 4,258 | 862 |
| Ten chat messages | 46, 57, 60, 61, 60, 57, 60, 59, 62, 61 | 583 | 673 | 743 / 883 | 3,112 | 765 |

Values are bytes and include the existing REF inside each original. The direct and relayed columns are alternative delivery budgets. The independent repair column starts with just the final object already held. The archive received each original directly. It answers on a single return leg as the first named relay (+16 B per answer). The form requires four 11 B requests, 64 B of wrappers and 754 B of originals. Chat needs nine 11 B requests, 144 B of wrappers and 522 B of originals. The receiver learns ancestor IDs successively. These costs exclude airtime overhead, retries and IDs. [Relief-desk replay and FETCH hex](../research/exchanges-x2/x2-03-history.md)

### Catch-up budget on a directed QUILL net

Proposed client limits for the exercise are nine missing IDs per operator-authorized walk, one outstanding request per station and at most one request from a station per two 90 s cycles. Across the net permit at most four FETCH controls per rolling eight cycles, each with one 8 B ID in this profile (44 control bytes per window for unscoped, tagged requests). Leave any excess queued. Larger scoped requests debit their real bytes against the same 44 B limit. Replies also need separate data grants and the chair may defer every repair. An operator must explicitly renew an exhausted walk.

On a link configured to carry PARTS over opaque QUILL DATA, carry the **existing FETCH control inside a granted DATA turn**. Use a normal recovery request for the turn where a raise is necessary. The hand-raise and beacon do not encode FETCH. An unsupported binding leaves a local gap. Before claiming a grant, listen for a uniformly selected 0–30 s and suppress if an equivalent request/answer was heard. Wait for the grant even after that timer expires. The one-answer-per-ID-per-10 s limit is a floor; a 90 s row is already longer. Apply the longer per-ID retry backoff (3, 6, … minutes) and the channel/station limits at each eligible row.

| Walk from X2-03 tip | Request grants | Answer fragment grants | Cycle-end elapsed at 90 s/grant |
|---|---:|---:|---:|
| Five forms | 4 | 9 | 1,170 s (19 min 30 s) |
| Ten chats | 9 sequential | 9 | 1,620 s (27 min) |

These schedules start at the first available grant and charge a full row per request or 112 B response fragment. They exclude contention and pre-grant listening. In X2-04 three late desks need the same parent. Suppression yields one request and one answer. When the archive lacks the other parent it sends zero bytes. Silence gives no proof of absence. Two attempts, a local defer and expiration leave a visible gap. [Late desks and the missing form](../research/exchanges-x2/x2-04-late-desk-storm.md)

## Net and gateway operation

A relay checks admission, duplicate status, remaining hops, local route membership, outgoing footprint and available service before queuing. The chair may grant a single responding archive, defer routine summaries or close a catch-up window. Other holders listen and suppress an equivalent answer. Coalesce duplicate raises, respect the bound grant and local retry ceiling, and cancel held answers once a peer supplies the item. Route knowledge, high priority on another carrier or an incoming mesh broadcast cannot grant HF airtime. Use addressed delivery when available. The archive answers selected missing IDs. Never flood received history on a net join, a restored gateway or a cache advertisement. Manual audio retains its explicit per-burst operator action. [Exchange client ADR](proposed-exchange-client.md) · [QUILL app modes](../spec/QUILL_APP_ARCHITECTURE.md)

In X2-01, WA4XAB receives a complete, signed HF object and sends it across a mesh link. KC2XDE admits that same stream before resegmenting for VHF. A gateway may change MTU, transfer key, framing, link checksums and transmitting call. It carries the same embedded origin, content bytes and accumulated path. Retain whichever remaining hop budget is smaller across a bridge, or stop if the adapter cannot preserve it. The compact QUILL profile's limit is 1,792 opaque bytes including applicable envelopes. An oversized object stays held for a compatible route. The relay cannot shrink the object, truncate the path, strip a signature or split an original into independently asserted originals. [QUILL compact payload](../../quill/PAYLOAD.md) · [Gateway scenario](../research/exchanges-x2/x2-01-forwarding.md)

## Station identification and third-party traffic

On each US amateur leg, the transmitting relay identifies using **its own** call at the end of the communication and at least every ten minutes during it, in a method permitted for that transmission. The payload continues to identify the originator. A route label, short tag or displayed origin alone does not meet the station identification requirement. Each control operator remains responsible for the outgoing content, band, mode and station control arrangements. If automatic control is contemplated, the applicable authorization has to be established for that operation. [47 CFR §97.119](https://www.ecfr.gov/current/title-47/section-97.119) · [§97.109](https://www.ecfr.gov/current/title-47/section-97.109) · [§97.221](https://www.ecfr.gov/current/title-47/section-97.221)

Screen traffic carried on behalf of a third party under §97.115, including eligibility where the third party participates and the foreign-station restrictions, arrangements and exceptions when applicable. A mesh-to-amateur gateway checks this at the boundary. Carry openly decodable information. A public signature or content hash checks integrity and leaves the message readable. Do not put encrypted mesh payloads onto an amateur leg to obscure their meaning. A gateway that cannot establish suitability holds the item for operator review. These examples use only fictional exercise traffic in offline replay. [47 CFR §97.115](https://www.ecfr.gov/current/title-47/section-97.115) · [§97.113(a)(4)](https://www.ecfr.gov/current/title-47/section-97.113)

Under §97.219 the originating station’s control operator is primarily accountable for a retransmitted message. The first forwarding station must authenticate the station from which it accepts traffic on behalf of the system or accept accountability for a violation in the message. Subsequent forwarding operators must discontinue forwarding violative messages once aware. An embedded key or claimed relay path alone cannot establish that authentication. [47 CFR §97.219](https://www.ecfr.gov/current/title-47/section-97.219)
