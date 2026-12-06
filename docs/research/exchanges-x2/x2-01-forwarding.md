# X2-01 · The binder and its return receipt

During a fictional supply exercise, KA0XTT originates “EXERCISE. Blue binder ready at base.” The destination, KD5XHJ, replies “Copied the blue binder message at the exercise desk.” Each operator reviews the transfer on the next available link. This replay models complete copies. A link ACK alone never marks the desk as having read the message.

The original card is 165 B, signed by KA0XTT, with ID `cf09a4d5fa1d135d`. The receipt is 182 B, signed by KD5XHJ, with ID `851d4d7ac55b7e30` and an `ack` REF to that card. Signatures use public fixture keys.

| Step | Simulated transmission | Carrier | Claimed relays in order | Wrapper + original (B) | Receiving screen and operator action |
|---:|---|---|---|---:|---|
| 1 | KA0XTT → WA4XAB | QUILL HF | Direct | 9 + 165 | WA4XAB admits the original, verifies the issuer key and holds the card for mesh. |
| 2 | WA4XAB → KC2XDE | mesh | WA4XAB | 16 + 165 | KC2XDE sees KA0XTT as author and WA4XAB as the received-from station. It queues one VHF delivery. |
| 3 | KC2XDE → KB7XFG | VHF | WA4XAB → KC2XDE | 23 + 165 | KB7XFG sees the same signed card and two claimed upstream relays. It selects the exercise desk. |
| 4 | KB7XFG → KD5XHJ | mesh | WA4XAB → KC2XDE → KB7XFG | 30 + 165 | KD5XHJ admits one original and sees the three-relay route. Forwarding allowance is exhausted. The operator opens the card and chooses Acknowledge. |
| 5 | KD5XHJ → KB7XFG | mesh | Direct | 9 + 182 | KB7XFG sees a new signed receipt from KD5XHJ. Its ack resolves to the card already held. It selects the return route. |
| 6 | KB7XFG → KC2XDE | VHF | KB7XFG | 16 + 182 | KC2XDE verifies the receipt and keeps the card as its parent. It holds one mesh delivery. |
| 7 | KC2XDE → WA4XAB | mesh | KB7XFG → KC2XDE | 23 + 182 | WA4XAB verifies the receipt and holds it for the HF grant. |
| 8 | WA4XAB → KA0XTT | QUILL HF | KB7XFG → KC2XDE → WA4XAB | 30 + 182 | KA0XTT verifies the receipt signature, resolves the ack to the sent card and shows human confirmation. |
| 9 | WA4XAB → KD5XHJ | VHF | WA4XAB | 16 + 165 | Existing binder card and receipt stay in place. Record a second route via WA4XAB. Do not originate a second receipt or pending forward. |
| 10 | WA4XAB inspects its off-path copy of step 4 | Local only | WA4XAB → KC2XDE → KB7XFG | 0 sent | Its own call already appears in the path. Suppress the forward. |

At the originating desk, steps 1–7 leave the card awaiting a human receipt. Only step 8 supplies it. An upstream path claim can be inspected separately from the immediately received transmitter. Replaying step 9 first at KD5XHJ changes which path was seen first. The card, identifier and signature remain the same. The chair grants only an eligible queued leg. Lost link ACKs affect that leg’s delivery status.

[Exact streams, path observations and expected receiver views](x2-01-forwarding.json) · [Wrapper and loop rules](../../adr/proposed-forwarding-history.md)

The JSON’s `wrapper_controls` include exact candidate field bytes after service selection. The checker rejects malformed length/count, a repeated path and a false last-hop claim, holds an exhausted route and coalesces a duplicate. A plausible invented upstream call remains an unverified route claim.
