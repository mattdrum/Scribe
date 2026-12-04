# F4: calibrated HF fading, blind acquisition, and longer equalization

## Reproduce

From this directory, install the repository's `../../requirements.txt` and run:

```sh
OPENBLAS_NUM_THREADS=1 python channel_checks.py
OPENBLAS_NUM_THREADS=1 python run.py --frames=4 --snr=-8,0,12 --noise-trials=256 --jobs=4
python plot.py
```

Run larger cells with `--frames=100` before drawing conclusions about
thresholds or robustness. `--cond=...` and `--out=...` allow staged sweeps.
No baseline code is altered. F4 maps to `Mode('GM25')` in `quill/real/sim_real.py`.

## Channel math and validation

[ITU-R F.1487, Annexes 1–3](https://www.itu.int/dms_pubrec/itu-r/rec/f/R-REC-F.1487-0-200005-I%21%21PDF-E.pdf)
specifies a simplified two-skywave comparison channel: independent circular
complex Gaussian taps, each at half the mean total receive power, the same
Doppler spread on both taps, zero Doppler shift in these tests, and fixed
differential delay. Let `D` be the listed spread, `sigma = D/2`, and
`tau` the differential delay. The received signal before CFO and noise is

```text
y(t) = [g0(t) x(t) + g1(t) x(t-tau)] / sqrt(2)
Sg(f) ∝ exp(-f²/(2 sigma²)), E|gi|² = 1
Rgi(dt) = exp(-2 pi² sigma² dt²)
```

Draw complex Gaussian Fourier coefficients and multiply by the square root of
the normalized Gaussian power spectrum. Interpolate from 200 samples/s to
the waveform's 2,000 samples/s by polyphase FIR. At 2 ksample/s each listed delay
is an integer sample count. The checked mean power, circularity, independent
path cross-correlation and ACF are in `calibration.txt`. The achieved Doppler
spreads were 0.101, 0.497, 1.001, 9.894 and 30.194 Hz for 0.1, 0.5, 1, 10 and 30
Hz targets at the synthesis rate. The old baseline fade generator uses a Gaussian
**amplitude** response with standard deviation `D/2`, giving a **power** spread
of `D/sqrt(2)`, not `D`. Do not relabel its earlier thresholds as F.1487.

| Annex 3 channel | Differential delay | Doppler power spread, 2σ |
|---|---:|---:|
| Mid quiet (former good) | 0.5 ms | 0.1 Hz |
| Mid moderate | 1 ms | 0.5 Hz |
| Mid disturbed (former poor) | 2 ms | 1 Hz |
| Mid disturbed NVIS (ground wave omitted) | 7 ms | 1 Hz |
| High quiet | 1 ms | 0.5 Hz |
| High moderate | 3 ms | 10 Hz |
| High disturbed | 7 ms | 30 Hz |

White complex sample noise power is `Fs/(2500·10^(SNR/10))`, to preserve QUILL's
existing 2.5 kHz reference at complex baseband `Fs=2000`. This is a reference
noise spectral density, **not** a 2.5 kHz receive filter sampled at 2 ksample/s.
Sideband response, rig phase noise, sample clock error, carrier drift, RFI,
cochannel collisions and impulsive noise are not included here. CFO is uniform
on ±25 Hz and start time uniform over 0.8–2.4 s. A 0.65 s prefix supplies
noise-only calibration without using the true start time in the blind receiver.

## Receiver comparisons

- **Baseline blind:** unmodified F4 STFT/known-preamble acquisition and receive
  path. Accept any estimated parameters that pass the acquisition-metric
  threshold; report frame success by verified transmitted payload, not by an
  oracle prescreen. Diagnostic "near" acquisition means timing within 2 ms of
  either actual path and CFO within 2 Hz of oscillator CFO. This diagnostic is
  not a prerequisite for decode and frequencies can legitimately be pulled by
  fading. A preliminary threshold of 1.7694 was set from 128 noise-only searches
  using the upper empirical 98th percentile; on 128 disjoint noise windows it
  produced 3 triggers (~2.3% per 3 s search window). Preamble threshold alone is
  **not** an operational false-accept criterion. Gate acceptance on a validated
  protected header, then use pilot consistency plus CRC. Measure false accepts
  on overlapping search windows, keyed radio recordings and in-band interference.
- **Baseline known sync:** unchanged four-tap receiver, supplied first arrival
  and oscillator CFO. Fading is still estimated from the existing pilots.
- **Long pilot comparator:** eight effective symbol lags `[-2,+5]` (128-state
  log-MAP BCJR), first arrival and oscillator CFO supplied, differential delay
  supplied. Independent training estimates matched pulse responses for each
  known delay. A constrained two-path pilot LS model leaves an edge-ISI noise
  term, then interpolates both fading gains by the exact calibrated Gaussian
  covariance kernel. No payload bits or true fading taps are used for this arm.
- **Long known-channel comparator:** supplies fading samples as well. Uses
  a single pilot-fitted common phase for the baseline modulator's clipped
  first pulse. Matched filter plus symbol sampling and an eight-tap linear pulse
  model still leave residual model error, so this is a diagnostic, not a bound.

At 500 symbols/s one symbol is 2 ms. The 7 ms NVIS path separation is 3.5
symbols before adding the intrinsic filter memory. Longer memory must not
add unconstrained independent taps to the existing pilot fit: eight pilot
symbols cannot identify eight complex taps with adequate noise margin once
edge ISI is accounted for. The comparison exploits known physical delay and
two independent complex gains instead. Follow up with a delay profile inferred
from preamble and pilots, soft timing/CFO hypotheses validated by the header,
and a jointly estimated two-path equalizer. Re-estimate SNR/MER after combining
the actual shaped pre/postamble with the new RX.

Pilot runs recur every `64/500 = 128 ms` (7.8125 observations/s if collapsed
to one gain per run). A Gaussian with `D=10 Hz` has about 43.5% of its power
outside ±3.906 Hz; with `D=30 Hz`, about 79.5%. Thus a wider equalizer alone
will not track the faster profiles. Try shorter pilot spacing and/or
a slower, less ambitious high-latitude waveform, measuring net goodput.

## Evidentiary limits

`spots.csv` records paired trials for each receiver, errors among the 8,096
baseline information bits, and threshold/acquisition diagnostics. For a rejected
preamble, `blind_errors=8096` is an erasure code for the entire frame, **not** a BER
observation. Common seeds pair conditions across receivers and SNR within a
profile. Report counts, not interpolated thresholds or BER compliance. Even
4/4 has a one-sided exact 95% lower success bound of only 47%; 0/4 has an upper
bound of 53%. Independent frames and few observations do not constitute
the continuous duration and BER tests in Annex 3 §6. Preserve this sweep for
debugging; use independent, longer fade realizations and representative replay
captures for engineering decisions.

## Results from the checked-in sweep

Each cell below is payload successes out of four at **−8 / 0 / +12 dB**.
All cells that include the long equalizer compare paired attempts on the same
signal realization. Quiet and moderate mid/high duplicate the physical preset
where the table says so, but use independent seeds.

| Condition | Baseline blind | Baseline known sync | Long pilot, known sync and delay | Long known channel |
|---|---|---|---|---|
| AWGN | 4/4/4 | 4/4/4 | — | — |
| Mid quiet | 3/4/4 | 4/4/4 | — | — |
| Mid moderate | 3/4/4 | 3/4/4 | — | — |
| Mid disturbed | 4/4/4 | 4/4/4 | 4/4/4 | 4/4/4 |
| Mid NVIS, 7 ms / 1 Hz | 0/0/0 | 0/0/0 | 4/4/4 | 4/4/4 |
| High quiet | 4/4/4 | 4/4/4 | — | — |
| High moderate, 3 ms / 10 Hz | 0/0/0 | 0/0/0 | 0/0/0 | 4/4/4 |
| High disturbed, 7 ms / 30 Hz | 0/0/0 | 0/0/0 | 0/0/0 | 4/4/4 |

In the NVIS case, coarse preamble acquisition landed near one of the two
arrivals in all trials; the baseline still failed with exact sync. This points
to equalizer memory, not simply an acquisition failure. Under the faster
10–30 Hz profiles, a long detector worked on these samples only with known
channel taps. Fixing preamble acquisition and/or knowing delay alone does not
fix these channels. Treat high-latitude quiet as a separate usable case for
further testing, not evidence that F4 works under all high-latitude conditions.

## Estimating the NVIS echo delay

The earlier sweep supplied the first arrival, carrier frequency offset (CFO)
and echo separation to the long equalizer. This paired experiment estimates
all three from the received burst. Each row contains 24 frames. A decode
requires a passing parity check and all 8,096 transmitted information bits
correct. The timing and separation columns give exact matches at 2,000
samples/s. Every frame triggered the preamble detector.

| Echo delay | SNR in 2,500 Hz | Legacy decodes | Long equalizer, estimated timing/CFO/delay | Long equalizer, supplied timing/CFO/delay | Exact first arrival | Exact separation |
|---|---:|---:|---:|---:|---:|---:|
| 2 ms | −8 dB | 21 | 20 | 24 | 18 | 16 |
| 4.5 ms | −8 dB | 6 | 23 | 24 | 23 | 23 |
| 7 ms | −10 dB | 0 | 0 | 0 | 22 | 21 |
| 7 ms | −8 dB | 0 | 19 | 24 | 24 | 24 |
| 7 ms | 0 dB | 0 | 24 | 24 | 24 | 24 |
| 7 ms | +12 dB | 0 | 18 | 24 | 18 | 23 |

At 7 ms and −8 dB all five missed frames had the exact arrival and delay.
Supplying the true CFO as well recovered all five on the same samples. At
+12 dB the six missed frames locked 140–980 ms early. Five of those six
still reported the correct separation. A plausible echo estimate alone
cannot validate a burst start. At −10 dB even the supplied-sync receiver
decoded zero frames. The 2 ms control also favors retaining the legacy
receiver as a candidate. [Per-frame results](nvis_delay.csv) · [Plot](../plots/nvis_delay.png)

**Receiver.** The legacy F4 detector supplies coarse timing and CFO. At the
fixed acquisition threshold of 1.7694, the receiver tests pairs of arrivals
within ±10 ms of that coarse start, with separations of 0.5–9 ms in 0.5 ms
steps. It fits two shifted copies of the known Costas preamble, allowing
independent complex gains in each of eight 140 ms blocks. The pair that
explains the most energy supplies the first arrival and separation. The long
equalizer uses the acquired CFO and estimates fading gains from the pilots.
The supplied-sync comparator also estimates its gains from pilots.

**Scope.** All cells use the calibrated equal-mean-power two-path model with
1 Hz Doppler spread, random start (0.8–2.4 s) and uniform CFO (±25 Hz).
The experiment assumes that spread for pilot interpolation, a 0.65 s
noise-only prefix, a stable sample clock and zero carrier drift. The 4.5 ms
control is a synthetic intermediate delay. Each delay has 24 held-out
realizations, reused across SNRs at that delay. The original F4 bulk waveform
has a placeholder header. Off-grid delays, protected-header acceptance and
high-latitude tracking require separate measurements. These counts do not
establish a sensitivity threshold.

**Reproduction.** With Python 3.12.14 and the pinned research environment,
run from the repository root:

```sh
python -m pip install -r quill/research/ldpc/requirements.txt
cd quill/research/channel
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
python -m unittest -v test_delay_search
python nvis_delay.py --frames 24 --seed 1850
python plot_nvis_delay.py nvis_delay.csv ../plots/nvis_delay.png
```

The trial seed sequence is [1850, delay in samples, frame index 0–23].
Seed 1849 was used for development and 512 for independent pulse training.

## Protected-header selection on NVIS

Across the 96 simulated bursts the candidate list delivered 95 complete
frames and the single-lock receiver delivered 70. The candidate list decoded
the correct header on all 96. Gains and losses below are paired comparisons
on identical bursts. Each cell contains 24 bursts.

| Fade set | SNR in 2,500 Hz | Correct headers, single → list | Complete frames, single → list | Gained / lost |
|---|---:|---:|---:|---:|
| Replay (1850) | −8 dB | 23 → 24 | 18 → 24 | 6 / 0 |
| Replay (1850) | +12 dB | 18 → 24 | 18 → 24 | 6 / 0 |
| Fresh (1851) | −8 dB | 23 → 24 | 21 → 23 | 3 / 1 |
| Fresh (1851) | +12 dB | 13 → 24 | 13 → 24 | 11 / 0 |

On the fresh −8 dB fade for frame 6, both receivers got the word and first
arrival exactly right. The carrier error changed from −0.007 Hz to +0.607 Hz
after candidate selection, and the body failed. A correct header can validate
the start while the carrier estimate still hurts the longer body. Retain the
original carrier estimate for a future CRC-gated retry experiment.

Of 1,024 independent noise-only windows, 41 triggered both receivers. The
single-lock arm tried 41 headers and the list tried 246. Neither accepted a
header. Zero accepts gives a one-sided exact 95% upper bound of 0.292% per
independent three-second search for this noise distribution. This does not
measure false accepts from interfering signals or overlapping searches.

Across the signal-bearing bursts, the median CPU time through the header
decision was 24 ms for a single lock and 98 ms for the list. The median
paired increase was 75 ms. Median total CPU time, including early rejections
and body decodes, was 0.819 s and 0.936 s, respectively. The list changes
receiver processing only and adds no transmitted symbols.
[Per-trial scores and timings](header_trials.csv) · [Results plot](../plots/header_trials.png)

Both receivers see the same F4 burst, including a convolutionally coded
16-bit word with CRC-16 and a 1,008-byte body with CRC-32. A complete delivery
requires the correct word and the exact transmitted body. The receiver gates
its one bulk LDPC attempt on the header CRC, then checks LDPC convergence and
the body CRC. Ground truth is used only to score results. Both receivers use
the same eight-lag pilot equalizer for the header and body.

- **Single lock.** Use the existing acquisition threshold (1.7694), refine
  the two arrivals near its winning start and try the protected header once.
- **Candidate list.** Keep that lock and add one from a second search of the
  full three-second interval. The second search sums correlation energy over
  eight preamble blocks at each timing and frequency (±30 Hz in 2.5 Hz
  steps). Refine the two arrivals near each lock, then try the header at
  three carrier offsets (0 and ±1 Hz). Reject if no word passes CRC-16 or
  if accepted trials disagree on the word. For a consistent word, regenerate
  its waveform and fit two delayed copies over four 220 ms blocks. Use the
  timing and carrier with the highest explained energy, allowing a final
  carrier correction of ±1.5 Hz in 0.25 Hz steps. The header equalizer reads
  32 samples beyond its candidate header for filter lookahead. No body bits
  are decoded while choosing among candidates.

Seed 1850 replays the earlier 7 ms / 1 Hz fades, carrier offsets, noise and
start times. The protected header and body CRC change the waveform. The
single-lock arm uses that same protected waveform to give a paired baseline.
Seed 1851 supplies a fresh set of fades. Each set reuses its 24 realizations
at both SNRs. This isolates the receiver decision with the original Costas
preamble, stable sample clock, constant CFO, 0.65 s noise-only prefix and
known 1 Hz spread. The noise control uses independent complex white-noise
windows, each with a three-second search and enough following samples for
header validation.

CPU times measure one warmed receiver process with one BLAS thread, timed
from acquisition through header decision and through final delivery or
rejection. Each arm runs independently, with alternating order by frame.
Timing excludes waveform generation and JIT warm-up. The ~60 s burst
airtime is common to both arms.

From the repository root, using the same Python 3.12.14 environment as above:

```sh
cd quill/research/channel
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
python header_trials.py --seeds 1850 1851 --frames 24 --noise 1024 --noise-seed 1852
python plot_header_trials.py header_trials.csv ../plots/header_trials.png
```

Seed 1849 warms the receiver before measurement. Independent per-frame word
generation uses [fade seed, 8121, frame index]. Simulation outcomes are
deterministic; measured CPU times vary by machine and run.

## HF multipath stress test

At +12 dB, adding a 3 ms path to the two equal outer paths reduced complete
deliveries from 24/24 to 0/24. All 24 three-path headers were correct.
At −8 dB the same change reduced deliveries from 24/24 to 0/24, with 23
correct headers. On these trials most failures occur after header validation.
The current two-path equalizer cannot be relied on for this three-path profile.

| Paths and relative mean powers | Correct headers at −8 dB | Complete at −8 dB | Correct headers at +12 dB | Complete at +12 dB |
|---|---:|---:|---:|---:|
| 0 and 7 ms, equal (control) | 24/24 | 24/24 | 24/24 | 24/24 |
| 0 and 7 ms, late path 6 dB weaker | 24/24 | 24/24 | 24/24 | 24/24 |
| 0 and 7 ms, late path 6 dB stronger | 24/24 | 20/24 | 24/24 | 24/24 |
| 0 and 7.25 ms, equal | 24/24 | 23/24 | 24/24 | 24/24 |
| 0, 3 and 7 ms, middle path 3 dB below either outer path | 23/24 | 0/24 | 24/24 | 0/24 |

For the injected 7.25 ms echo, every accepted estimate fell at 7 or 7.5 ms.
For three paths at +12 dB, 12/24 estimates recovered the outer spacing of
7 ms and those payloads also failed. The next diagnostic is to supply all
three delays to the pilot equalizer on these same samples and measure how
many bodies it can recover before developing a blind three-path estimator.
[Per-frame scores](multipath.csv) · [Results plot](../plots/multipath.png)

This test holds the protected-header candidate receiver fixed and changes the
channel between one transmitter and one receiver. The control is the 7 ms
two-path model used above. The other profiles are engineering stress cases.
The off-grid echo is halfway between two samples at the 2 ksample/s modem
clock. The receiver still fits at most two arrivals on its original 0.5 ms
grid. It receives no injected delay, path count, relative powers or fading
samples.

Each profile uses the same 24 fresh payloads, headers, starts, carrier offsets,
outer-path fading processes and noise draws at both SNRs. Each path has
independent complex Gaussian fading with 1 Hz Doppler spread. A separately
seeded third fading process supplies the 3 ms path. Mean path powers sum to one
in every profile. Adding or strengthening an echo therefore changes how the
same mean signal power is distributed. Instantaneous powers still fade.
A zero-padded integer shift implements whole-sample delays. A 65-tap
Kaiser-windowed sinc implements the extra half sample. The regression tests
check this filter at baseband tones through ±250 Hz and compare the control
samples with the previous simulator at both SNRs.

A delivery requires the correct protected header and the exact CRC-checked
body. Estimates of spacing in the CSV are recorded only when a header passes.
For three paths this is the spacing of the receiver's selected pair.
These trials cover HF baseband propagation with stable clock and carrier.
VHF FM propagation, receiver capture when two stations key, and PTT/squelch
timing require separate offline models.

Reproduce from the repository root using the Python 3.12.14 environment
specified above:

```sh
cd quill/research/channel
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
python -m unittest -v test_multipath test_delay_search
python multipath.py --seed 1853 --frames 24
python plot_multipath.py multipath.csv ../plots/multipath.png
```

Frame indices run from 0 to 23. The waveform and outer paths use
[1853, 14, frame], the header word uses [1853, 8121, frame], and the
third path uses [1853, 3, frame].

The 250-baud grant-sized fragment and noncoherent high-latitude fallback have
now been exercised on both 10 Hz and 30 Hz profiles. [Fallback results](FLUTTER.md)
