# QUILL U.S. dial-frequency shortlist (research, not enabled)

**Scope:** U.S. amateur stations, ITU Region 2; VHF/UHF entries are East Tennessee/SERA research candidates, not national presets. Reviewed 2026-12-05. This compares published plans and incumbent channels, not measured occupancy. None is assigned to QUILL, guaranteed clear, or permission to transmit. Keep this table in a versioned, region-selectable operating profile, not the V1 wire format. Do not ship TX enabled from this list. QUILL hardware and on-air qualification require separate approval.

## What to evaluate first

1. **40 m, 7.1210 USB primary / 7.1175 USB alternate:** first shared-HF pair to monitor. Both sit in the upper U.S. 40 m data segment and outside the FCC's listed 7.100–7.105 MHz automatic digital segment. They are for the operator-controlled candidate only. These frequencies can still carry CW or SSB activity propagated from elsewhere; yield to it. Avoid the FT8/JS8 and contest area around 7.074–7.090, W1AW's 7.095 MHz bulletin, VarAC's 7.105 MHz calling area and adjacent QSY slots, the 7.110 MHz emergency center used in Region 1, and the published CW/digital activity on 7.114 MHz.
2. **2 m, 145.590 FM simplex primary / 145.670 alternate:** first local pair to monitor for the future VHF profile. Both are listed by SERA for digital/packet simplex. They are not claims of vacancy. Check neighboring channels, current local packet/Winlink users, and plan fit. Do not use APRS on 144.390, the FM voice calling channel 146.520, or the 145.800–146.000 satellite sub-band for a QUILL default.
3. **Open-dial full-channel QSO:** do not make either net preset the default working frequency. Operators choose a separate clear dial setting that keeps the actual emissions clear of both sides of the rendezvous window and fits their own data privileges and local band plans. Announce it through the QSY flow only after operational approval. No automatic TX, retune or fallback.

## HF and MF/LF

All numbers in the preset columns are **MHz USB dial**, not RF centers. For planning only, take the center of the research lane bank to be dial +1,500 Hz. A nominal 2.7 kHz window then extends from dial +150 Hz to dial +2,850 Hz. For example, 7.1210 gives 7.12115–7.12385 MHz, and 7.1175 gives 7.11765–7.12035 MHz. These windows leave 800 Hz between them, and 1,150 Hz between the primary window's upper edge and 7.125 MHz. This is window arithmetic, not proof of an emitted spectrum mask.

A **single-lane candidate** means one signal near dial +1,500 Hz with measured occupied width fitting the applicable narrowband recommendation, usually 500 Hz in the indicated Region 2 segment. It does not enable the nine-lane shared net or full-channel peer mode. Do not assume a lane meets the limit until measured through a representative radio/audio chain.

| Band | Primary | Alternate | Proposed scope and tradeoff |
|---|---:|---:|---|
| 2200 m, 630 m | None | None | No current QUILL profile fits the operating constraints. Separate study for bandwidth, sharing, power and pre-operation notice. |
| 160 m | 1.8040 | 1.8070 | Single lane only for first evaluation. The Region 2 1.800–1.810 MHz digital segment is 500 Hz. Avoid W1AW CW at 1.8025, the FT8/JS8/DX area near 1.840, and the VarAC/experimental/beacon area at the top of the band. |
| 80 m | 3.5835 | 3.5870 | Single lane only. Centers 3.5850 and 3.5885 MHz fall inside Region 2's 3.580–3.590 narrow digital segment. Check Olivia, Hell and RTTY occupancy; avoid W1AW 3.5815 CW and 3.5975 digital, WSPR and VarAC. Do not presume this pair supports a full lane bank. |
| 60 m | None | None | Secondary service with government incumbents. The current U.S. rules include four discrete channels and a 5.3515–5.3665 MHz segment with different power constraints. No standing QUILL rendezvous proposed here. |
| **40 m** | **7.1210** | **7.1175** | First shared-HF window pair to survey. Both fit within the ARRL data planning segment through 7.125 MHz under the illustrative USB mapping. There remains real CW/SSB and intermittent digital activity. Neither is a suitable automatic-net preset. |
| 30 m | None | None | Secondary band with tight choices between JS8, FT8, WSPR, FT4, packet and Winlink. The top 10 kHz can accommodate wider signals in the Region 2 plan, but a recurring default would need measured occupancy and coordination. |
| 20 m | 14.0835 | 14.0865 | Single-lane survey only (RF centers 14.0850/14.0880). Avoid the FT8/JS8/FT4 cluster, 14.090 DXpedition/contest use, W1AW 14.095, WSPR, 14.100 beacons and the VarAC/packet area above them. Competes with ordinary RTTY on busy days; not a nationwide launch channel yet. |
| 17 m | None | None | The edge between CW, FT8/FT4/JS8, W1AW, WSPR, VarAC and the 18.110 MHz beacons is too cramped for a standing default without occupancy evidence. |
| 15 m | 21.0815 | 21.0840 | Single-lane survey only (RF centers 21.0830/21.0855). Check nearby JS8, Olivia, MFSK and RTTY; avoid W1AW and the automatic/Winlink area starting around 21.090. |
| 12 m | None | None | Crowded narrow digital space around FT8/FT4/JS8/WSPR, with VarAC/automatic activity and the 24.930 MHz beacons nearby. Leave a manual option rather than invent a standing channel. |
| 10 m | 28.0820 | 28.1000 | Single-lane survey only, in the narrow data segment. Avoid nearby RTTY, W1AW 28.095, FT8 DXpedition slots, VarAC 28.105 and the higher beacon segment. Useful later as an HF option for U.S. Technician licensees with 10 m data privileges. |

The FCC's 2.8 kHz maximum for applicable HF data is a legal ceiling, not a recommendation to occupy it everywhere. The voluntary IARU and ARRL plans often put particular activities in narrower slices. Outside the automatic digital segments listed in §97.221(b), §97.221(c) is a limited exception with an interrogation requirement and a 500 Hz cap, not permission for an unattended beacon or wide net. The actual controller/ACK/heartbeat operator-control model, permitted digital code, ID and emission fit still need separate review before operation. Do not copy this U.S. shortlist to other administrations.

## VHF, UHF and above

FM numbers below are **channel centers in MHz**, with no repeater offset. They are not approvals for a modulation or deviation. Preserve the distinction between FM carrier center and HF USB dial in the app. VHF QUILL is still unqualified.

| Band | Primary | Alternate | Proposed scope and tradeoff |
|---|---:|---:|---|
| 6 m | 50.680 | 50.740 | Local survey only, in ARRL's nonvoice segment; avoid 50.620 packet calling and 50.350 W1AW. The same frequencies may have incumbent uses in other regions. |
| **2 m** | **145.590** | **145.670** | First East Tennessee/SERA simplex pair to survey. Use locally validated digital/packet spacing and adjacent-channel protection; check the Winlink directory and monitor at the actual endpoints. |
| 1.25 m (222–225 MHz) | 223.560 | 223.620 | Local survey only within the ARRL digital/packet block. Verify both with the local coordinator and packet users; busy backbone or simplex activity takes priority. |
| 1.25 m (219–220 MHz) | None | None | Restricted forwarding allocation, not a general QUILL chat preset. |
| 70 cm | 441.1375 | 440.9875 | SERA-only narrow FM survey candidates on the 12.5 kHz digital/packet simplex list, deliberately not 441.000 digital calling or 446.000 voice calling. Adjacent hotspot channels and regional coordination matter. No wide FM preset on these channels. |
| 33 cm, 23 cm | None | None | Local opt-in only; require a qualified radio profile and coordination for existing links, repeaters and shared services. |
| 13 cm, 9 cm where authorized, 5 cm, 3 cm, 1.2 cm, 6 mm, 4 mm, 2.5 mm, 2 mm, 1 mm, and higher U.S. allocations | None | None | No generic preset. Defer to current FCC allocations, local/weak-signal and satellite plans, and a separate supported hardware and sharing review. |
| 4 m | None | None | No domestic U.S. amateur allocation for a default. |

## Before promoting a default

- Start with receive-only surveys, no QUILL TX. Capture the full proposed window plus adjacent spectrum from at least two geographically separated RX sites for a week or longer, including weekday and weekend intended net hours. On HF include the planned daytime and evening paths. On VHF/UHF use the actual endpoint coverage area, not a remote national receiver.
- Log time, site, mode, calibrated noise floor, seconds occupied, median and worst-window occupancy, overlapping incumbent modes, known schedule, and receiver gaps. Use [PSK Reporter](https://pskreporter.info/) as a spot cross-check, not an occupancy measurement; unspotted modes, CW, voice and hidden stations still count. Check the current gateway/coordination directories before reusing any quiet-looking channel.
- Reject a repeatable overlap with a known emergency net, beacon, satellite, repeater or packet link. If both candidates are busy, defer rather than automatically key or jump. Compare both windows at the intended hours, publish only the ones with credible margins for review, and retain per-band suppression and manual overrides. Absence of a decoded signal is not evidence of a clear channel.

## Sources

- [FCC §97.101 channel sharing](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.101), [§97.221 automatic control](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-C/section-97.221), [§97.307 bandwidth/emission standards](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.307), [60 m final rule](https://www.govinfo.gov/content/pkg/FR-2026-01-14/html/2026-00587.htm).
- [ARRL band plan](https://www.arrl.org/band-plan), [U.S. privilege chart](https://www.arrl.org/files/file/Regulatory/Band%20Chart/OTAbands.pdf), [IARU Region 2 plan](https://www.iaru.org/wp-content/uploads/2020/10/IARU-Region-2-Band-plan.pdf), [IARU emergency frequencies](https://www.iaru-r1.org/about-us/committees-and-working-groups/emcomm/emergency-communications-frequencies/).
- [ARRL W1AW schedule](https://www.arrl.org/w1aw-operating-schedule), [ARRL Field Day digital recommendations](https://www.arrl.org/files/file/Field-Day/2026/2026-ARRL-FD-Packet.pdf), [VarAC calling frequencies](https://www.varac-hamradio.com/), [JS8Call guide](https://js8call.com/downloads/JS8Call_User_Guide.pdf), [WSJT-X operating guide](https://wsjtx.github.io/wsjtx/guide-full.html), [USKA digital-mode frequency reference](https://uska.ch/en/radio-amateurs/operation/modes/digital-modes/), [Winlink RMS channel directory](https://winlink.org/RMSChannels), [Iowa club 40 m digital net](https://heartlandhams.org/weekly-nets/).
- [SERA 2 m utilization plan](https://sera.org/wp-content/uploads/2016/11/sera-fup-144.pdf), [SERA 70 cm utilization plan](https://sera.org/wp-content/uploads/2016/11/sera-fup-440.pdf), [Tennessee coordination contact](https://sera.org/home/sera-districts/sera-districts-tn/).
