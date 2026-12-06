# Provisional: reply-binding amortization for 20 replies

Phase 4 checkpoint supplement; not a conformance oracle or a wire decision. **9 B remains a warm application-body target.** The old probe produced 9-byte lab blobs for three small values, not an approved reply layout or an edition-bound field map. This reprices exactly those bytes with SCRIBE's stock outer encoder and checks those three values against the stock F replies. In the archived fixture, the 20 replies are revisions from **one** fictional station. Treating them as different repliers who each pay cold setup is a counterfactual overhead model, not a demonstrated multi-peer binding or authenticated tally.

The [pinned #65 input](https://github.com/mattdrum/Scribe/blob/7495f1f2dd48bbf1a28dd6a25d58e3c677f721f7/research/phase3/forms/results.json) carries a 318 B stock T/F spotter object whose full SCRIBE-ID1 the lab handle binds. Do not conflate it with the 68 B reply-display T in the separate legacy comparator. The binding material is 2 B handle + 32 B parent digest: 34 B unframed, 43 B as its own experimental x stream, or 40 B incremental when measured in the same stock stream as the form. Twenty opaque lab replies cost 360 B framed (18 B each), versus 450 B for the stock F replies alone. The linked source form and the reply-display template serve different purposes.

| Delivery scenario | Bytes including the common 318 B form | Logical streams | Illustrative time |
|---|---:|---:|---:|
| Net control broadcasts form + binding together once; all 20 reuse it | **718** = 358 + 360 | 21 | 40.90 s |
| Net control broadcasts form and binding separately once each | 721 = 318 + 43 + 360 | 22 | 41.30 s |
| One form, plus 20 separately framed cold bindings and the same replies | **1,538** = 318 + 20 × 43 + 360 | 41 | 86.90 s |
| Stock comparator: same parent form plus its separate reply T and twenty F streams | 836 = 318 + 68 + 450 | 22 | 47.05 s |

Combined broadcast saves **820 stream bytes** against the individually framed setup case in this workload. If binding framing is ignored but reply framing kept, the setup-only floors are 712/1,358 B (shared/per-replier). If the full form is already available to everyone, remove its 318 B from both separate-stream totals: 403 vs 1,220 B. If comparing just the 450 B legacy F replies with an equally provisioned form, three independently transmitted 34 B lower-bound bindings already put the 360 B framed lab replies at 462 B before additional framing. The stock comparator lacks the proposed reply revision/authentication semantics and is not a production-format equivalence claim.

Time is only size sensitivity at the **same illustrative** 20 B/s and 0.25 s between logical streams. A logical SCRIBE stream is not an RF frame or airtime grant. No RF headers, handshake, identity/authorization proof, rate changes, scheduling, ACK, retries, actual guards or field-map provisioning priced. One extra full shared broadcast would raise 718 B to 1,076 B; a binding-only repeat when the exact form is already known raises it to 761 B. Neither figure establishes delivery probability. Do not apply a combined-stream ID to the form: the experiments verify that the exact extracted form stream retains its original ID but the combined stream has a different ID. A production extraction/binding contract would need separate review.

**Recommendation:** keep the 9 B warm-body target and investigate one session-scoped announcement, not a format allocation. Shared handles can only be interpreted under the verified form edition, exact full ID, stable field map, and unambiguous net/session/controller generation. Neither handle nor checksum authenticates a station, proves operator confirmation, or authorizes transmission. Bind responder/revision scope separately; decline ambiguous or stale bindings. Loss, RX-only or late arrival, controller restart or rollover, rebind, collision recovery and retransmission need explicit fallback and expected answers before any adoption; no guessed state. These were not implemented or qualified here.

Reproduce from an independent main checkout after installing the repository's Python dependencies:

```sh
git fetch origin refs/pull/65/head
git show 7495f1f2dd48bbf1a28dd6a25d58e3c677f721f7:research/phase3/forms/results.json > /tmp/phase3-form-fixture.json
python research/phase4/reply-binding/measure.py --fixture /tmp/phase3-form-fixture.json --check
```

The paired results file pins exact fixture SHA-256, stock-framed sample hashes and accounting. No wire or registry change, no hardware or TX.

Rechecked the exact pinned fixture on the post-#67 baseline, without selecting a
reply layout. If some of the 20 assumed peers missed the shared binding but
already hold the exact form, and each needs one extra standalone lab binding,
the measured framing gives `718 + 43 × late_peers` bytes. With 1, 10, 19 and 20
late peers the totals are **761**, **1,148**, **1,535** and **1,578** B respectively,
against **1,538** B for always sending 20 independent cold bindings. This is a
cost sensitivity, not a measured loss rate or an endorsement of individual
retransmission. If peers also missed the form, these estimates no longer apply.
An actual carrier, collision/expiry behavior and authenticated reply semantics
still depend on the open #64/#65 decisions.
