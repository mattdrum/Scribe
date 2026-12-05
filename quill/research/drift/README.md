# F4 carrier drift and frame edges

All experiments are software-only and isolated from SCRIBE. Baseline is the GM25 path at `ef465c915bf0ea8eec21203d33331cacff07ba41`: 500 binary GMSK symbols/s, BT 0.25, 8 pilot symbols per 64, IRA LDPC rate 0.32 and 8,096 information bits (1,000 payload bytes plus 12 overhead bytes). SNR is referenced to 2,500 Hz. Fading in this directory is the *legacy* two-tap process, with 2 ms separation and the baseline Doppler parameter, not a standards-conformant F.1487 implementation. See [baseline implementation](https://github.com/mattdrum/Scribe/tree/ef465c915bf0ea8eec21203d33331cacff07ba41/quill/real), including its [legacy threshold table](https://github.com/mattdrum/Scribe/blob/ef465c915bf0ea8eec21203d33331cacff07ba41/quill/real/results_tables.md).

## Reproduce

From the checkout root, after installing `quill/requirements.txt`:

```sh
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/tmp/quill-mpl NUMBA_CACHE_DIR=/tmp/quill-numba PYTHONDONTWRITEBYTECODE=1
cd quill/research/drift
python drift_sweep.py --frames 48 --fd 0 --snr -11 -10.5 -10 -9.5 --output drift_awgn.json
python drift_sweep.py --frames 48 --fd 1 --snr -9 -8.5 -8 -7.5 -7 --output drift_fading.json
python framing.py --frames 100 --snr -14 -12 -10 -8 -6 -4 -2
python postamble.py
python summarize.py
python -m unittest -v
```

Each output JSON includes raw counts and the same basename PNG summarizes them. The two receivers at each drift point see exactly the same frame and noise; for a given invocation the RNG stream is also paired across drift rates. Startup takes time because the baseline allocates an 8,096-bit IRA graph, and low-SNR points run the full 60-iteration LDPC decoder. The fixed seeds are in the scripts.
Reference environment: Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, Numba 0.68.1, Matplotlib 3.10.8.

## Drift correction

Legacy curves put 10%-MER thresholds at −10.2 and −9.9 dB with 0.1 and 0.5 Hz/s AWGN, and at −8.1 and −7.1 dB with the 1 Hz fading setting: respectively +0.3 and +1.0 dB. The new comparison also includes random ±25 Hz CFO, modeled phase/frequency noise, 50 ppm sample clock, and the same acquisition pass for both receivers. Acquisitions use the legacy 2.15 quality threshold; the simulator counts an estimate outside ±4 ms and ±2 Hz as failed. Those are scoring guards, not knowledge passed to the drift estimator.

Current receiver tracks symbol-level phase after matched filtering. A long burst at 0.5 Hz/s can walk by about 30 Hz, with roughly 900 cycles of accumulated quadratic phase relative to the initial carrier: at 60 s, `0.5 a t² = 900`. The second receiver first removes a fitted carrier at sample level, then calls the original receiver unchanged. For delay-bank pilot observations P:

```
Delta = 64 / 500 = 0.128 s
C_m = sum_delay overline(P_(m-1,delay)) * P_(m,delay)
t_m = midpoint of the pilot pair
a_hat = argmax_a |sum_m C_m exp(-j 2 pi Delta a (t_m - t_center))|
```

The complex phase of the aligned sum gives residual frequency at center time, initially modulo 1/Delta = 7.8125 Hz. Convert it back to the burst start and select the alias nearest the preamble CFO. The effective correction is `exp(-j2π(fhat_res*t + a_hat*t²/2))`. Each C is capped at the 95th percentile magnitude; the −1.25…+1.25 Hz/s search uses 0.01 steps and local parabolic maximizer refinement. No transmitted data, injected drift, or true time offset is supplied to this estimator. Adjacent pilot products avoid directly unwrapping low-quality phases; [Morelli/Mengali's burst CFO paper](https://arpi.unipi.it/handle/11568/49067) is background on data-aided frequency estimation, not this chirp estimator.

This is a **buffered** 60-second frame fit and a linear-drift hypothesis, not a streaming fix. Nonlinear warm-up, jump in drift, near-edge front-end filtering, mixed-user interference, out-of-search slopes and short packets need testing. A bad chirp fit can damage a packet: use CRC-gated baseline fallback, and add a low-coherence rejection threshold after separate training/validation. A buffered F4 result does not establish viability for 2-second chat.

## Preamble, header and postamble candidates

- Preserve the 56×20 ms Costas preamble. Smooth instantaneous frequency with a 2 ms Gaussian standard deviation and ramp RF amplitude over the first 20 samples (10 ms, sin²). Keep the existing coarse STFT bank and switch only the fine template; the experiment shares the same impairment/noise seed between candidates. Do not equate this baseband spectral result with a transmitter spectral certification.
- At 500 symbols/s, 0.88 s holds 440 symbols: ten 44-symbol blocks, each with eight pilots and 36 data symbols. Candidate word: 2 version bits, 2 profile bits, and 12 length/type-specific bits (experiment instead randomizes the whole 16-bit word), followed by CRC-16/CCITT-FALSE (init FFFF). The legacy receiver did not decode a header; the simulated comparator is a proposed 10× soft repetition code with four filler symbols per block.
- Stronger candidate: terminate a rate-1/2 K=7 (171,133 octal) encoder with six tail bits. That gives 76 coded bits from 32+6 input bits. Map four complete copies plus 56 of the 76 bits to the 360 positions and interleave once across all ten blocks. Estimate four complex taps from each pilot run, Wiener-smooth across blocks, do baseline-style BCJR soft demodulation, add repeated LLRs, Viterbi-decode and CRC-check. The encoder uses [CCSDS generator polynomials](https://ccsds.org/Pubs/131x0b5.pdf#page=26) but the modulation, parity polarity, framing and interleaver are QUILL-specific, so this is not a CCSDS wire format. Do not publish the RNG-generated research interleaver as a wire specification; publish an explicit table or algorithm after choosing the header.
- Postamble: reverse the first seven Costas tones (0.14 s), smooth the same way and apply the 10 ms ramp at the final edge. Both simulated pre-to-header, header-to-data and data-to-post junctions align phase. Isolated edge spectra use the same analysis window at the *interior* boundary for both candidates to avoid attributing artificial on/off transients to smoothing. Power beyond ±250 Hz is an integrated ratio to total marker power, not the legacy full-packet ACPR or a field measurement.
- Post detection is a scheduled diagnostic, not a decode requirement: assume an expected end within ±8 ms and a tracker already within ±2 Hz of actual end carrier. Search a ±20 ms local timing window in 1 ms steps and ±4 Hz in 2 Hz steps; highest normalized squared correlation must exceed 0.05 (0.10 also measured) and fall within ±4 ms of truth for a hit. The postamble experiment simulates just the post inside the gate (no adjacent payload energy/co-channel traffic); its null is Gaussian noise. These results cannot establish operational false alarm rates.

## Timing implications

Preamble + header + post total 2.14 s before any payload or TX/RX guard. A 32-byte payload alone at the long F4-constrained net rate of `500 × (56/64) × 0.32 /8 = 17.5 B/s` needs at least 1.83 s before small-block FEC loss and packet headers. Thus 2–3 s is unsuitable for cold short messages using full F4 acquisition. Use separately tested synchronized short control/chat bursts, or revise the target. The 0.14 s marker should remain optional for end detection; length, assigned slot, and payload CRC are stronger end conditions.

The original acquisition null observation of 0/20,000 means an observed rate of zero, not a demonstrated upper bound of 1/20,000; the approximate one-sided 95% bound is 3/20,000, and an unmodeled interferer is a different null.

## Measured framing results

100 trials per condition, 0.5 Hz/s drift, random initial CFO ±25 Hz, modeled phase noise and 50 ppm sample-clock mismatch. Header success is joint through acquisition and exact CRC-valid word, not conditional on a good preamble:

| Channel/SNR₂₅₀₀ | Smooth-preamble acquisition, coded branch | Repetition header | Convolutional header |
|---|---:|---:|---:|
| AWGN, −12 dB | 97/100 | 24/100 | 85/100 |
| AWGN, −10 dB | 100/100 | 71/100 | 95/100 |
| 1 Hz, −10 dB | 97/100 | 36/100 | 73/100 |
| 1 Hz, −8 dB | 97/100 | 50/100 | 83/100 |
| 1 Hz, −6 dB | 99/100 | 74/100 | 95/100 |
| 2.5 Hz, −8 dB | 99/100 | 69/100 | 92/100 |

The repetition comparison uses the same smoothing but a different residual waveform during acquisition near the preamble boundary. Therefore the acquisition metric is not guaranteed identical per paired frame. Short-header trials do not also decode the 1,000-byte payload.

| Edge | Hard OBW99 | Smooth OBW99 | Hard power outside ±250 Hz | Smooth power outside ±250 Hz |
|---|---:|---:|---:|---:|
| Preamble | 364 Hz | 349 Hz | −25.65 dBc | −44.23 dBc |
| Postamble | 406 Hz | 352 Hz | −23.24 dBc | −42.64 dBc |

A smoothed preamble is a good bench candidate, not a release decision. Its acquisition was 96/100 vs 98/100 for hard in the 1 Hz −8 dB repetition branches. Test the hard/smooth acquisition false-alarm thresholds separately with a much larger null set including other modes, impulsive noise and adjacent transmitters.

At the 0.05 detection threshold, smoothed postamble 200-trial hits were 200/200 in −10 dB AWGN, 183/200 at −8 dB in the 1 Hz model, and 174/200 at −8 dB in the 2.5 Hz model. One of 10,000 noise windows fired in each of the hard and smooth nulls. For a single normalized matched correlation under IID circular Gaussian noise with L=280 samples, the tail is `(1-q)^(L-1)`; the search union bound at q=0.05 is `205 × .95^279 ≈ 1.24e−4`. The bound does not assume independent grid hypotheses; overlapping samples and on-air interferers are reasons not to treat the null experiment as a field false-alarm rate.

**Recommendation:** Use the convolutional candidate as the current long-frame header baseline, with no required postamble acquisition. Do not promote that header to protocol freeze: at −8 dB in the baseline 1 Hz model the header alone lost 17 frames even before payload decoding. Separate robust scheduled control from F4 bulk data, and next compare the integrated frame and stronger/longer control choices around the measured payload 10%-MER points.

## Measured carrier-drift results

Representative rows from the 48-frame paired sweeps. Values are successfully decoded entire messages; acquisition failures count as errors.

| Channel/SNR₂₅₀₀ | Drift | Baseline | Chirp-corrected | Only corrected / only baseline |
|---|---:|---:|---:|---:|
| AWGN, −10.5 dB | 0.5 Hz/s | 8/48 | 20/48 | 13 / 1 |
| AWGN, −10.0 dB | 0.1 Hz/s | 48/48 | 48/48 | 0 / 0 |
| AWGN, −10.0 dB | 0.5 Hz/s | 43/48 | 48/48 | 5 / 0 |
| 1 Hz, −9.0 dB | 0.5 Hz/s | 1/48 | 7/48 | 6 / 0 |
| 1 Hz, −8.5 dB | 0.5 Hz/s | 20/48 | 24/48 | 5 / 1 |
| 1 Hz, −8.0 dB | 0.1 Hz/s | 44/48 | 45/48 | 1 / 0 |
| 1 Hz, −8.0 dB | 0.5 Hz/s | 38/48 | 45/48 | 7 / 0 |

At −8 dB in the fading model the fit recovered seven entire messages and reproduced the corrected 0.1 Hz/s count. That is a strong candidate for the simulated linear drift, not proof of zero penalty: the exact paired test is p=0.015625 **at that point**, unadjusted for the other SNR cells. At −10.5 dB AWGN it also regressed one baseline success; keep baseline decode available when the candidate fails a CRC. The per-point raw paired counts and slope-error distributions are in the JSONs. The grid is coarse and sample counts modest; use interpolated crossings only as descriptive summaries, not as sensitivity specifications.

| Channel | Baseline 0.1 Hz/s | Baseline 0.5 Hz/s | Corrected 0.5 Hz/s |
|---|---:|---:|---:|
| AWGN interpolated 10% MER | −10.07 dB | −9.98 dB | −10.09 dB |
| Legacy 1 Hz fading interpolated 10% MER | −8.02 dB | −7.57 dB | −8.04 dB |

The observed uncorrected penalty in this rerun is about 0.1 dB AWGN and 0.45 dB fading, smaller than the legacy 0.3 and 1.0 dB estimates. The corrected and reference crossings were in the same tested SNR interval; the decimal places only make the interpolation reproducible. They are not sub-tenth-dB precision claims.

## CRC-gated drift retry

At +0.5 Hz/s the sample-level correction recovered 10 additional clean
frames and 11 additional faded frames in a fresh paired experiment. On the
1 Hz channel, increasing drift from +0.1 to +0.5 Hz/s cost 11 first-pass
decodes. With the retry enabled, the difference was two frames (59 vs 57).
These are fixed-SNR observations. The earlier sweep above provides the
interpolated threshold comparison.

| Channel, SNR in 2,500 Hz | Drift (Hz/s) | First-pass correct | Recovered on retry | Total correct |
| --- | ---: | ---: | ---: | ---: |
| AWGN, −10 dB | +0.1 | 61/64 | 1 | 62/64 |
| AWGN, −10 dB | +0.5 | 53/64 | 10 | 63/64 |
| AWGN, −10 dB | −0.5 | 64/64 | 0 | 64/64 |
| Legacy 1 Hz fade, −8 dB | +0.1 | 57/64 | 2 | 59/64 |
| Legacy 1 Hz fade, −8 dB | +0.5 | 46/64 | 11 | 57/64 |
| Legacy 1 Hz fade, −8 dB | −0.5 | 55/64 | 2 | 57/64 |

The buffered receiver uses the acquired timing and frequency and a metric
threshold of 2.15. It first tries the legacy 60-iteration IRA decoder. A
converged codeword with a valid CRC is delivered immediately. On failure,
the receiver estimates drift from the full burst's pilots, de-rotates the
samples and repeats the same decoder and CRC check. Only the scorer has
the transmitted bytes. All 384 preambles triggered and every accepted body
matched its transmitted bytes. False-accept rates under interference and
performance under nonlinear drift remain open. [Per-frame outcomes](crc_drift.csv) ·
[Recovery plot](../plots/crc_drift.png)

The research block holds 1,008 random opaque bytes and a four-byte,
big-endian IEEE CRC-32 computed over them. This preserves F4's 8,096
information bits and 59.856 s frame duration. The PHY header slot contains
the legacy placeholder. The experiment pairs payload, initial carrier offset
(uniform ±25 Hz), phase noise, 50 ppm clock error and channel/noise draws
across drift rates using NumPy seed components (73312, fading parameter,
frame index 0–63). The two signs use the same 64 underlying draws per channel.

Run in this directory with Python 3.12 and the packages pinned in
`../ldpc/requirements.txt`. The waveform interleaver uses seed 7 and
the IRA graph uses seed 0.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export NUMBA_CACHE_DIR=/tmp/quill-baseline-run/numba
python -m unittest -v
python crc_drift.py --frames 64 --seed 73312
python plot_crc_drift.py crc_drift.csv ../plots/crc_drift.png
```

## Complete F4 burst

At the same 59.996 s airtime, the convolutional header improved complete
delivery by 21, 22 and 15 frames across the three 64-frame paired samples.
Keep it as the bulk-frame research candidate. At −8 dB in the legacy 1 Hz
fade, four convolutional bursts lost the header and five more lost the
body. Improving header coding alone can recover only part of that deficit.

| Channel and SNR in 2,500 Hz | Header | Burst trials | Preamble triggers | Exact CRC-valid headers | Correct deliveries | Deliveries using drift retry |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| AWGN, −10 dB | Repetition | 64 | 64 | 42 | 41 | 4 |
| AWGN, −10 dB | Convolutional | 64 | 64 | 63 | 62 | 5 |
| Legacy 1 Hz, −8 dB | Repetition | 64 | 64 | 36 | 33 | 5 |
| Legacy 1 Hz, −8 dB | Convolutional | 64 | 64 | 60 | 55 | 10 |
| Legacy 2.5 Hz, −7 dB | Repetition | 64 | 64 | 44 | 42 | 6 |
| Legacy 2.5 Hz, −7 dB | Convolutional | 64 | 64 | 60 | 57 | 8 |

Each pair shares its 16-bit header word, 1,008 opaque body bytes, initial
carrier offset (uniform ±25 Hz), start delay (uniform 0.8–2.4 s), fading
and noise. Both use +0.5 Hz/s drift, oscillator phase noise and 50 ppm
sample-clock error. The burst comprises a smoothed 1.12 s Costas preamble,
440 GMSK header symbols and the IRA-coded payload in one continuous GMSK
modulation, followed by a phase-aligned 0.14 s smoothed postamble.

The receiver searches three seconds for the preamble, applies the 2.15
metric threshold, and requires over 400 samples of prehistory for the noise
estimate. It decodes the header using the candidate coding configured for
the run. A valid CRC-16 opens the payload decoder at the same timing and
carrier estimate. The payload decoder uses the existing CRC-32 and
pilot-based drift retry. Postamble detection is optional. The scorer
checks the exact header and body bytes. Timing and carrier truth enter
only the acquisition diagnostic (within 4 ms and 2 Hz). That diagnostic
passed on 63/64 AWGN bursts and all fading bursts for both candidates.
The experiment assumes a known F4 bulk profile and fixed payload size.
[Per-frame outcomes](joint_frame.csv) · [Stage plot](../plots/joint_frame.png)

In 512 independent noise-only search windows, neither configuration
triggered. In 512 windows with a true smoothed preamble followed by
unframed random GMSK at −8 dB in legacy 1 Hz fading, 510 triggered and
zero passed either header CRC. Both candidates saw the same null inputs.
Zero accepts in 512 gives a one-sided 95% binomial upper bound of 0.58%
per search under each tested null. Adjacent transmitters, impulsive
noise, and continuous overlapping searches remain open. [Null counts](joint_null.csv)

### Reproduction

Run under Python 3.12 with the dependencies pinned in
`../ldpc/requirements.txt`. The transmitted-frame seed components are
12210, channel index (0 AWGN, 1 legacy 1 Hz, 2 legacy 2.5 Hz) and frame
index 0–63. The null seed components are 12211, input index (0 noise,
1 preamble with random symbols) and trial index 0–511. Both candidates
share the F4 interleaver seed 7 and IRA graph seed 0. The convolutional
header interleaver uses seed 8121.

```sh
cd quill/research/drift
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export NUMBA_CACHE_DIR=/tmp/quill-baseline-run/numba
python -m unittest -v
python joint_frame.py --frames 64 --seed 12210
python joint_null.py --trials 512 --seed 12211
python plot_joint_frame.py joint_frame.csv ../plots/joint_frame.png
```
