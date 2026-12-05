# Phase 3: fictional forms, composition, replies, and interactive cards

Baseline SCRIBE `8f76abf`; compared to [V1 draft 22511c5](https://github.com/mattdrum/Scribe/blob/22511c5/SPEC_V1.md) and [ADR 0034](https://github.com/mattdrum/Scribe/blob/d19a136/docs/adr/0034-template-composition-and-local-library.md). Reproduce from repo root with normal SCRIBE dependencies, Python 3.12 and zstandard 0.25.0:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=scribe python research/phase3/forms/measure.py --check
```

[Exact vectors and results](results.json): raw, robust and warm wire hex, hash pins, lab bytes/outcomes and projective map. To regenerate omit `--check` and capture stdout. The harness tests Python reference output, not Rust/WASM parity for proposals.

| Fictional form | Real raw T+F stream / file | Real robust T+F stream | Real warm F-only stream | Actual existing ext 68 stream |
|---|---:|---:|---:|---:|
| ICS-213 exercise | 578 / 586 B | 453 B | 226 B | 179 B |
| Damage assessment | 227 / 235 B | 212 B | 73 B | Not installed as this schema |
| Net check-in | 214 / 222 B | 205 B | 72 B | Not installed as this schema |
| SKYWARN-style exercise | 318 / 326 B | 286 B | 92 B | 103 B |

The legacy ext 68 form has its own layout/edition and separately recorded values; the 179/103 B rows are **not** like-for-like replacements for T/F cards. The spotter drawing uses metric quantities and structured flood/event fields, whereas ext 68 uses its legacy units and a literal note. F-only requires a compatible cached T; its legacy CRC is not a secure hash. None of these sizes includes RF.

**Form pins:** exact canonical SHA-256 pins reproduced for ICS-213 at 1,334 B, damage assessment at 180 B and check-in at 194 B. Keep the pins once reviewed, never rebind a changed canonical edition to the same digest. These are descriptor bytes, not actual transmission sizes, a new registry allocation or PDF asset rights. The same-content composition fixture adds common exercise metadata locally without changing the three draft descriptors.

**P3-TEMPLATE-COMPOSITION:** recommend only local composition and flat wire now. Reassembling reused station/location/sign-off blocks locally emits bit-identical SCRIBE T/F. Separate same-content **lab descriptor bytes**: 1,387 B as repeated flat rows, versus 853 B unique blocks + 20 B root selectors + 232 B manifest = **1,105 B** before framing/fetch/index/asset bytes. Per-root count + selectors is 5 B only against that already verified manifest; four inline full pins instead are 133 B per root. Wrong or missing child leaves one local notice and good independent siblings; tested reference cycle, active depth and total visits, with fixture-only limits. Reserve all transport growth until cold/warm framing, offline fallback and full pins/path selections justify it.

**P3-FORM-REPLY:** recommend a **9 B warm application candidate**, not an allocation: lab bytes are tag 1 + scoped handle 2 + revision 2 + presence mask 1 + 3 one-byte values. Bind handle to exact full SCRIBE-ID1 before use, reject missing/ambiguous/expired binding and revision wrap, and use a longer variant or exact text instead of truncating larger typed values. Sample cold handle and pin cost **34 B** alone (not handshake/peer/edition metadata). Twenty lab replies cost **180 B**, or 360 B priced through the existing opaque x framing using a lab-local ID. Existing actual T once + twenty independent legacy F streams costs **518 B**, versus **1,208 B** for twenty actual drawn text + 8 B REF streams with the same three human-readable values. The controls carry neither the proposed scoped binding nor revision contract, so this is not a fully equivalent deployed byte win. Tests cover truncated/extra bytes, unknown/ambiguous exact pin, revision overflow, forbidden field, value too large, duplicate/latest/equal-conflict semantics. Leave final carrier/full scope and capability widths, three-field distribution, retry/setup, and cold/no-lookup acceptance TBD.

**P3-INTERACTIVE:** keep the normal L1 drawing plus optional bounded modifiers (zero duplicated fallback bytes), with no new primitive justified. Existing wire for the static nine-control drawing is **178 B**; separate viewer-only checks exercise topmost hits and clipping, no inferred location, exact preview and invalidation, advancing local ticks, close cancellation, and reset on reopen. No encoded modifier, real gesture/timeline timing, numeric/PRNG policy or cross-renderer parity is qualified; fixture meter values are not freeze limits. Fictional spotter tally handles twenty reports with all requested exercise fields. After a revised SIM01 reply, 18→17 mapped, hail 15→16, tornado 5→4, flood 10→9. Original records remain immutable. Actual existing L1 tally/map snapshots are **175→173 B** and round-trip byte-exact. They are not alerts or new network records.

No production code, registry, wire assignment, hardware or TX; no scoped authority proof, Phase 4 conformance or freeze. FRAMING sizes deliberately exclude transport overhead unless stated.
