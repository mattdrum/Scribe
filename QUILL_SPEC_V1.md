# QUILL V1 structural framing (review draft)

**Status: draft; no operational profile qualified.** This document consolidates control structure and byte framing only. PHY, waveform, FEC, acquisition, RF channel plan, scheduling/timing and radio operation are **UNQUALIFIED**. No transmission, hardware test or freeze is authorized. **DECIDED** is reviewed structure, **RESEARCH BASELINE** an exact historical format not yet assigned or enabled, **TBD** an unresolved definition or named evidence gate. Use [ADR 0026 and the accepted decision register](https://github.com/mattdrum/Scribe/blob/20f96d23183c87c1f257b9e37ae5648f5a773501/docs/adr/README.md#adr-0026-decision-source) and [pinned QUILL research 9275dab](https://github.com/mattdrum/Scribe/tree/9275dab03f7a77641455fc59c16d013a03c649e3/quill). Matthew’s latest overrides: reserved-only V1 grants on HF; VHF reserved with no actionable grant; reserve a future 9 B unreserved discriminator only, **no body or behavior**; 12 B tagged echo stays disabled until measured on hardware and separately enabled.

**Implementation checkpoint, post-#4/#67:** [main](https://github.com/mattdrum/Scribe/tree/c08b82e913a17b97684d767e1d1bb92bf159bc38/quill) contains research and M1/M2 offline replay, not a validated operational HF/VHF control profile. [PAYLOAD.md](quill/PAYLOAD.md) and [M2.md](quill/modem/M2.md) are offline evidence for bounded opaque transfer. The SCRIBE 4 MiB ingress and generic adapter reassembly ceilings do not change QUILL research lengths or establish qualified transport limits. SCRIBE receipt admission happens at its application boundary, never inside a timing/grant calculation. See [decision R64-07 and the open gates](docs/spec/REVIEW-0064.md); no research value qualifies a PHY, echo, timed activation, or authority.

## 1. Boundary, types and receive-only failure

QUILL delivers opaque application bytes, or explicit partial/invalid/unconfirmed status. Link context tracks net/session/source/transfer, integrity, fragments, selective ACK and bounded reassembly/retry/dedup. Bytes are unchanged across adapters; transfer IDs are not [SCRIBE-ID1](SPEC_V1.md#6-identity-partial-objects-and-adapters) and no partial data has complete-object identity. ACK, CRC, routing hash and source/leader claims are not authentication, QSL/reader confirmation or authority to transmit. No SCRIBE parser, resource install or application correction in QUILL. Type hint u8 (0 unspecified in the baseline) is advisory metadata only.

Network integers below are unsigned big-endian. u8/u16/u32 are 1/2/4 octets. An independently recognized framing/profile and bounded length precede any body parse. Genuine reserved bits send zero and ignore. They MUST NOT later change meaning, field width, frame layout, lane count or authority within an existing profile; use a separately recognized discriminator/profile. An unknown profile/type/selector/PHY is not padding. Unknown, unsynced, stale, invalid, contradictory, truncated or overlapping grant context has no TX authority. Stop at lost framing, don't scan arbitrary bytes for candidate headers, and never infer type or profile from length/body. Representable field ranges do not establish buffer, time or operational bounds.

## 2. Bootstrap and profile structure (DECIDED separation)

A separately registered backward-readable bootstrap provides bounded discovery/reacquisition without requiring the advertised PHY/selection. Its recognized profile selects exact controls/grants/data context, not just a waveform. Unknown/absent profile and unsynced/ambiguous authority stay receive-only. Hold namespace headroom for flutter-robust discovery on a recognizable bootstrap. Reserved future unreserved-grant discriminator absolute numeric value TBD and no V1 encoding. Legacy research profile values 0 HF-S1, 1 HF-4, 2 HF-5, 3 VHF-FM are not new reserved-profile allocations. VHF remains reserved in V1: the single-channel time-only design is research, no actionable grant or accepted VHF PHY/airtime. A VHF SCHEDULE cannot create a grant, even if its bytes would be valid HF fields under another profile. Profile registry values, control selectors and exact bootstrap version/discovery bounds are TBD.

### 2.1 HF operating profiles: shared net and open-dial peer-to-peer

**DECIDED scope, not an on-air profile.** QUILL shall leave room for both operating profiles:

| Profile | Intended use | Channel use |
|---|---|---|
| Shared HF net / public rendezvous | A predictable place to listen, check in, and exchange chat and SCRIBE objects in controller-scheduled turns. | The narrow-lane shared profile uses the committed reservation map and §4 grants. Any published rendezvous frequency is a nonexclusive operating convention, not a QUILL frequency allocation. |
| Open-dial HF peer-to-peer, full channel | Two operators agree to meet on a separate dial setting for a larger direct transfer. No net controller or grant is required by this profile. | One wider half-duplex link may use the usable width of a normal HF SSB data channel, within the permitted emission bandwidth. “Full channel” means one channel, not the whole amateur band. The target is higher delivered payload throughput than narrow-lane peer-to-peer. |

For the initial proposal, both operators explicitly choose the open-dial mode and a separate frequency outside the shared net/rendezvous passband. The peer exchange must positively agree on a recognized wide profile and fresh session before either endpoint may send wide DATA in a future qualified implementation. A shared-net beacon, discovery heartbeat, old grant or unknown profile must not switch modes, move either radio, or authorize a wide transmission. If the intended channel is busy, the peer does not support the mode, or agreement is lost or expires, no wide DATA is sent. There is no automatic widening, retuning, or transfer of net authority. Returning to the narrow mode is a separate choice with independently valid context. Existing narrow no-net operation remains available.

Both HF profiles carry the same opaque payload bytes. The wider profile does not require a SCRIBE format change or inherit the net DATA lengths, timings, or grants by implication. Give it its own profile discriminator when the registry is reconciled; do not assign a numeric value here, reuse the future 9 B net-grant discriminator, or reinterpret existing fields. Bootstrap, session negotiation, occupied bandwidth and spectral mask, waveform, FEC, framing limits, and turn timing are **TBD / UNQUALIFIED**. Existing mono-SSB receive work targets narrow M2 first and does not depend on this profile.

Frequency recommendations remain separate from the wire spec and require regional band-plan review. In the US, review channel sharing, permitted emissions/bandwidth, station identification and control before qualifying any operation. A planned rendezvous frequency is neither exclusive nor permission for one-way public broadcasting or automatic operation. See [47 CFR §97.101](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.101), [§97.113](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.113), and [§97.307](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.307). No hardware or TX authorized.

### 2.2 QSY invitation: move a conversation off the shared channel

**DECIDED feature, draft flow.** Provide an operator action labeled **Invite to working frequency (QSY)**. A station can announce that it is available to move during ordinary discovery, or invite a particular station during a contact. The availability notice is optional, is carried only in an otherwise permitted discovery opportunity, and does not request a broadcast ACK or move anyone. The addressed invitation is a short, readable coordination message, sent under the current access rules (a scheduled turn or a permitted no-net exchange). The [VarAC calling-frequency and QSY workflow](https://www.varac-hamradio.com/post/varac-quick-start-guide) is a usability reference, not a wire or CAT-control dependency.

1. **Propose.** Identify the stations, proposed dial frequency and sideband (or an unambiguous slot reference to a shared plan), intended narrow or full-channel peer profile, and a bounded invitation lifetime. Display the resolved frequency, mode, and profile to both operators. A slot number by itself is not a usable destination unless both sides resolve it under the same plan. A proposal is not a reservation or transmit grant.
2. **Accept or decline.** Only an explicit, matching acceptance by the addressed operator progresses the exchange. Match the accepted destination, mode/profile, peer and invitation; silence, an expired invite, simultaneous conflicting invites, an ambiguous slot or a failed reply must not trigger a move. An acceptance is coordination only, not permission to key.
3. **Tune and reacquire.** In the first scope, both operators tune manually and listen on the proposed frequency. The app retains the originating dial setting and shows how to return. Establish a fresh matching peer session on the destination, then apply §2.1 before sending DATA. No wide DATA on the rendezvous frequency; do not carry a net grant or active transfer binding onto the new frequency. If the destination is busy, the other peer is not heard in the agreed window, or the new session cannot be established, stop and offer a manual return to the original dial. No automatic retune, keying, or repeated announcements.

“Working frequency” means away from the shared conversation, not private, exclusive, or encrypted. Other stations can listen. Leave the invitation readable to compatible receivers; do not use a code or slot reference to obscure where the conversation moved. Unknown invitations may be ignored without affecting existing chat, grants or narrow DATA. No opcode, slot plan, RF frequency, timer value, or encoded layout assigned here. The byte budget, maximum exchanges under loss, exact rendezvous/recovery behavior and interoperability are gates, not approved operating values.

## 3. Control-frame research layouts (not V1 numeric allocations)

Research common prefix is 30 B, CRC trailer IEEE CRC-32 BE over preceding bytes. All start/duration/time units below are the historical analysis inputs, not operational V1 timing.

| Offset | Width | Research control field |
|---:|---:|---|
| 0 | 1 | Version/type: version high nibble 0 in research; low nibble 0 BEACON, 1 SCHEDULE, 2 CLAIM, 3 HANDOFF |
| 1 | 1 | Profile selector |
| 2 | 1 | Flags: bit 0 wide check-in, bit 1 grants committed, bit 2 holdover/recovery |
| 3 | 1 | Queue backlog saturated at 255 |
| 4 | 2 | Net ID |
| 6 | 4 | Full authority generation |
| 10 | 2 | Cycle sequence |
| 12 | 4 | UTC integer seconds at beacon boundary; exact V1 control time representation TBD |
| 16/18/20 | 2 each | Cycle duration, broad start offset, broad duration; research deciseconds |
| 22 | 1 | Cycles until broad window; 0 this cycle, 255 none |
| 23 | 4 | Controller routing hash, not authority |
| 27/28/29 | 1 each | Backup, admission ACK and grant counts |

Legacy tail: ranked u32 backup hashes (B), 6 B admission ACKs (A), 8 B legacy absolute grants (G), CRC; `34+4B+6A+8G` bytes. Admission ACK baseline: routing hash u32, request seq u8, status u8 (0 pending/1 admitted/2 retry/3 collision/full-ID needed); not a grant. Reservation research places a 2 B map after a 4 B traffic extension and before variable records. With two backups its modeled size is `48+6A+8G+15S` B (S selective ACKs); 6 grants and 2 selective ACKs, no admissions → 126 B. Tail grammar, traffic fields/order, exact lengths and valid count ceilings are **TBD**, not recoverable by inverting the byte formula. Legacy absolute lanes never reinterpreted as ordered indexes.

Research 8 B hand raise: routing hash at offsets 0–3, request seq at 4, version/intent/reserved nibble (2+2+4 bits) at 5, demand at 6 in 16 B units, CRC-8/ATM at 7 (poly 07 hex, init/xorout zero). Demand 255 means ≥4065 B; zero permitted for join. V1 admission collisions, full ID/nonce binding and exact intent/selector values TBD. A reply or hash alone never authorizes TX. The current receiver gives the reserved nibble no interpretation. The pre-freeze Choice A in [the hand-raise proposal](https://github.com/mattdrum/Scribe/pull/102) would assign bit 0 at version 0. A receiver ignoring it schedules the ordinary request. Choice B keeps all four bits reserved. Matthew’s decision is pending.

## 4. HF reserved-only map-index grant (DECIDED)

This layout is for the recognized HF reservation profile only. Never interpret a VHF SCHEDULE or a legacy/non-matching profile as this HF grant, even if length, map and index happen to match. A wrong-profile control remains non-actionable and cannot refresh HF grant authority. BE u16 map uses bits 0–8, bit 0 lowest-frequency lane. Bits 9–15 sent zero, ignored. Require 2 or 3 distinct selected lanes including the independently validated beacon lane. Grant resolves index against ascending set bits of **that same known fresh committed beacon**, never another beacon or an inferred lane. `0x0082 → [1,7]`, `0x0092 → [1,4,7]`.

| Offset | Width | Reserved-only V1 grant |
|---:|---:|---|
| 0 | 2 | Station short ID |
| 2 | 1 | Admission ACK index; research 255 none |
| 3 | 1 | b7 direction, b6:5 priority, b4:3 PHY codepoint, b2 reserved send zero/ignore, b1:0 map index |
| 4 | 2 | Start from beacon boundary (historical u16 in deciseconds; qualified units/limits TBD) |
| 6 | 2 | Duration (historical u16 in deciseconds; qualified units/limits TBD) |

Approved structure only: the reserved-only HF grant is always 8 B, with no priority/PHY bit trade. Index 3 always invalid; index 2 invalid in two-lane map. For 0092, controls 1A and 1E both select lane 7 and PHY codepoint 3 without endorsing any PHY. Against 0082 these controls are invalid. Reject contradictory/overlap/overrun/unbound/unsynced/stale commitments. Includes admission, downlink and recovery grants if authorized by a grant in this profile. **Unreserved RF is not scheduled by V1.** Only reserve the discriminator (numeric value TBD) for possible future 9 B grant. Do not specify a 9 B record, parse a mixed-width tail, or implement an operational fallback. Gain: 0 additional grant bytes vs older 8 B layout; map still costs 2 B when used.

Avoidance lease is bounded and distinct from the current grant. A fresh validated beacon may refresh a map only; stale duplicates, received energy or echo cannot issue/renew authorization. Research c+3 lease is not a qualified transmit timeout. Retain no authority across ambiguity or lost sync. Wrap, restart, takeover, ACK index/short-ID binding and catch-up/discovery exact rules are TBD.

## 5. Tagged echo (held structure; disabled)

Research layout retained for offline comparison only: `1 kind (32 hex in research), 2 net ID, 1 low octet of full authority generation, 2 originating cycle, 2 exact originating map, 4 CRC-32 BE over bytes 0–7` = **12 B**; costs zero while disabled. Echo is at most an avoidance hint for a bounded verified original context if later enabled; cannot grant/admit, confer/transfer authority, echo an echo, or extend lease beyond the origin. Low generation alone cannot resolve full authority at wrap; hidden listeners without trusted context ignore. Disabled record cannot change active state. Type number and contexts remain TBD. No 11 B fallback substitution. Maintain independent guard, suppress on unknown or failing measured hardware fit, and require separately authorized evaluation before enable.

[Research timing and channel evidence](https://github.com/mattdrum/Scribe/blob/9275dab/quill/research/net/ECHO_MARGIN.md) was modeled only: 5.816 s waveform in 7 s leaves 1.184 s for joint transitions/clock/dispatch, 184 ms spare with an assumed 1 s transition. [Flutter trials](https://github.com/mattdrum/Scribe/blob/9275dab/quill/research/channel/ECHO_FER.md): both compared lengths failed 64/64 in each tested 10 and 30 Hz flutter case at +12 dB. Neither is a hardware result or default timing.

## 6. Opaque DATA and ACK (exact research layouts; policy TBD)

Recognized bound context selects explicit or compact and any outer padding; never infer from payload. For explicit layout, header 18 B; body 0–112 B; 4 B BE IEEE CRC-32 over header/body. Explicit byte offsets from [PAYLOAD](https://github.com/mattdrum/Scribe/blob/9275dab/quill/PAYLOAD.md):

| Offset | Width | Explicit DATA |
|---:|---:|---|
| 0 / 1 | 1 each | Research version/type 10 hex, type hint |
| 2 / 4 | 2 each | Sender session and bound source short ID |
| 6 | 4 | Sender transfer ID |
| 10 / 11 | 1 each | Zero-based fragment index and fragment count (1–16) |
| 12 | 2 | Whole object length 0–1792 |
| 14 | 4 | Whole object CRC-32 |

Compact header (8 B): hint at 0, scoped short transfer u8 at 1, high-nibble fragment index and low-nibble count−1 at 2, last-fragment length at 3, whole-object CRC-32 at 4–7. Body then 4 B frame CRC of `session:u16be || source:u16be || compact header || body`. No binding bytes inside compact header; negotiated binding is not free and not inferred from value bytes. Explicit fallback design only if recognized; M2 prebinding is not a standardized handshake. Every nonfinal fragment is 112 B. Last length 0 only for one-fragment empty object. Compact length = 112×(count−1)+last; verify all repeated metadata, count/index, body length, any known padding and checks. Never route based on rejected fragments. Legacy padding variants follow research only; do not assume 134 or 124 is an on-air codeword requirement.

Selective ACK research 15 B: 1 version/type 11 hex, 2 original sender session, 2 original source, 4 original transfer ID (zero-extend bound u8 compact ID), 2 BE fragment bitmap, 4 CRC-32. Bitmap bit 0 is fragment 0; bits outside count must be zero. Valid peer/binding and live scope only. Merge valid ACK bitmaps only within the same bound transfer (bitwise OR). A set bit acknowledges a valid frame, but the receiver MUST withhold the **final outstanding bit** (not necessarily highest index; withhold bit 0 if fragment zero arrives last) until assembled whole-object length and CRC both pass. If either fails, abort that assembly without delivery and do not emit a completing bitmap; sender MUST NOT retire it as a success. Restart after failure requires a fresh transfer/object ID within that binding; failure/reset signaling is TBD. Successful sender retirement requires all declared bits in the same valid live scope. Accept valid out-of-order within bounds; conflicting duplicate invalidates scope; identical duplicate doesn't redeliver. Reacquire/abandon ambiguous restart/expiry; no reuse of live IDs and no claim about actual bounded horizon until defined. Retry, failure ACK behavior, binding exchange, ACK authority and resumption TBD. CRC-32 check vector for ASCII 123456789: CBF43926; CRC is not a security check.

Byte ledger: 22/12 B overhead per explicit/bound fragment, 15 B per bitmap ACK; 16 full fragments of 112 B represent 1,792 B payload, 2,144/1,984 B logical frames respectively before outer framing/PHY/FEC/operations costs. Charge actual metadata, control and expected link overhead separately. No SCRIBE slot cost or wire change.

R64-07 approves structure only: fresh committed HF map, no actionable VHF grant, reserve only a future discriminator (no 9 B form or selected value), and disabled 12 B echo. A completing ACK attests whole-object length/CRC, not authentication or application authority. Operational profile numbers, binding, expiry, timing, and PHY remain open.

## 7. Named remaining gates

Every gate **TBD, Phase 3**. No measurement in this draft enables an operational profile. Phase 4 requires qualifying independent framed-byte, controlled device and offline signal evidence before any operational decision.

| Gate | Explicit test / decision | Safe failure |
|---|---|---|
| **P3-Q-BOOT** | Trace clean/wrong/unknown bootstrap and full control frame including bounded counts and admissions; assign separate reserved-discriminator/profile ranges and future flutter headroom only after review. | RX-only, ignore absent or ambiguous layout. |
| **P3-Q-FIT** | Evaluate modeled worst-case control/admission bursts, cadence, count/size limits and candidate single-lane VHF PHY fit without assuming timings; separate app/FEC/ACK/hint/cold formation costs. | No operation on unqualified PHYs; discard bad context. |
| **P3-Q-RESERVE** | Verify unsupported future 9 B discriminator cannot affect V1 parser, schedule or priority/PHY interpretation. No 9 B body specified or fitted. | No out-of-map grant. |
| **P3-Q-AUTH** | Offline ambiguous wrap, restart, takeover, stale maps, unavailable ACK index and expiry tests; record sequence/lease temporal limits for Phase 4. | Expire/clear; no inherited TX authority. |
| **P3-Q-ECHO** | Hold 12 B echo disabled. Review hardware measurement plan for guard, transitions, clock, delay/dispatch and independent hidden receiver context. Any hardware measurement requires separate authorization and the enabling decision is separate. | Disabled regardless of modeled pass; no 11 B switch. |
| **P3-Q-OPAQUE** | Exact explicit/compact frame reassembly, lost/misaligned ACK, bound peer/key/restart and complete-only scoping; record actual binding and capacity bytes, retries/warm/cold. | No compact without binding; explicit receive-only/incomplete as needed. |
| **P3-Q-RF-SAFETY** | Use the proposed reproducible offline test matrix below; measure against reviewed acceptance candidates, not operational defaults. Hardware parameters, channel claims and Part 97 operation must be reviewed separately. | Unqualified; no TX or on-link safety assertion. |

### Proposed offline acceptance matrix (TBD, not qualification)

Pin the exact software/model revision, RNG seeds, profile, signal/noise calibration and measured field units. Where research defines a receiver, compare expected bytes and frame outcomes against a clean reference plus impaired signed mono PCM WAV at the declared receiver sample rate; log exact sample rate, bit depth, scaling/reference level, SHA-256, expected bytes/framing/profile, sample timestamp and expected synchronization/error result. Retain analytic I/Q where the receiver model requires it. Include seeded AWGN, delayed/fading paths, carrier/sample-clock offsets, near/adjacent and hidden-terminal cases, missed beacons and negative controls. For an undefined PHY leave the signal fixture explicitly TBD, not fabricated. No waveform/hardware execution or TX is authorized by this draft.

Use [#60's numeric acceptance candidates and assumptions](https://github.com/mattdrum/Scribe/blob/0c2d49ac5679712546f76bc93f3fe16b72431e66/docs/V1_GAP_AUDIT.md#numeric-acceptance-candidates-matthew-to-approve-not-measured-compliance). Candidate comparisons below use SNR in 2.5 kHz. Try ≥1,000 seeded frames/point; candidate pass requires the Wilson 95% upper bound at or below the stated error target. Count misses at acquisition, frame length, FEC, CRC and byte verification. Report complete-object error and unique payload goodput separately, with elapsed time including modeled contention, grants, guards, retries, idle and station-ID allowance.

| Offline case | Proposed calibration point and score |
|---|---|
| F4 historical waveform, not a net profile | Repeat 1,000 B object study at −10.2 / −8.1 / −7.2 dB, respectively AWGN / 1 Hz / 2.5 Hz fading; compare ≤10% complete-message error, not frame FER. |
| Legacy HF-S1 / HF-4 / HF-5, only if studied | DATA ≤10% FER at −8 dB AWGN and −4 dB 1 Hz fading; control ≤5% FER at 0 dB NVIS (7 ms/1 Hz); compare aggregate unique goodput 1.0/2.0/2.5 B/s separately. |
| HF reservation, two and three lanes | DATA ≤10% FER at −8 dB AWGN and −4 dB midlatitude moderate, and beacon ≤5% at 0 dB NVIS; score modeled control fit and aggregate unique goodput against 1.5/2.0 B/s. Score tagged echo against the same control target and modeled guard independently **as a disabled research record**, never as permission to enable it. |
| HF open-dial full-channel peer-to-peer (P3-Q-FIT / P3-Q-RF-SAFETY) | Once a candidate is defined, compare against narrow M2 peer-to-peer at equal peak transmit power and the same SNR reference over clean and faded channels. Deliver identical 1,000 B and 1,792 B objects; report unique goodput in B/s including setup, turnarounds, ACKs and retries, whole-object success, and measured occupied bandwidth. Require a measured goodput gain at comparable delivery reliability and no overlap with the shared rendezvous passband in the channel-plan fixture. No waveform or threshold approved by this test plan. |
| HF QSY invitation (P3-Q-FIT / P3-Q-AUTH) | Compare explicit dial frequency with a version-matched slot reference. Count control bytes and shared-channel airtime through successful reacquisition; distinguish elapsed time and time on the shared channel. Replay lost, repeated, crossed and late acceptance, mismatched slot plans, busy destination and timeout. Check for no unsolicited repeat, no inherited grant, and no DATA before a fresh destination session. No encoding or timer approved. |
| HF flutter | DATA research candidate ≤10% FER at +4 dB (3 ms/10 Hz) and +12 dB (7 ms/30 Hz), scored separately. Future control headroom only, proposed ≤5% at +12 dB in both cells; report current normal echo failure as an unqualified negative control. |
| VHF single-channel, reserved | If a candidate simulation is available, score control ≤5% and DATA ≤10% FER at +12 dB demodulated audio SNR and modeled ≥5 B/s aggregate; log channel/deviation/filter/squelch assumptions separately from HF. No VHF grant, negotiated PHY or operational enabling. |
| Sync loss, guard and RF-safety state | Replay ±50 ppm per oscillator, timestamp jitter, clock step, reference loss, missed beacons, holdover, rollover/restart, reacquisition and source switching. Proposed P99.9 pairwise dispatch uncertainty ≤25 ms HF / ≤15 ms VHF simulation only, with transitions/path/guard accounted independently. Without current trustworthy map, time and grant stay receive-only, and VHF remains non-actionable regardless. Offline CCA comparison includes adjacent leakage and hidden cases, false idle ≤1% at declared noise+8 dB and idle false busy ≤5% as candidates, not a safety/legal guarantee. Simulate watchdog stop/fault, guard no-overrun and ID/duty accounting without PTT or hardware. |

## 8. PHY, waveform and timing: UNQUALIFIED

**PHY UNQUALIFIED.** Profile codepoints do not select any enabled channelizer, modulation family, demodulator, FEC, audio sample rate or detection policy. HF FFT/filters, VHF simplex timing, acquisition/gain and fade/adjacency behavior are research, not approved defaults. A timing number in §§3–5 sizes a historical format only. **Waveform, hardware timing, controller schedule/radio turnaround and watch-desense/PTT constraints are UNQUALIFIED**. No borrowing arbitrary RF slots, gear settings or generalizing a software replay to hardware. Bench, licensing/control and any later enablement require separate approval. An unknown or unqualified profile cannot authorize transmission.

## 9. Phase 4 framed-byte vector requirements (listed, not built)

- `hf_reserved_map_and_wrong_profile`: ordered map index examples, ignored padding, invalid index across maps, malformed length and overlap, unknown profile/bootstrap and reserved future discriminator. A valid-looking HF reservation grant under a wrong profile cannot authorize or refresh; legacy absolute lane parse stays distinct.
- `hf_open_dial_profile_isolation` (case list until encoding is approved): an acknowledged fresh peer profile in a simulated separate channel; legacy/unknown peer, wrong profile, stale agreement, busy channel or overlap with rendezvous passband keep wide DATA disabled. An HF grant or beacon cannot activate open-dial operation; a peer exchange cannot create or refresh shared-net authority. Check that narrow decoding and opaque delivery are unchanged.
- `hf_qsy_invitation_non_authoritative` (case list until encoding is approved): announcement creates no move or broadcast reply; addressed decline, missing/mismatched/late acceptance, conflicting invite, unknown plan/profile and lost reacquisition create no DATA authority. A valid manual move starts an independent peer session. A legacy listener handles unknown invitation safely and stays on its existing channel.
- `vhf_schedule_nonactionable`: valid-looking VHF SCHEDULE (including an otherwise valid HF grant-shaped tail) cannot create/reuse HF grant state or authorize any transmission, even after a valid HF map was seen.
- Fresh generation/cycle/restart, stale/bad CRC/tag/window and 255→0 low-gen alias; disabled echo never changes active state; measured constraints needed rather than modeled enable.
- Exact explicit/compact BE lengths and CRC including empty and full-last fragments, expected profile padding and rejected inconsistent count/index/CRC/binding.
- ACK out-of-order, duplicates, old key/path/scope, masks outside range, no app delivery until CRC/completeness. `fragments_pass_object_fails`: individually valid frame CRCs but whole-object length or CRC disagrees (separate cases); verify no final outstanding bit (including out-of-order lowest-index last arrival), no receiver delivery and no sender success retirement. A well-formed companion transfer gets the held bit only after whole-object validation. Hash of unchanged opaque object equals hash on another adapter; partial never yields SCRIBE-ID1.
- Offline structural decoder parity; later independent clean/impaired WAV and timing/FER/CCA fixtures only when phase gates qualify them. No conformance/hardware or on-air run in this framing draft.

Phase 5 freeze applies only after review and evidence. Until then no interoperability, safety or FCC Part 97 compliance claim.
