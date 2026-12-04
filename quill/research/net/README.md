# QUILL net: discrete-event pilot study

The CSVs and figure are seeded **simulations, not on-air results**. These
results inform MAC decisions; they are not a link-budget or capacity claim
for a particular radio.

The follow-up experiment measures full object delivery, guarded VHF joins and
controller takeover. [First object-traffic results](TRAFFIC.md)

## Reproduce

From this directory with Python 3.10+:

```sh
python -B -m unittest -v
python -B net_sim.py --out results
# Core simulation is stdlib-only; use --no-plot without matplotlib.
```

Default sweep: 12 seeds per condition, 24 simulated cycles, 4,860 main runs
plus 576 cohort runs. Outputs: `results/net_sweep.csv`,
`results/net_sweep.png`, and `results/net_cohort_sensitivity.csv`.
The main sweep uses N = 8/24/48, HF cycle 60/90/120 s, VHF cycle 10/15/20 s,
base-only or four width/cadence combinations, HF four/five lanes, and no,
partial, and full hidden terminals. CSV rows are per run, not aggregates.
For a compact comparison, average a metric across the 12 rows for a
condition (blank fields are undefined, not zero).

## Model and math

- Time is integer ms, with a heap of discrete CCA/TX-start events, plus
  beacon/control, admission windows and fixed scheduled slot boundaries.
  Half-open on-air intervals collide on any same-lane overlap at the
  controller. There is no capture; simultaneous starts cannot sense each
  other even in the all-visible baseline. Partial visibility means groups
  of four mutually audible members; groups are hidden from each other.
  Hidden topology and propagation/fading are deliberately independent.
- An 8 B hand-raise + 4 B assumed framing takes
  `T = burst_overhead + 1000*12/R` ms, i.e. 1,950 ms at the assumed
  narrow HF 8 B/s with 450 ms burst overhead, and 500 ms at the assumed
  FM 80 B/s with 350 ms overhead. Rates are **post-FEC useful-body
  placeholders** (HF data uses the provided ~17 B/s F4 estimate;
  VHF and narrow join rates and short-frame overhead are not measured).
  At 0.2 s CCA steps a single hidden HF transmission spans nearly ten
  CCA steps. For one idle step with n visible contenders, the probability
  of exactly one launch is `n * p * (1-p)^(n-1)` at p = 3/8, about
  11.2% at n=8 and 0.018% at n=24. Packet control and repeated CCA make
  this an illustration, not the simulated collision probability.
- At each idle CCA step, transmit with probability 0.375 (the midpoint of the 0.25–0.50 design range; NET_DESIGN.md recommends starting at 0.25 on a single congested lane) or check again
  next step. A busy visible peer causes uniform exponential deferral
  with maximum 16 steps (3.2 s). One transmission per station per cycle;
  on no ACK, next-cycle retries start with expanding random delay,
  capped at 15 steps (3 s). A burst must fit before a window/boundary.
  The HF wide window replaces normal assignments on all lanes and lets
  each entrant pick one lane. HF normal contention stays on lane 0
  concurrent with reception of data on the other lanes. HF ACKs use the
  next beacon; VHF uses its single lane for beacon, check-in, same-cycle
  ACK/schedule, then data. The VHF base window is 1.8 s; periodic windows
  replace it with 3 or 5 s. Wide check-in and FM need a current beacon
  acquisition; the normal HF side lane does not.
- Control airtime reserves a modeled 20 B base, room for up to 12 four-byte
  ACK tokens, and 5 B per estimated grid cell grant. HF accounts for one
  control burst and VHF for two. This is an airtime abstraction, not an
  implementation of the design note's exact wire layout. The controller
  will not ACK more than 12 per cycle. Data uses 12 s HF / 2 s FM slots,
  with burst overhead, guard (200/150 ms respectively), and 12 B framing.
  At 17 B/s, a good HF slot has
  `floor((12 - 0.45 - 0.20)*17) - 12 = 180 B` body capacity.
  RR grants never assign a station twice in one time row; every joined
  station offers saturated, equally weighted traffic. Bad links have
  half the useful-body rate. Goodput means bytes delivered **to the
  controller**, not end-to-end reception by the entire net. Model
  assumes the controller can receive all modeled HF lanes concurrently.
- Each station starts in a stationary 18%-bad two-state link process.
  Per cycle it keeps state with probability `exp(-cycle_seconds/35)`
  or redraws with stationary bad probability 0.18. Conditioned on state,
  beacon/ACK decode probabilities are 0.995 good / 0.65 bad, hand-raise
  0.985 / 0.40, data 0.98 / 0.65; these are scenario parameters, not
  F4 results. An eligible ACK token has a separate decode trial after
  hearing the beacon. No capture, correlated regional outages, adjacent
  channel leakage, control split-brain, resynchronization, relays,
  legal-band availability or mixed chat/card traffic are modeled.
- Stations arrive uniformly in the first two cycles (cold-start load).
  Join is timed to ACK receipt. Join fraction reports success by horizon
  (24 cycles); p50 and p95 include only successful stations, and must
  never be read without the join fraction. Collision rate counts
  individual transmissions participating in an overlap, not the share
  of contention windows with any collision. Throughput divides delivered
  bytes by the entire wall-clock run, including control/busy/idle time.
  Jain fairness is `(sum x)^2/(N*sum(x^2))` for bytes delivered; use
  all-N fairness to detect admission starvation and joined-only fairness
  to inspect the scheduled population. Both are undefined if nobody
  delivers any bytes.

## Results

Means across 12 seeds. Representative midpoint profiles, N=24, periodic
window every three cycles. `p95` is conditional on ever joining; means
are over per-run p95 values, not a quantile pooled across all stations.

| Profile | Hidden terminals | Wide (s) | Joined | Hand-raises overlapping | Join p95 (s) | Goodput (B/s) | Jain, all N |
|---|---|---:|---:|---:|---:|---:|---:|
| HF, 5 lanes, 90 s | none | 0 | 100.0% | 9.2% | 231 | 38.51 | .984 |
| HF, 5 lanes, 90 s | partial | 0 | 64.2% | 92.9% | 1,245 | 38.36 | .582 |
| HF, 5 lanes, 90 s | partial | 20 | 99.3% | 81.4% | 1,513 | 34.64 | .779 |
| HF, 5 lanes, 90 s | full | 0 | 45.1% | 95.9% | 183 | 38.44 | .445 |
| HF, 5 lanes, 90 s | full | 20 | 91.7% | 86.4% | 1,702 | 34.51 | .683 |
| HF, 4 lanes, 90 s | full | 20 | 83.7% | 87.3% | 1,660 | 27.23 | .653 |
| VHF FM, 15 s | none | 0 | 81.9% | 76.3% | 311 | 28.86 | .356 |
| VHF FM, 15 s | none | 3 | 97.2% | 71.8% | 274 | 27.13 | .488 |
| VHF FM, 15 s | full | 0 | 6.6% | 99.2% | 203 | 16.26 | .068 |
| VHF FM, 15 s | full | 3 | 8.7% | 99.1% | 212 | 15.23 | .077 |

A low conditional p95 in a nearly jammed configuration is survivorship,
**not** fast admission. At 48 fully hidden stations with periodic wide
on, HF five-lane joins drop to 28.3%, FM to 0.7%. Saturated served stations
can still fill data slots, so healthy aggregate goodput does not prove
the net is fair. The HF 90 s/full-hidden result also implies 28 minutes
p95 even among stations that join; reducing collisions alone is not a
latency solution. At the same 90 s / five-lane / N=24 HF setting, running
the 20 s window every **two** rather than three cycles raised fully hidden
join coverage to 100% in these 12 seeds, cut conditional p95 to 1,217 s,
and reduced goodput to 32.27 B/s. At N=48, the most successful fully hidden
HF configuration in the sweep (120 s cycle, 20 s every two) still joined
only 46.0%. The best tested fully hidden N=24 FM setting (10 s cycle,
5 s every three) joined 25.3% with 97.6% of transmissions overlapping.
These are scenario results, not universal optima. The same 24-cycle
horizon gives longer cycle settings more elapsed seconds, so compare
latency in seconds and coverage together.

## Optional overload experiment

A control-announced `cohort_count` assigns a once-per-cycle open cohort by
station ID hash modulo that count and rotation by cycle counter. It gates
both HF normal and wide contention and FM contention **only when this
experiment is enabled**; it is not the default always-open profile.
The design would need cohort count, phase and fallback published in the
beacon before activation (or a separate method for beacon-less stations).
Synthetic identity hashes are fixed across seeds, so this does not sample
all possible cohort occupancy distributions.

With N=24 and fully hidden FM, four cohorts raise join coverage from 8.7%
to 40.6% at the 24-cycle horizon, but still leave most stations unjoined.
With N=48, sixteen cohorts give 21.2% vs 0.7%; more cohorts trade wait time
for lower offered load. In 24-station five-lane HF, four cohorts make
joins **worse**, 70.8% vs 91.7%, despite less overlap. Do not turn it on
by default; test explicit invited or signaled contention rounds for FM
overload, and measure realistic carrier sensing and capture before
choosing an admission gate. Preserving normal HF wide fallback gives
better coverage in this baseline than a blanket cohort constraint.
