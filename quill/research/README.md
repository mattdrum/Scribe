# QUILL research baseline

Source: `mattdrum/Scribe`, branch `quill-realism` at
`ef465c915bf0ea8eec21203d33331cacff07ba41`. This research is scoped to
`quill/research/`. All reported new numbers are from simulations or
bench calculations, not measurements made over the air. Individual modules
say which components are modeled, idealized or still missing.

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

- **Drift:** at 0.5 Hz/s and −8 dB (legacy nominal 1 Hz fade), the buffered
  pilot-based fit recovered 45/48 vs 38/48 with the baseline on the same
  realizations. In AWGN at −10 dB it recovered 48/48 vs 43/48. Keep decoder
  fallback and test independent real oscillator recordings; this uses pilots
  from the complete bulk burst and is not a streaming/chat solution.
- **Framing:** at −8 dB with the legacy 1 Hz fade, the coded header decoded
  83/100 vs 50/100 for soft repetition. Isolated smoothed pre/post edges had
  less out-of-band power than hard edges; neither result measures a full
  transmitted RF burst. Joint acquisition + short header + bulk payload
  and format-lock false alarms remain to be tested.
- **Standard fading:** with 7 ms / 1 Hz NVIS at three spot SNRs, the baseline
  decoded 0/12 even with known sync. The longer equalizer decoded 12/12
  supplied timing, CFO and delay. It still needed true taps to recover
  the 10–30 Hz Doppler cases, so delay estimation and pilot tracking need
  separate work. The baseline nominal Doppler labels are not F.1487 labels.
- **Coding.** At the 200-iteration cap, BG1 failed on 0/100 clean F4 frames
  at −10.5 dB and IRA failed on 33/100. In the legacy 1 Hz fade at −9 dB,
  the counts were 39/100 and 61/100. Both receivers had known timing and
  carrier offset. [Matched-iteration experiment](ldpc/README.md#matched-iteration-checkpoint)

## Reproduction

Each linked note has local commands and seed/config details. The Python files
import the waveform/decoder from the **same** baseline checkout. Scripts only need
QUILL; the SCRIBE sender/decoder and grammar are not dependencies. Files under
`net/results/` are per-run data, not synthetic benchmark screenshots. The other
CSV/JSON corpora are small spot sweeps: report their counts and censoring, not just
success percentages.
