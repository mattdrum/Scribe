# SCRIBE radio modes: QUILL-HF (robust and fast levels) and QUILL-V

Naming: **SCRIBE** is the message format (formerly VR1). **QUILL-HF** is the HF mode (levels R = robust r 1/3, M = r 1/2, F = fast); **QUILL-V** is the VHF/UHF family (below).

A feasibility and design study of a dedicated HF single-block mode and VHF/UHF variants.

This is a feasibility and design study. Nothing here has been tested on the air. Code is in `/workspace/vecrad_modem`:
* `capacity.py`: constrained-capacity limits.
* `ldpc.py` and `sim.py`: LDPC codec and message-error simulation.
* `hf_calc.py`: tables and plots.
* `vhf_calc.py`: the VHF/UHF numbers.
* `sim_fast.py`, `refine.py`, `papr.py`: the fast-level simulation, crossing refinement and PAPR estimate.
* `real/`: sample-level fast-level PHY, receivers (acquisition, tracking, GMSK BCJR), realism and PA runs (§8.1-8.3).

Re-run with `python3 -m venv .venv && . .venv/bin/activate && pip install numpy scipy matplotlib numba`,
then `python capacity.py; for i in $(seq 0 14); do python sim.py 200 $i; done; for n in F1 F2 F3; do for c in awgn 0.5Hz 1Hz 2.5Hz; do python sim_fast.py $n $c 150; python refine.py $n $c 150; done; done; python hf_calc.py; python vhf_calc.py`, and for §8.1: `cd real; python acq_curve.py noise 0 20000; for w in awgn 1.0 2.5; do python acq_curve.py $w 400; done; python pa_spectrum.py; python run_jobs.py jobs_base.txt 7; python run_jobs.py jobs_pa.txt 7; python analyze_real.py` (set `OMP_NUM_THREADS=1` and run jobs in parallel; the fast sims take ~15 min on 8 cores).

> **Status (2026-12-02): QUILL is paused while SCRIBE is finished.**
> * **Done:**
>   * HF robust/mid levels (H2), with genie sync.
>   * QUILL-V variants (design targets).
>   * The fast level, including the sample-level realism study (§8.1): Costas acquisition with Pd/Pfa, Kalman/RTS tracking, ±25 Hz offset, 0.05-0.5 Hz/s drift, phase noise, clock error, and Rapp/clip PA sweeps with spectra.
>   * The constant-envelope GMSK alternative, and the final fast-level choice (**F4 GMSK**, §8.2), with the level table (§8.3). All runs finished and their results are in `real/results/`.
> * **Left:**
>   1. Two-pass sample-level de-rotation for the F4 receiver (0.5 Hz/s drift loss).
>   2. Re-simulate acquisition with the Gaussian-smoothed preamble, and add a postamble/mid-frame Costas block.
>   3. Simulate the fast-level header.
>   4. Real-sync re-runs of the robust level (H2).
>   5. A 5-tap equaliser for delays > 2 ms.
>   6. Swap the study LDPC for 5G NR BG1/BG2.
>   7. A proper Watterson/ITU-R F.1487 channel, plus QRN/QRM.
>   8. On-air tests.

## 0. Summary

**Recommended robust level (QUILL-HF-R/M): H2. 16-GFSK at 6.25 Bd, 100 Hz wide, 16 sub-channels on a 156.25 Hz grid inside one 2.7 kHz SSB channel. Each SCRIBE message (48 B to ~1 KB) goes out as one LDPC codeword with a full-block interleaver.**
* **Robust rate (r = 1/3):** 7.6 b/s net. 10 % message error at **-20.2 dB SNR in 2500 Hz on AWGN**, or -18.6 dB on a 2-path Rayleigh channel (1 Hz Doppler spread, 2 ms delay). Both figures are simulated with genie sync; budget ~0.5 dB more for real sync.
  That is about 1 dB less energy per bit than FT8's published -21 dB threshold. 48 B takes 1.1 min, 200 B 3.7 min, 500 B 9.0 min.
* **Fast rate (r = 1/2):** 11.5 b/s. -18.9 dB on AWGN. 48 B takes 43 s, 200 B 2.5 min, 1000 B 11.8 min.
* **FAST level (QUILL-HF-F), ~1 KB/min: final choice F4, GMSK 500 b/s (BT 0.25) with 8-symbol pilot runs every 64 symbols, r 0.32 LDPC, constant envelope.** 1000 B in 60 s (133 b/s payload, 140 b/s during data), 427 Hz occupied (99 %), four planned HF lanes per 2.7 kHz, **PAPR 0 dB**. With a real receiver (Costas acquisition, Kalman/RTS frequency tracking, ±25 Hz offset, 0.1 Hz/s drift, TCXO-less phase noise, 50 ppm clock) it reaches 10 % message error at **-10.2 dB (AWGN), -8.1 dB (2-path 1 Hz) and -7.2 dB (2.5 Hz)**. That is within 0.5 dB of multicarrier F3 at equal average power and **2.9-4.5 dB better than F3 at equal PEP**, so one waveform works on every rig, including ones driven into saturation. See §8.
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

![sensitivity vs airtime (robust and fast levels)](plot_sensitivity_vs_airtime.png)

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

![simulated MER](plot_sim_mer.png)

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
* The HF specified-code question under §97.307(f)(3) remains open. Document the modulation, coding, framing and identification technique for review under §97.309 before Matthew considers an HF test. QUILL carries opaque payload bytes.
* §97.119: ID at the end of each communication and at least every 10 minutes. ID must use CW, phone, or a *specified* digital code. Safest practice:
  * Put the callsign in the header in 7-bit ASCII/IA5 rather than a packed hash.
  * Keep each transmission ≤ 10 min (this is part of the data-cap answer).
  * Optionally append a 20 wpm CW ID for automated stations.
* §97.221(c): automatically controlled stations responding to interrogation outside the ACDS sub-bands are limited to **≤ 500 Hz**. The candidate widths above are design estimates. Assess the complete keyed emission for each candidate.

**Duty cycle and heat**
* GFSK has a constant envelope and keys 100 % of the time during a transmission, so a 9 min block is a 9 min key-down.
* Most 100 W rigs are rated for continuous digital duty only at reduced power. Recommend ≤ 50 % of rated power for transmissions over ~3 min, plus a fan, and enforce the 10 min transmission cap.
* At -20 dB thresholds, 25-50 W is normally plenty.

## 7. Recommendation and alternates
| Role | Design | Why |
| --- | --- | --- |
| **Primary** | **H2 16-GFSK 6.25 Bd, 100 Hz, 16 sub-channels; r 1/3 (7.6 b/s, -20.2 dB) and r 1/2 (11.5 b/s, -18.9 dB)** | Meets -20 dB; small fading loss; tolerant of Doppler spread up to ≥ 2.5 Hz; 16 sub-channels per SSB channel; ≤ 500 Hz, so it qualifies for automatic control |
| **Fast level (1 KB/min)** | **F4 GMSK 500 b/s BT 0.25, pilot runs, r 0.32 (133 b/s payload, 427 Hz; -10.2 dB AWGN / -8.1 dB faded with real sync)** | Meets 1 KB/min in ≤ 500 Hz; constant envelope, so full PEP on any rig; selected by its own sync pattern |
| Fast alternate (linear rigs only) | F3 4-carrier coherent QPSK, 400 Hz, r 1/4 (-10.2 / -8.4 dB at equal average power) | 0.3-0.5 dB better at equal average power, but 3-4 dB worse at equal PEP and needs ≥ 4 dB backoff to keep regrowth ≤ -30 dBc |
| Mid-rate alternate | H3 32-GFSK, 250 Hz, 8 sub-channels (17.9 b/s, -17.4 dB) | 1 KB in 7.6 min, inside the 10 min cap |
| Quiet-path alternate | H5 coherent BPSK, 40 Hz, up to 40 sub-channels (6.25 b/s, -23.5 dB AWGN) | Best sensitivity on stable paths; needs a good oscillator; degrades fast with Doppler |
| Later upgrade | H2 with a non-binary GF(16) LDPC or iterative demapping | About +1.4 dB (CM vs BICM) with the same waveform; same airtime |
| Compatibility option | H1 8-GFSK, 50 Hz (JS8 width) | Fits existing JS8/FT8 habits and filters; 1.7 dB worse than H2 in fading |

## 8. QUILL-HF FAST level: ~1 KB per minute inside 500 Hz
**Target:** 1000 B payload + 12 B overhead = 8096 bits in about 60 s, so ~137 b/s net. The research target is OBW99 ≤ 500 Hz. Assessing §97.221(c) requires a separate bandwidth measurement. Same single-block 1024 B LDPC (K = 8096), same conventions as §1. SNR is in 2500 Hz at 10 % message error.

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

![fast MER](plot_fast_mer.png)
![frontier](plot_frontier.png)

**Results**
* **1 KB/min is achievable.** F3 reaches 10 % message error at **-10.3 dB on AWGN and -8.2 to -8.8 dB through the Watterson-like 2-path channel**, at 140 b/s: 1000 B in 60 s, 200 B in 14 s and 48 B in 5 s.
  Budget ~0.5-1 dB for real sync and frequency tracking, so plan on about **-8 dB (fading) to -9.5 dB (clean)**.
* **Distance to the limits:** Shannon at 140 b/s is -14.2 dB, so F3 is 3.9 dB away on AWGN and 5.4 dB away in fading. The robust level H2 is 6.5 dB from Shannon, so F3 is a tighter design, because coherent QPSK spends its energy better.
* **Cost against H2:** about 10 dB of sensitivity (-20.2 → -10.3) for 18× the rate. That is 2.7 dB less than plain Shannon scaling (12.6 dB) would cost would suggest, thanks to the coherent modulation. Rule of thumb for the whole family: ~3 dB per halving of rate (not simulated between the two end points). 1 KB in 2 min would sit near -13 dB and 1 KB in 4 min near -16 dB.
* **F3 beats F2** by 0.6 dB on AWGN and 0.6-0.8 dB with fading, so the extra carriers only add pilot overhead (20 % vs 12.5 %) and PAPR. More than 4 carriers is not worthwhile. Statistics: 150 messages per point (300 for F1), refined at 0.1 dB steps near 10 %, so each crossing is good to about ±0.15 dB. Differences between the 0.5/1/2.5 Hz rows are of that order, so the data show no clear Doppler trend across 0.5-2.5 Hz for the coherent designs.
* **F1 is 3.7 dB worse than F3 on AWGN and 6 dB worse in fading** (-6.6 dB clean, -2.0 to -2.5 dB faded). Noncoherent detection at r 0.68 has little coding gain and loses its time diversity.
* **VARA HF 500:** the N5TW chart shows ~1.0-1.4 KB/min at -5 dB, so it meets the same 1 KB/min goal at about -5 dB. F3 needs about 3.5-4 dB less SNR for the same rate (one-way, no ARQ, no connect), while VARA needs a return path and ~12 s to connect. Below -5 dB the chart says nothing about VARA.

**Practical issues found by the genie-sync study** (resolved below): multicarrier QPSK is not constant-envelope (PAPR 99.9 % is 6.9 dB for F3 and 7.9 dB for F2; `papr.py`), and the genie sync left the frequency/timing penalty unmeasured.

### 8.1 Realism study: acquisition, drift, phase noise, PA, and a constant-envelope candidate

Code is in `real/` (sample-level, fs = 2 kHz complex baseband): `quill_phy.py` (waveforms, channel, PA models), `quill_rx.py` (receivers), `sim_real.py` (end-to-end message-error runs), `acq_curve.py`, `pa_spectrum.py`, `analyze_real.py` (tables `real/results_tables.md` and plots), `run_jobs.py` with `jobs_*.txt`. Each point is 50 messages of 1000 B, so the crossings are good to about ±0.2 dB. Acquisition failures count as message errors.

**Frame.** A 1.12 s preamble (eight cyclic rotations of the 7×7 Costas array, 7-FSK at 50 Bd, 50 Hz spacing, 364 Hz wide, sent at full PEP), then a 0.88 s header slot (random symbols in the sims), then the data.

**Receiver.**
* **Acquisition:**
  1. A 5 ms-hop STFT with 2.5 Hz bins forms a normalised Costas metric over a 3 s × ±30 Hz search.
  2. Semi-coherent correlation (4 × 0.28 s) with the known phase-continuous preamble gives fine timing and frequency (±6 samples, 0.1 Hz steps).
  3. Full coherent correlation with parabolic interpolation follows. Residual error is ~0.03 Hz rms on AWGN and 0.2-0.5 Hz rms in fading.
* **Tracking:**
  * A two-state (frequency, drift) Kalman filter with an RTS smoother runs on pilot phase increments, unwrapped around the prediction (PLL-like).
  * For F2/F3, the trajectory is removed at sample level before the matched filters (two passes), so even 30 Hz of total drift causes no matched-filter mismatch.
  * Timing: energy (F2/F3) or the pilot delay-profile centroid (GMSK) per 2 s, then a robust linear fit absorbs the clock ppm.
  * Channel: the same 2 Hz-design Wiener estimator as before.
* **F4 GMSK:**
  * The Laurent linear model (a_k = j^k d_k after differential precoding) is used, with 4 complex taps (-1..2) per pilot run estimated by least squares.
  * The taps are frequency-tracked, Wiener-smoothed across runs, and fed to an 8-state log-MAP BCJR equaliser. Its LLRs go to the same LDPC decoder.
  * The equaliser also absorbs the 2 ms multipath (one symbol at 500 Bd).

**Rig impairments ("rig" scenario):**
* Initial offset uniform ±25 Hz, drift 0.1 Hz/s.
* TCXO-less phase noise: Wiener phase at -60 dBc/Hz at 10 Hz, plus 0.02 Hz/√s random-walk frequency.
* 50 ppm sample-clock error.

**Real acquisition and tracking vs genie** (SNR in 2500 Hz at 10 % MER, average power):

| Mode | Channel | Symbol-level genie (earlier §8) | Sample-level genie | Real rx + rig impairments | Loss vs genie |
| --- | --- | --- | --- | --- | --- |
| F3 4×80 Bd QPSK | AWGN | -10.3 | -10.3 | **-10.2** | +0.0 |
| F3 | 1 Hz | -8.8 | -8.6 | **-8.4** | +0.2 |
| F3 | 2.5 Hz | -8.2 | -7.9 | **-7.7** | +0.2 |
| F2 8×40 Bd QPSK | AWGN | -9.7 | -9.8 | -9.7 | +0.0 |
| F2 | 1 Hz | -8.1 | -7.9 | -8.0 | -0.0 |
| F2 | 2.5 Hz | -7.4 | -7.4 | -7.3 | +0.1 |
| **F4 GMSK 500 b/s BT 0.25** | AWGN | - | -10.3 | **-10.2** | +0.1 |
| F4 | 1 Hz | - | -8.3 | **-8.1** | +0.3 |
| F4 | 2.5 Hz | - | -7.4 | **-7.2** | +0.3 |
| F4' GMSK BT 0.2 | AWGN / 1 / 2.5 Hz | - | -10.2 / -8.0 / -7.1 | -10.1 / -7.8 / -7.1 | ≤ +0.2 |

**Drift sweep** (rig impairments, threshold in dB):

| Mode | Channel | 0.05 Hz/s | 0.1 | 0.2 | 0.5 Hz/s |
| --- | --- | --- | --- | --- | --- |
| F3 | AWGN | -10.2 | -10.2 | -10.2 | -10.2 |
| F3 | 1 Hz | -8.4 | -8.4 | -8.5 | -8.6 |
| F4 (BT 0.25) | AWGN | -10.3 | -10.2 | -10.1 | -9.9 |
| F4 (BT 0.25) | 1 Hz | -7.9 | -8.1 | -7.8 | -7.1 |
| F4' (BT 0.2) | AWGN | -10.0 | -10.1 | -10.0 | -9.4 |
| F4' (BT 0.2) | 1 Hz | -7.8 | -7.8 | -7.4 | -6.7 |

* **The degradation from realistic sync is ≤ 0.3 dB for every mode up to 0.2 Hz/s.**
* At 0.5 Hz/s (30 Hz over the message) F3 is unaffected thanks to the sample-level de-rotation. F4 loses 0.3 dB (AWGN) to 1 dB (fading), because its tracker only de-rotates after the matched filter and tracks once per 128 ms pilot run.
* The buffered F4 research receiver now retries a failed block with a pilot-based drift estimate and sample-level de-rotation. [Drift experiment](research/drift/README.md#crc-gated-drift-retry)
* Spec: TX drift ≤ 0.2 Hz/s (any rig after warm-up). Above that the receiver still decodes, with ≤ 1 dB loss at 0.5 Hz/s.

![realistic MER](plot_real_mer.png)

**Preamble acquisition** (`plot_acq.png`):
* The detector threshold is set from 20 000 noise-only 3 s × ±30 Hz search windows, none of which crossed it. So **Pfa < 5·10⁻⁵ per window**, i.e. < 1 false alarm per 17 h per slot. A false alarm only costs a failed CRC.
* Pd counts a detection only when the timing is within ±4 ms and the frequency within 2 Hz.

| SNR2500 | -16 | -15 | -14 | -13 | -12 | -11 | -10 | -9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pd AWGN | 0.51 | 0.82 | 0.95 | 0.97 | 0.99 | 1.00 | 1.00 | 1.00 |
| Pd 2-path 1 Hz | 0.47 | 0.53 | 0.70 | 0.77 | 0.90 | 0.93 | 0.97 | 0.98 |
| Pd 2-path 2.5 Hz | 0.45 | 0.62 | 0.79 | 0.91 | 0.95 | 0.97 | 0.99 | 1.00 |

* **Pd at F4's operating point is 1.00 (AWGN, -10.2 dB), 0.98 (1 Hz, -8.1 dB) and 1.00 (2.5 Hz, -7.2 dB).** F3 is the same.
* On AWGN the preamble detects 4 dB below the data threshold. In slow fading the residual ~2 % misses are deep fades over the 1.12 s preamble. They are already inside the MER figures above.
* A 0.56 s postamble, or a second Costas block mid-frame, would remove most of them for 1 % more airtime (not simulated).

![acquisition](plot_acq.png)

**PA nonlinearity** (Rapp p = 2 and hard clip; IBO is input backoff from saturation relative to RMS; SNR_Psat is the threshold referred to the PA's saturated output = PEP; real rx and rig impairments; F3 shown, F2 in `real/results_tables.md`):

| F3 setting | Pavg/Psat | OBW99 | Adjacent 500 Hz slot (ACPR) | 10 % MER, AWGN, SNR_Psat | Distortion loss (avg-power terms) | 1 Hz fading, SNR_Psat |
| --- | --- | --- | --- | --- | --- | --- |
| Linear, PEP at signal peak | -8.2 dB | 380 Hz | -63 dBc | -2.1 dB | 0 | -0.2 dB |
| Rapp IBO 6 dB | -6.5 dB | 382 Hz | -33.6 dBc | -3.8 dB | 0.0 | - |
| Rapp IBO 4 dB | -4.9 dB | 384 Hz | -28.6 dBc | -5.1 dB | +0.2 dB | -3.6 dB |
| Rapp IBO 2 dB | -3.6 dB | 394 Hz | -24.8 dBc | -6.3 dB | +0.4 dB | -4.7 dB |
| Clip IBO 6 dB | -6.0 dB | 380 Hz | -43.4 dBc | -4.2 dB | 0.0 | - |
| Clip IBO 4 dB | -4.3 dB | 382 Hz | -30.4 dBc | -5.8 dB | +0.2 dB | - |
| Clip IBO 1 dB | -2.3 dB | 532 Hz | -22.4 dBc | -7.3 dB | +0.6 dB | - |
| **F4 GMSK (saturated, CE)** | **0 dB** | **427 Hz** | **-29.6 dBc** | **-10.2 dB** | **0** | **-8.1 dB** |
| F4' GMSK BT 0.2 (CE) | 0 dB | 394 Hz | -33.8 dBc | -10.1 dB | 0 | -7.8 dB |

* **QPSK tolerates clipping well (≤ 0.6 dB distortion loss even at 1 dB IBO), but the spectrum does not.** Regrowth ≤ -30 dBc in the adjacent slot needs ≥ 4 dB IBO (hard clip) or ≥ 5 dB (Rapp).
* At ≤ 1 dB IBO the modeled 99% occupied bandwidth exceeds the 500 Hz slot budget.
* **Net at equal PEP:**
  * F4 is **4.4 dB better** than F3 at the -30 dBc regrowth limit (-10.2 vs -5.8 dB) and 2.9 dB better than F3 clipped to 1 dB IBO (which is out of spec).
  * In fading at 1 Hz it is 4.5 dB better than F3 at 4 dB Rapp backoff.
  * **At equal average power F3 is 0.0 / 0.3 / 0.5 dB better** (AWGN / 1 Hz / 2.5 Hz). F2 is worse than F3 in every case.
* Proposed 500 Hz slot mask, relative to the in-band PSD peak: -20 dB at 250-300 Hz, -30 dB at 300-450 Hz, -40 dB beyond (`plot_pa_spectra.png`). Both GMSK variants and linear F3 pass it; clipped/Rapp F3 fails it at every IBO ≤ 4 dB.
* The hard-keyed 7-FSK preamble has -29.9 dBc ACPR and slightly exceeds the mask. Gaussian frequency smoothing (BT = 1) brings it to -50 dBc with no effect on the correlator (spectrum checked; acquisition not re-simulated). The spec should use the smoothed preamble.

![PA](plot_pa.png)
![spectra](plot_pa_spectra.png)

### 8.2 Final fast-level choice: F4, GMSK with pilot runs

**Decision: QUILL-HF-F = F4.** Constant-envelope GMSK, 500 b/s, BT 0.25. Blocks of 64 symbols, each starting with a fixed 8-symbol pilot run (12.5 % overhead). Rate-0.32 LDPC (K = 8096, n = 25 300) with a full-block interleaver. Same 1.12 s Costas preamble and 0.88 s header as F3.

**Why:**
1. The brief allows ≤ 1 dB penalty at equal PEP for a single all-rig design. F4 has **no penalty at equal PEP; it gains 3-4.5 dB.** It also gives up only 0-0.5 dB at equal average power.
2. It tolerates a saturated PA, ALC overshoot and audio-chain clipping by construction. F3 needs a linear, carefully set-up chain plus ≥ 4 dB backoff to stay inside the slot.
3. Realistic sync costs ≤ 0.3 dB, the same as F3.

BT 0.25 rather than 0.2: 0.1-0.4 dB better sensitivity and better drift tolerance, at -29.6 dBc ACPR versus -33.8 dBc. BT 0.2 stays a spec option (one sync-pattern code point) for crowded bands.

| F4 key numbers | |
| --- | --- |
| Threshold (10 % MER, 1000 B, real sync, rig impairments) | **-10.2 dB AWGN; -8.1 dB (1 Hz) and -7.2 dB (2.5 Hz) 2-path** (SNR in 2500 Hz; Eb/N0 ≈ 2.3 dB AWGN) |
| Throughput | 1000 B in 59.9 s (133 b/s payload incl. sync; 140 b/s during data); 200 B in 14 s, 48 B in 5.4 s |
| Bandwidth / channels | 427 Hz OBW99. Budget four HF lanes per 2.7 kHz. Data-only estimates give about 494 Hz central 99.75% power width and 557 Hz at −26 dB from peak PSD. Full keyed-burst bandwidth remains open. [Review](research/REVIEW.md) |
| PAPR | **0 dB** (constant envelope); preamble also CE |
| Acquisition | Pd ≥ 0.98 at the operating point, Pfa < 5·10⁻⁵ per 3 s window, ±25 Hz search |
| Frequency tolerance | ±25 Hz offset searched (can widen to ±60 Hz at more CPU), drift ≤ 0.2 Hz/s for ≤ 0.3 dB loss |
| Receiver cost | 8-state BCJR over ~29 k symbols + LDPC: well under 1 s per message in Python/numba |

### 8.3 QUILL-HF level table

| Level | Waveform | Occupied BW / slots per 2.7 kHz | Net rate | SNR2500 @10 % MER (AWGN / 2-path 1 Hz) | 200 B | 1000 B | Sync / level selection |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **R** (robust) | H2 16-GFSK 6.25 Bd, r 1/3 | 100 Hz / 16 | 7.6 b/s | -20.2 / -18.6 dB (genie sync; +~0.5 dB real) | 3.7 min | max ~512 B per 10 min transmission | 7×7 Costas on the 16-GFSK tones at the start and every 77 symbols. One of 4 Costas variants per block → 16-bit mode word over 8 blocks: 2-bit PHY version, **2-bit level/rate (R/M)**, 7-bit length, 5-bit check |
| **M** (mid) | H2 16-GFSK 6.25 Bd, r 1/2 | 100 Hz / 16 | 11.5 b/s | -18.9 / -16.4 dB (model) | 2.5 min | 11.8 min (over the 10 min cap; ≤ 840 B) | Same pattern as R; level from the mode word |
| **F** (fast) | **F4 GMSK 500 b/s BT 0.25, pilot runs, r 0.32** | 427 Hz / 4 planned | 133 b/s | **-10.2 / -8.1 dB (real sync)** | 14 s | 60 s | Own 1.12 s preamble: 8 rotations of the 7×7 Costas, 7-FSK 50 Bd, 50 Hz spacing, Gaussian-smoothed. The rotation order (a 2-bit code over the 8 rows) carries the PHY version and the BT 0.25/0.2 option. Then a 0.88 s repetition-coded header: format version, length, CRC-8 |

**How the receiver selects the level:**
* It runs both correlators in parallel on the slot:
  * the robust 6.25 Bd Costas detector (FT8-like, 16 sub-channels);
  * the fast 50 Bd Costas detector (four planned slots, ±25-60 Hz).
* The two patterns differ in symbol rate, tone spacing and bandwidth, so cross-detection is negligible: a fast preamble puts its 7 tones 50 Hz apart over 350 Hz, while the robust Costas uses 6.25 Hz tones within 100 Hz.
* Level F is identified by the fast preamble alone. R vs M comes from the robust mode word.
* An F transmission occupies 5 robust sub-channels for 1 min, so listen-before-talk covers the whole 500 Hz slot. Where F slots and R sub-channels sit in each band is a band-plan question (see Open questions).

**Implementation risks left:**
1. **Not on the air.** The channel is a 2-path Watterson-like model. Real HF adds impulsive noise, QRM and, on some paths, Doppler spreads > 2.5 Hz, where F4 (500 Bd, 4-tap equaliser) loses 1 dB from 1 → 2.5 Hz. Delays > 2 ms (one symbol) need a 5-tap / 16-state equaliser and longer pilot runs.
2. The buffered F4 drift retry has been tested with simulated linear drift up to ±0.5 Hz/s. Nonlinear oscillator drift and shorter bursts remain open.
3. Detection metric robustness against another QUILL/FT8 signal in the slot, and the preamble's 2 % miss rate in slow fading (postamble option).
4. The header was not simulated (random symbols in its slot); a repetition-coded 1-2 B header at this SNR needs checking.
5. The GFSK-smoothed preamble was checked for spectrum but not re-simulated for Pd. The study IRA code should be replaced by 5G NR BG1 at r ≈ 1/3 (expected within ±0.2 dB).
6. Rig audio paths: the F4 waveform must pass through the rig's SSB filter (typically 300-2700 Hz). Place slots ≥ 300 Hz above the dial and check group-delay ripple, which the equaliser absorbs only if it varies slowly across 427 Hz.

---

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
* **Fast level (§8):** the first table in §8 is symbol-level with genie sync. §8.1 re-simulates at sample level, with real acquisition and tracking, a ±25 Hz offset, drift, phase noise, clock error, 2-path fading with true ISI/ICI, and PA models. That is still a 2-path model with no QRN or QRM, and 50 messages per point (±0.2 dB). Channel estimation is time-direction only (a 2-D estimator might gain ~0.5 dB for F3). The VARA comparison uses a chart reading, not a measurement.
* All HF simulations use genie timing and frequency, ideal SNR knowledge for the LLRs, and a 2-path tone-level fading model. No impulsive noise (QRN), adjacent-channel interference, AGC or transmit-chain distortion was modelled.
  Budget +0.5-1 dB for real receivers and confirm on a proper Watterson simulator (e.g. the ITU-R F.1487 profiles in a sample-level model) and on the air.
* The study code is an IRA LDPC, not the exact 5G NR base graphs. Expect performance within ~0.3 dB of these results.
* H4 and the VHF numbers are models only. Reference-mode thresholds are as published; their binary payload rates are estimates.
* Statistical resolution: 200 messages per point, so about ±0.1-0.2 dB on the 10 % crossing.

## Open questions
0. Fast level: answered in §8.1-8.2. GMSK with pilot runs (F4) matches F3 to within 0.5 dB at 0 dB PAPR, and real acquisition costs ≤ 0.3 dB. Still open: whether BT 0.2 should be the default in crowded bands, and where the F slots go in each band plan.
1. Should H2 r 1/3 be the only default? Or should the first transmission go at r 1/2, with incremental-redundancy parity sent only when a weak station NACKs or a scheduled repeat is due?
2. What is the actual ID policy? An ASCII callsign field plus the 10 min cap, or also a CW ID? An ARRL/FCC reading on whether an in-block ASCII callsign satisfies §97.119(b)(3) would help.
3. Which sub-bands, and what sub-channel slot plan? Coordinate with the existing JS8, FT8 and Winlink allocations.
4. Should a wider-spacing submode (12.5 Hz, 200 Hz wide) be reserved for high-latitude and flutter paths?
5. How should acknowledgements work for directed messages? Perhaps a short FT8-style ACK in the same slot plan.
6. The decoder needs ~20-60 belief-propagation iterations on a 6-25 kbit codeword: trivial on a PC, worth checking on a Raspberry Pi Zero class device.
