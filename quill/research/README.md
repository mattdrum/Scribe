# QUILL research baseline

Source: `mattdrum/Scribe`, branch `quill-realism` at
`ef465c915bf0ea8eec21203d33331cacff07ba41`. This research is scoped to
`quill/research/`. All reported new numbers are from simulations or
bench calculations, not measurements made over the air. Individual modules
say which components are modeled, idealized or still missing.

## Operating profiles

[Reservation echo and hidden-station loss](net/ECHO.md) measures one-hop recovery after missed beacons. [Alpha modem’s conducted bench mode](../ALPHA_MODEM.md#conducted-bench-mode-after-alpha) covers keyed occupancy and receiver gain.

[HF reservations and cold admission](net/RESERVATIONS.md) compares two and three announced lanes and the VHF join timing options. [Normative HF receiver requirements](../RECEIVER.md) gives the gain, headroom and usable passband requirements.

[HF spacing, identity cadence and shared net traffic](net/SHARED.md) gives the current nine-lane candidate and its receiver limits.

[Compact frames and ten-lane discovery checkpoint](net/COMPACT.md) covers the current byte budgets, measured spectra and paired capacity runs.

- [No net](../NO_NET.md) — discovery, directed QSOs, optional message forwarding and net formation.
- [Scheduled net](NET_DESIGN.md) — admissions, turns and controller takeover.
- [250-baud fragment and high-latitude fallback](channel/FLUTTER.md) — grant-sized bursts and channel results.

## Read in this order

1. [Net design](NET_DESIGN.md): timing profiles, on-wire sizes, admission,
   half-duplex scheduling, takeover, Part 97 and decisions.
2. [Net sweep](net/README.md): reproducible discrete-event simulation for 8,
   24 and 48 stations, three visibility graphs and an overload experiment.
   [Admission and fairness plot](admission.png).
3. [Drift and framing](drift/README.md): paired F4 drift experiments,
   candidate preamble/postamble and a protected short PHY header.
4. [Standard HF channels and equalization](channel/README.md): F.1487
   profiles, calibration, acquisition diagnostics and long-delay screen.
5. [Matched-airtime FEC comparison](ldpc/README.md): baseline IRA and two
   NR graph candidates, full-block F4 spot runs and uncertainty.
6. [Comparative and field plan](BENCHMARK_AND_FIELD_PLAN.md): primary-source
   comparisons, bench/on-air progression and reproducible measurement contract.
   Cross-modem values are published references, not a new calibrated head-to-head.

## Decision summary

- **Do not promise 2–3 s HF chat with the existing modem.** F4's full
  1 KB codeword is ~60 s. At equivalent rate, a 3 s burst after the existing
  overhead and guard fits only ~13 information bytes before link framing. A short
  PHY/control code and protected short payload blocks are release gates.
  At the existing data rate a 5 s control budget is also too small for the
  proposed 106-byte beacon example. Budget real IDs and RF transitions.
- **Keep the HF wide join option; do not carry its RF design to VHF FM.**
  In the 24-station fully hidden 5-lane/90 s scenario, 20 s every third cycle
  admitted 91.7% by the horizon versus 45.1% without wide; moving to every second
  cycle admitted all stations across 12 seeds for ~2.2 B/s additional cost.
  Join tails were still many minutes. For initial hardware use one validated lane,
  then characterize four; five is conditional on a proven wide passband and
  adjacent coexistence. VHF remains one RF channel and needs admission pacing:
  even the strongest default fully hidden tested setup admitted only 25.3%.
- **Keep the current F4 code as the reference, not the final choice.** Test
  BG1 first at equal airtime across the complete receiver; clean equal-airtime
  results were stronger than faded results. The current record is too small
  for a reliable dB gain claim.
- **Address interference, control and compliance before real RF.** Prefer
  attended simplex and staged conducted tests. Resolve the intended HF
  code classification and ID mechanism. Do not infer unattended compliance
  from an OBW99 number or assume that hash election solves a radio partition.

## Waveform results at a glance

- **Drift.** At +0.5 Hz/s, a CRC-gated pilot-based retry raised complete
  F4 decodes from 53/64 to 63/64 in −10 dB AWGN and from 46/64 to
  57/64 at −8 dB in legacy 1 Hz fading. It uses pilots from the full
  bulk burst. [Drift results and negative-slope control](drift/README.md#crc-gated-drift-retry)
- **Framing.** At −8 dB in legacy 1 Hz fading, the convolutional header
  delivered 55/64 complete F4 bursts versus 33/64 with repetition. All 64
  convolutional bursts triggered, 60 passed the header and 55 delivered the
  correct body. Both candidates saw the same impairments and airtime.
  [Complete-burst experiment](drift/README.md#complete-f4-burst)
- **Standard fading.** In the 7 ms / 1 Hz NVIS simulation, estimating both
  arrivals and carrier offset raised bulk decodes from 0/24 to 19/24 at −8 dB.
  The same receiver decoded 24/24 at 0 dB. At +12 dB it locked early on six
  bursts and decoded 18/24. The earlier 10–30 Hz Doppler sweep still required
  true fading taps. [NVIS receiver comparison](channel/README.md#estimating-the-nvis-echo-delay)
- **Protected-header timing on NVIS.** Across replay and fresh fades, a list
  of up to six timing/carrier candidates raised complete deliveries from
  70/96 to 95/96, with one paired loss at −8 dB. Both receivers rejected all
  1,024 white-noise windows. [Paired results and CPU cost](channel/README.md#protected-header-selection-on-nvis)
- **HF multipath.** On fresh 1 Hz fades at +12 dB, the receiver delivered
  24/24 frames with equal paths at 0 and 7 ms. With a third path at 3 ms,
  it read all 24 headers but delivered 0/24 frames.
  [Unequal-power, fractional-delay and three-path tests](channel/README.md#hf-multipath-stress-test)
- **Coding.** At the 200-iteration cap, BG1 failed on 0/100 clean F4 frames
  at −10.5 dB and IRA failed on 33/100. In the legacy 1 Hz fade at −9 dB,
  the counts were 39/100 and 61/100. Both receivers had known timing and
  carrier offset. [Matched-iteration experiment](ldpc/README.md#matched-iteration-checkpoint)

- **HF bandwidth.** At 500 b/s the complete F4 burst reached 600.6 Hz on the
  mean-referenced −26 dB estimate. Scaling the entire burst to 250 b/s gave
  302.7 Hz and about 120 s airtime. [Measurement and candidate](bandwidth/README.md)
  · [US regulatory questions and publication plan](REGULATORY.md)

## Reproduction

Each linked note has local commands and seed/config details. The Python files
import the waveform/decoder from the **same** baseline checkout. Scripts only need
QUILL; the SCRIBE sender/decoder and grammar are not dependencies. Files under
`net/results/` are per-run data, not synthetic benchmark screenshots. The other
CSV/JSON corpora are small spot sweeps: report their counts and censoring, not just
success percentages.
