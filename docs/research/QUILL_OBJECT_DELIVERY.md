# QUILL complete-object delivery at matched bandwidth and peak power

This file-only experiment compares the existing 250-baud HF modem (HF250), 4-FSK and eight-carrier differential OFDM. A fourth profile switches between 4-FSK and OFDM using receiver feedback. All four carry the same compact DATA fragments. The experiment asks how often the **entire original object** arrives and how long that takes. The candidates remain research options. [Original screening experiment](QUILL_PHY_OPTIONS.md) · [M2 file modem](../../quill/modem/M2.md)

## Complete-object results

Each cell gives **objects delivered out of 400 / median seconds to delivery**. Timing includes retries, guards and feedback. At matched peak power, the existing HF250 modem gives the best weak-HF delivery. Fixed differential OFDM wins on strong flat links. The adaptive profile captures most of OFDM’s clean-link time saving, but its 4-FSK fallback and feedback delay both matter on changing links. [Full results, including conditional intervals and p95 times](../../tools/sim/quill/object_results.csv) · [Paired physical receiver traces](../../tools/sim/quill/object_traces.csv.gz)

| Channel and peak SNR | Object | HF250 | Fixed 4-FSK | Fixed OFDM | Adaptive |
|---|---:|---:|---:|---:|---:|
| Moderate HF, −6 dB | 200 B | 400 / 44 | 381 / 68 | 0 / — | 381 / 69 |
| Moderate HF, −6 dB | 500 B | 400 / 121 | 350 / 169 | 0 / — | 350 / 170 |
| Moderate HF, −6 dB | 2,048 B | 400 / 481 | 243 / 746 | 0 / — | 243 / 753 |
| AWGN, +12 dB | 200 B | 400 / 44 | 400 / 43 | 400 / 37 | 400 / 40 |
| AWGN, +12 dB | 500 B | 400 / 121 | 400 / 118 | 400 / 104 | 400 / 108 |
| AWGN, +12 dB | 2,048 B | 400 / 481 | 400 / 470 | 400 / 415 | 400 / 422 |
| VHF Rician, +6 dB | 2,048 B | 400 / 507 | 398 / 520 | 400 / 415 | 398 / 525 |
| 7 ms NVIS, 0 dB | 2,048 B | 400 / 481 | 398 / 545 | 0 / — | 398 / 550 |
| Moderate HF, +6 dB, drift/impulse/amplifier stress | 2,048 B | 0 / — | 275 / 670 | 0 / — | 263 / 728 |
| Alternating weak/strong, 90 s intervals | 2,048 B | 400 / 481 | 386 / 570 | 231 / 815 | 364 / 614 |

On moderate HF at −6 dB, 4-FSK trailed HF250 by 39.25 percentage points on 2,048 B objects (paired 95% interval −44.0 to −34.5). In the underlying physical sample, HF250 decoded 63/64 DATA bursts (Wilson 95% interval 91.7–99.7%), 4-FSK decoded 39/64 (48.7–71.9%) and OFDM decoded 0/64 (0–5.7%). Retries raised HF250 to 400/400 complete objects. The 4-FSK p95 arrival was 896 s against 532 s for HF250. On +6 dB VHF, fixed OFDM had a 437 s p95 against 558 s for HF250. The adaptive rule stayed in 4-FSK throughout that VHF cell because the lower-quartile receive estimate did not clear the entry threshold.

On the alternating link the adaptive sender changed mode 6.8 times per 2,048 B object on average. It spent slots trying OFDM just after the simulated link weakened. Delivery fell 9.0 points behind HF250 (paired 95% interval −12.25 to −6.25), with a 713 s p95 against 507 s for HF250. On clean +12 dB AWGN the adaptive sender switched once, after the first fragment. Its 7.49 s penalty relative to fixed OFDM comprises 2.878 s for the initial 4-FSK burst and 18 × 0.256 s for feedback.

The combined stress test changes the order. At +6 dB on moderate HF, 4-FSK delivered **275/400** large objects while HF250 and OFDM delivered zero. The forward 4-FSK receiver decoded 61/64 physical draws, but its common HF250 feedback waveform decoded only 5/64 standard ACKs. At −6 dB under the same stress, fixed 4-FSK and adaptive each delivered 198/400 of the 200 B objects and none of the 2,048 B objects. This experiment varied drift, impulses and amplifier nonlinearity together. The follow-up isolates them, tests a receiver-only correction, and repeats this object comparison. [HF250 impairment diagnosis](HF250_STRESS_DIAGNOSIS.md)

In the independent, byte-for-byte modem runs (24 objects per profile per channel, eight at each size), every profile delivered 24/24 on AWGN at +12 dB and on Rician VHF at +6 dB. In moderate HF fading at −6 dB, HF250 delivered 24/24, fixed 4-FSK and adaptive each delivered 22/24, and OFDM delivered 0/24. At 0 dB on the same HF model, OFDM delivered 4/24 and each other profile delivered 24/24.

### Where 2,048 B delivery first reached 90%

Each entry gives the lowest tested peak SNR at which at least 360 of 400 objects arrived, followed by the **median / p95 seconds** among deliveries there. The thresholds are sampled grid points. Times on one row can correspond to different SNRs. The +6 dB VHF row above gives the comparison at one common SNR.

| Channel | HF250 | Fixed 4-FSK | Fixed OFDM | Adaptive |
|---|---:|---:|---:|---:|
| Moderate HF | −9 dB, 532 / 635 | −5 dB, 620 / 721 | +3 dB, 482 / 570 | −5 dB, 626 / 728 |
| Rician VHF | −11 dB, 532 / 635 | −8 dB, 595 / 721 | +1 dB, 415 / 459 | −8 dB, 601 / 728 |

## What was matched

All DATA bursts use 2,000 complex samples/s, a unit peak envelope and an approximately 212 Hz central 99% occupied bandwidth. The shoulder widths also match to within 2 Hz in the linear simulation. The challenger symbol durations and FIR cutoffs were selected on spectra from separate calibration bytes. No error-rate result entered that selection. HF250 uses the repository's GMSK burst generator, header acquisition, soft demodulator and LDPC decoder. The challengers retain the first study's modulation and rate-1/2 IRA coding, with the code length increased for M2's 124-byte DATA block. [Physical layer comparison](../../tools/sim/quill/object_phy.py) · [Reference receiver](../../quill/research/channel/heartbeat_rx.py)

| DATA profile | Symbol interval / guard | OBW99 (Hz) | Mean-referenced −26 dB edges (Hz) | Mean dB below common peak | Burst (s) |
|---|---|---:|---|---:|---:|
| 4-FSK | 18 ms | 212.16 | −155.76 to +141.11 | 1.39 | 18.018 |
| Differential OFDM | 47 ms + 11.5 ms prefix | 212.52 | −147.95 to +147.95 | 9.14 | 15.140 |
| HF250 | Existing 250-baud framed burst | 211.64 | −149.90 to +146.97 | 0.03 | 18.616 |

Peak SNR in the tables is unit peak power divided by noise in 2,500 Hz. For example, at a nominal 0 dB, OFDM's average SNR is about −9.14 dB, while HF250's is about −0.03 dB. Average energy follows measured burst power and duration. The first study used equal mean power and different occupied widths; its thresholds answer a different question. Spectra include burst edges and use 512-sample Hann windows, 75% overlap and a 2,048-point FFT. Across 12 held-out random packets, the worst short-window levels outside ±250 Hz in the nonlinear test were −30.3, −32.8 and −37.3 dB for 4-FSK, OFDM and HF250, respectively. [Spectral results](../../tools/sim/quill/object_spectrum.csv) · [Bandwidth metric](../../quill/research/bandwidth/README.md)

## The adaptive decision and its price

The sender starts in **4-FSK**. After a valid DATA fragment the receiver estimates noise from the quiet prefix. It subtracts this estimate from the total power in half-second blocks and takes the lower quartile. This reduces the score on a fading link. It converts to a 2,500 Hz reference and adds the observed profile's calibration offset (1.4 dB for 4-FSK, 9.1 dB for OFDM). An estimate of at least **+6 dB** requests OFDM. While already in OFDM, **+3 dB** suffices to stay there. Loss of DATA or a missing/invalid acknowledgment makes the sender use 4-FSK next. These thresholds were set before scoring the held-out object trials.

The receiver returns one mode bit in a modeled extension octet before the feedback CRC. A standard 15-byte ACK takes **6.072 s** in the actual HF250 control waveform. The 16-byte adaptive ACK takes **6.328 s**, an extra **0.256 s per reserved feedback slot**, including timeouts. Fixed profiles use the same 15-byte HF250 ACK. In direct adaptive replay the receiver tries both DATA preambles and accepts a unique result with a valid bound compact-frame CRC. The forward link therefore spends no extra mode bytes. A lost ACK does not require synchronized mode state. Both decoders cost CPU. These are simulator conventions for pricing a switch.

## Channels, retry budget and scoring

- AWGN gives the flat-link control. The HF channels use ITU-R F.1487 equal-power Gaussian-Doppler taps for mid-latitude quiet (0.5 ms/0.1 Hz), moderate (1 ms/0.5 Hz), disturbed (2 ms/1 Hz) and NVIS (7 ms/1 Hz). The separate VHF model uses a fixed direct ray (80% power) and a Rayleigh echo (20%, 1 ms delay, 4 Hz Doppler spread), giving approximately 6 dB Rician K. [Channel model](../../quill/research/channel/watterson.py)
- All candidate bursts in a paired draw see the same sampled noise, taps, onset and oscillator over their common time span. Actual durations determine how much of that trace each consumes. Forward and reverse draws are independent. Onset is uniform from 0.8 to 1.2 s and constant offset is uniform from −8 to +8 Hz. The challengers search the scheduled arrival window. HF250 uses the existing buffered header search. Receivers do not receive the true offset or tap values.
- The stress cells add either sign of 0.5 Hz/s drift, independent impulsive interference (0.1% of samples at 10× baseline noise amplitude) and a Rapp p=2 amplifier with unit saturation amplitude. Their SNR labels refer to the same pre-amplifier peak and baseline noise. In a separate cold-search control all three receivers accepted zero valid compact DATA frames in 400 independent noise-only windows each. This checks the bounded search interval. It does not qualify a continuously listening modem. [Noise-window counts](../../tools/sim/quill/object_noise.csv)
- Each profile uses the same stop-and-wait experiment with two modeled 0.5 s turnaround guards, selective bitmap ACKs and four attempts per fragment. M2's compact headers, padding, binding CRC, whole-object CRC, duplicate handling and reassembly are reused. The 200 B and 500 B objects need two and five fragments. For 2,048 B, send 1,792 B and 256 B as two existing transfers, requiring confirmation of the first before starting the second. The 19 fragments count as one success only after exact concatenation. The clock starts at the first DATA burst and ends at receiver delivery of the last byte. Acquisition lead uncertainty is part of the sampled receive window. Network rendezvous and station ID time are outside this measurement. A failed ACK can still delay a later fragment or the second transfer. [M2 transport](../../quill/research/net/transport.py)
- The main table replays measured PHY outcomes. A trace is successful only when its decoded information block is byte-exact. A replay passes the original compact packet through the real reassembler on a successful draw and drops it on a failed draw. Paired alternatives use the same draw index for each fragment/attempt. Draws are independent across packets; slow inter-packet fading correlation could change retry tails. The alternating case selects moderate HF at −6 dB or AWGN at +12 dB in successive 90 s intervals, with random starting phase. A burst uses the state at its start. The sender sees only feedback.
- There are 45,520 physical receiver outcomes, 259,200 object/profile replays across 54 scenarios, and 384 separate direct end-to-end checks. Each object cell contains 400 paired replays. The broad grid uses 64 independently simulated forward/reverse draws per channel and SNR. The finer sweeps in moderate HF and Rician VHF use 400 independent physical draws per SNR, with 1 dB spacing within each cluster of test points. The CSV gives Wilson 95% intervals for object delivery and a paired bootstrap difference from HF250 in percentage points. These intervals are conditional on the measured trace bank. They exclude finite-bank uncertainty, especially in the 64-draw cells. The median and 95th percentile are for delivered objects. Empty timing fields mean none completed.
- Direct replay separately generates every DATA and ACK waveform from the actual object or bitmap, demodulates both directions and compares the reconstructed bytes. Eight independent seeds cover four channel/SNR settings, three sizes and all four policies. These trials check the trace abstraction and mode signaling with real bytes. [Direct object results](../../tools/sim/quill/object_direct.csv)

## Reproduction

Use the Python 3.12 environment and NumPy, SciPy and Numba versions in the original study. From the repository root:

```sh
export OPENBLAS_NUM_THREADS=1
sim=tools/sim/quill
python "$sim/object_experiment.py" objects "$sim/object_traces.csv.gz" > /tmp/objects.csv
cmp /tmp/objects.csv "$sim/object_results.csv"
```

To regenerate the underlying physical trials and independent checks:

```sh
python "$sim/object_experiment.py" trace > /tmp/broad.csv
python "$sim/object_experiment.py" trace --channel mid_moderate --snr -10 -9 -8 -5 -4 -3 1 2 3 --draws 400 --seed 3188 > /tmp/fine.csv
python "$sim/object_experiment.py" trace --channel mid_moderate mid_nvis vhf_rician --snr -6 6 --stress --draws 64 --seed 3189 > /tmp/stress.csv
python "$sim/object_experiment.py" trace --channel vhf_rician --snr -11 -10 -9 -8 -7 1 2 3 --draws 400 --seed 3190 > /tmp/vhf.csv
python "$sim/object_experiment.py" objects /tmp/broad.csv /tmp/fine.csv /tmp/stress.csv /tmp/vhf.csv > /tmp/objects.csv
python "$sim/object_validation.py" spectrum > /tmp/spectrum.csv
python "$sim/object_validation.py" noise > /tmp/noise.csv
python "$sim/object_validation.py" direct > /tmp/direct.csv
```

Receiver CPU samples in the trace file are host process milliseconds per attempted decode. On an x86-64 Xeon Platinum 8573C, median process times per attempted DATA decode across the broad grid were 9.1 ms for 4-FSK, 16.2 ms for OFDM and 62.9 ms for HF250 (first four draws excluded for warm-up). Missed acquisitions count as attempts. Native ARM timing and continuous-search load remain unmeasured. The spectrum and channel results describe digital baseband simulations. SMPL retains first post-alpha priority.

## Research recommendation

1. **Keep HF250 as the weak-HF reference.** It has the highest complete-object delivery in moderate fading at the weakest useful levels, and its constant-envelope signal makes good use of peak power.
2. **Carry fixed differential OFDM forward as the strong-link challenger.** Its shorter bursts pay off on flat and sufficiently strong VHF links. Report both completion probability and tail time when assessing a new receiver.
3. **Retain 4-FSK as the weak-link control for challenger experiments.** It costs less receiver CPU and led the combined drift/impulse/amplifier test. Check its performance under each impairment separately and test the return channel before considering it for drift-prone links.
4. **Defer the tested adaptive profile.** It spends an extra feedback octet even when it stays in one mode. If the work resumes after SMPL, first compare HF250 fallback plus OFDM against fixed HF250 using persistent channel traces, and calibrate a switch on independent training data. Native ARM receive timing would also help establish the cost of trying both preambles. Any QUILL V1 selection remains with Matthew.
