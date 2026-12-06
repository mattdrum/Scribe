# Independent review of the QUILL research baseline

Reviewed 2 December 2026 against `quill-realism` at `ef465c9` and the
committed research patch. Nothing here is an on-air measurement or a
merge recommendation for `main`.

## Verdict

Apply with fixes, as a research branch only. The patch is clean, stays
inside `quill/research/`, and the reported JSON, CSV and plots
reproduce. The problems are in how some conclusions are framed and in
the simulation's assumptions, not in a broken checkout.

## Caveats

- **The BG1 gain is overstated.** The baseline IRA decoder hits its
  60-iteration cap near threshold. At 200 iterations, clean F4 failures
  at −10.5 dB fall from about 54% to 7/24, while BG1 stays at 0/24 and
  still converges much faster. Keep BG1 as the leading candidate, but
  do not treat the headline equal-iteration comparison as the true
  coding gain.
- **The net simulation is optimistic.** Hand-raises assume 450 ms of
  overhead, while F4 still needs about 2 s of sync and header. Carrier
  sense is instant and slot-aligned. Every station arrives within two
  cycles, a flash crowd rather than steady state. The VHF horizon is
  only six minutes. Jain fairness counts stations that never joined.
- **The F.1487 results are four-frame spots, not thresholds.** They
  are useful diagnostics (especially the NVIS and high-latitude
  failures), not sensitivity specifications.
- **The VARA and ARDOP rows in the benchmark plan were not verified
  against the cited sources in this review.** Treat them as pointers,
  not as a calibrated comparison.
- **Occupied bandwidth versus §97.221(c).** A 99% width of about
  427 Hz is not the Part 97 −26 dB bandwidth. On the F4 data waveform
  alone, the 99.75% power width is about 494 Hz and the −26 dB-from-peak
  width is about 557 Hz, already marginal against 500 Hz before adding
  the real transmit chain.

The first follow-up commit documents three internal inconsistencies:
the study used p=0.375, not the design's initial p=0.25; the default HF
broad window is 20 s, not a 25 s figure implied by the 5–30 s range;
and the drift README now cites NumPy 2.3.5, matching the pin.

## Recommended next steps

1. Keep this work on the research branch. Do not merge it to `main`.
2. Rerun the net simulation with at least 2 s of hand-raise overhead,
   about 1 s of sensing latency, steady-state arrivals, and a
   beacon-advertised slot count or access probability. A slotted join
   is the likely fix for hidden VHF.
3. Waveform priorities: a short control PHY with sync of 1 s or less;
   a stronger header; blind delay estimation with a 7 ms equalizer;
   faster pilots, or an explicit "not for 10–30 Hz Doppler" limit;
   BG1 versus IRA at an equal iteration budget with at least 100 frames
   per point; and F.1487 threshold curves instead of four-frame spots.
4. Settle the HF code path (specified-code framing and how station IDs
   are sent) before any HF transmission.
5. Measure the −26 dB bandwidth over a full keyed burst.
6. Plan for four lanes on HF, and one lane for first trials.

## Open issue — acquisition and tracking on three-path HF

On the same 24 seed-1853 bursts per SNR (paths at 0, 3 and 7 ms, middle
path −3 dB), the protected header and carrier estimator were frozen. Only
the bulk equalizer received the extra delay information. It fitted all
complex path gains from the original eight-symbol pilot runs. No injected
gains, path powers or oscillator frequency were supplied.

| SNR in 2,500 Hz | Exact headers | Original complete | True relative delays, acquired start | True relative delays and true first arrival |
|---|---:|---:|---:|---:|
| −8 dB | 23/24 | 0/24 | 12/24 | 17/24 |
| +12 dB | 24/24 | 0/24 | 18/24 | 24/24 |

All 48 original header and delivery outcomes match the prior multipath CSV.
Known spacings recover part of the loss. Knowing the absolute first arrival
as well recovers every +12 dB burst, but six accepted −8 dB headers still
have a failed body. Blind three-path recovery and the weak-SNR limit remain
open. No equalizer redesign was attempted. From `quill/research/channel`,
run `OPENBLAS_NUM_THREADS=1 python three_path_diagnostic.py` in the pinned
research environment. [Paired results](channel/three_path_diagnostic.csv)

## High-latitude fallback checkpoint

For the 250-baud HF fragment format, a noncoherent 54.624 s burst recovered
24/24 frames on the 3 ms / 10 Hz channel and 16/24 on the 7 ms / 30 Hz
channel at −8 dB; both gave 24/24 at 0 dB. The normal pilot receiver with
supplied synchronization scored 0/24 in all four cells. Keep the fallback
as a grant-selected research profile. Residual 30 Hz losses, acquiring control
in flutter and real-radio performance remain open. The previous three-path
diagnostic was replayed unchanged. [Paired evidence](channel/FLUTTER.md)
