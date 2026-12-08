# HF250 under oscillator drift, impulsive noise and PA distortion

**Linear carrier drift caused the 0/400 collapse in #90.** On the original +6 dB moderate-HF draws, every DATA preamble triggered. Three headers failed, and the other 61 bursts reached the payload decoder and failed FEC. The standard receiver returned 0/64 exact DATA and 5/64 exact ACKs. A single receiver-only retry estimated drift from the burst’s existing opening and closing markers. It recovered 62/64 DATA and 61/64 ACKs, and delivered 400/400 of the 2,048 B objects with a 481 s median and 532 s p95. The research recommendation remains HF250 for weak HF, fixed differential OFDM for strong links and adaptive deferred. SMPL stays first post-alpha. [Accepted object study](QUILL_OBJECT_DELIVERY.md) · [Physical results](../../tools/sim/quill/stress/stages.csv)

**Compatibility.** The accepted change is receiver-only. Nothing on air changes. Existing transmitters send the same preamble, postamble, DATA and ACK waveforms and bytes. Old receivers stay compatible and retain their existing performance.

The follow-up measures the ceiling, changing-rate oscillators, integrity, ACK delays and ARM receiver cost. [Package E hardening study](HF250_RECEIVER_HARDENING.md)

## Complete-object comparison

Each cell gives **byte-exact objects delivered out of 400 / median seconds among deliveries**. The first four receivers, inputs and scoring rules come from #90. The fifth uses the same HF250 signals in both directions with the marker retry enabled. The entire 2,048 B object must survive two M2 transfers. The combined-stress rows include all three sizes at both SNRs. All sizes, p95 times and paired delivery differences are available in the result file. [Object results](../../tools/sim/quill/stress/objects.csv) · [Original four profiles](../../tools/sim/quill/object_results.csv)

| Channel and peak SNR | Object | HF250 | Fixed 4-FSK | Fixed OFDM | Adaptive | HF250 + retry |
|---|---:|---:|---:|---:|---:|---:|
| Moderate HF, −6 dB | 200 B | 400 / 44 | 381 / 68 | 0 / — | 381 / 69 | 400 / 44 |
| Moderate HF, −6 dB | 500 B | 400 / 121 | 350 / 169 | 0 / — | 350 / 170 | 400 / 121 |
| Moderate HF, −6 dB | 2,048 B | 400 / 481 | 243 / 746 | 0 / — | 243 / 753 | 400 / 481 |
| AWGN, +12 dB | 200 B | 400 / 44 | 400 / 43 | 400 / 37 | 400 / 40 | 400 / 44 |
| AWGN, +12 dB | 500 B | 400 / 121 | 400 / 118 | 400 / 104 | 400 / 108 | 400 / 121 |
| AWGN, +12 dB | 2,048 B | 400 / 481 | 400 / 470 | 400 / 415 | 400 / 422 | 400 / 481 |
| VHF Rician, +6 dB | 2,048 B | 400 / 507 | 398 / 520 | 400 / 415 | 398 / 525 | 400 / 481 |
| 7 ms NVIS, 0 dB | 2,048 B | 400 / 481 | 398 / 545 | 0 / — | 398 / 550 | 400 / 481 |
| Moderate HF, +6 dB, combined | 200 B | 0 / — | 400 / 43 | 0 / — | 400 / 43 | 400 / 44 |
| Moderate HF, +6 dB, combined | 500 B | 0 / — | 400 / 118 | 0 / — | 400 / 119 | 400 / 121 |
| Moderate HF, +6 dB, combined | 2,048 B | 0 / — | 275 / 670 | 0 / — | 263 / 728 | 400 / 481 |
| Alternating weak/strong, 90 s intervals | 2,048 B | 400 / 481 | 386 / 570 | 231 / 815 | 364 / 614 | 400 / 481 |
| Moderate HF, −6 dB, combined | 200 B | 0 / — | 198 / 143 | 0 / — | 198 / 145 | 390 / 44 |
| Moderate HF, −6 dB, combined | 500 B | 0 / — | 62 / 432 | 0 / — | 62 / 436 | 393 / 173 |
| Moderate HF, −6 dB, combined | 2,048 B | 0 / — | 0 / — | 0 / — | 0 / — | 286 / 661 |

In separate end-to-end trials the stock receiver delivered 0/8 at each size (200, 500 and 2,048 B) at both −6 and +6 dB under combined stress. The retry delivered 8/8 in each group. These runs modulated the actual fragments and ACK bitmaps and compared reassembled bytes. Eight independent seeds per size give a coarse cross-check, particularly at −6 dB. [Direct trials](../../tools/sim/quill/stress/direct.csv)

## What breaks, and where

On the independent moderate-HF +6 dB sample, drift alone moved stock 2,048 B delivery below 90% between **0.075 and 0.10 Hz/s**, then to zero at **0.125 Hz/s**. Stock DATA burst delivery reached zero at 0.20 Hz/s. Short ACKs held up longer. The marker retry delivered 400/400 large objects at every drift level in the table. The rate is the absolute injected slope, with both signs represented. Observed counts give a tested bracket for this receiver and channel.

| Drift only (Hz/s) | Stock DATA / 64 | Stock ACK / 64 | Stock 2,048 B / 400 | Retry DATA / 64 | Retry 2,048 B / 400 |
|---:|---:|---:|---:|---:|---:|
| 0 | 64 | 64 | 400 | 64 | 400 |
| 0.05 | 63 | 64 | 400 | 63 | 400 |
| 0.075 | 56 | 64 | 400 | 63 | 400 |
| 0.10 | 35 | 64 | 162 | 63 | 400 |
| 0.125 | 5 | 64 | 0 | 63 | 400 |
| 0.20 | 0 | 61 | 0 | 63 | 400 |
| 0.50 | 0 | 4 | 0 | 63 | 400 |

**Pairwise isolation.** At +6 dB the original impulse setting alone, PA alone, and impulses plus PA each yielded 64/64 stock DATA. Adding 0.5 Hz/s drift to either alone gave 0/64, as did all three together. The receiver therefore fails without an impulse or a nonlinear amplifier. In the independent three-way cell the retry delivered 62/64 DATA, 62/64 ACKs and 400/400 large objects.

**Static offset has its own acquisition limit.** With zero drift and +6 dB, stock DATA counts at absolute offsets of 15, 16, 17 and 18 Hz were 64, 62, 41 and 0 out of 64. The retry gave the same counts. The preamble’s coarse ±30 Hz reference-clock bank corresponds to ±15 Hz on the stretched physical waveform, with some additional reach from fine refinement. The original offset was uniformly within ±8 Hz. Near this search edge results vary across SNR, so a monotone interpolation would be misleading.

**Impulse density and PA loss matter on weaker links.** At −6 dB the original impulse setting alone passed 63/64 DATA, while 1% of samples at 30× amplitude passed 0/64. Ten-sample impulse bursts at the original expected occupancy and 10× amplitude passed 64/64. PA alone passed 63/64 at 0 dB saturation, 55/64 at −3 dB saturation and 13/64 at −6 dB saturation. At +6 dB all three passed 64/64. AM/PM alone up to 90° at peak also gave 64/64 DATA at +6 dB. The marker retry addresses drift. The dense-impulse result calls for a separate front-end treatment.

![Exact DATA versus drift, offset, impulse rate and amplitude, PA saturation and phase rotation](../../tools/sim/quill/stress/hf250_sweeps.png)

![Exact forward DATA and return ACK counts for paired impairments](../../tools/sim/quill/stress/hf250_pairs.png)

## Why HF250 loses the payload

The receiver estimates one carrier from the 2.24 s preamble and passes that value to the header demodulator and the pilot-aided GMSK equalizer. The buffered HF250 path selects `track=False`. A fixed offset inside the search band is usually removed. A changing offset keeps accumulating after acquisition. At 0.5 Hz/s, a long DATA burst’s last pilots see about 8.5 Hz of extra carrier relative to the preamble midpoint. Pilot runs are 64 symbols or 0.256 s apart. An 8.5 Hz residual rotates more than two full cycles between runs. Smoothing/interpolating the complex channel taps at that spacing cannot reliably recover the intervening phase. The shorter ACK can also fail before a large object is confirmed. [Stock receiver](../../quill/research/channel/heartbeat_rx.py) · [Pilot equalizer](../../quill/real/quill_rx.py)

On the original combined +6 dB sample, median absolute DATA onset error was 0.5 ms relative to the first tap and median carrier error at the preamble midpoint was 0.17 Hz. Removing the known injected slope **as a diagnostic only** restored 64/64 DATA and 64/64 ACKs. On 32 independent combined-stress bursts, pre-FEC DATA hard-bit error rates in transmission-time quartiles were 45.5%, 56.4%, 52.4% and 56.5%. Derotation with the injected slope reduced those to 1.31%, 0.98%, 1.17% and 1.32%. The supervised bit comparison used the expected block length even on a rejected header. These tests localize the damage upstream of LDPC and deinterleaving. The #90 noncoherent 4-FSK receiver retained 61/64 DATA draws under the same impairment. Its approximately 56 Hz tone spacing gives it more margin against a 9 Hz sweep. Its common stock HF250 ACK still passed only 5/64. [Independent mechanism trials](../../tools/sim/quill/stress/mechanism.csv)

![Losses at preamble, header and FEC versus carrier drift, with retry deliveries overlaid](../../tools/sim/quill/stress/hf250_stages.png)

## Receiver options ranked for the reported failure

1. **Retry once with a measured linear derotation.** Preserve a CRC-valid stock decode. On failure after a trigger, despread the second half of the public preamble and the scheduled postamble, estimate each marker’s frequency across seven timing offsets and divide their difference by elapsed time. Search ±3 Hz around the acquired initial carrier and ±27 Hz at the tail, with a ±1.25 Hz/s slope bound. Remove quadratic phase anchored at the preamble midpoint, then retry the existing header, GMSK, LDPC and transport CRC at the same timing and carrier. Neither the true drift nor transmitted data enter the retry. On the independent 32-draw +6 dB combined-stress comparison it delivered 32 DATA and 31 ACKs. The corresponding stock counts were 0 and 1. On the original 64 draws, median additional x86 process time among retries was 38 ms per DATA and 15 ms per ACK. Buffered samples, a known scheduled length and the existing closing marker are needed. It operates on the existing HF250 bytes, bandwidth and airtime. [Experimental receiver](../../tools/sim/quill/stress/receiver.py)
2. **Enable the existing pilot frequency tracker on a CRC-gated second pass.** This reuses an existing receiver routine and requires a decoded header. It delivered 27/32 DATA and 21/32 ACKs on the same +6 dB comparison. At −6 dB those counts fell to 18 and 9, against 23 and 21 for the marker retry. This is a lower implementation-effort fallback when a closing marker is unavailable. [Tracker comparison](../../tools/sim/quill/stress/mechanism.py)
3. **Blank large impulsive samples when that impairment dominates.** The simple six-times-robust-RMS front end recovered 30/32 DATA and 27/32 ACKs at −6 dB with 1% of samples hit at 30× noise amplitude. Stock recovered 0 and 2. Under the original combined +6 dB condition the blanker alone recovered 0 DATA and 1 ACK. It adds a median power estimate and one threshold operation per sample. Erasure-weighted soft decisions and joint blanker-plus-drift operation would need separate measurements.
4. **Keep wider offset search and PA headroom as conditional options.** Expanding the acquisition bank addresses oscillators outside the measured capture range at added search cost. HF250’s clean DATA mean power was only 0.03 dB below peak. Memoryless AM/PM on a near-constant envelope mostly introduces a common phase. Reduced PA output power matters at low SNR. The observed drift failure gives little reason to change PAPR limits, interleaving, or FEC. [#90 calibrated spectra](../../tools/sim/quill/object_spectrum.csv)

This is a reference-receiver experiment. A field implementation would need to test non-linear oscillator motion, a damaged or absent closing marker, continuous interference and clock error. The null control used 128 impulsive-noise windows and 128 genuine preamble/header windows followed by noise. Neither receiver accepted a packet in either set. The available host was x86-64. Native ARM timing remains open. Any proposed PHY-format change would require a separate ADR. [Null outcomes](../../tools/sim/quill/stress/null.csv)

## Matrix and reproduction

- The independent matrix covers 56 settings, 168 setting/SNR cells and 64 paired forward/reverse draws for every setting at −6, 0 and +6 dB peak SNR referred to 2,500 Hz. Each has the #90 2,000-sample/s, equal-peak DATA waveform, 0.8–1.2 s onset and ITU-R F.1487 moderate two-tap channel (1 ms delay, 0.5 Hz spread). The default initial CFO is uniform ±8 Hz. For an absolute-offset sweep the magnitude is fixed and its sign follows the paired draw. Drift uses both signs. DATA and ACK channels are independent. Timing, fading, noise, packet bytes and random impulse locations are paired across settings and receiver policies. [Exact setting parameters](../../tools/sim/quill/stress/settings.csv) · [Sweep generator](../../tools/sim/quill/stress/sweep.py)
- Individual axes vary drift through 1 Hz/s, offset to 30 Hz, per-sample impulse probability from 0.01% to 1% and noise-amplitude multiplier from 4× to 30×. A separate burst control spreads hits over ten contiguous samples (5 ms) at matched expected occupancy. A memoryless Rapp p=2 PA varies the saturation level relative to unit input peak from +6 to −6 dB. The AM/PM curve is θ × 2p/(1+p) at normalized input power p, with θ from 0° through 90°. The PA operates before the channel, and output power is retained. At the original saturation level the unit peak loses 1.51 dB. Pairwise tests cross two doses per family and two static offsets with drift. In the pair plot, 10× means 0.1% hits, 30× means 1% hits, and −6 dB PA includes 45° AM/PM. The reference three-way setting is 0.5 Hz/s, 0.1% at 10×, 0 dB saturation and zero AM/PM.
- The original anchor draws reproduce every stored HF250 DATA/15-byte ACK byte-exact flag. For these rows the analysis also checks all 21 stock HF250 object counts, medians and p95s against #90. The object clock and four-attempt retry cap come from the same reassembler. Each 400-object cell resamples its physical trace bank. Wilson intervals and paired bootstrap differences for objects are conditional on that bank. Draws are independent across fragment attempts, except for #90’s alternating channel selection. Receiver process time is measured separately from link time. [Paired physical outcomes](../../tools/sim/quill/stress/traces.csv.gz) · [Analysis](../../tools/sim/quill/stress/summarize.py)

Use Python 3.12, NumPy 2.5.5, SciPy 1.18.1, Numba 0.68.1 and Matplotlib 3.11.2. From the repository root, this reproduces the committed tables and plots from the stored physical outcomes.

```sh
s=tools/sim/quill/stress
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/quill-mpl
mkdir -p /tmp/hf250-results
python "$s/summarize.py" "$s/traces.csv.gz" --out /tmp/hf250-results
cmp /tmp/hf250-results/objects.csv "$s/objects.csv"
cmp /tmp/hf250-results/stages.csv "$s/stages.csv"
python "$s/plot.py" --data /tmp/hf250-results/stages.csv --out /tmp/hf250-results
```

Regenerate the waveforms with the commands below. CPU measurements vary with machine and load. Randomness for the main matrix, receiver alternatives and direct transfers uses separate fixed seeds. The marker retry was piloted on twelve original #90 stress draws before independent evaluation.

```sh
python "$s/sweep.py" matrix > /tmp/hf250-matrix.csv
python "$s/sweep.py" anchors > /tmp/hf250-anchors.csv
python "$s/summarize.py" /tmp/hf250-matrix.csv /tmp/hf250-anchors.csv --out /tmp/hf250-results
python "$s/mechanism.py" > /tmp/hf250-mechanism.csv
python "$s/validation.py" objects > /tmp/hf250-direct.csv
python "$s/validation.py" null > /tmp/hf250-null.csv
```
