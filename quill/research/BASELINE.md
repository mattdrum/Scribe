# QUILL simulation baseline

Checkpoint 1, 3 December 2026. Tested `quill-realism` at `7d1ae8f`,
rebased from PR #4 head `b83600a` onto `main` at `bea0284`. The
`quill/` trees of `b83600a` and `7d1ae8f` were byte-identical before
the checkpoint was recorded. During the rebase, the root `.gitignore`
took main's version, dropping two QUILL-specific ignore entries from
the PR diff. All trials ran offline.

## F4 legacy receiver

F4 is the `GM25` mode, binary GMSK at 500 symbols/s with BT 0.25,
8 pilots per 64-symbol block and rate-0.32 IRA LDPC. The frame models
1,000 B of payload and 12 B of overhead in 25,300 coded bits.
`1.12 + 0.88 + 452 × 64 / 500 = 59.856` s per frame gives
16.71 payload B/s including preamble and the placeholder header slot.

These are 10% message error rate (MER) crossings, using the last
crossing from above, interpolation in log MER and a half-frame error
floor for cells with zero errors. Each SNR point has 50 frames and
counts acquisition failures as message errors. The receiver models
±25 Hz initial offset, 0.1 Hz/s drift, oscillator phase noise and 50 ppm
sample-clock error. The nominal fading labels describe the legacy
two-path model with 2 ms delay and use its original spread convention.
All SNR values are referenced to 2,500 Hz.

| Channel | Original 10% MER | Rerun 10% MER | Change | Rerun bracket, errors / frames |
| --- | ---: | ---: | ---: | --- |
| AWGN | −10.16 dB | −10.23 dB | −0.07 dB | 35/50 at −10.5 dB and 1/50 at −10.0 dB |
| Legacy 1 Hz | −8.06 dB | −8.07 dB | −0.01 dB | 20/50 at −8.5 dB and 4/50 at −8.0 dB |
| Legacy 2.5 Hz | −7.17 dB | −7.26 dB | −0.09 dB | 12/50 at −7.5 dB and 2/50 at −7.0 dB |

The table compares finite-sample estimates at the same settings.
The rerun pins Python hashing to make the trial sequence repeatable.

The original realism study reports an F4 advantage of 2.9–4.5 dB over
F3 at equal peak envelope power. The rerun covers the three F4 rig
curves used for the headline thresholds. The earlier F3 comparison and
broader legacy acquisition, PA decode and mode-selection sweeps remain
historical references. [Realism study](../REPORT.md)

The rerun of the legacy GMSK data-spectrum script reproduced 427 Hz
OBW99, 0 dB PAPR and −29.6 dBc adjacent-slot power. The independent
review reports about 494 Hz for the central 99.75% power
width and about 557 Hz for the −26 dB-from-peak PSD width. The later complete-burst
simulation tests the 500 Hz engineering target and reports a separate
mean-referenced estimate. [Independent review](REVIEW.md) ·
[Complete-burst follow-up](bandwidth/README.md)

## Research receiver and coding

| Experiment | Condition | Baseline | Candidate |
| --- | --- | ---: | ---: |
| Paired drift, messages decoded | AWGN, −10 dB, 0.5 Hz/s | 43/48 | 48/48 after buffered chirp correction |
| Paired drift, messages decoded | Legacy 1 Hz, −8 dB, 0.5 Hz/s | 38/48 | 45/48 after buffered chirp correction |
| Header decoded through acquisition | Legacy 1 Hz, −8 dB | 50/100 soft repetition | 83/100 convolutional |
| Isolated postamble detection at 0.05 threshold | Legacy 1 Hz, −8 dB | 184/200 hard marker | 183/200 smoothed |
| Frame errors at equal coded airtime | F4 AWGN, −10.5 dB | 26/48 IRA | 1/48 BG1 |
| Frame errors at equal coded airtime | F4 legacy 1 Hz, −9 dB | 32/48 IRA | 25/48 BG1 |

The drift candidate uses pilots across the complete bulk burst. In the
paired study, linear interpolation on the sampled 1 Hz MER grid puts
the legacy threshold at −8.02 dB for 0.1 Hz/s and −7.57 dB for 0.5 Hz/s.
The corrected 0.5 Hz/s threshold is −8.04 dB on that grid.
The header trial ends after header decode. The isolated postamble
detector assumes an expected end and a tracked carrier. At its 0.05
threshold it triggered on 1/10,000 Gaussian noise windows for each
template. The FEC rerun preserves the existing 60-iteration cap per
code block and known timing/CFO for the F4 comparisons. The review's
separate 200-iteration IRA trial (7/24 clean failures at −10.5 dB) is
a reason to revisit the coding comparison before assigning a sensitivity
gain. [Independent review](REVIEW.md)

## F.1487 channel spots

Four frames per condition at each of −8, 0 and +12 dB. The noise-only
holdout triggered in 3/128 search windows at an acquisition threshold
of 1.7694.

| Profile | Blind legacy F4 | Legacy F4 with known sync | Long pilot receiver | Long known-channel comparator |
| --- | ---: | ---: | ---: | ---: |
| AWGN | 12/12 | 12/12 | — | — |
| Mid-latitude quiet | 11/12 | 12/12 | — | — |
| Mid-latitude moderate | 11/12 | 11/12 | — | — |
| Mid-latitude disturbed | 12/12 | 12/12 | 12/12 | 12/12 |
| Mid-latitude disturbed NVIS, 7 ms / 1 Hz | 0/12 | 0/12 | 12/12 | 12/12 |
| High-latitude quiet | 12/12 | 12/12 | — | — |
| High-latitude moderate, 3 ms / 10 Hz | 0/12 | 0/12 | 0/12 | 12/12 |
| High-latitude disturbed, 7 ms / 30 Hz | 0/12 | 0/12 | 0/12 | 12/12 |

These counts diagnose delay and tracking failures. The longer pilot
receiver was supplied timing, CFO and differential delay. The
known-channel comparator was also supplied true fading taps. The
calibration and the spot grid cover AWGN and the seven channel presets.
[Channel study](channel/README.md)

## Net admission

The seeded sweep used `p=0.375`, 24 cycles per run, and a 20 s HF
broad window in the default periodic profile. The separate initial
design setting is `p=0.25`. The drift note and the dependency pin
already agree on NumPy 2.3.5. All three documentary corrections were
present at the incoming PR head.

Representative scenarios with 24 fully hidden stations, averaged over
12 seeds. The 24-cycle horizon gives different wall-clock times for
different cycle lengths. Join p95 is the mean per-run p95 among
successful joins.

| Profile | Broad window | Joined | Overlapping attempts | Join p95 | Goodput |
| --- | --- | ---: | ---: | ---: | ---: |
| HF, 5 lanes, 90 s | Off | 45.1% | 95.9% | 183 s | 38.44 B/s |
| HF, 5 lanes, 90 s | 20 s every 3 cycles | 91.7% | 86.4% | 1,702 s | 34.51 B/s |
| HF, 5 lanes, 90 s | 20 s every 2 cycles | 100.0% | 79.3% | 1,217 s | 32.27 B/s |
| HF, 4 lanes, 90 s | 20 s every 3 cycles | 83.7% | 87.3% | 1,660 s | 27.23 B/s |
| VHF FM, 1 lane, 15 s | 3 s every 3 cycles | 8.7% | 99.1% | 212 s | 15.23 B/s |
| VHF FM, 1 lane, 10 s | 5 s every 3 cycles | 25.3% | 97.6% | 174 s | 18.04 B/s |

The simulation assumes a cold-start cohort, instantaneous slot-aligned
carrier sensing, and short modeled hand-raise overheads (450 ms HF and
350 ms VHF). The five-lane row is a sensitivity case. The review
recommends budgeting four lanes and validating coexistence. A 3 s
slot with 2 s of sync/header and a 0.2 s guard fits six complete F4
pilot/data blocks. At the bulk code rate, `floor(6 × 56 × 0.32 / 8)`
gives 13 information bytes before link framing.

The VHF 15 s / 3 s-window cohort experiment raised admission from
8.7% with one cohort to 40.6% with four rotating callsign-hash cohorts.
Stations within each cohort still used the original contention rules.
All 12 run seeds shared the same synthetic callsign assignments.
For the VHF follow-up, test hashing the full callsign with a
beacon-advertised round number to select a guarded join slot. Change
the round number on retry to reshuffle collisions. With independently
uniform choices, `N` eligible stations and `S` slots yield an expected
`N × (1 − 1/S)^(N − 1)` singleton slots before RF losses. At `N=24`
and `S=8` that is about 1.1 per round. Compare cohort gating, slot
selection and their combination under realistic VHF burst timing.

## Reproduction

Both net CSVs (5,436 runs), the drift and framing JSONs, the four F4
coding CSVs and the channel calibration matched byte for byte. The binary
AWGN coding CSV matched after sorting rows. The channel spot grid matched
all acquisition fields and decode outcomes across 96 trial rows. Bit counts
on failed channel decodes varied. The net and drift/framing unit suites
passed all 10 tests, and the noiseless IRA, BG1 and BG2 checks passed.

The reruns used Python 3.12.14 and the pinned waveform dependencies.
Each command group starts from the repository root or explicitly
changes to its working directory. The longer groups can run in
parallel once the IRA graph caches have been prepared.
[Waveform dependencies](ldpc/requirements.txt)

```bash
quill_repo=$(pwd)
quill_run=/tmp/quill-baseline-run
python3 -m venv /tmp/quill-baseline-venv
/tmp/quill-baseline-venv/bin/python -m pip install --disable-pip-version-check \
  --no-cache-dir -r quill/research/ldpc/requirements.txt
export PATH=/tmp/quill-baseline-venv/bin:$PATH
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MPLBACKEND=Agg
export MPLCONFIGDIR="$quill_run/mpl" NUMBA_CACHE_DIR="$quill_run/numba"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$quill_run"/{net,drift,channel,ldpc,real}
(cd "$quill_repo/quill" && python -c 'from sim_fast import code_for; print(code_for(0.32).n)')
(cd "$quill_repo/quill/research/ldpc" && python compare_ldpc.py --test \
  --ira-cache "$quill_run/ldpc/ira8096.npy")
```

**Legacy F4 and spectrum.** `PYTHONHASHSEED=0` gives frame RNG seeds
3443885315, 469705964 and 1571973006 for AWGN, 1 Hz and 2.5 Hz,
respectively. The mode interleaver uses seed 7, IRA construction uses
seed 0 and pilot generation uses seed 99. The PA/spectrum waveform
uses seed 3.

```bash
cd "$quill_run/real"
PYTHONHASHSEED=0 python "$quill_repo/quill/real/sim_real.py" GM25 rig_awgn 50 \
  -12.0,-11.5,-11.0,-10.5,-10.0,-9.5,-9.0
PYTHONHASHSEED=0 python "$quill_repo/quill/real/sim_real.py" GM25 rig_1Hz 50 \
  -10.0,-9.5,-9.0,-8.5,-8.0,-7.5,-7.0,-6.5
PYTHONHASHSEED=0 python "$quill_repo/quill/real/sim_real.py" GM25 rig_2.5Hz 50 \
  -10.0,-9.5,-9.0,-8.5,-8.0,-7.5,-7.0,-6.5,-6.0
python "$quill_repo/quill/real/pa_spectrum.py"

mkdir -p "$quill_run"/{original,reread}/real/results
cp "$quill_repo"/quill/real/results/*.json "$quill_run/original/real/results/"
cp "$quill_repo"/quill/real/results/*.json "$quill_run/reread/real/results/"
cp "$quill_run/real/results"/GM25_rig_{awgn,1Hz,2.5Hz}.json "$quill_run/reread/real/results/"
(cd "$quill_run/original/real" && python "$quill_repo/quill/real/analyze_real.py" > analysis.log)
(cd "$quill_run/reread/real" && python "$quill_repo/quill/real/analyze_real.py" > analysis.log)
```

The net sweep uses seeds 0–11 in each scenario.
[Net sweep plot](plots/baseline/net_sweep.png)

```bash
cd "$quill_repo/quill/research/net"
python -m unittest -v
python net_sim.py --out "$quill_run/net" --seeds 12 --cycles 24
```

Postamble frame trials use seed 13881 and noise trials use seed 31209.
[AWGN drift plot](plots/baseline/drift_awgn.png) ·
[1 Hz drift plot](plots/baseline/drift_fading.png) ·
[Header plot](plots/baseline/framing_results.png) ·
[Postamble plot](plots/baseline/postamble_results.png)

```bash
cd "$quill_repo/quill/research/drift"
python -m unittest -v
python drift_sweep.py --frames 48 --seed 73311 --rates 0.1 0.5 --fd 0 \
  --snr -11 -10.5 -10 -9.5 --output "$quill_run/drift/drift_awgn.json"
python drift_sweep.py --frames 48 --seed 73311 --rates 0.1 0.5 --fd 1 \
  --snr -9 -8.5 -8 -7.5 -7 --output "$quill_run/drift/drift_fading.json"
python framing.py --frames 100 --seed 12209 --snr -14 -12 -10 -8 -6 -4 -2 \
  --output "$quill_run/drift/framing_results.json"
python postamble.py --frames 200 --noise 10000 \
  --output "$quill_run/drift/postamble_results.json"
python summarize.py "$quill_run/drift"/{drift_awgn,drift_fading}.json
```

Channel calibration uses seed 242 and two checks use seeds 9 and 23.
The spot run starts noise trials at 11847.
[Channel spots plot](plots/baseline/spots.png)

```bash
cd "$quill_repo/quill/research/channel"
python channel_checks.py > "$quill_run/channel/calibration.txt"
python run.py --frames=4 --snr=-8,0,12 --noise-trials=256 --jobs=4 --seed=1847 \
  --out "$quill_run/channel/spots.csv"
python plot.py "$quill_run/channel/spots.csv" "$quill_run/channel/spots.png"
```

The noiseless graph check uses seed 890. The F4 interleaver uses seed 7.
[Coding plot](plots/baseline/ldpc-sweeps.png)

```bash
cd "$quill_repo/quill/research/ldpc"
quill_ldpc="$quill_run/ldpc"
python compare_ldpc.py --ira-cache "$quill_ldpc/ira8096.npy" --channel awgn \
  --n 24 --seed 41207 --snr=-.5,0,.5,1,1.5,2 --output "$quill_ldpc/awgn.csv"
python compare_ldpc.py --ira-cache "$quill_ldpc/ira8096.npy" --channel f4-clean \
  --n 12 --seed 41207 --snr=-11,-10.5,-10,-9.5,-9 --output "$quill_ldpc/f4-clean.csv"
python compare_ldpc.py --ira-cache "$quill_ldpc/ira8096.npy" --channel f4-1hz \
  --n 12 --seed 41207 --snr=-9,-8.5,-8,-7.5,-7 --output "$quill_ldpc/f4-1hz.csv"
python compare_ldpc.py --ira-cache "$quill_ldpc/ira8096.npy" --channel f4-clean \
  --n 36 --seed 41208 --models ira,bg1 --snr=-10.5 --output "$quill_ldpc/f4-clean-confirm.csv"
python compare_ldpc.py --ira-cache "$quill_ldpc/ira8096.npy" --channel f4-1hz \
  --n 36 --seed 41208 --models ira,bg1 --snr=-9 --output "$quill_ldpc/f4-1hz-confirm.csv"
python plot_ldpc.py "$quill_ldpc"/{awgn,f4-clean,f4-1hz,f4-clean-confirm,f4-1hz-confirm}.csv \
  --output "$quill_ldpc/ldpc-sweeps.png"
```
