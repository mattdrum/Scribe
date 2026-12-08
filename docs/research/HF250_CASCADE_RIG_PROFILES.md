# HF250 receiver cascade on HF rig profiles

**Python reference, PR #96.** The receiver tries the stock decoder, fits a linear drift between the existing preamble and postamble, then attempts decision-directed tracking of the original samples. It accepts the first transport-CRC-valid frame of the scheduled length. Valid stock DATA or ACK uses one decode. An unacquired burst uses zero. Each eligible retry runs at most once, including after a header/FEC failure that produces no CRC-valid candidate. Three is the per-burst cap. Nothing on air changes and old receivers stay compatible. [Receiver](../../quill/modem/hf250.py) · [File-session receive path](../../quill/modem/lanes.py) · [Package E](HF250_RECEIVER_HARDENING.md)

**The digital-ready profile is the primary target. Cold IC-718 support depends on maintaining tuning throughout a transfer.** The cascade delivered 256/256 and 256/256 complete 2 KiB objects on the digital-ready AWGN control at +6 and −6 dB. With Doppler and fading the counts were 256/256 and 256/256. For this review “essentially perfect” means at least 99% observed complete-object delivery in a cell. Even 256/256 has a 98.57% two-sided 95% lower confidence limit. These simulations assess the specified trajectories and do not certify every physical rig.

The cold IC-718 with one initial tuning adjustment and the path overlay delivered 35/256 and 35/256 complete 2 KiB objects. A good first burst does not establish cold-start support through an eight-minute transfer. Measure the actual pair and evaluate receive-side frequency updates between bursts before committing to unattended cold-start operation.

## Equipment and propagation models at 10 MHz

| Profile | Published basis | Implemented trajectory and limits |
| --- | --- | --- |
| Digital-ready, IC-7300 class | Icom specifies frequency stability within ±0.5 ppm, equivalent to ±5 Hz per endpoint at 10 MHz. | Each endpoint has an independent static term in ±2.5 Hz and an exponentially relaxing thermal term initially in ±2.5 Hz. Together they respect ±5 Hz. Thermal time constants of 180–900 s and uniform draws are modeling choices. The bounds alone do not specify a drift rate. [IC-7300 specifications](https://www.icomjapan.com/lineup/products/IC-7300EUR/) |
| IC-718 without the optional high-stability crystal | Icom gives ±200 Hz from one minute to one hour after power-on, then ±30 Hz/h at 25 °C. The first minute has no specified bound. | A burst at model time zero corresponds to the one-minute mark. Each endpoint independently relaxes from a signed value in ±200 Hz toward its warm frequency with a 180–900 s time constant. This is an envelope-compatible cold-start family, **not measured IC-718 population data**. The blind case assumes the dial was accurate when warm. The centered case removes the initial pair offset once, leaving a uniform ±3 Hz alignment error. Both LOs continue to move during subsequent packets. [IC-718 specifications](https://www.icomjapan.com/lineup/products/IC-718/) |
| Path overlay on either rig | A published 10 MHz WWV skywave measurement shows a roughly ±1.5 Hz Doppler excursion. ITU-R F.1487 provides the mid-latitude moderate fading preset. | A common sinusoidal frequency offset with 1.5 Hz amplitude, independent phase and 600–3,600 s period models slow wander. The periods are sensitivity assumptions. Independent equal-power Watterson taps at 0 and 1 ms use 0.5 Hz full two-sigma Doppler spread. Mean carrier shift and stochastic tap spread are distinct. The path-free control uses AWGN. [Lombardi, QST, Fig. 3](https://www.arrl.org/files/file/QST/This%20Month%20in%20QST/2023/03%20mar%2023/QST%202023-03%20Lombardi.pdf) · [ITU-R F.1487, Annex 3](https://www.itu.int/rec/R-REC-F.1487/en) |

Instantaneous offset is sender LO minus receiver LO plus path Doppler. The reverse ACK swaps station roles, retains the path shift and starts 19.116 s after DATA onset. The station parameters persist within a trial. Both SNRs use the same underlying noise and fading for comparison. The SNR reference is peak power to noise in 2,500 Hz, consistent with #90. These 10 MHz figures do not establish coverage over every amateur band. For example, opposite ±0.5 ppm errors at 28 MHz can differ by 28 Hz before any path shift. [Oscillator functions and measured-curve replay](../../tools/sim/quill/cascade/profiles.py)

## Complete-object delivery with fixed station pairs

Each entry reports **complete 2 KiB receiver deliveries out of 256 station pairs**, with a 95% interval for delivery probability. The downloadable table includes 200 B, 500 B and 2 KiB, plus median and 95th-percentile time on completed objects. [All fixed-pair results](../../tools/sim/quill/cascade/fixed_pair_objects.csv)

| Rig and path | SNR | Stock | Stock + marker | Stock + tracking | Cascade |
| --- | --- | --- | --- | --- | --- |
| Digital-ready | +6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| Digital-ready | -6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| Digital-ready + path | +6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| Digital-ready + path | -6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| IC-718, centered once | +6 dB | 35 (9.7–18.5%) | 34 (9.4–18.1%) | 34 (9.4–18.1%) | 34 (9.4–18.1%) |
| IC-718, centered once | -6 dB | 35 (9.7–18.5%) | 35 (9.7–18.5%) | 35 (9.7–18.5%) | 35 (9.7–18.5%) |
| IC-718, centered once + path | +6 dB | 34 (9.4–18.1%) | 35 (9.7–18.5%) | 35 (9.7–18.5%) | 35 (9.7–18.5%) |
| IC-718, centered once + path | -6 dB | 33 (9.0–17.6%) | 35 (9.7–18.5%) | 35 (9.7–18.5%) | 35 (9.7–18.5%) |
| IC-718, blind | +6 dB | 158 (55.5–67.7%) | 154 (53.9–66.2%) | 159 (55.9–68.1%) | 159 (55.9–68.1%) |
| IC-718, blind | -6 dB | 161 (56.7–68.8%) | 158 (55.5–67.7%) | 166 (58.7–70.7%) | 166 (58.7–70.7%) |
| IC-718, blind + path | +6 dB | 154 (53.9–66.2%) | 151 (52.7–65.1%) | 152 (53.1–65.4%) | 152 (53.1–65.4%) |
| IC-718, blind + path | -6 dB | 147 (51.1–63.6%) | 145 (50.3–62.8%) | 144 (49.9–62.4%) | 146 (50.7–63.2%) |

Payload length matters. At −6 dB the digital-ready + path cascade delivered 256, 256 and 256 out of 256 for 200 B, 500 B and 2 KiB. With the once-centered cold IC-718 + path, those counts were 231, 108 and 35. These are separate complete objects sharing the same 256 station-pair draws.

Each cell draws 256 independent pairs of oscillators, random information bytes and channel realizations. Both SNRs and all policies share those draws. Oscillator age advances with every 25.688 s DATA/response slot, including lost responses. Each slot measures exact physical decoding of a representative full compact DATA and a reverse ACK when required. Within a trial their bytes stay fixed so the policies share the same channel probes. The M2 replay applies those exactness outcomes to its round-robin fragments and cumulative bitmap, stopping an individual timeline at receiver delivery or its four-attempt cap. This retains the payload-class assumption from #90. It does not physically encode every distinct last-fragment length or bitmap. Fades and noise are redrawn between slots. In the blind cold-start model the radios converge toward their warm calibration. The 16-fragment first transfer of a 2 KiB object can continue trying for many more slots than the two fragments of a 200 B object. This gives the blind pair time to enter the search window and explains why the larger blind object can have higher observed delivery. A cold pair centered once instead warms away from its initial alignment. The two transfers making up 2 KiB share their station clocks. A first transfer needs sender confirmation before the second can start. Intervals in this section are two-sided exact binomial intervals over complete independent pair trials. [Object clock and signal generator](../../tools/sim/quill/cascade/persistent.py) · [All payload sizes and intervals](../../tools/sim/quill/cascade/fixed_pair_objects.csv) · [Fixed-pair experiment run](https://github.com/mattdrum/Scribe/actions/runs/47610051584)

## Single scheduled bursts and drift headroom

Exact DATA bursts out of 256 independent physical draws per cell, followed by two-sided 95% Clopper–Pearson intervals. The reverse ACK uses its own channel realization. All ACK rates are in the physical CSV. [DATA and ACK](../../tools/sim/quill/cascade/physical.csv)

| Condition | SNR | Stock | Stock + marker | Stock + tracking | Cascade |
| --- | --- | --- | --- | --- | --- |
| Digital-ready | +6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| Digital-ready | -6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| Digital-ready + path | +6 dB | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| Digital-ready + path | -6 dB | 253 (96.6–99.8%) | 253 (96.6–99.8%) | 255 (97.8–100.0%) | 255 (97.8–100.0%) |
| IC-718, centered once | +6 dB | 71 (22.3–33.7%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) | 256 (98.6–100.0%) |
| IC-718, centered once | -6 dB | 60 (18.4–29.1%) | 256 (98.6–100.0%) | 255 (97.8–100.0%) | 256 (98.6–100.0%) |
| IC-718, centered once + path | +6 dB | 58 (17.7–28.3%) | 255 (97.8–100.0%) | 251 (95.5–99.4%) | 256 (98.6–100.0%) |
| IC-718, centered once + path | -6 dB | 54 (16.3–26.6%) | 242 (91.0–97.0%) | 193 (69.6–80.5%) | 248 (93.9–98.6%) |
| IC-718, blind | +6 dB | 17 (3.9–10.4%) | 23 (5.8–13.2%) | 27 (7.1–15.0%) | 27 (7.1–15.0%) |
| IC-718, blind | -6 dB | 16 (3.6–10.0%) | 23 (5.8–13.2%) | 27 (7.1–15.0%) | 27 (7.1–15.0%) |
| IC-718, blind + path | +6 dB | 18 (4.2–10.9%) | 24 (6.1–13.6%) | 25 (6.4–14.1%) | 25 (6.4–14.1%) |
| IC-718, blind + path | -6 dB | 17 (3.9–10.4%) | 24 (6.1–13.6%) | 23 (5.8–13.2%) | 25 (6.4–14.1%) |

For the path overlay at the first DATA onset, the digital profile has a sampled 95th-percentile absolute offset of 5.74 Hz and slope of 0.0124 Hz/s. Its fastest sampled net slope is 0.0219 Hz/s. For a centered cold IC-718 pair with the same path, the corresponding initial slope is 0.773 Hz/s at the 95th percentile and 1.235 Hz/s at the sampled maximum, close to the marker estimator’s ±1.25 Hz/s clamp. The receiver’s nominal coarse search is ±15 **physical** Hz; the implementation also makes a local refinement. The centered cold IC-718 starts inside the search window, but centering once does not stop either reference warming. After 120 s only 84/256 centered pairs with the path overlay remain within ±15 Hz. After 481 s only 29/256 remain there. The search-window counts describe geometry, not decoded packets. A wider blind search, receiver-side re-centering between bursts, or waiting for stabilization are separate hypotheses requiring measurement. [Offset and slope quantiles across time](../../tools/sim/quill/cascade/profile_margin.csv)

## Engineering stress controls

Exact DATA bursts out of 256 physical draws under the earlier engineering controls, with 95% intervals.

| Condition | SNR | Stock | Stock + marker | Stock + tracking | Cascade |
| --- | --- | --- | --- | --- | --- |
| Linear 0.50 Hz/s | +6 dB | 0 (0.0–1.4%) | 250 (95.0–99.1%) | 246 (92.9–98.1%) | 255 (97.8–100.0%) |
| Linear 0.50 Hz/s | -6 dB | 0 (0.0–1.4%) | 241 (90.5–96.7%) | 185 (66.3–77.7%) | 253 (96.6–99.8%) |
| Warm-up control | +6 dB | 0 (0.0–1.4%) | 49 (14.5–24.5%) | 250 (95.0–99.1%) | 251 (95.5–99.4%) |
| Warm-up control | -6 dB | 0 (0.0–1.4%) | 27 (7.1–15.0%) | 182 (65.1–76.6%) | 189 (68.0–79.1%) |
| Wander control | +6 dB | 0 (0.0–1.4%) | 16 (3.6–10.0%) | 248 (93.9–98.6%) | 249 (94.4–98.9%) |
| Wander control | -6 dB | 0 (0.0–1.4%) | 8 (1.4–6.1%) | 162 (57.1–69.2%) | 165 (58.3–70.3%) |
| Combined stress | +6 dB | 0 (0.0–1.4%) | 251 (95.5–99.4%) | 251 (95.5–99.4%) | 256 (98.6–100.0%) |
| Combined stress | -6 dB | 0 (0.0–1.4%) | 217 (79.8–88.9%) | 124 (42.2–54.7%) | 231 (85.9–93.6%) |

The linear and combined controls use the Package E upper requested rate of 0.5 Hz/s, within the initial slope range of some two-ended cold IC-718 examples and far above the digital model. “Warm-up control” steps from ±0.5 to ±0.05 Hz/s halfway through the burst. “Wander control” has 2 Hz amplitude and a 20 s period, with slope magnitude up to 0.628 Hz/s; this is much faster than the cited-path model’s maximum 0.0157 Hz/s sinusoidal slope. Combined stress adds the earlier impulse/PA settings to linear drift. These controls use moderate Watterson fading and ±8 Hz initial offset. Their results locate algorithm limits; equipment support is assessed from the rig and fixed-pair tables. [Every linear point at 0.025 Hz/s spacing and the ceiling extension](../../tools/sim/quill/cascade/physical.csv)

The companion #90-style M2 table uses the same per-burst rates but redraws a physical pair on each attempt in 10,000 paired replays per cell. Comparing it with the fixed-pair results shows how reacquisition assumptions affect cold-oscillator claims. Its probability bounds propagate physical-sample uncertainty as in Package E. [Independent-attempt object replay, 200 B, 500 B and 2 KiB](../../tools/sim/quill/cascade/objects.csv)

## CRC and resource integrity

The Python cascade produced **0 wrong accepted frames on 38,912 scheduled physical inputs**. The zero-, one-, two- and three-attempt counts were 907, 12,064, 19,153 and 6,788, respectively. Channel draws recur across sweep settings, and stages within a burst are correlated. The pooled count is a measurement, not an independent rare-event bound.

In a second population, a random payload substitution before FEC retained the original transport CRC. All 256 DATA and 256 ACK negative controls traversed the full three-stage cascade. The validator saw 503 wrong post-FEC DATA candidates and 518 wrong ACK candidates; it accepted 0 and 0. Zero false accepts in 256 independent corrupted bursts of each type gives a one-sided 95% upper bound of 1.16% per **control burst**. Several candidates can come from the same physical input. [Per-burst CRC audit](../../tools/sim/quill/cascade/crc_negatives.csv.gz) · [All measured stages](../../tools/sim/quill/cascade/trials.csv.gz)

A uniformly random wrong checksum syndrome passes IEEE CRC-32 with probability 2⁻³². The most conservative random-syndrome union estimate permits three wrong candidates per DATA slot. With at most four attempts per fragment, that gives 24, 60 and 228 CRC opportunities per 200 B, 500 B and 2 KiB object, or 5.59 × 10⁻⁹, 1.40 × 10⁻⁸ and 5.31 × 10⁻⁸ for **any wrong DATA candidate** under that model. Including an ACK check for every candidate doubles those estimates. Most slots try fewer stages, and a wrong candidate must survive additional checks to yield a wrong delivered object. The experiment cannot establish a one-in-billions field rate. M2 reassembly uses the same CRC-32 polynomial. Only some upper-layer resource paths verify an independently trusted SHA-256. The draft ADR compares mandatory expected hashes, alternate reassembly checks and current practice, with byte costs and legacy compatibility. M2 already has cumulative ACKs. [Draft integrity ADR](../adr/proposed-quill-object-integrity.md)

## Python decode cost

Median **total process CPU per burst in milliseconds**, including acquisition, every attempted decode and CRC validation. Peak RSS is in MiB across the full policy process.

| Native CPU | Python policy | +6 DATA ms | +6 ACK ms | −6 DATA ms | −6 ACK ms | Peak MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Xeon 6975P-C | Stock | 77.0 | 25.4 | 69.5 | 16.7 | 279.7 |
| Xeon 6975P-C | Stock + marker | 100.0 | 34.6 | 87.0 | 28.0 | 280.4 |
| Xeon 6975P-C | Stock + tracking | 101.9 | 35.0 | 97.3 | 28.1 | 279.9 |
| Xeon 6975P-C | Cascade | 99.6 | 34.3 | 94.9 | 29.7 | 280.5 |
| Neoverse-N2 | Stock | 84.3 | 33.0 | 85.4 | 23.2 | 240.9 |
| Neoverse-N2 | Stock + marker | 108.3 | 43.6 | 104.1 | 36.7 | 240.2 |
| Neoverse-N2 | Stock + tracking | 111.6 | 44.6 | 116.4 | 37.4 | 237.6 |
| Neoverse-N2 | Cascade | 109.3 | 44.3 | 113.5 | 39.8 | 242.6 |

The table uses eight timed whole decodes per direction/SNR group under combined stress. Each policy runs in a fresh single-threaded OpenBLAS process on the same saved fixtures. A clean frame and an extra stressed frame warm the decoder before measurement. Peak memory covers the entire process, including interpreter, scientific libraries, JIT caches and buffers. Sampling noise and different paths during warm-up can change the ordering of process peaks. These are hosted x86 and native ARM64 results. Physical Pi and Android phone timings remain open. [Raw timing and peak memory](../../tools/sim/quill/cascade/benchmark.csv) · [Native CI measurements](https://github.com/mattdrum/Scribe/actions/runs/47610051542) · [Pi, phone and RX888 commands](../../tools/sim/quill/cascade/HARDWARE.md)

## Reproduce

From the checkout root, use Python 3.12, NumPy 2.5.5, SciPy 1.18.1 and Numba 0.68.1. The CSVs are research artifacts. The shared PCM16 witnesses cover success at each stage and final rejection. The package includes no transmitter or wire-format changes.

```sh
s=tools/sim/quill/cascade
export OPENBLAS_NUM_THREADS=1
python -m pytest -q quill/modem/test_hf250.py "$s/test_measure.py" "$s/test_clocks.py"
python "$s/rig_trials.py" > /tmp/hf250-rigs.csv
python "$s/report.py" "$s/trials.csv.gz" --out /tmp/hf250-summary --fixed-pair "$s/fixed_pair_trials.csv.gz"
python "$s/false_accepts.py" > /tmp/hf250-negatives.csv
python "$s/persistent.py" cold718_path > /tmp/hf250-cold-path.csv
python "$s/margins.py" > /tmp/hf250-margins.csv
```

For the full continuous linear sweep, pass the selected `linear_...` names with `--profiles` as listed in `physical.csv`. Draw IDs are stable across invocations and `--first-draw` supports resuming a run. A 1,801-second synthetic dual-WAV test of the passive logger recovered all 1,801 valid seconds of a 16 Hz exponential offset with 0.014 Hz RMSE. Real rig warm-up, receiver gain and reference-clock uncertainties still require the on-device receive-only measurement. [Recording, quality flags and simulator replay](../../tools/sim/quill/cascade/HARDWARE.md)
