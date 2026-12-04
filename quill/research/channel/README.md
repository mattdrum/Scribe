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
