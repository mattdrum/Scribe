# Phase 3: preserved bytes, Core fallback and scoped OTA

Baseline: SCRIBE main `8f76abfec1c27b409e74d3259644c4fde3b1384c`; target draft [#64 at 22511c5](https://github.com/mattdrum/Scribe/pull/64/files/22511c55f566d7c43841a8d6bdb5c59916eaebef). This directory has no production code changes, new allocations, hardware runs or TX. The result manifest distinguishes the existing implementation, future rules, and an isolated research body.

From the repository root, with the stock Python reference dependencies installed:

```sh
python research/phase3/core/measure.py
```

A passing invocation runs the actual slots-only budget gate and checks the reproducible results against `vectors.json`; generate a candidate result file with `--write` and review the diff separately. Original fixture bytes and slot-budget inputs are not duplicated or exported here. New example content is fictional.

## P3-BASELINE-PRESERVE

| Measurement | Actual stock result |
|---|---|
| Same-input slots-only ceiling | **1,281/1,281** passed with `tools/check_slot_budgets.py`; this is a stock baseline, not a proposed format result. |
| Valid optional-extension conformance fixture | **144 B** received vs **118 B** after stock best-effort decode/re-encode. The full SCRIBE-ID1 changes (the 26 B difference is not a preserve-mode saving). |
| Same complete frames as file and stream | Identical SCRIBE-ID1 through both wrappers; short tail, deliberately incomplete transfer, or CRC failure must not be admitted by a complete-only adapter. The lab framing oracle accepts an explicit completeness status. |
| Authored/preserved scalar values | Stock u127/u128/s−1/s64 produce `7f 80 01 01 80 01`; stock reader accepts 2 B legacy zero `80 00` while stock writer emits the 1 B minimal `00`. The three geographic track fixture timestamps each exercise exact Unix IR recovery around the legacy 2025 epoch. Composed/decomposed and mixed-direction text round-trip exact legacy UTF-8 bytes; this does not qualify NFC authoring policy, UBA display, rounding, or other epochs. |

**Recommendation:** preserve exact verified carried bytes, not a decoded object; require all **1,281** ceiling comparisons to keep passing for candidate changes. Re-encoding is a distinct mode with potentially different bytes/ID. Finish per-field widths and rounding plus multi-viewer terminology/rendering evidence before qualification. Cloud reference correctness was measured; no device memory or full source/wire round-trip claim.

## P3-CORE-LINK

The stock reader retained known drawing operations after optional x, XOP and private F0. The stock strict reader rejected unknown mandatory X, XOPM and an unknown required capability. Best effort retained independent draw siblings in those cases, but also retained the dependent NOP after the unknown XOPM in the same draw chunk. Stock same-version E0 and E8 caused both the affected and following sibling draw to be absent. The framed E0/E8 cases are **proposed** inputs under #64, not currently valid stock SCRIBE operations. Their acceptance for V1 is a forward requirement, not proof of implementation. The valid boundary and identity oracle records exact full IDs separately from presentation status, including mandatory-X and unknown-cap streams that the stock strict viewer rejects.

For eight repeated fictional objects (two typed values each), measured actual serialized lab application envelopes using the **stock** X/CRC mechanics (lowercase x ancillary here). Candidate type bodies are not a SCRIBE encoder output for new semantics; only their outer framing is stock.

| Objects per bounded envelope | Opaque values | Per-field type tags | Per-object mini descriptor | Shared descriptor in same recoverable unit |
|---:|---:|---:|---:|---:|
| 1 | 17 B | 19 B | 20 B | 20 B |
| 2 | 23 B | 27 B | 29 B | 26 B |
| 4 | 37 B | 45 B | 49 B | 40 B |
| 8 | 62 B | 78 B | 86 B | 65 B |

**Recommendation:** keep the optional/mandatory class split, bound dependent scope to independently recoverable regions and never run a dependent suffix after an unknown interpretation change. Select shared descriptor only when values and descriptor share a trusted boundary: in this trial the cost was **+3 B per homogeneous unit**, versus **+2 B per two-field row** for per-field tagging. Use per-field tags for a singleton when needed and test sparse/heterogeneous fields before selecting type widths; no descriptor and no registry match means ID notice only. Do not change the existing wire to fit this toy layout. Fallback link ID/body, approved data types, and exact same-version decoder outcomes require the final P4 vectors.

## P3-OTA-TABLES

Existing main has the generic x envelope and the separate stock online dictionary updater; it does not implement the required in-app ext 69 lifecycle. This lab uses the stock encoder/decoder for byte-01 framing/CRC and an isolated request/reply body shaped by ADR 0013 §9 for one fictional slot/type. Main round-trips the ANCILLARY x/69 raw bytes, **not** structured OTA. The exact full hash is provided to the test cache through scoped manifest context; zero extra request pin bytes here must not be mistaken for a production full-pin commitment. Payload and descriptor grammar, exact selectors, hint encoding and lifecycle limits remain unallocated.

| Measured lab item | Bytes |
|---|---:|
| One request stream, stock framing included | 14 |
| One matched reply stream, stock framing included | 77 |
| Resident matching schema bytes | 29 |
| One retry request (no link layer) | 14 |
| Lab manifest serialization, separately priced | 128 |

A warm cache renders the matching label; cold typed/opaque and RX-only cases immediately show appropriate fallback. Coalescing holds one request for the pin; a separately confirmed in-memory provider parses it and returns one reply; a passive late receiver can reuse the hash-pinned broadcast. Wrong type/version/algorithm/pin/length, changed bytes under the expected hash, truncated frames, ambiguous hint, duplicate reply and expired reply don't promote the entry. Accepted unsigned replies are scoped to this pre-pinned object and cannot override a verified table. A retry is bounded; eviction restores fallback; received card bytes and ID stay unchanged. No content-triggered request/reply or authority. Measured local test uses 2 ticks for the no-loss reply, retry at tick 3, terminate after tick 6; these are deterministic harness inputs, not thresholds for production.

The separate schedule-only sensitivity calculation assumes uniformly random initial wait, one turn per message and one extra request/reply exchange on first-reply loss. For historical 90/18 s research cycles, no-loss means are **135/27 s**, or **315/63 s** with one lost reply. Those values exclude actual airtime, turnaround, manifest setup, competing traffic and other losses. VHF is reserved, not a deliverable profile, and none of these numbers qualify a radio or model actual application latency.

**Recommendation:** keep **full 32-byte SHA-256** plus exact type/version/size as the promotion rule; one in-flight request per scoped pin and separately bounded source/global cache and retry controls. Keep immediate typed/ID fallback independent of OTA. Adopt no timer, selector or cache width from the lab. A qualified production request/reply path, multi-client quotas, table rights/catalog and exact framing must still be evidenced; no new wire behavior is adopted here.

### Phase 4 identity preflight

The oracle in `identity_oracle.py` uses only the standard library and carries through the original libset/list bytes. `identity-kat.json` records literal preimages built from the byte-domain definition and fixed SHA-256 answers independently produced by OpenSSL. The preflight covers minimal and accepted non-minimal default and explicit headers, two explicit library rows, changed hint bytes, excluded capabilities and magic, and incomplete transfer / truncated CRC cases. Running it does not import or judge any decoder:

```sh
python research/phase3/core/identity_oracle.py
```

The existing core harness runs that preflight before comparing the stock Python reader and identity function with the same fixtures. The standalone oracle is a research reference, not the production admission policy or evidence of Rust/WASM parity. No wire or allocation change.
