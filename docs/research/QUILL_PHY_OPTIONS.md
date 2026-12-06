# Three weak-signal PHY options for QUILL

**Initial screening.** The fragment results advanced 4-FSK and differential OFDM to a file-only comparison against the existing 250-baud HF candidate. At −12 dB in a moderate HF fade, narrow 4-FSK delivered 8 of 32 fragments, chirp delivered 3 and OFDM delivered none. At 0 dB on a flat channel, wide OFDM delivered all 32 at 259 payload bit/s. A single choice for both links would sacrifice either weak-HF delivery or bulk speed.

Main already contains an HF candidate, a file modem and calibrated channel research. The M2 file modem carries objects up to 1,792 B. The 2,048 B case below is an extrapolation for the three experimental profiles. SMPL retains first post-alpha priority. These profiles are simulation inputs and propose no QUILL encoding, app integration or operating frequency. [QUILL status](../../quill/README.md) · [M2](../../quill/modem/M2.md) · [Candidate bandwidth measurements](../../quill/research/bandwidth/README.md)

The complete-object follow-up found that HF250 led in weak HF fading and that fixed differential OFDM was fastest on strong links. Switching between 4-FSK and OFDM cost 0.256 s per feedback slot. [Matched-peak object experiment](QUILL_OBJECT_DELIVERY.md)

## Experiment

Each single-lane fragment carries 32 payload bytes, eight modeled header bytes and a four-byte CRC. All three profiles use the repository's irregular repeat-accumulate LDPC encoder, 352 information bits, rate 1/2, a fixed bit interleaver and up to 40 belief-propagation iterations. The decoder knows the profile and length. Requiring a valid syndrome and exact recovery of all 44 input bytes counts the CRC and excludes false deliveries. [FEC implementation](../../quill/ldpc.py) · [Simulation](../../tools/sim/quill/compare.py)

| Candidate | Modulation and receiver | Principal tradeoff |
|---|---|---|
| 4-FSK | Two bits per symbol on four orthogonal tones. Four matched filters supply noncoherent soft decisions. | Long symbols concentrate energy. A frequency error approaching a tone spacing can exchange tone labels. |
| OFDM-lite | Eight orthogonal carriers carry differential BPSK. A reference symbol and 25% cyclic prefix precede differential FFT-bin decisions. | Eight coded bits per symbol give the shortest bursts. Delay beyond the prefix, residual carrier error and changes between adjacent symbols degrade decisions. A real amplifier would also see multitone peaks. |
| Chirp/CSS | Three bits select one of eight cyclic shifts of a linear chirp. An eight-template noncoherent receiver computes bit likelihoods. | Time shifts and frequency shifts can look alike. Multipath produced correct preamble detections followed by body failures, particularly in the wide profile. |

The complex sample rate is 8 kHz. Narrow and wide modulation intervals are 32 and 8 ms, giving tone spacings of 31.25 and 125 Hz. OFDM adds 8 and 2 ms of prefix respectively. Each burst includes a known eight-symbol preamble (plus an OFDM reference), the coded body, padding to a whole symbol and both transients of a Kaiser-windowed FIR. The filter cutoff is 42% of the slot width on either side of the center. Each finished burst has unit mean power.

The AWGN case represents a flat, frequency-stable weak VHF SSB link and provides an HF control. For HF, the repository's ITU-R F.1487 mid-latitude moderate Watterson implementation adds independent equal-power Rayleigh paths at 0 and 1 ms with Gaussian Doppler power spread 0.5 Hz (two standard deviations). The receiver gets no fading taps. SNR is mean signal power divided by noise in **2,500 Hz** for both widths. Noise uses that reference before any receiver filtering. VHF mobile multipath, FM capture, AGC, PA distortion and interference lie outside these results. [Channel implementation and calibration](../../quill/research/channel/README.md) · [ITU-R F.1487](https://www.itu.int/rec/R-REC-F.1487/en)

## Delivered throughput

Each entry is payload bit/s including failed bursts. From left to right each group gives **−12, −6, 0 and +6 dB SNR**. The numerator is the number of exact frames times 256 payload bits. The denominator is the total scheduled waveform duration. Random acquisition lead-in is receiver search uncertainty and consumes no transmitted airtime. [Counts for all 48 cells](../../tools/sim/quill/results.csv)

| Candidate | Slot | AWGN (bit/s) | Moderate Watterson (bit/s) |
|---|---:|---|---|
| 4-FSK | 500 Hz | 22.2 / 22.2 / 22.2 / 22.2 | 5.5 / 22.2 / 22.2 / 22.2 |
| OFDM | 500 Hz | 0 / 64.8 / 64.8 / 64.8 | 0 / 28.3 / 64.8 / 64.8 |
| CSS | 500 Hz | 31.8 / 32.8 / 32.8 / 32.8 | 3.1 / 29.7 / 32.8 / 32.8 |
| 4-FSK | 2.5 kHz | 0 / 88.6 / 88.6 / 88.6 | 0 / 24.9 / 85.9 / 88.6 |
| OFDM | 2.5 kHz | 0 / 0 / 259.1 / 259.1 | 0 / 16.2 / 137.7 / 259.1 |
| CSS | 2.5 kHz | 0 / 127.1 / 131.1 / 131.1 | 0 / 4.1 / 32.8 / 41.0 |

Each cell has 32 seeded trials. In the narrow −6 dB fade, 4-FSK delivered 32/32, CSS 29/32 and OFDM 14/32. A two-sided 95% Wilson interval for 32/32 is approximately 89–100%. A zero count still permits a success probability of about 11%. The 6 dB grid supports a screening comparison. It cannot locate a 10% frame-error threshold.

## Bandwidth, airtime and receiver cost

The frequency edges enclose the central 99% of the digital signal power. A two-sided Welch estimate averages the first eight seeded bursts with a 1,024-sample Hann window, 75% overlap and a 4,096-bin FFT. The measured edges of each narrow profile lie inside ±250 Hz and those of each wide profile inside ±1,250 Hz. A centered linear SSB passband is assumed. The FCC's mean-referenced 26 dB bandwidth test and the spectrum at the beginning and end of a burst require separate measurements. [Part 97 bandwidth definition](https://www.ecfr.gov/current/title-47/section-97.3) · [Existing full-burst measurement method](../../quill/research/bandwidth/README.md)

| Candidate | Slot Hz | 99% edges relative to center (Hz) | OBW99 Hz | One frame (s) | 200 B (s) | 500 B (s) | 2,048 B (s) | RX CPU ms/frame |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4-FSK | 500 | −85…+52 | 136 | 11.552 | 80.9 | 184.8 | 739.3 | 15.9 |
| OFDM | 500 | −159…+158 | 317 | 3.952 | 27.7 | 63.2 | 252.9 | 14.3 |
| CSS | 500 | −159…+157 | 316 | 7.808 | 54.7 | 124.9 | 499.7 | 10.9 |
| 4-FSK | 2,500 | −329…+202 | 531 | 2.888 | 20.2 | 46.2 | 184.8 | 7.2 |
| OFDM | 2,500 | −694…+696 | 1,389 | 0.988 | 6.9 | 15.8 | 63.2 | 13.3 |
| CSS | 2,500 | −696…+696 | 1,392 | 1.952 | 13.7 | 31.2 | 124.9 | 9.1 |

Airtime is for one pass through 7, 16 or 64 fixed-size fragments, including padding of the last fragment. Any missing fragment leaves the object incomplete. MAC reservations, turnarounds, station ID, retries and ACKs add elapsed time. A 500 B wide OFDM object needs 15.8 seconds of waveform even on a clean link. Its 17/32 fragment result in the 0 dB fade makes that a poor estimate of *delivery* time there.

CPU is the median across eight cell means per profile on an x86-64 Xeon Platinum 8573C with one OpenBLAS thread. It includes preamble search, frequency correction, demodulation and LDPC decoding on triggered frames. Channel generation, encoding and JIT compilation are excluded. Missed triggers cost less than a full decode. The four/eight template banks and the OFDM FFT all ran faster than simulated time. An ARM single-board computer and a continuously searching receiver need their own timings.

## Acquisition and carrier error

Each trial starts at a random sample within two modulation intervals. The receiver searches time and carrier jointly using the preamble, with carrier hypotheses out to ±0.5 tone spacing. It knows the noise variance. A Bonferroni threshold targets at most 0.001 false triggers per searched white-noise window under that assumption. The experiment records threshold crossings, timing within 1/16 symbol of either actual path, and exact decode separately. Continuous cold search and noise-only false alarms need independent trials.

The main sweep draws a constant offset uniformly within **±12.5 Hz narrow or ±50 Hz wide**. At −12 dB in narrow HF, 4-FSK triggered 21/32 and delivered 8, OFDM triggered 27 and delivered 0, and CSS triggered 23 and delivered 3. At +6 dB in wide HF, CSS triggered and timed all 32 yet delivered only 10. Improving the trigger alone would leave most of those losses.

With the injected range widened to ±1 full spacing (±31.25 or ±125 Hz) and the search bank held fixed, the 0 dB narrow AWGN deliveries fell from 32/32 each to **17, 16 and 31** for 4-FSK, OFDM and CSS. On wide Watterson they were **15, 7 and 5**. The chirp timing/carrier ambiguity can sometimes preserve the data despite a biased start. These fractions average over the offset range. Capture at either endpoint needs a separate measurement. Drift during a frame was zero. [Existing drift experiments](../../quill/research/drift/README.md)

## Implementation rights and US band constraints

The simulation uses the repository's Apache-2.0 IRA code and locally implemented demodulators. The 4-FSK filter bank and differential OFDM FFT use generic techniques. For either, a future implementation should track its DSP library notices and review the actual LDPC construction and receiver choices. No cellular graph tables or modem firmware were imported. CSS deserves a separate claim review. Semtech holds patents involving cyclic chirps and particular preamble arrangements. This research waveform has no LoRa interoperability claim. A source license and a third-party patent clearance answer different questions. [Repository license](../../LICENSE) · [US 9,252,834](https://patents.google.com/patent/US9252834B2/en) · [US 12,206,537](https://patents.google.com/patent/US12206537B2/en)

The following table is for US Part 97 data segments and operator privileges. Symbol rate counts modulation symbols per second. Payload bit/s, subcarrier count and chirp time-bandwidth product are different quantities. The governing segment and emission classification matter even when the occupied signal fits a filter. [§97.301 privileges](https://www.ecfr.gov/current/title-47/section-97.301) · [§97.305(c) band table](https://www.ecfr.gov/current/title-47/section-97.305) · [§97.307(f) standards](https://www.ecfr.gov/current/title-47/section-97.307)

| US band or segment | Applicable data rule |
|---|---|
| 160 m (MF), and authorized data portions of 80, 40, 30, 20, 17, 15, 12 and 10 m | §97.307(f)(3) sets 2.8 kHz and requires a specified code. The former HF 300/1,200 baud ceilings were removed. The 2200/630 m exceptions retain 300 baud or the 1 kHz FSK shift provision. [FCC 23-93, Appendix A](https://docs.fcc.gov/public/attachments/FCC-23-93A1.pdf) |
| 60 m | The 2026 rule covers 5.332, 5.348, 5.373 and 5.405 MHz and the 5.3515–5.3665 MHz segment. Section 97.307(f)(14) caps emissions at 2.8 kHz, invokes §97.309 for data and requires care with transmission length. Secondary status and channel, power and emission placement provisions still apply. [2026 final rule](https://www.govinfo.gov/content/pkg/FR-2026-01-14/html/2026-00587.htm) |
| 6 m, 50.1–54 MHz, and 2 m, 144.1–148 MHz | Under (f)(5) specified-code data has a 19.6 kbaud ceiling. Unspecified codes are subject to §97.309(b). The authorized width is 20 kHz. The table also invokes the (f)(2) communications-quality phone bandwidth restriction. [§97.305(c)](https://www.ecfr.gov/current/title-47/section-97.305) · [§97.307(f)](https://www.ecfr.gov/current/title-47/section-97.307) |
| 1.25 m, 222–225 MHz | Under (f)(6), 56 kbaud for specified codes, 100 kHz authorized width, and (f)(2) where invoked. Unspecified codes follow §97.309(b). The 219–220 MHz segment has separate fixed digital message-forwarding restrictions and (f)(13) permits 100 kHz. [§97.303(l)](https://www.ecfr.gov/current/title-47/section-97.303) · [§97.307(f)](https://www.ecfr.gov/current/title-47/section-97.307) |

QUILL's arbitrary binary payload leaves the specified-code mapping open on (f)(3) segments. Section 97.309(a)(4) addresses a publicly documented technique used with a specified code. CSS also needs an emission-classification review. The §97.305(c) table lists SS at 222–225 MHz and higher bands, and §97.311 governs SS. A 500 Hz design target alone cannot establish eligibility for automatic control. Section 97.221(c) includes an interrogation/response condition and channel exclusions. [§97.309](https://www.ecfr.gov/current/title-47/section-97.309) · [§97.311](https://www.ecfr.gov/current/title-47/section-97.311) · [§97.221](https://www.ecfr.gov/current/title-47/section-97.221) · [Project regulatory memo](../../quill/research/REGULATORY.md)

## Reproduce

From the repository root, use Python 3.12 with NumPy 2.5.5, SciPy 1.18.1 and Numba 0.68.1. The first command reproduces the checked-in 1,536 frame trials. The second reproduces the offset stress comparison. Frame outcomes use fixed seeds. CPU times vary by machine and load. [Raw sweep](../../tools/sim/quill/results.csv)

```sh
OPENBLAS_NUM_THREADS=1 python tools/sim/quill/compare.py > /tmp/quill-main.csv
OPENBLAS_NUM_THREADS=1 python tools/sim/quill/compare.py --snr 0 --offset-bins 1 > /tmp/quill-offset.csv
```

## Ranking and experiments to settle the top two

1. **4-FSK for weak HF.** It achieved the highest delivery count in the weakest fade and the smallest occupied bandwidth. Narrow 4-FSK gave up about a factor of three in clean-link throughput to narrow OFDM. Use it as the weak-HF challenger.
2. **Differential OFDM for bulk traffic and flat VHF SSB.** It had the shortest error-free airtime in both widths. A narrow −6 dB fade cut delivery to 14/32 despite 32 successful triggers. Test frequency tracking, prefix length and multitone peak headroom before interpreting the clean-link advantage as a field advantage.
3. **CSS as a comparison case.** Narrow CSS delivered 29/32 in the −6 dB fade and tolerated excess offset well on flat narrow links. Wide HF delivery stayed at 10/32 even at +6 dB. Revisit a multipath-aware chirp receiver and the licensing/classification questions if chirps remain competitive.

For the next file-only experiment, replay the top two and the current 250-baud QUILL control on identical channel realizations at matched occupied width, energy and 200/500/2,048 B object sizes. Sweep SNR in 1 dB steps near each transition with at least 400 trials per cell. Include F.1487 quiet, moderate, disturbed and 7 ms NVIS profiles, plus a separate VHF two-ray/Rician replay. Measure paired object success, confidence intervals, median and 95th-percentile completion time with a common retry budget, and ARM CPU time.

Then inject both signs of fixed offset and drift, cold-start lead uncertainty, impulsive noise and a simulated nonlinear amplifier. Count misses and false locks in noise-only windows. Measure full-burst mean-referenced −26 dB edges, short-window excursions and OFDM backoff at equal peak power. Rank by HF object completion at the weakest common SNR and by VHF completion time at 90% object delivery, subject to measured bandwidth. Matthew can use those results to decide whether either warrants post-SMPL work.
