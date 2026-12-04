# 0026. QUILL reserved grants, tagged echo and opaque transfer

**Status:** proposed for Phase 2 checkpoint. No radio operation or claim of hardware timing.

## Context
The 8 B legacy grant encodes only three absolute lane bits. Recent nine-lane trials use a bitmap already announced by the beacon; mandatory recovery and robust profile recognition remain separate RF/wire issues. #60 confirms qualifying modeled headroom only, not real-time or flutter acceptance.

## Decision
- For the reserved profile, index ascending set bits in the **same validated committed beacon map**, never physical lane numbers. Bitmap is BE u16, lanes 0–8, research selects two or three including beacon, padding bits 9–15 sent zero/ignored. `0x0082 → [1,7]`, `0x0092 → [1,4,7]`. Keep eight-byte grant widths: short station u16, ack-index u8, control u8, start and duration u16 each, BE. Control bit 7 direction, 6:5 priority, 4:3 PHY, 2 reserved send-zero/ignore, 1:0 map index. Index 3 invalid; 2 invalid with two lanes. Applies to admission, downlink and recovery if a grant authorizes them. Genuine unreserved RF requires separate **9 B** grant coding (candidate explicit absolute-lane ninth octet), never stealing priority/PHY. No incompatible reinterpretation of legacy layouts. Require same authoritative context and reject unformed/expired/invalid schedule, unsynced authority or unavailable slot: listen only. Nominal reservation beacon analysis must price +1 B per out-of-map grant before any approval.
- Keep separate backward-readable bootstrap and negotiated reservation-profile namespaces; approved separation does not allocate numbers. Specify profile discovery and unknown behavior; recognize no authorization by length guess. Reserve flutter-robust profile headroom with discovery on a decodable bootstrap. Tie authorization to bounded fresh grants and soft map renewal/expiry, with no grant inherited through timeout or takeover.
- Conditional **12 B tagged echo** ([research tagged layout](https://github.com/mattdrum/Scribe/blob/9275dab/quill/research/net/ECHO.md)): research tag 0x32, net u16, authority generation low 8 bits of authoritative u32, origin cycle u16, map u16, CRC-32 BE over first eight bytes. Same origin and finite lease; never increases authority, admits, grants or propagates another echo. Low octet not freshness by itself. Retain only safe avoidance with defensible net/time context, and expire when uncertain. Before freeze settle how hidden RX-only stations avoid ambiguity and how full-gen/cycle comparison, restart and rollover work. [Model](https://github.com/mattdrum/Scribe/blob/9275dab/quill/research/net/ECHO_MARGIN.md) 5.816 s + assumed 1.000 s = 6.816 s in 7 s, **184 ms modeled margin**; suppress if transitions + uncertainty + dispatch cannot fit 1.184 s. Final guard is not borrowed. Both encodings failed 64/64 at +12 dB in tested 10/30 Hz flutter; no claim for live rigs or VHF.
- [Opaque adapter](https://github.com/mattdrum/Scribe/blob/9275dab/quill/PAYLOAD.md): original 18+4 B and compact prebound 8+4 B DATA overhead, ≤112 application B per fragment, ≤16 fragments, 15 B selective ACK as research baselines. Reassembly, acceptance, retries, bound dedupe/ACK and time limits stay in transport; no assumption M2 prebinding negotiated itself. Define session binding/restart, ACK peer and loss time windows separately. Deliver complete bytes and optional type hint or explicit incomplete/failure status. QUILL transfer ID is never SCRIBE-ID1; no SCRIBE parser in modem, no authority from an ACK. HF lane profile and VHF single-channel time-only use distinct physical timing; no VHF PHY assumed.

## Alternatives rejected
- **Keep 3-bit absolute lane or take a priority/PHY bit:** rejected for the nine-lane reserved profile; first cannot name nine lanes, second loses existing meaning.
- **All grants 9 B:** rejected for reserved-only map mode; +1 B only if an approved unreserved-lane use actually needs its own separately discriminated grant.
- **11 B implicit echo default:** rejected as normative default; no measured FER advantage, and implicit layout selection is unsafe without a bound profile. Keep in research, tagged only if real measured window fits.
- **Modem parses SCRIBE/reuses session ID as content identity:** rejected; transport lower layer supplies opaque bytes/typed failure, and another adapter must retain identical content meaning.

## Wire layout, byte costs and budget-gate impact
| Field layout | Exact decided/research costs |
|---|---|
| Reserved 8 B grant | BE station-short u16 (2), ACK index (1), control (1), start u16 (2), duration u16 (2). Control: b7 direction, b6–5 priority, b4–3 PHY, b2 reserved send-zero/ignore, b1–0 ascending set-bit index into the validated 2 B map in that committed beacon. Example 0x0092, controls 0x1A/0x1E both select third lane 7 and PHY=3; on 0x0082 index 2 is invalid. |
| 9 B only when genuinely unreserved | +1 B per grant. Numeric format discriminator, placement and old-profile behavior **UNDECIDED**. Preserve priority/PHY bits. Research reservation beacon `48+6A+8G+15S` B incl. CRC/map, where A admissions, G grants, S queued selective ACKs. 6 grants/2 ACKs =126 B, or 132 B with six 9 B grants before added signaling. Recheck 22 s modeled control fit; no occupancy exemption. |
| Tagged echo (conditional) | 1 type (research 0x32), 2 net, 1 low generation, 2 originating cycle, 2 map, 4 CRC-32 = **12 B**, BE multi-octet. 0 B if absent. 5.816 s waveform +1.000 s assumed transitions, **184 ms** spare in 7 s (11 B compact: 440 ms modeled margin). Low byte is not full generation, authority or fresh lease. |
| Opaque transport baseline | ≤112 application B per fragment, ≤16 fragments. For 1,792 B: explicit 16×(112+22)=2,144 B vs prebound 16×(112+12)=1,984 B before padding/FEC/ACKs/controls; 15 B per bitmap ACK (1+2+2+4+2+4), negotiate binding and retries separately. |

No new SCRIBE overhead or slots increase. Profile/bootstrap numeric assignments, duration/resource gates and transfer limits beyond approved records remain **UNDECIDED**.

## Core, Standard and Full degradation
Core, Standard, Full receive the identical completed opaque object or explicit invalid/incomplete transport status. Core shows bounded incomplete/notice under SCRIBE’s rules without granting identity to partial objects; higher tiers only enrich known application data. Unsupported QUILL profile yields RX-only, not a guessed parse, grant, or waveform assertion.

## Required conformance vectors (planned, not built)
- `reserved_map_index_padding`: controls for both b2 values match map/PHY, invalid column cannot schedule; stale/overlap/unsynced grant not valid.
- `grant9_profile_demux`: separately advertised layout only, wrong legacy/profile rejects schedule; exact vector once discriminator decided.
- `unknown_bootstrap_rxonly`, `echo_crc_window_and_wrap`: unknown profile never authorizes, echo validates CRC/cycle/net/map/timing, low-octet collision or 255→256 requires consistent independent context and cannot extend lease arbitrarily.
- `echo_timing_uncertainty`: modeled suppress if bound absent or combined time exceeds 1.184 s available after waveform, no guard borrowing. Offline per-profile clean/impaired WAV baseline and unsupported high-latitude case; not yet qualification.
- `opaque_reordered_missing_duplicate_and_cross_adapter`: exactly once within scoped dedupe horizon, incomplete has no object identity, complete object digest unaffected by adapter.

Additional source/evidence gate: Exact byte/profile tests in Phase 4, WAV cases, missing/wrong map and untrusted rollover, hidden/near-far/stale-grant, fragmentation/idempotence acceptance, offline CCA/clock/timing qualification and measured no-overrun limits subject to future authorizations. No transmitted signals.

## Security, privacy and Part 97
CRC, echo, low generation, routing hash or ACK are not identity or authority. TX control, listen-before-talk, guard/time-lock, bounded PTT/ID, failure-to-RX and automated-control eligibility require independent Part 97 review and actual measurement before any operational use. No TX, conducted qualification or regulatory authority in this ADR. See [47 CFR §97.119](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.119) and [§97.221](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-C/section-97.221) in later operational review.

## Open questions
**UNDECIDED:** bootstrap/profile registries, discovery timing/VHF PHY and robustness, grant9 control discriminator, takeover/restart/wrap and hidden RX-only echo resolution, negotiated compact binding/ACK peer/retry/dedupe policy, measured FER/timing/CCA/guard tests. Distinct known layouts and priority/PHY rules are settled.

## Release-notes line (when implemented)
Adds profile-bound reserved-lane grants and a conditional tagged echo while keeping SCRIBE identity above QUILL transport.
