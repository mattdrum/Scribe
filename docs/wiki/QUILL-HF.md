# QUILL HF

Part of the [[Home|SCRIBE 1.0 draft]]. [[QUILL-V]] [[Transport]] [[Security]]

**Status: design and feasibility. Not a waveform you can put on the air, and not a conformance test.** Nothing in this part has been built into a modem or measured on the air. SCRIBE does not depend on QUILL. A transmission of SCRIBE MAY use any other digital mode that can carry the bytes.

Where this part says "recommended", that is the target the study would build next. The MER figures are outputs of `quill/sim.py`, `quill/sim_fast.py` and `quill/vhf_calc.py`. They are not minimum requirements for an implementation. The study codec is an IRA LDPC, not the exact 5G NR base graphs named as the design choice.

The code lives in `quill/`, not in a path outside this repository.

> **Design and feasibility study. Nothing here has been built into a modem or tested on the air.** QUILL = Quiet Universal Instruction Link Layer, the companion mode of the SCRIBE format (see `../README.md`).

# SCRIBE radio modes: QUILL-HF (robust and fast levels) and QUILL-V

Naming: **SCRIBE** is the message format (formerly VR1). **QUILL-HF** is the HF mode (levels R = robust r 1/3, M = r 1/2, F = fast); **QUILL-V** is the VHF/UHF family (below).

A feasibility and design study of a dedicated HF single-block mode and VHF/UHF variants.

This is a feasibility and design study. Nothing here has been tested on the air. Code is in `quill/`:
* `capacity.py`: constrained-capacity limits.
* `ldpc.py` and `sim.py`: LDPC codec and message-error simulation.
* `hf_calc.py`: tables and plots.
* `vhf_calc.py`: the VHF/UHF numbers.
* `sim_fast.py`, `refine.py`, `papr.py`: the fast-level simulation, crossing refinement and PAPR estimate.

Re-run with `python3 -m venv .venv && . .venv/bin/activate && pip install numpy scipy matplotlib numba`,
then `python capacity.py; for i in $(seq 0 14); do python sim.py 200 $i; done; for n in F1 F2 F3; do for c in awgn 0.5Hz 1Hz 2.5Hz; do python sim_fast.py $n $c 150; python refine.py $n $c 150; done; done; python hf_calc.py; python vhf_calc.py` (set `OMP_NUM_THREADS=1` and run jobs in parallel; the fast sims take ~15 min on 8 cores).

## 0. Summary

**Recommended robust level (QUILL-HF-R/M): H2. 16-GFSK at 6.25 Bd, 100 Hz wide, 16 sub-channels on a 156.25 Hz grid inside one 2.7 kHz SSB channel. Each SCRIBE message (48 B to ~1 KB) goes out as one LDPC codeword with a full-block interleaver.**
* **Robust rate (r = 1/3):** 7.6 b/s net. 10 % message error at **-20.2 dB SNR in 2500 Hz on AWGN**, or -18.6 dB on a 2-path Rayleigh channel (1 Hz Doppler spread, 2 ms delay). Both figures are simulated with genie sync; budget ~0.5 dB more for real sync.
  That is about 1 dB less energy per bit than FT8's published -21 dB threshold. 48 B takes 1.1 min, 200 B 3.7 min, 500 B 9.0 min.
* **Fast rate (r = 1/2):** 11.5 b/s. -18.9 dB on AWGN. 48 B takes 43 s, 200 B 2.5 min, 1000 B 11.8 min.
* **FAST level (QUILL-HF-F), ~1 KB/min:** **F3, 4 carriers × 80 Bd coherent QPSK with pilots, 400 Hz, r 1/4**: 140 b/s, 1000 B in 60 s, 200 B in 14 s, 48 B in 5 s. 10 % message error at **-10.3 dB (AWGN) and -8.2 to -8.8 dB (2-path fading)**, simulated. About 10 dB less sensitive than H2. See §8. Caveat: it needs linear transmission (PAPR ~7 dB) and precise frequency lock.
* **Weaker stations:** they can combine repeats. Two copies give about -23 dB; incremental redundancy (sending new parity, r → 1/4 → 1/5) does slightly better.
  Every repeat refers to the same message ID, so the receiver still gets the whole message or nothing.
* **Alternates:**
  * H3 (32-GFSK, 250 Hz, 8 sub-channels): 2.2 B/s, -17.4 dB.
  * H5 (coherent BPSK with pilots, 40 Hz): -23.5 dB on AWGN, but fragile once Doppler spread exceeds about 1 Hz and needs ±0.1 Hz frequency tracking.
  * H4 (64-FSK with a GF(64) code, 600 Hz, 4 sub-channels): 3.2 B/s, -17.5 dB. Model only, not simulated.
  * Upgrade path for H2: a non-binary GF(16) code, or iterative demapping, is worth about +1.4 dB (the CM vs BICM limits in §2).
* **Answers to the owner's questions:**
  * *Data cap?* Yes, but set it by airtime: **≤ 10 min per transmission**. That covers the §97.119 10-minute ID rule (the callsign inside the block is only decoded at the end), transmitter heat, and fair use of a shared sub-channel.
    The hard byte cap is the code's maximum: 5G NR LDPC base graph 1 takes up to 8448 bits = 1056 B, so **1044 B payload** after the 12 B overhead. Within 10 minutes that means ~512 B at r 1/3 and ~840 B at r 1/2, or the full 1 KB on H3.
  * *Version identifier?* Yes, at two levels. A 2-bit PHY/FEC version is signalled through the choice of sync arrays, so even an old receiver can tell "not for me". A 1-byte format version sits in the 8 B message header, the same convention as the VHF section.

## 1. Conventions (shared by HF and VHF/UHF)
* **Per-message overhead: 12 B.** An 8 B header (format version, type, length, packed callsign/ID, message ID) plus a CRC-32 over the payload. The FEC adds its own syndrome check.
* **Sensitivity:**
  * HF and VHF weak-signal modes: SNR in a 2500 Hz reference bandwidth at **10 % message error**. Here SNR2500 = Eb/N0 + 10·log10(Rb/2500), where Rb is the net user bit rate and all sync and pilot energy counts as signal.
  * HF numbers are simulated with genie timing and frequency. Add ~0.5 dB for real acquisition.
  * VHF numbers are design targets, not simulated. FM and native-digital VHF modes are quoted in dBm at the stated noise figure.
* **Airtime:** one-way, single-shot, no ARQ. HF: a 1 s ramp, then (payload + 12 B)·8 / Rb. Shortening gives any length in byte steps, so the 64/256/1024 B tiers become labels with no padding cost.

## 2. Link budget
* Wideband Shannon limit: Eb/N0 ≥ ln 2 = -1.59 dB, which means SNR2500,min = 10·log10(Rb·ln2/2500). At 7.6 b/s that is **-26.7 dB**. With a 100 Hz bandwidth constraint it is still -26.6 dB.
* Constrained limits come from `capacity.py` (Monte Carlo mutual information). CM is the coded-modulation limit, reachable with a non-binary code or iterative demapping. BICM is the limit for a binary code fed with bit LLRs. The table gives the minimum Eb/N0 in dB, excluding sync. "Rayleigh" means ideally interleaved fast fading.

| Modulation | r=1/3 AWGN (CM / BICM) | r=1/3 Rayleigh | r=1/2 AWGN | r=1/2 Rayleigh |
| --- | --- | --- | --- | --- |
| noncoherent 8-FSK | 3.1 / 4.1 | 4.3 / 5.3 | 2.9 / 3.8 | 5.0 / 5.8 |
| noncoherent 16-FSK | 2.3 / 3.7 | 3.5 / 4.8 | 2.1 / 3.3 | 4.1 / 5.2 |
| noncoherent 32-FSK | 1.8 / 3.5 | 2.9 / 4.5 | 1.5 / 3.0 | 3.6 / 5.1 |
| noncoherent 64-FSK | 1.3 / 3.4 | 2.5 / 4.3 | 1.1 / 2.8 | 3.1 / 4.8 |
| coherent BPSK (ideal CSI) | -0.5 | 0.5 | 0.2 | 1.8 |
| coherent BPSK r=1/4 | AWGN -0.8 | Rayleigh -0.0 | | |

* Noncoherent MFSK pays 2-4 dB against coherent BPSK, but it needs no phase reference, tolerates drift, and works on bad Doppler paths. That is why FT8, JS8, Olivia and Q65 all use it.
  With a binary code, larger M loses more to BICM: 1.4 dB for 16-FSK at r 1/3 and 2.3 dB for 64-FSK.
* For H2 r 1/3 on AWGN: BICM limit 3.7 dB + sync 0.38 dB = 4.1 dB. The simulation reaches 4.9 dB, about 0.8 dB from the limit at K = 2048 bits. In SNR terms: Shannon -26.7 dB, 16-FSK CM -22.5 dB, BICM -21.1 dB, simulated -20.2 dB.
* **Fading margin (Watterson-like 2-path, simulated):**
  * Long block at r 1/3: 1.4-1.7 dB. One codeword spans minutes and the interleaver spreads it over the whole block, giving massive time diversity.
  * r 1/2: 2.9-3.0 dB (H1, H3).
  * Short block (K = 512): +0.5 dB more.
  * Coherent BPSK: 2.7 dB at 1 Hz and 5.2 dB at 2.5 Hz Doppler spread.
* **Drift and Doppler.** With 6.25 Hz tone spacing, H2 lost nothing between 0.5, 1 and 2.5 Hz spread (-18.5 to -18.6 dB). The simulation includes inter-carrier interference from fading within a symbol. Expect degradation above ~3 Hz spread (spread over 0.5× the tone spacing), as on auroral or flutter paths. For those, use a 2× spacing submode as Q65 does: 200 Hz wide, 8 sub-channels.
  Absolute frequency error is searched for. Drift is tracked at each Costas block (every 13.4 s); keep it under ±0.6 Hz per block, roughly ≤ 3 Hz/min.

## 3. FEC for single blocks of 50-1000 B
* **Choice: 5G NR LDPC (3GPP TS 38.212).** Base graph 2 covers K ≤ 3840 bits (480 B) at rates down to 1/5. Base graph 1 covers K ≤ 8448 bits (1056 B) at rates down to 1/3.
  Lifting sizes plus shortening and puncturing give any K with one decoder family. The circular-buffer redundancy versions give **incremental redundancy for free**, and open implementations exist (OpenAirInterface, srsRAN, AFF3CT, Sionna).
  The study codec (`ldpc.py`) is an IRA code with DVB-S2-style degree profiles and an accumulator, which is structurally similar. It is 0.76 dB from the BPSK limit at r 1/2 and K = 2048, which is representative.
* **Other options:**
  * The FT8 (174,91) family: 91 bits is too small. A 1 KB message would need ~90 codewords, so whole-message semantics are lost and the gain of a long code is forfeited.
  * Polar codes (5G control channel, K ≤ 1024 bits with SCL decoding): very good at K ≤ 512 bits (the 48 B message plus overhead is 480 bits), weaker at long K. A possible later option for the 64 B tier.
  * Turbo codes (LTE, K ≤ 6144 bits): comparable performance, but serial decoding and an error floor. LDPC is preferred.
* **CRC:** keep SCRIBE's CRC-32. A false accept is about 2^-32 per failed decode, compared with FT8's CRC-14.
* **Long-block gain (simulated, 16-FSK r 1/3):**
  * K 512 → 2048: +0.2 dB on AWGN, +0.5 dB in fading.
  * K 2048 → 8192: ~0 dB. With a binary code the BICM loss dominates.
  * Against FT8-sized blocks, the main win is time diversity and no per-frame sync and addressing, not raw AWGN coding gain.
* **Repeats while keeping whole-message semantics:**
  1. *Chase combining.* The receiver stores soft values (LLRs) keyed by (callsign, message ID, version) and adds repeats: about +3 dB per doubling.
  2. *Incremental redundancy.* A repeat carries new parity (redundancy version 1, 2, 3), taking r from 1/3 toward 1/5. It is somewhat better than Chase.
  3. *Fountain/Raptor (RFC 6330).* Packet-level and ideal for the VHF meteor-scatter variant (B1). On HF, incremental redundancy on one codeword has no per-packet overhead, so it is preferred.
* **Interleaving:** a full-block pseudo-random bit interleaver. Adjacent coded bits sit minutes apart, so a fade costs scattered soft erasures that the code absorbs. This is how the simulation got its small fading margins.

## 4. HF candidate designs
"Sub-channels" counts slots in a 2500 Hz usable passband (200-2700 Hz of a 2.7 kHz filter). Sensitivity is for K = 2048 bits (256 B). The 48 B tier is ~0.2 dB worse on AWGN and ~0.5 dB worse in fading.

| Design | Occupied BW | Slot | Sub-channels per 2.7 kHz SSB | Symbol rate | Net rate | Eb/N0 @10% MER (AWGN) | SNR2500 @10% MER AWGN | 2-path Rayleigh 1 Hz/2 ms | 48 B | 200 B | 500 B | 1000 B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 8-GFSK 6.25 Bd r1/2 (JS8-width) | 50 Hz | 62.5 Hz | 40 | 6.25 Bd | 8.59 b/s (1.07 B/s) | 4.9 dB | -19.8 dB (sim) | -16.9 dB (sim) | 57 s | 3.3 min | 8.0 min | 15.7 min |
| H2 16-GFSK 6.25 Bd r1/3 (recommended, robust) | 100 Hz | 156.25 Hz | 16 | 6.25 Bd | 7.64 b/s (0.95 B/s) | 4.9 dB | -20.2 dB (sim) | -18.6 dB (sim) | 1.1 min | 3.7 min | 9.0 min | 17.7 min |
| H2 16-GFSK 6.25 Bd r1/2 (recommended, fast) | 100 Hz | 156.25 Hz | 16 | 6.25 Bd | 11.46 b/s (1.43 B/s) | 4.5 dB | -18.9 dB (sim) | -16.4 dB (model) | 43 s | 2.5 min | 6.0 min | 11.8 min |
| H3 32-GFSK 7.8125 Bd r1/2 | 250 Hz | 312.5 Hz | 8 | 7.8125 Bd | 17.90 b/s (2.24 B/s) | 4.1 dB | -17.4 dB (sim) | -14.4 dB (sim) | 28 s | 1.6 min | 3.8 min | 7.6 min |
| H4 64-FSK 9.375 Bd GF(64) LDPC r1/2 | 600 Hz | 625 Hz | 4 | 9.375 Bd | 25.78 b/s (3.22 B/s) | 2.4 dB | -17.5 dB (model) | -14.9 dB (model) | 20 s | 1.1 min | 2.7 min | 5.3 min |
| H5 coherent BPSK 31.25 Bd r1/4, 20 % pilots | 40 Hz | 62.5 Hz | 40 | 31.25 Bd | 6.25 b/s (0.78 B/s) | 2.5 dB | -23.5 dB (sim) | -20.8 dB (sim) | 1.3 min | 4.5 min | 10.9 min | 21.6 min |

Sensitivity is for a K = 2048-bit block (256 B tier) with genie sync; add ~0.5 dB for real sync/tracking. Airtime = 1 s ramp + (payload + 12 B) x 8 / net rate (LDPC shortening, so no tier padding).

| Reference mode | BW | Threshold (2500 Hz) | Implied Eb/N0 (wall-clock rate) | Net binary rate (est.) | 48 B | 200 B | 500 B | 1000 B | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FT8 | 50 Hz | -21 dB | 6.2 dB | 0.60 B/s | 1.5 min | 5.8 min | 14.0 min | 28.0 min | https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html (Table 7) |
| JS8 Normal (claimed -24) | 50 Hz | -24 dB | 1.9 dB | 0.80 B/s | 1.0 min | 4.2 min | 10.5 min | 21.0 min | https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html |
| JS8 Fast | 80 Hz | -20 dB | 4.2 dB | 1.20 B/s | 40 s | 2.8 min | 7.0 min | 14.0 min | JS8Call guide |
| JS8 40 (Turbo) | 160 Hz | -18 dB | 3.9 dB | 2.00 B/s | 24 s | 1.7 min | 4.2 min | 8.4 min | JS8Call guide |
| Q65-60A | 108 Hz | -27.6 dB | 5.6 dB | 0.15 B/s | 6.0 min | 23.0 min | 56.0 min | 1.9 h | WSJT-X Table 7 |
| Q65-30A | 217 Hz | -24.8 dB | 5.4 dB | 0.30 B/s | 3.0 min | 11.5 min | 28.0 min | 56.0 min | WSJT-X Table 7 |
| Olivia 8/250 | 250 Hz | -14 dB | 10.5 dB | 1.10 B/s | 44 s | 3.0 min | 7.6 min | 15.2 min | https://www.w1hkj.org/modes/olivia.htm (base64 payload, 1.46 char/s) |
| Olivia 32/1000 | 1000 Hz | -12 dB | 9.4 dB | 2.29 B/s | 21 s | 1.5 min | 3.6 min | 7.3 min | w1hkj Olivia table (24 wpm, base64) |
| VARA HF 500 (ARQ; N5TW chart: ~1.0-1.4 KB/min still at -5 dB, chart ends there) | 500 Hz | -5 dB | <= 3.4 dB (chart floor, ARQ) | 20.00 B/s | 2 s | 10 s | 25 s | 50 s | [wlsim] p.12 chart; sigidwiki VARA_HF; +12 s connect |

Notes on the reference rows:
* JS8 uses the FT8 waveform, so its claimed -24 dB implies 1.9 dB Eb/N0. That is implausible next to WSJT-X's -21 dB for the same waveform; use about -21 dB for a fair comparison.
* Reference airtimes assume ~9-12 B of binary payload per 77/87-bit frame, or base64 for Olivia, and count wall-clock time including the T/R gaps.
* VARA HF 500 is an ARQ mode and needs a return link and a connection. The N5TW Winlink simulator chart (p. 12, WGN/MPG/MPP) shows it still moving roughly 1.0-1.4 KB/min at -5 dB, which is where that chart ends. Its true floor is lower but not published there; the reference noise bandwidth is not stated. Its lowest speed level is 18 b/s (sigidwiki).

URLs:
* WSJT-X guide (Tables 7-9): https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html
* JS8Call guide: https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html
* Olivia: https://www.w1hkj.org/modes/olivia.htm
* VARA: https://www.sigidwiki.com/wiki/VARA_HF and the Winlink/N5TW simulator comparison (https://winlink.org/sites/default/files/a_winlink_digital_mode_performance_comparison_based_on_the_ionis_sim_hf_vhf_channel_simulator_-_july_5_2020_0.pdf)
* 5G NR LDPC: 3GPP TS 38.212 §5.3.2
* RaptorQ: https://www.rfc-editor.org/rfc/rfc6330

![sensitivity vs airtime (robust and fast levels)](https://raw.githubusercontent.com/mattdrum/Scribe/main/quill/plot_sensitivity_vs_airtime.png)

## 5. Simulation (`sim.py`, 200 messages per point; the K = 8192 run used 66)
**Model:**
* Noncoherent energy detection with ideal bit LLRs, a full-block bit interleaver and the IRA-LDPC decoder (layered belief propagation, up to 60 iterations).
* 2-path Rayleigh: equal-power paths with Gaussian Doppler spectra, applied per tone with the frequency-dependent phase of the 2nd path. Fading is sampled 8× per symbol, so leakage into neighbouring tones is included.
* BPSK uses pilot-smoothed channel estimates (one pilot every 5 symbols).
* Timing and frequency are genie; sync and pilot energy is still charged to the SNR.

| Case | SNR2500 at 10 % MER | Eb/N0 (net) |
| --- | --- | --- |
| H1 8FSK r1/2 K2048 2-path 1Hz/2ms | -16.9 dB | 7.7 dB |
| H1 8FSK r1/2 K2048 AWGN | -19.8 dB | 4.9 dB |
| H2 16FSK r1/2 K2048 AWGN | -18.9 dB | 4.5 dB |
| H2 16FSK r1/3 K2048 2-path 0.5Hz/1ms | -18.5 dB | 6.6 dB |
| H2 16FSK r1/3 K2048 2-path 1Hz/2ms | -18.6 dB | 6.5 dB |
| H2 16FSK r1/3 K2048 2-path 2.5Hz/2ms | -18.5 dB | 6.7 dB |
| H2 16FSK r1/3 K2048 AWGN | -20.2 dB | 4.9 dB |
| H2 16FSK r1/3 K512 2-path 1Hz/2ms | -18.1 dB | 7.1 dB |
| H2 16FSK r1/3 K512 AWGN | -20.0 dB | 5.2 dB |
| H2 16FSK r1/3 K8192 AWGN | -20.2 dB | 4.9 dB |
| H3 32FSK r1/2 K2048 2-path 1Hz/2ms | -14.4 dB | 7.0 dB |
| H3 32FSK r1/2 K2048 AWGN | -17.4 dB | 4.1 dB |
| H5 BPSK r1/4 K2048 2-path 1Hz/2ms | -20.8 dB | 5.3 dB |
| H5 BPSK r1/4 K2048 2-path 2.5Hz/2ms | -18.3 dB | 7.7 dB |
| H5 BPSK r1/4 K2048 AWGN | -23.5 dB | 2.5 dB |

![simulated MER](https://raw.githubusercontent.com/mattdrum/Scribe/main/quill/plot_sim_mer.png)

**What the simulations show:**
1. **H2 meets the -20 dB goal on AWGN** with genie sync. Expect -19.7 dB in practice, and about -18 dB on a Poor-path Watterson channel.
2. **The low-rate code pays off in fading.** On AWGN, H2 r 1/3 and H1 (8-FSK r 1/2) have the same Eb/N0, but in fading H2 is 1.7 dB better while only 11 % slower.
3. **Coherent BPSK wins by 3.3 dB on a quiet channel, and the margin melts with Doppler.** It is +2.2 dB at 1 Hz and roughly break-even at 2.5 Hz, where H2 also carries 22 % more bits per second. Real frequency error and phase noise would hurt it further.
4. **Waterfalls are steep** (0.5 dB from 90 % to 1 % message error). A station either copies the whole message or nothing, so a combined repeat (+3 dB) is the right recovery mechanism.

## 6. Practical design
**Sync and preamble for long one-shot blocks**
* 7×7 Costas arrays (as in FT8) are placed at the start and then every 77 symbols (13.4 s), so sync costs 1/12 of the energy.
* Detection integrates the Costas energy as it arrives. Early blocks give an early "message in progress" indication, and the full set gives a solid frame and frequency lock plus drift tracking.
* The choice among four Costas variants carries 2 bits per block. Over 8 blocks that gives a 16-bit mode word: 2-bit PHY version, 2-bit rate, 7-bit length in 16 B units (up to 1056 B) and a 5-bit check, repeated cyclically. The receiver therefore knows K and the rate before it decodes, and no separate header codeword is needed.

**UTC slots or asynchronous**
* Start transmissions on 15 s UTC boundaries. Searching is cheaper, it matches FT8/JS8 habits, and the clock needs only ±1 s.
* Durations are variable and end when the block ends. Use listen-before-talk on the chosen sub-channel and recommend random slot selection among the 16.
* Asynchronous starts are possible because sync is self-contained, at extra CPU cost.

**Rig frequency accuracy**
* Slots are 156 Hz with ±28 Hz guard. The transmitter should sit within ±10 Hz of the slot centre; the receiver searches ±60 Hz.
* A TCXO rig (±0.5 ppm) is ±14 Hz at 28 MHz: fine. A non-TCXO rig (±5 ppm, so ±140 Hz at 28 MHz) needs calibration, for example against WWV, as WSJT-X already supports.
* Drift during a 10 min transmission must stay ≤ ~3 Hz/min. H5 (coherent) additionally needs residual frequency error below ~0.1 Hz after tracking.

**Part 97 on HF** (eCFR current to 2026-11-30)
* §97.307(f)(3): authorized bandwidth for data is 2.8 kHz, and the HF symbol-rate limit is gone (FCC 23-93, 88 FR 85127, effective 2024-01-08).
  All candidates are 40-600 Hz wide. Even all 16 H2 sub-channels from one station would fit, but one sub-channel per station is the etiquette.
* §97.305(c) data segments: 160 m all; 80 m 3.500-3.600; 40 m 7.000-7.125; 30 m all; 20 m 14.00-14.15; 17 m 18.068-18.110; 15 m 21.0-21.2; 12 m 24.89-24.93; 10 m 28.0-28.3. 60 m: the five channels, data allowed, 2.8 kHz (§97.307(f)(14)).
  Novice and Technician licensees are CW-only on 80/40/15 m (f)(9). Pick quiet sub-bands near the existing digital watering holes.
* §97.309(a)(4) and (b): binary SCRIBE counts as an "unspecified digital code". That is allowed on HF data segments if it is not used to obscure meaning, so **publish the full PHY, FEC and SCRIBE specs and reference code**. Also keep the ability to log decoded content.
* §97.119: ID at the end of each communication and at least every 10 minutes. ID must use CW, phone, or a *specified* digital code. Safest practice:
  * Put the callsign in the header in 7-bit ASCII/IA5 rather than a packed hash.
  * Keep each transmission ≤ 10 min (this is part of the data-cap answer).
  * Optionally append a 20 wpm CW ID for automated stations.
* §97.221(c): automatically controlled stations responding to interrogation outside the ACDS sub-bands are limited to **≤ 500 Hz**. H1, H2, H3 and H5 qualify; H4 (600 Hz) does not.

**Duty cycle and heat**
* GFSK has a constant envelope and keys 100 % of the time during a transmission, so a 9 min block is a 9 min key-down.
* Most 100 W rigs are rated for continuous digital duty only at reduced power. Recommend ≤ 50 % of rated power for transmissions over ~3 min, plus a fan, and enforce the 10 min transmission cap.
* At -20 dB thresholds, 25-50 W is normally plenty.

## 7. Recommendation and alternates
| Role | Design | Why |
| --- | --- | --- |
| **Primary** | **H2 16-GFSK 6.25 Bd, 100 Hz, 16 sub-channels; r 1/3 (7.6 b/s, -20.2 dB) and r 1/2 (11.5 b/s, -18.9 dB)** | Meets -20 dB; small fading loss; tolerant of Doppler spread up to ≥ 2.5 Hz; 16 sub-channels per SSB channel; ≤ 500 Hz, so it qualifies for automatic control |
| **Fast level (1 KB/min)** | **F3 4-carrier coherent QPSK, 400 Hz, r 1/4 (140 b/s, -10.3 dB AWGN / -8.5 dB faded)** | Meets 1 KB/min in ≤ 500 Hz; selected by its own sync pattern; needs a linear rig |
| Fast fallback (constant envelope) | F1 4-FSK 110 Bd, r 0.68 (137 b/s, -6.6 dB / -2.3 dB) | No PAPR penalty; 3.7-6 dB less sensitive |
| Mid-rate alternate | H3 32-GFSK, 250 Hz, 8 sub-channels (17.9 b/s, -17.4 dB) | 1 KB in 7.6 min, inside the 10 min cap |
| Quiet-path alternate | H5 coherent BPSK, 40 Hz, up to 40 sub-channels (6.25 b/s, -23.5 dB AWGN) | Best sensitivity on stable paths; needs a good oscillator; degrades fast with Doppler |
| Later upgrade | H2 with a non-binary GF(16) LDPC or iterative demapping | About +1.4 dB (CM vs BICM) with the same waveform; same airtime |
| Compatibility option | H1 8-GFSK, 50 Hz (JS8 width) | Fits existing JS8/FT8 habits and filters; 1.7 dB worse than H2 in fading |

## 8. QUILL-HF FAST level: ~1 KB per minute inside 500 Hz
**Target:** 1000 B payload + 12 B overhead = 8096 bits in about 60 s, so ~137 b/s net. Occupied bandwidth ≤ 500 Hz, which keeps the §97.221(c) automatic-station exemption available. Same single-block 1024 B LDPC (K = 8096), same conventions as §1. SNR is in 2500 Hz at 10 % message error.

**Why noncoherent FSK cannot do it efficiently.** Orthogonal M-FSK needs M·Rs of bandwidth, so the raw rate in 500 Hz is 500·log2(M)/M b/s. That is 250 b/s for 4-FSK, 187 for 8-FSK and 125 for 16-FSK. Net 137 b/s therefore forces a code rate near 0.68 with 4-FSK, and 0.9 with 8-FSK (not worth considering). Coherent QPSK uses the bandwidth about 4× better, so it can run a strong r ≈ 1/4 code.

**Candidates** (all simulated; AWGN and the 2-path Rayleigh channel at 0.5/1/2.5 Hz Doppler spread, 2 ms delay):
* **F1: 4-FSK, 110 Bd, 440 Hz, r 0.68.** Constant envelope, 1 s ramp, same Costas sync as the robust level.
* **F2: 8 carriers × 40 Bd QPSK, 50 Hz spacing (400 Hz), 1 pilot in 5, r 0.275.**
* **F3: 4 carriers × 80 Bd QPSK, 100 Hz spacing (400 Hz), 1 pilot in 8, r 0.25.**
* F2 and F3 use RRC α = 0.25 and a 2 s preamble: about 1 s of sync plus about 1 s of header (version, length, CRC-8 as a repetition-coded block).
* Coherent receiver: per-carrier Wiener channel estimate from the pilots, **designed for 2 Hz Doppler spread whatever the real spread is** (deliberate mismatch, so no result is tuned to its channel). The LLRs are scaled by the estimator's own error variance. A full-block interleaver spans all carriers and the whole minute.

| Design | BW | Sub-ch. per 2.7 kHz | Net rate | Eb/N0 AWGN | SNR2500 @10% MER: AWGN | 0.5 Hz | 1 Hz | 2.5 Hz | 48 B | 200 B | 500 B | 1000 B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F1 noncoherent 4-FSK 110 Bd, r0.68 | 440 Hz | 5 | 137 b/s (17.1 B/s) | 6.0 dB | -6.6 dB | -2.0 dB | -2.3 dB | -2.5 dB | 5 s | 13 s | 31 s | 1.0 min |
| F2 8-carrier coherent QPSK 40 Bd/car, pilots 1/5, r0.275 | 400 Hz | 5 | 141 b/s (17.6 B/s) | 2.8 dB | -9.7 dB | -8.0 dB | -8.1 dB | -7.4 dB | 5 s | 14 s | 31 s | 59 s |
| F3 4-carrier coherent QPSK 80 Bd/car, pilots 1/8, r0.25 | 400 Hz | 5 | 140 b/s (17.5 B/s) | 2.3 dB | -10.3 dB | -8.6 dB | -8.8 dB | -8.2 dB | 5 s | 14 s | 31 s | 60 s |

Pilot symbols have the same power as data, so their energy is charged to the SNR. The 2 s preamble adds airtime but not data energy. For the 48-500 B rows the same code rate is assumed, so airtime scales with length; real short blocks lose ~0.5 dB more (as in the K = 512 vs 2048 comparison of §3).

![fast MER](https://raw.githubusercontent.com/mattdrum/Scribe/main/quill/plot_fast_mer.png)
![frontier](https://raw.githubusercontent.com/mattdrum/Scribe/main/quill/plot_frontier.png)

**Results**
* **1 KB/min is achievable.** F3 reaches 10 % message error at **-10.3 dB on AWGN and -8.2 to -8.8 dB through the Watterson-like 2-path channel**, at 140 b/s: 1000 B in 60 s, 200 B in 14 s and 48 B in 5 s.
  Budget ~0.5-1 dB for real sync and frequency tracking, so plan on about **-8 dB (fading) to -9.5 dB (clean)**.
* **Distance to the limits:** Shannon at 140 b/s is -14.2 dB, so F3 is 3.9 dB away on AWGN and 5.4 dB away in fading. The robust level H2 is 6.5 dB from Shannon, so F3 is a tighter design, because coherent QPSK spends its energy better.
* **Cost against H2:** about 10 dB of sensitivity (-20.2 → -10.3) for 18× the rate. That is 2.7 dB less than plain Shannon scaling (12.6 dB) would cost would suggest, thanks to the coherent modulation. Rule of thumb for the whole family: ~3 dB per halving of rate (not simulated between the two end points). 1 KB in 2 min would sit near -13 dB and 1 KB in 4 min near -16 dB.
* **F3 beats F2** by 0.6 dB on AWGN and 0.6-0.8 dB with fading, so the extra carriers only add pilot overhead (20 % vs 12.5 %) and PAPR. More than 4 carriers is not worthwhile. Statistics: 150 messages per point (300 for F1), refined at 0.1 dB steps near 10 %, so each crossing is good to about ±0.15 dB. Differences between the 0.5/1/2.5 Hz rows are of that order, so the data show no clear Doppler trend across 0.5-2.5 Hz for the coherent designs.
* **F1 is 3.7 dB worse than F3 on AWGN and 6 dB worse in fading** (-6.6 dB clean, -2.0 to -2.5 dB faded). Noncoherent detection at r 0.68 has little coding gain and loses its time diversity.
* **VARA HF 500:** the N5TW chart shows ~1.0-1.4 KB/min at -5 dB, so it meets the same 1 KB/min goal at about -5 dB. F3 needs about 3.5-4 dB less SNR for the same rate (one-way, no ARQ, no connect), while VARA needs a return path and ~12 s to connect. Below -5 dB the chart says nothing about VARA.

**Practical issues specific to the fast level**
* **Peak power.** Multicarrier QPSK is not constant-envelope. Simulated PAPR (99.9 %) is **6.9 dB for F3 and 7.9 dB for F2** (`papr.py`); F1 and H2 have 0 dB. On a rig limited by PEP, F3's average power is therefore ~7 dB lower unless the signal is clipped and filtered (typically ~5 dB left, with ~0.5-1 dB of distortion loss).
  At **equal PEP**, F3's -8.8 dB (faded, 1 Hz) becomes about -1.9 dB unclipped or -3.8 dB clipped, against F1's -2.3 dB: **the two are roughly level, with F3 up to ~1.5 dB ahead if clipped**, not 6 dB ahead. At equal *average* power F3 wins by 6 dB. Linear amplifiers and a clean audio chain are required for F2/F3; F1 tolerates a saturated amplifier.
* **Frequency.** Coherent detection needs the preamble to bring residual carrier error under ~0.2 Hz and the oscillator to drift under ~0.1 Hz/s; the pilots then track phase. The simulations assume genie frequency, so the real penalty is unmeasured. This is the largest open risk for F2/F3.
* **Sync-pattern selection.** The receiver correlates in parallel against the robust-level Costas pattern (6.25 Bd, 16-GFSK) and the fast-level pattern (two 7×7 Costas arrays at 50 Bd on the fast band's tones, 1 s). Each pattern identifies its level directly. The fast preamble's per-symbol Es/N0 at the -9 dB operating point is about +8 dB (FT8's sync symbols sit near +5 dB at its threshold). Preamble detection was not simulated.
* **Channels and rules.** 400 Hz occupied plus 50 Hz guard gives 5 fast channels per 2.7 kHz SSB channel. At ≤ 500 Hz it qualifies under §97.221(c). The airtime-based 10 min cap is no limit here: 1 KB takes 1 min.
* **Heat.** 60 s at ~7 dB below PEP is easy on a 100 W rig.

**Recommendation for the fast level:** **F3 (4 × 80 Bd QPSK, pilots 1 in 8, r 1/4) as QUILL-HF level F**, with F1 (4-FSK 110 Bd) as the constant-envelope fallback for rigs that cannot run linearly. Next steps are to simulate frequency acquisition, phase noise and clipping, and to try a constant-envelope coherent alternative (GMSK/CPM with pilots), which could get F3's sensitivity with H2's 0 dB PAPR. Neither has been tried here.

---
