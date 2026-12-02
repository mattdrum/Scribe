# QUILL V

Part of the [[Home|SCRIBE 1.0 draft]]. [[QUILL-HF]] [[Transport]]

## QUILL-V: VHF/UHF variants (merged; same 12 B overhead and airtime conventions)
Here the sensitivities are design targets. The B2 weak-signal assumption of 4.5 dB Eb/N0 for 64-FSK with a GF(64) code is conservative next to the HF results, where binary 16-FSK reached 4.9 dB simulated and the CM limit for 64-FSK at r 1/2 is 1.1 dB.


Status: design targets from a link budget (`vhf_calc.py`), **not simulated or measured**. Sensitivities assume
the stated Eb/N0. Airtimes are one-way, single-shot (UI/broadcast style, no ARQ). They include key-up,
preamble, a 12 B in-band header + CRC-32 per message, and whole LDPC codewords. B1 is the exception: it
uses fountain frames. Rules checked against eCFR Title 47 Part 97 as of 2026-11-30.

### V1. Part 97 rules that bind the VHF/UHF designs (verified text, eCFR current to 2026-11-30)

| Band (data segment) | § 97.305(c) row | § 97.307(f) standard | Symbol-rate limit | Bandwidth limit | Other |
| --- | --- | --- | --- | --- | --- |
| 6 m: 50.1-54.0 MHz (50.0-50.1 CW only) | (4)(i)-(ii) | (f)(2), (f)(5); (f)(8) above 51 MHz | 19.6 kBd (specified codes) | 20 kHz (unspecified codes) | (f)(2): no wider than a comms-quality phone emission of the same modulation type |
| 2 m: 144.1-148.0 MHz (144.0-144.1 CW only, so **no data/Q65 below 144.1**) | (4)(iii) | (f)(2), (5), (8) | 19.6 kBd | 20 kHz | same (f)(2) cap |
| 1.25 m: 219-220 MHz | (4)(iv) | (f)(13) | none stated | 100 kHz | data only; fixed point-to-point message forwarding, 30-day ARRL/AMTS notice (§ 97.303(l)) |
| 1.25 m: 222-225 MHz | (4)(v) | (f)(2), (6), (8) | 56 kBd | 100 kHz | (f)(2) cap |
| 70 cm: 420-450 MHz | (5)(i) | (f)(6), (8) | 56 kBd | 100 kHz | no (f)(2) row; 420-430 MHz barred north of Line A (§ 97.303(m)) |
| 33 cm, 23 cm and up | (5)(ii)+ | (f)(7), (8), (12) | none | none beyond § 97.307(a) "no more than necessary" | |

Notes
* § 97.307(f)(5)/(6) wording: the symbol-rate cap applies to the *specified* codes of § 97.309(a) (Baudot, AMTOR, ASCII).
  *Unspecified* codes, which cover the binary SCRIBE bytecode, are capped by bandwidth (20 kHz or 100 kHz) and by the § 97.309(b) conditions. Those conditions are: not to obscure meaning, a public spec, and keeping records if an FCC Regional Director asks. Every design below meets **both** limits, so the classification question does not matter.
* The 2023 Report & Order (FCC 23-93, WT Docket 16-239, effective 2024-01-08) removed the HF symbol-rate limit and set 2.8 kHz in its place.
  Its FNPRM proposes removing the VHF/UHF baud limits while keeping the 20 kHz and 100 kHz bandwidths. As of the 2026 Unified Agenda (FR 2026-16615) that proposal is **still pending**, and the eCFR text still shows 19.6 kBd and 56 kBd.
* § 97.307(f)(1), the modulation index ≤ 1 rule, applies only to HF phone segments. It does **not** constrain VHF FM data.
* § 97.307(e): spurious emissions 30-225 MHz must be ≥ 60 dB down (≤ 25 µW for ≤ 25 W transmitters).
* § 97.221(b): automatic control of data stations is allowed on 6 m and shorter bands, which covers unattended SCRIBE gateways.
  Sending data through a voice repeater is up to its control operator or trustee (§ 97.205).

Sources: https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D (§§ 97.303, 97.305, 97.307, 97.309, 97.221);
FCC 23-93 https://docs.fcc.gov/public/attachments/FCC-23-93A1.pdf; 88 FR 85127 (2023-12-07);
2026 Unified Agenda https://www.federalregister.gov/documents/2026/08/14/2026-16615/

### V2. Variant A: FM-compatible (stock FM transceiver or repeater)

**A1, through the mic and speaker path (works through voice repeaters).** Single carrier, 1800 Bd, RRC α = 0.25,
centred at 1700 Hz (575-2825 Hz). One pilot per 16 symbols drives an adaptive DFE. Codes are 802.11n LDPC
n = 1944. The modcod ladder is QPSK r1/2, 8PSK r2/3 and 16QAM r3/4, and the sync word picks the modcod.
What limits it:
* **Pre-emphasis and de-emphasis.** TX pre-emphasis (+6 dB/oct, 300-3000 Hz) is followed by the deviation limiter or clipper.
  Energy near 2.5-3 kHz therefore hits the clipper ~13 dB before 600 Hz does (2.2 octaves × 6 dB). Drive level is set so the top band edge stays linear.
  The preamble carries a two-tone probe so the receiver measures the net tilt, because some radios de-emphasize without pre-emphasis.
  16QAM is only offered once the probe shows < 1 dB compression.
* **Audio passband.** The CTCSS high-pass (< 300 Hz) and the 3 kHz splatter low-pass set 575-2825 Hz. A 12.5 kHz channel (±2.5 kHz deviation) gives ~6 dB less audio SNR than 25 kHz (±5 kHz).
* **Repeaters.** Key-up is 0.3-0.6 s (the RX squelch or CTCSS decode plus the TX rise; the tables use 0.5 s, simplex 0.2 s).
  The squelch tail and hang time (0.5-3 s) and the courtesy beep add to turnaround, which hurts ARQ, not one-way airtime.
  A CW ID or voice ID overlay can wipe one codeword, so each burst repeats its last codeword when the ID timer is near.
  The timeout timer (often 3 min) caps a burst at ≤ 60 s. Voting receivers can switch mid-burst. Linked systems (EchoLink, AllStar, IRLP) re-encode audio, so 8PSK r2/3 is the maximum there.
  Mixed-mode DMR, Fusion and D-STAR repeaters destroy the waveform through the vocoder.
* **Sensitivity** is set by the FM threshold, not by Eb/N0. The figures are SINAD-based estimates for a typical HT.
  Through a repeater, the weaker hop dominates.
* Compared with Bell 202 AX.25 (57 B/s typical): 3.7x faster at QPSK r1/2 and up to 11x at 16QAM, using the same radio and cable.

**A2, through the 9600 data port (flat discriminator or modulator; simplex and packet nodes only).** It uses the
G3RUH-compatible 9600 Bd scrambled 2-FSK waveform (±3 kHz, Carson ~15.6 kHz), so existing port alignment carries over.
HDLC/AX.25 is replaced by LDPC r2/3 and the SCRIBE framing. Voice repeaters do not pass it, and it needs a 25 kHz channel.

### V3. Variant B: SSB weak-signal (tropo, meteor/aircraft scatter, EME)

**B1, scatter and good tropo.** OQPSK 2000 Bd (2.4 kHz, the same occupancy as MSK144). 144 ms frames are 16 sync
bits plus LDPC(272,200). Each frame carries a 24-bit header (msg id, K, symbol index), 20 B of payload and a CRC-16.
Payload frames are **fountain-coded** (RaptorQ-style): any K+2 frames from any pings rebuild the message, so
partial pings and out-of-order frames are never wasted. MSK144 repeats one 77-bit message until a ping
lands, so 1000 B needs ~112 messages to be caught in sequence. Its open-path time looks similar (8.1 s vs
7.6 s), but its wall-clock time is far longer. MS wall time depends on the ping rate. The open-path times in the table assume an
estimated 1-3 % useful duty on 2 m random meteors, which makes 1000 B ~5-15 min (estimate). 6 m pings are longer and
denser. Doppler and multipath: pings and aircraft add tens of Hz of offset. The receiver searches ±200 Hz, and each frame
carries its own sync. On tropo with a steady signal ≥ +2 dB SNR in 2500 Hz, B1 runs continuously at 139 B/s.

**B2, deep weak-signal.** Noncoherent 64-FSK (Doppler-tolerant: no carrier phase needed) with GF(64) LDPC
(200,100) symbols, so 75 B per codeword. Long codewords amortize sync better than Q65's (63,13). A 16-symbol Costas
preamble is followed by one pilot every 8 symbols, which tracks drift and EME Doppler after rig-side Doppler correction.
* Tropo, 31.25 Bd (2 kHz): ~10 B/s at -10 dB in 2500 Hz.
* EME, 3.33 Bd. Tone spacing scales with libration spread the way Q65 submodes do: A (3.33 Hz) for 6 m and 2 m,
  B (6.67 Hz) for 70 cm, C (13.3 Hz) for 23 cm, D (26.7 Hz) for 13 cm and up. Wider spacing costs ~1 dB, as in WSJT-X Table 8 trends.
  The keying rate is selectable. Halving it gains ~3 dB, so 1.67 Bd reaches ~-23 dB at 0.55 B/s.
* Against WSJT-X (Table 7 thresholds, 50 % decode, 2500 Hz). FT8 is -21 dB at about 0.7 B/s if each 77-bit message carried
  ~9 B of binary. Q65-60A is -27.6 dB at 0.18 B/s. B2-EME-A gives -20 dB at 1.1 B/s, which is the same energy per bit (Q65 Eb/N0
  is ~4.4 dB, B2's target is 4.5 dB). The gain comes from carrying **arbitrary binary** in long blocks, not from beating Q65 on
  sensitivity. Q65 also benefits from AP decoding and message averaging, which B2 cannot use on unknown data.
  Practical EME payloads are the 48 B template-field messages (~72 s). 1000 B is ~16 min of TX.

### V4. Variant C: native digital, wide channel (local high rate)

* **C1, 12.5 kHz.** The M17 PHY (4FSK 4800 Bd, ±2.4 kHz outer, RRC α = 0.5, ~9 kHz) with M17's packet coding replaced by
  LDPC r2/3 in 1944-bit codewords: 787 B/s vs M17 packet's 562 B/s typical. It runs on existing M17 or SDR hardware with a firmware change.
* **C2, 25 kHz.** 4FSK 9600 Bd, RRC α = 0.2, h = 0.25 (outer ±3.6 kHz). Carson 18.7 kHz, which is under the 20 kHz cap for 6 m and 2 m.
  Symbol rate 9.6 kBd is under 19.6 kBd. It gives 1.77 kB/s.
* **C3, 100 kHz (222-225 MHz and 70 cm only; 219-220 MHz for fixed forwarding links).** 4-GFSK 38.4 kBd (≤ 56 kBd),
  ~75 kHz occupied (≤ 100 kHz). It gives 7 kB/s, so even a 10 kB AVIF photo takes ~1.5 s.

### V5. Per-design table

Channels per allotment: Variant A takes the whole FM voice channel. B is counted per 2.5 kHz SSB passband and
per 100 kHz of weak-signal segment. C is counted per 100 kHz. Sensitivity: dBm assumes the stated noise figure. "dB in 2500 Hz" follows the WSJT convention.

| Design | Occupied BW | Channels per allotment | Net rate (bulk) | Sensitivity (target) | 48 B | 200 B | 500 B | 1000 B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 FM audio, QPSK r1/2 (via repeater) | 2.25 kHz audio in 12.5/25 kHz FM ch. | 1 per FM channel (8 or 4 per 100 kHz) | 212 B/s (1.7 kb/s) | audio SNR >= 8 dB; ~ -119 dBm (~12 dB SINAD) | 1.2 s | 1.8 s | 3.5 s | 5.8 s |
| A1 FM audio, 8PSK r2/3 (via repeater) | 2.25 kHz audio in 12.5/25 kHz FM ch. | 1 per FM channel (8 or 4 per 100 kHz) | 424 B/s (3.4 kb/s) | audio SNR >= 15 dB; ~ -116 dBm (~20 dB SINAD) | 1.0 s | 1.4 s | 2.1 s | 3.3 s |
| A1 FM audio, 16QAM r3/4 (via repeater) | 2.25 kHz audio in 12.5/25 kHz FM ch. | 1 per FM channel (8 or 4 per 100 kHz) | 635 B/s (5.1 kb/s) | audio SNR >= 22 dB; ~ -110 dBm (near full quieting) | 0.91 s | 1.2 s | 1.5 s | 2.3 s |
| A2 FM 9600-port, 2-FSK 9600 Bd r2/3 (simplex) | ~16 kHz (needs 25 kHz ch.) | 4 per 100 kHz | 800 B/s (6.4 kb/s) | -119 dBm (Eb/N0 8 dB + 3 dB radio loss, NF 6 dB) | 0.29 s | 0.50 s | 0.90 s | 1.5 s |
| B1 SSB scatter/tropo, OQPSK 2000 Bd fountain | 2.4 kHz | 1 per 2.5 kHz SSB; 40 per 100 kHz | 139 B/s (1.1 kb/s) | +2 dB in 2500 Hz per frame (Eb/N0 5.5 dB) | 0.72 s | 1.9 s | 4.0 s | 7.6 s |
| B2 SSB weak-signal 64-FSK, tropo 31.25 Bd | 2.0 kHz | 1 per 2.5 kHz; 40 per 100 kHz | 10.4 B/s (83 b/s) | -10.3 dB in 2500 Hz (Eb/N0 4.5 dB) | 7.8 s | 22 s | 51 s | 101 s |
| B2 SSB weak-signal 64-FSK, EME-A 3.33 Bd (6 m/2 m) | 213 Hz | ~10 per 2.5 kHz | 1.1 B/s (9 b/s) | -20.0 dB in 2500 Hz (Eb/N0 4.5 dB) | 72 s | 3.5 min | 8.0 min | 15.8 min |
| B2 SSB weak-signal 64-FSK, EME-C 3.33 Bd x4 spacing (23 cm) | 853 Hz | ~2 per 2.5 kHz | 1.1 B/s (9 b/s) | -19.0 dB in 2500 Hz (Eb/N0 5.5 dB) | 72 s | 3.5 min | 8.0 min | 15.8 min |
| C1 4FSK 4800 Bd r2/3 (M17 PHY, 12.5 kHz) | ~9 kHz | 8 per 100 kHz | 787 B/s (6.3 kb/s) | -123 dBm (Eb/N0 8 dB, NF 5 dB) | 0.29 s | 0.49 s | 0.90 s | 1.5 s |
| C2 4FSK 9600 Bd r3/4 (25 kHz) | ~14-16 kHz (Carson 18.7) | 4 per 100 kHz | 1771 B/s (14.2 kb/s) | -117 dBm (Eb/N0 10 dB, NF 5 dB) | 0.16 s | 0.27 s | 0.37 s | 0.68 s |
| C3 4GFSK 38.4 kBd r3/4 (100 kHz; 1.25 m/70 cm only) | ~75 kHz | 1 per 100 kHz | 7083 B/s (56.7 kb/s) | -112 dBm (Eb/N0 9 dB, NF 5 dB) | <0.1 s | 0.10 s | 0.13 s | 0.20 s |

| Reference mode | BW | Net rate | Threshold (2500 Hz) | 48 B | 200 B | 500 B | 1000 B | basis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FT8 (77-bit msg; ~9 B binary per msg) | 50 Hz | 0.7 B/s | -21 dB | 76 s | 4.8 min | 11.8 min | 23.6 min | WSJT-X Table 7; TX time only, x2 wall time with T/R |
| Q65-30A | 217 Hz | 0.4 B/s | -24.8 dB | 2.5 min | 9.8 min | 23.8 min | 47.6 min | WSJT-X Table 7 |
| Q65-60A (2 m EME) | 108 Hz | 0.2 B/s | -27.6 dB | 5.1 min | 19.6 min | 47.6 min | 95.2 min | WSJT-X Table 7 |
| MSK144 (per 72 ms frame) | 2.4 kHz | 125.0 B/s | n/a (ping-limited) | 0.43 s | 1.7 s | 4.0 s | 8.1 s | WSJT-X Fast modes table; open-path time, each msg must be caught |
| AX.25 1200 AFSK (connected, typical) | FM ch. | 57.0 B/s | ~12 dB SINAD | 3.8 s | 6.5 s | 12 s | 21 s | results.md 5 |
| AX.25 9600 G3RUH (typical) | 25 kHz ch. | 125.0 B/s | — | 1.9 s | 3.1 s | 5.5 s | 9.5 s | results.md 5 |
| M17 packet (4FSK 9600) | 9 kHz | 562.0 B/s | — | 0.59 s | 0.86 s | 1.4 s | 2.3 s | results.md 5, M17 spec |

Fixed overheads are included above: A1 has 0.5 s repeater key-up + 0.1 s preamble (simplex is 0.3 s less);
A2 and C have 20-50 ms key-up + preamble; B2 has a 16-symbol preamble (0.5 s tropo, 4.8 s EME). Reference rows for
FT8 and Q65 give TX time only, assuming ~9 B of binary per 77-bit message. With T/R alternation the wall time is about double.


## Caveats
* **Fast level (§8):** channel evaluated per carrier (flat within each carrier). ISI and inter-carrier interference are not modelled; at the operating Es/N0 (below ~5 dB per symbol) they sit >10 dB below the noise. Frequency, timing and phase noise are ideal; no clipping or amplifier nonlinearity was applied; channel estimation is time-direction only (a 2-D time/frequency estimator might gain ~0.5 dB). VARA comparison uses a chart reading, not a measurement.
* All HF simulations use genie timing and frequency, ideal SNR knowledge for the LLRs, and a 2-path tone-level fading model. No impulsive noise (QRN), adjacent-channel interference, AGC or transmit-chain distortion was modelled.
  Budget +0.5-1 dB for real receivers and confirm on a proper Watterson simulator (e.g. the ITU-R F.1487 profiles in a sample-level model) and on the air.
* The study code is an IRA LDPC, not the exact 5G NR base graphs. Expect performance within ~0.3 dB of these results.
* H4 and the VHF numbers are models only. Reference-mode thresholds are as published; their binary payload rates are estimates.
* Statistical resolution: 200 messages per point, so about ±0.1-0.2 dB on the 10 % crossing.

## Open questions
0. Fast level: can a constant-envelope coherent waveform (GMSK/CPM with pilots) recover F3's sensitivity without the 7 dB PAPR? And how much SNR does real frequency acquisition cost F3?
1. Should H2 r 1/3 be the only default? Or should the first transmission go at r 1/2, with incremental-redundancy parity sent only when a weak station NACKs or a scheduled repeat is due?
2. What is the actual ID policy? An ASCII callsign field plus the 10 min cap, or also a CW ID? An ARRL/FCC reading on whether an in-block ASCII callsign satisfies §97.119(b)(3) would help.
3. Which sub-bands, and what sub-channel slot plan? Coordinate with the existing JS8, FT8 and Winlink allocations.
4. Should a wider-spacing submode (12.5 Hz, 200 Hz wide) be reserved for high-latitude and flutter paths?
5. How should acknowledgements work for directed messages? Perhaps a short FT8-style ACK in the same slot plan.
6. The decoder needs ~20-60 belief-propagation iterations on a 6-25 kbit codeword: trivial on a PC, worth checking on a Raspberry Pi Zero class device.
