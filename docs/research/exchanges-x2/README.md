# X2 · Forwarding and history traces

Four authored offline exchanges exercise the [proposed forwarding and history ADR](../../adr/proposed-forwarding-history.md). Their inner objects use the repository's existing SCRIBE encoder. The named paths and expected desk views describe proposed client behaviour. No adapter discriminator or encoded wrapper is assigned. These cases supplement the frozen X1 and X1b baseline of 62 scenarios, 631 events and 2,612 station screens. [X1](../exchanges/README.md) · [X1b](../exchanges-x1b/README.md)

| Case | What to inspect | Human replay | Machine-readable trace |
|---|---|---|---|
| X2-01 | Was the receipt signed by the destination, and does it still resolve after a three-relay return? | [The binder and its return receipt](x2-01-forwarding.md) | [JSON](x2-01-forwarding.json) |
| X2-02 | Can the late desk identify the compiler, request one of twenty sources, and distinguish a track update from a new summary? | [Four teams, twenty fixes](x2-02-compiled-positions.md) | [JSON](x2-02-compiled-positions.json) |
| X2-03 | Which ancestor can the relief operator request with only the two tips in hand, and how much does repair cost? | [Two threads at the relief desk](x2-03-history.md) | [JSON](x2-03-history.json) |
| X2-04 | Three late stations share one answer and retain a gap after archive misses. | [Three desks, one archive](x2-04-late-desk-storm.md) | [JSON](x2-04-late-desk-storm.json) |

## Replay without a transmitter

1. Start with separate local stores per observing station. The JSON object catalogue supplies immutable input to the harness. An individual receiver starts with only its declared arrivals. Local fixture keys such as `pos-01` connect the test records. On a simulated link use the serialized streams and their actual eight-byte REF identifiers.
2. Base64-decode `stream_b64` as bytes. Check `bytes`, SHA-256 of the exact stream (`sha256`), the admitted full `SCRIBE-ID1` digest (`digest`), its leading eight bytes (`id8`), embedded author and parsed REF order. Resolve each REF against what that station has already admitted. Verify SIG against its included fixture key and original signed prefix. An unsigned object has no SIG result. Fictional keys describe this test only. [Identity and signatures](../../adr/proposed-forwarding-history.md#what-crosses-a-hop)
3. In X2-01 deliver `outbound`, then `receipt_return`, then the alternate route and the local loop check. Hand the receiving adapter the proposed envelope fields out-of-band. Check `wrapper_B`, `wrapped_B`, claimed path length and remaining allowance, immediate sender, payload SHA and independent signature result after each leg. Inspect the receiver view. The destination has one card and two path observations after the alternate copy. A local loop check emits zero bytes.
4. In X2-02 follow `steps` at the indicated desks. Verify the twenty numbered rows against twenty decoded, ordered `quote` entries. Check each team's immediate marker parent and the track's parent. Admit the summary at the late desk before revealing any sources to it. In `selective_repair`, replay the existing FETCH control and return just the named object. The first row then has independent signature evidence. Nineteen missing parents remain.
5. In X2-03 admit the originals captured by the archive. At the relief desk initially supply only `arrival_order_at_relief`. For each branch, read the tip's parent ID, check the actual tagged FETCH bytes in `parent_fetches`, deliver the original named by the answer, then reveal its next gap. Compare visible counts, causal sequence, correction status and target hash at every response. Replay each branch from the local store and assert zero outgoing service bytes.
6. Count a service wrapper once per transmitted object, then add the original length. Count a FETCH once per request. The three-relay aggregate counts all four legs. Local views, suppression and cached reconstruction cost zero. The tables omit carrier-specific frame bytes, station IDs, scheduling, loss and retransmission. They are reproducible service-byte budgets, not airtime estimates. The fixtures model no on-air or wired transmissions.

All calls come from the existing exchange allowlist. Marker coordinates are exercise drawing units. The ICS-213 uses fictional people and exercise offices from [X1-26](../exchanges/x1-26-general-message-across-a-ridge.md).

Run `python tools/check_exchange_history.py` with repository dependencies for the four replays and negative controls, including signer pins, damaged REF, path/count inconsistencies, expired forwarding allowance and duplicate delivery.

**December 6 REF decision.** All newly authored REF entries use eight-byte IDs. The [reader and writer vectors](ref-widths.json) resolve existing 4/5/6-byte entries and the eight-byte write to the same signed original. The baseline X2 byte and airtime assumptions already price eight bytes.

**December 6 wrapper decision.** By default the wrapper omits the repeated origin (2/9/16/23 B for zero through three six-character relay calls). Include the origin when an owner must be shown (9/16/23/30 B). The existing trace totals use this owner-present form. [Decision and cost table](../../adr/proposed-forwarding-history.md#named-forwarding-wrapper-and-optional-origin)
