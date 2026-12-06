# Proposed ADR — Negotiated interactive HF sessions

**Draft for Matthew’s decision.** Place a mutually selected, exclusive P2P profile on a clear working channel for a drawing board or chat. No V1 bits, level names, negotiation behavior or modem changes are adopted. SMPL remains first post-alpha. The reference station in H transmits only its single-lane HF250 profile.

## What the repository supports today

The frequency plan anticipates an open-dial full-channel QSO. The file modem receives nine lanes and exchanges addressed objects using a single lane per burst. The original feasibility tables price one-way single shots; M2 subsequently added bitmap ACKs and selective retries. A recognizable sync or protected length helps a receiver identify a burst after transmission. The sender selects the waveform. No current exchange agrees the protocol version, compact binding, common rate set or downgrade. There is no implemented bonded or 2.8 kHz P2P profile and therefore no measured operational rate at any of the four SNRs. [Frequency plan](../../quill/research/US_FREQUENCY_SHORTLIST.md) · [M2](../../quill/modem/M2.md) · [V1 gap audit](../V1_GAP_AUDIT.md) · [Feasibility report, §§8–8.3](../../quill/REPORT.md)

The F1–F4 feasibility alternatives target similar fast payload rates: F1 17.1 B/s, F2 17.6 B/s, F3 17.5 B/s, and F4 about 16.6 B/s bulk (133 bit/s). The R/M/F study and its distinct sync patterns provide precedent for sender-selected acquisition. These rates omit return traffic and give no supported SNR-to-rate ladder. The 2.5 kHz-slot eight-carrier screening study delivered 2.03, 17.21 and 32.39 B/s in moderate fading at −6, 0 and +6 dB respectively, with 32-byte fragments and equal **mean** transmit power. It did not test +15. The following proposed ladder includes that missing SNR and holds **peak** power constant across levels. [Feasibility rates](../../quill/fast_tables.md) · [Screening measurements](../research/QUILL_PHY_OPTIONS.md) · [Matched-peak baseline](../research/QUILL_OBJECT_DELIVERY.md)

## Setup, compatibility and control

1. An operator opens a clear frequency and addresses an **OFFER** using a universally decodable explicit HF250 DATA frame. Use ordinary directed origin/destination calls, a fresh session token, supported version and compact profile, offered level mask and maximum occupied width. The draft vector uses readable ASCII in the existing envelope; it fits in the 112-byte explicit payload. No compact frame assumes its own prior agreement.
2. The other operator returns **ACCEPT** on the same explicit profile with the same token, the exact chosen version/profile and intersection of supported levels and bandwidth. A new transmitter enters the session only on that addressed match. The first bound DATA confirms receipt to the responder. Duplicated OFFER/ACCEPT is idempotent. A fresh exchange invalidates old tokens. Refuse unknown versions, invalid width, unsupported additions, stale tokens or a mismatching peer. The token correlates state; it does not authenticate an operator. Conditional transport binding continues to cover session/source/object IDs. The parties must also agree the object sequence locally pending final byte-layout review.
3. Each full explicit DATA waveform takes 19.640 s. Two waveforms plus two modeled 0.5 s direction-change guards cost **40.280 s** before the first interactive turn. Assume both received first try. A missed ACCEPT adds a timeout and explicit operator retry. Cap setup at two offers. Then close or let the operators select an ordinary fixed legacy exchange. A cached, versioned prearrangement could avoid setup but has stale-state and downgrade risks; do not assume it on first contact.
4. A fixed or old receiver can expose the initial offer as ordinary application data, ignore it, or select only its supported fixed profile. It cannot authenticate support, change mode or key a reply merely by hearing it. An unknown higher-level preamble, unexpected frame or unnegotiated feedback length yields no delivered payload, ACK or trained state. A fixed-only peer continues using legacy 15-byte feedback. The proposed 16-byte feedback shares a length with a compact discovery heartbeat. Only an established, correctly typed return grant, correct binding/CRC and session state can identify it; length alone is insufficient. Every TX opportunity still requires the local operator under H.

## Candidate levels and ACK price

| Proposed level | Payload per physical block | Waveform time | Largest measured OBW99 / mean −26 dB width | Peak to average |
|---|---:|---:|---:|---:|
| Robust HF250 | 112 B compact DATA | 18.616 s | 213.63 / 299.81 Hz | 0.03 dB |
| Middle | 32 B | 0.988 s | 1,403.37 / 2,117.19 Hz | 9.03–9.19 dB |
| Wide | 32 B | 0.494 s | 2,225.23 / 2,748.05 Hz | 9.13–9.25 dB |

Middle/wide are contiguous eight-carrier differential OFDM, IRA rate 1/2 and a 25% cyclic prefix, with modeled eight-byte headers and four-byte CRCs. At 8 ksample/s the useful symbols have 64 and 32 samples. The widest tested burst leaves **51.95 Hz** below the 2.8 kHz ceiling. This is a small ideal-baseband margin. Fixed-peak OFDM sacrifices about 9 dB mean power. The ADR proposes investigating a wider contiguous waveform without lane bonding. Nine independently acquired lanes would need power sharing, extra synchronization, a fragment/lane map and a reservation against other stations. Nine times a single-lane goodput is not a defensible estimate at fixed peak power. [32-packet spectra](../../tools/sim/quill/p2p/spectrum.csv) · [Physical draws](../../tools/sim/quill/p2p/physical.csv.gz)

Price one signed, quantized dB report in one additional octet before the return CRC. The proposed ACK takes **6.328 s**, 0.256 s more than the legacy 6.072 s. Two 0.5 s modeled guards make the return cost **7.328 s per grant** (legacy 7.072 s). These guards are allowances for PTT release/attack and receiver recovery. Physical PTT and operator reaction time are unmeasured and are not included. A robust grant contains one DATA frame. A wide or middle grant can send up to 16 sequential blocks then receive one bitmap, with at most four transmissions per outstanding byte range. After a level change resegment only outstanding ranges. Exact range/bitmap identification, preamble signaling, duplicate lifetime and the common short header need a separate validated wire design. The existing bitmap has 16 bits; it does not implement this cross-level mapping today.

Start robust. Use the receiving station’s lower-quartile signal-power estimate over four burst sections, corrected for quiet-prefix noise in 2,500 Hz and the nominal waveform backoff (0 or 9 dB). Report the lowest successfully accepted block estimate for that grant. Round to whole dB and clamp to −32…+31. Two consecutive valid reports at ≥+10 dB promote robust to middle, and two at ≥+14 dB promote middle to wide. One report below +8 or +11 dB demotes from middle or wide respectively. Two consecutive missing or invalid reports return to robust. The receiver only tries levels in the negotiated mask. A rejected header cannot request promotion. Each transmitter maintains its own state; implementations should keep separate state for each direction. The tables below use alternating turns with independent return-link observations. [Decision vectors](../../conformance/proposals/quill-p2p-session.json)

## Interactive cost

The following are confirmed application bytes per second and seconds per confirmed turn from eight-turn sessions. Timed intervals include failed attempts, padding, return waveforms, both turnaround guards and station ID. The primary table holds each two-ended station pair across its session. The published CSV also contains the 40.280 s setup-inclusive goodput. The 99 and 337 B inputs represent complete serialized turns ready for the radio transport. If the app adds an address wrapper, base64, a signature or a board-state header, increase that size before computing the block count.

**Confirmed payload B/s.** Each entry lists robust / middle / wide / adaptive. The denominator includes time spent on failed turns. Each fixed-station cell contains 32 station pairs with eight turns each.

| Station and bytes | −6 dB | 0 dB | +6 dB | +15 dB |
|---|---:|---:|---:|---:|
| Digital + AWGN, 99 B | 3.68 / 0.00 / 0.00 / 3.68 | 3.68 / 0.00 / 0.00 / 3.68 | 3.68 / 0.77 / 0.00 / 3.68 | 3.68 / 8.08 / 9.63 / 5.05 |
| Digital + AWGN, 337 B | 3.19 / 0.00 / 0.00 / 3.19 | 3.19 / 0.00 / 0.00 / 3.19 | 3.19 / 1.65 / 0.00 / 3.19 | 3.19 / 17.58 / 24.53 / 12.17 |
| Digital + fading, 99 B | 3.27 / 0.00 / 0.00 / 3.27 | 3.68 / 0.00 / 0.00 / 3.68 | 3.68 / 0.66 / 0.19 / 3.68 | 3.68 / 7.60 / 6.58 / 4.93 |
| Digital + fading, 337 B | 2.77 / 0.00 / 0.00 / 2.77 | 3.19 / 0.00 / 0.00 / 3.19 | 3.19 / 1.59 / 0.48 / 3.19 | 3.19 / 16.81 / 16.64 / 10.03 |
| Cold IC-718 + fading, 99 B | 2.64 / 0.00 / 0.00 / 2.64 | 3.57 / 0.00 / 0.00 / 3.57 | 3.66 / 0.58 / 0.15 / 3.66 | 3.66 / 7.60 / 6.17 / 4.76 |
| Cold IC-718 + fading, 337 B | 2.59 / 0.00 / 0.00 / 2.59 | 3.13 / 0.00 / 0.00 / 3.13 | 3.18 / 1.00 / 0.31 / 3.18 | 3.18 / 16.18 / 15.88 / 6.91 |

**Digital-ready + fading turn time.** Each cell gives seconds per confirmed turn / confirmed turns per minute. A dash means zero confirmed turns.

| Policy and bytes | −6 dB | 0 dB | +6 dB | +15 dB |
|---|---:|---:|---:|---:|
| Robust, 99 B | 30.3 / 1.98 | 26.9 / 2.23 | 26.9 / 2.23 | 26.9 / 2.23 |
| Middle, 99 B | — / 0 | — / 0 | 150.3 / 0.40 | 13.0 / 4.60 |
| Wide, 99 B | — / 0 | — / 0 | 516.3 / 0.12 | 15.1 / 3.99 |
| Adaptive, 99 B | 30.3 / 1.98 | 26.9 / 2.23 | 26.9 / 2.23 | 20.1 / 2.99 |
| Robust, 337 B | 121.5 / 0.49 | 105.7 / 0.57 | 105.7 / 0.57 | 105.7 / 0.57 |
| Middle, 337 B | — / 0 | — / 0 | 212.6 / 0.28 | 20.0 / 2.99 |
| Wide, 337 B | — / 0 | — / 0 | 707.2 / 0.08 | 20.2 / 2.96 |
| Adaptive, 337 B | 121.5 / 0.49 | 105.7 / 0.57 | 105.7 / 0.57 | 33.6 / 1.79 |

The airtime floors on an isolated error-free grant, excluding setup, periodic/closing ID and human delay, are:

| Level | 99 B seconds / turns per minute | 337 B seconds / turns per minute |
|---|---:|---:|
| Robust | 25.944 / 2.31 | 103.776 / 0.58 |
| Middle | 11.280 / 5.32 | 18.196 / 3.30 |
| Wide | 9.304 / 6.45 | 12.762 / 4.70 |

A 99 B turn pads four 32-byte blocks, a snapshot pads 11. On HF250 they take one and four 112-byte blocks with an ACK per block. The 6.328 s feedback dominates the strong-link small turn. A long unbroken 337 B stream cannot be priced at the raw subcarrier bitrate. A field trial must add manual release/response and listen-before-transmit time. Faster or piggybacked feedback is a separate candidate. [All levels, failure counts, seconds per confirmed turn, turns/minute, median and p95](../../tools/sim/quill/p2p/results.csv)

## Evidence, limits and decision

The physical receiver runs at −6, 0, +6 and +15 dB peak SNR in a 2,500 Hz noise reference. Every exact block includes acquisition, FEC and byte equality. Feedback has its own noise, fading, CRC and binding; physical successes and reported margins drive the replay. The digital no-path arm has the two endpoint oscillators and AWGN. Add the G moderate two-tap 1 ms/0.5 Hz path plus Doppler for the digital and cold IC-718 arms at 14 MHz. Each endpoint has its own oscillator and reverse feedback changes sign. The receiver reacquires each sampled physical record. The wide PHY uses its short scheduled onset window; maintaining that schedule on real rigs is unverified.

There are 128 independent draws per stationary physical cell. A second bank keeps 32 independent pairs at ages 0/30/60/120/240/480/900/1,800 s and samples a new fade/noise at each age. Fixed-station replay takes the nearest sampled age for each transmission opportunity and can hold a fade across a group of blocks. It is a coarse correlation stress, not a continuously generated HF path. The resampled sensitivity arm redraws independently for each physical block. Its 128 eight-turn sessions reuse the 128-record bank. The cyclic case changes among −6/0/+6/+15 dB every 75 seconds. The tables count failures in elapsed time. A zero-delivery cell has zero B/s and undefined seconds per confirmed turn. Proposal feedback observations occupy the same 16-byte waveforms as the prior adaptive study with randomized report bytes. The simulated scheduler uses the quantized measured value only after a decoded ACK. No higher-level modem was added to the station or apps.

Charge 3.9 s per station for the final ID and a periodic ID around the continuing ten-minute interval. Across 20 bursts from two operators with one closing ID each, this saves 70.2 s versus 3.9 s every burst. The modeled clean turn floors omit these shared costs; the session table includes them. [H identification policy](../../quill/onair/ONAIR.md) · [47 CFR §97.119](https://www.law.cornell.edu/cfr/text/47/97.119)

At +15 dB with the digital-ready fading pair, fixed middle confirmed 252/256 board turns at 7.60 B/s and 253/256 snapshots at 16.81 B/s. Adaptive confirmed 256 and 255 respectively but spent time earning promotion. Wide alone confirmed only 231 and 234. On the cold changing-SNR trace the 337 B comparison favored fixed robust for delivery (255/256 versus adaptive 248/256). A faster conditional time on successful wide turns can hide many abandoned turns.

**Decision requested.** Keep HF250 as the common setup and recovery candidate. Evaluate fixed wide versus adaptive middle/wide on persistent, bidirectional traces at matched peak power, then measure a shorter explicitly negotiated return opportunity. Before allocating any V1 field, settle the range/bitmap mapping and replay behavior, characterize clock error and PTT, and demonstrate spectral margin through a real radio. Only consider on-air evaluation under a separately authorized profile. SMPL keeps its post-alpha priority.

Reproduce using `study.py` for random-age draws and `study.py --draws 32 --ages` for station histories. Save each CSV with `gzip -n`. Run `turns.py physical.csv.gz histories.csv.gz --out results.csv`, `spectrum.py` and `vectors.py` from the repository root using their paths below. [Study and replay](../../tools/sim/quill/p2p/) · [Executable draft vectors](../../tools/sim/quill/p2p/vectors.py)
