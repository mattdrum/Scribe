# V1 decision proposal · advisory priority on a hand-raise

**Matthew decides before layout freeze.** The four low bits of hand-raise byte 5 are the **reserved nibble**. Today no receiver interprets that nibble. Choice A assigns b0 at version 0 before freeze, with no version gate. A receiver ignoring b0 serves the ordinary request using intent and demand. Send reserved bits as zero and ignore them on receipt; their meaning cannot change later within the same recognized profile. A receiver does not reject a request merely because a reserved bit is set. Unknown versions still convey no authority. [V1 draft §§1, 3–4](https://github.com/mattdrum/Scribe/blob/7475bb8/QUILL_SPEC_V1.md) · [Proposed insertion for the V1 draft](../spec/QUILL_V1_HAND_RAISE_REVIEW.md)

| Choice | Consequence |
|---|---|
| Define byte 5 mask `0x01` as advisory **before V1 freezes** | One of the four bits acquires a V1 meaning. Bits 3:1 stay reserved. Request and grant each remain 8 B. Incremental encoded cost is 0 B. A reader that ignores the hint still serves the request normally. |
| Freeze all four bits as reserved | Keep them zero on send and ignore them on receive throughout this profile's lifetime. Adding this indication later consumes a separately recognized request version value from the two-bit version space. A new version requires explicit recognition and fallback to an ordinary V1 raise when unavailable. |

### Proposed limits if Matthew chooses the bit

1. A requester MAY mark a **chat or recovery** request for at most seven 16 B demand units (112 B). Other intents or larger demands MUST receive ordinary scheduling regardless of the bit. Follow the underlying intent's validity rules. A CRC-8/ATM checks corruption; it provides **no authentication**. Validate the binding, generation, window, sequence and CRC before admitting the request.
2. The chair MAY reorder **already pending**, eligible requests when choosing a future open row. It MUST preserve committed grants, keyed DATA/ID tails, listening windows and the routine airtime allocation. It MUST coalesce retries by bound station and sequence. It MUST NOT grant from the hint alone.
3. Budget at most **one promoted short row per bound station per four open-floor grants** (rolling window, charged on honor, no credit accumulation). Across all bound stations, the chair MUST also limit actual advances over FIFO to one per rolling four open-floor grants. An eligible request already first in FIFO consumes no promotion. Ties within class use oldest valid request first; retain routine aging. After an unjustified claim, the chair records its reason, demotes that station to ordinary service for at least the next four open-floor grants and requires operator review before restoring eligibility. The operator can handle actual emergency traffic under applicable rules.
4. Only the existing priority field on the **valid committed grant**, byte 3 b6:5, evidences honor. A raised bit, successful admission ACK, early-looking row or recipient's fallback cannot establish honor. Display the priority class signaled by the grant; leave ordinary grants ordinary even if that sender asked for promotion. No new class codepoint is assigned here.

### Request vectors for review

Hex is network order. These examples use research version zero and illustrative intent values join/chat/bulk/recovery = 0/1/2/3. Final intent assignments remain with the V1 spec. Bytes 0–3 are the bound station's routing hash, 4 the sequence, 5 version/intent/reserved nibble, 6 demand and 7 CRC-8/ATM (poly 07, init/xorout zero). The grant mask is `0x60`; extract the class as `(control & 0x60) >> 5` only after validating the whole grant.

| Eight bytes | Expected result under the pre-freeze option |
|---|---|
| `a8 98 3f 07 0e 10 06 91` | Ordinary chat, 6 units. |
| `a8 98 3f 07 0e 11 06 84` | Same chat and demand, eligible hint. |
| `a8 98 3f 07 0e 11 07 83` / `a8 98 3f 07 0e 11 08 ae` | At 7 eligible; at 8 process at ordinary priority. |
| `a8 98 3f 07 0e 31 07 2d` | Recovery, 7 units, eligible. |
| `a8 98 3f 07 0e 21 07 7a` / `a8 98 3f 07 0e 01 00 c1` | Bulk or join: no promotion. |
| `a8 98 3f 07 0e 11 06 91` | Changed bit with stale checksum. Discard. |
| `b7 a6 d3 85 14 11 05 2e` | Ridge's marked chat for the all-marked run. Equal-class ties retain order. |

Under the reserved-nibble option, both CRC-valid chat vectors of demand 6 are ordinary requests. Neither case changes SCRIBE. [Counterfactual timing fixture](../research/exchange-design/priority-counterfactual.json)

In the two-request replay, the urgent wait falls from 170.05 to 80.05 s and the displaced wait rises from 88.05 to 178.05 s. With all requests marked, FIFO wins. In the six-request replay four stations mark, one advances and the next three rows follow FIFO. The CI replay checks both budgets.
