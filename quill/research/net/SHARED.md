# HF lane spacing, long-call identity and shared traffic

Carry **nine lanes on 300 Hz centers** forward for offline work. With a +30 dB adjacent station, every lane occupied and a fixed-gain 10-bit receiver with headroom, the weak heartbeat decoded in 90 of 96 paired trials on 300 Hz centers and 54 of 96 on 250 Hz centers. Moving to 300 Hz recovered 36 trials and lost zero. Fixed gain or usable gain readback matters. The current decoder failed on all uncompensated wideband AGC trials. [Receiver and traffic plot](../plots/shared_spacing.png)

## Receiver margin

The victim and its neighbor have independent, equal-mean-power two-path Watterson channels before the 30 dB near/far offset. The four trial positions rotate between the two outer lanes and two interior lanes. Each column has 48 trials. The numerator is a full, exact, CRC-checked weak heartbeat.

| Receiver condition | Moderate, 250 Hz | Moderate, 300 Hz | Disturbed, 250 Hz | Disturbed, 300 Hz |
|---|---:|---:|---:|---:|
| Weak station alone, linear | 45 | 45 | 47 | 46 |
| +30 dB neighbor, linear | 25 | 44 | 30 | 46 |
| +30 dB neighbor, raw AGC and ADC | 0 | 0 | 0 | 0 |
| +30 dB neighbor, gain readback | 24 | 44 | 29 | 46 |
| +30 dB neighbor, overload and gain readback | 7 | 19 | 6 | 23 |
| All lanes active, fixed gain with headroom | 24 | 44 | 30 | 46 |
| All lanes active, gain readback | 24 | 44 | 28 | 46 |
| All lanes active, overload and gain readback | 6 | 14 | 4 | 16 |

- **Spacing.** Ten centers span ±1125 Hz or nine span ±1200 Hz. Both use the same modeled ±1350 Hz front end and 125 Hz low-pass per lane. Minimum measured integrated adjacent rejection was 26.27 dB at 250 Hz and 40.93 dB at 300 Hz. Relative to a nominal +30 dB blocker this leaves **−3.73 vs +10.93 dB** of rejection margin. Independent fades can temporarily increase the instantaneous disparity. At the outer lanes the fixed-gain, fully loaded receiver scored 28/48 versus 46/48. The nine-lane trial leaves only 150 Hz from outer center to nominal passband edge.
- **Channel and comparison.** Wanted mean SNR is −4 dB in 2,500 Hz. Mid-latitude moderate uses 1 ms delay and 0.5 Hz Doppler spread, disturbed uses 2 ms and 1 Hz. Starts are 0.8–1.2 s into a 9 s record with offsets within ±10 Hz. The victim, blocker and wideband noise are paired between spacings. In loaded trials all other lanes carry simultaneous independent heartbeats at the wanted station's mean level. The receiver decodes the designated weak victim for scoring.
- **Gain and overload.** Wideband AGC has 5 ms attack, 250 ms release and a 0.20 full-scale RMS target ahead of a signed 10-bit I/Q ADC. Readback divides quantized samples by the applied gain before channelization, using the modeled receiver's own gain history. A fixed-gain arm puts each ADC rail at 128 times the wanted RMS, about 12 dB above the strong station's mean RMS. It recorded zero clipped samples at the CSV precision. The overload arm instead limits each component to ±16 wanted RMS ahead of AGC. It clipped about 52% of composite samples across the full records. Raw AGC plus overload decoded 0/96 at either spacing. The loaded readback result under overload, 30/96 at 300 Hz, leaves front-end headroom an open hardware requirement.
- These results cover the two specified fading channels, synthetic filters and gain models. They do not establish an analog radio's passband, gain telemetry, linearity, operational threshold, or a regulatory bandwidth measurement. A sensible next offline receiver check is a recorded IF or audio chain with known gain settings. [Waveform trials](../channel/spacing.csv) · [Receiver model](../channel/spacing.py)

## Full long-call identity cadence

Each 36-minute run has a four-minute minimum interval, randomized starts, one fresh random lane per opportunity, and 25% long calls except the short-call reference. Coverage is the pooled fraction of reachable **directed** pairs discovered. The 24 placements and scheduling seeds match the previous checkpoint.

| Cadence for long calls | 12 stations, 9 lanes | 24 stations, 9 lanes | 48 stations, 9 lanes | 48 stations, original 10 lanes |
|---|---:|---:|---:|---:|
| All short calls, 16 B reference | 99.89% | 99.88% | 99.89% | 99.90% |
| Full every fourth opportunity | 98.81% | 98.78% | 97.81% | 97.98% |
| Full every fourth actual transmission | 98.98% | 98.93% | 98.37% | 98.45% |
| Full every second actual transmission | 99.65% | 99.58% | **99.44%** | 99.55% |
| Full every transmission | 99.89% | 99.85% | **99.85%** | 99.86% |

Prefer **every second actual transmission** to retain the approved hash scheme. Start with the 28 B identity. A CCA deferral keeps it due. Interleaving 16 B references gives 22 B per long-call beat on average, versus 19 B at one in four. For sent-count scheduling, reserve the longer start window for long calls and release unused time at the actual end. The proposed sender calls `pack_compact(2, identity_index=number_already_sent)`. The default API retains the previous four-opportunity behavior for archived runs. All receivers keep the existing 900 s identity freshness check. Each 16 B reference still needs a unique, previously heard full identity.

At 48 stations on nine lanes, every second actual transmission reduced unresolved receptions from 6,529 to 2,801 compared with every fourth actual transmission. Coverage specifically from long callers rose from 93.91% to 98.17%, and the mean within-run p95 for all discovered pairs fell from 898 to 744 s. Using full identity every time reached 99.81% for long callers. Across the entire mixed population the measured average reservation was 7.42, 7.50 and 7.65 s per emitted heartbeat for every fourth, second and every transmission. The two-beat candidate leaves 0.45 percentage points below the 99.89% short-call reference. This experiment compared periodic identity policies. An identity-request exchange remains untested. [Full per-seed comparisons](results/identity.csv) · [Wire format](../../NO_NET.md)

## Established net and no-net stations on one passband

One 12-member net shares the same nine physical lanes with 12, 24 or 48 additional no-net stations. A common event queue resolves who is transmitting, who can sense the channel, co-channel overlap and adjacent leakage at each receiver. Missed grants suppress DATA. Missed ACKs change retries, which change later occupancy. Discovery-only and net-only controls use the same geometry, seeds and loads.

| No-net stations | Discovery alone / alongside net | Discovery p95 alone / alongside net | Net objects delivered / confirmed alongside heartbeats | Blocked net DATA / sent |
|---:|---:|---:|---:|---:|
| 0 | — | — | 238 / 226 | 0 / 1,579 |
| 12 | 99.65% / 99.44% | 451 / 873 s | 214 / 198 | 126 / 1,602 |
| 24 | 99.58% / 99.51% | 638 / 867 s | 200 / 188 | 208 / 1,579 |
| 48 | 99.44% / 99.32% | 744 / 942 s | 177 / 156 | 379 / 1,584 |

Every net arm offered 288 objects. At 48 no-net stations, complete unique net bytes fell from 89,608 to 39,160. Missed member-beacon receptions rose from 267 to 1,272 across 24 runs, including the seeded receive-loss model. A high discovery percentage alone conceals this cost.

A second traffic mix includes directed conversations as well as heartbeats. One out of four no-net stations offers a 48 B message to a particular peer once it has heard that peer, with a 16 B matching reply. Undiscovered or unreachable destinations remain in the denominator.

| No-net stations | No-net QSOs with reply, alone / alongside net | QSO offers | Net delivered / confirmed with heartbeats and QSOs | Shared discovery |
|---:|---:|---:|---:|---:|
| 12 | 63 / 60 | 72 | 213 / 197 | 99.19% |
| 24 | 128 / 124 | 144 | 197 / 186 | 99.45% |
| 48 | 250 / 245 | 288 | 175 / 152 | 99.16% |

**Timing and assumptions.** Net members start admitted with one 48, 400 or 1,000 B object each. A 90 s cycle reserves 22 s for a lane-zero beacon carrying grants and at most two 15 B selective ACKs. Up to six compact DATA grants rotate on lanes 1, 4 and 7, three in parallel, in two 20 s rows. Every third cycle reserves 20 s for broad check-in. This established-net experiment leaves that interval idle. Two connected backups share state. The primary fails before cycle eight, election uses the existing two-miss rule and lowest callsign hash, and an announcement precedes resumed grants. The winner uses its own location. For baseline receive losses the model retains 0.96 beacon and 0.85 DATA success draws in addition to shared-medium interference. Controller takeover and admitted load are held constant across cases.

**Directed exchange.** Each disjoint pair has jittered opportunities on a random lane every 180 s from minute four. A caller checks direct-hearing freshness and senses the lane before keying. A decoded addressed message permits a same-lane reply 22 s later. Each attempt reserves the exchange for 44 s at participating endpoints, suppressing their heartbeats during active contact. No prior compact binding is assumed. Request and reply use explicit DATA headers, fixed 134 B PHY blocks, CRC checks and duplicate suppression. An unanswered caller can transmit up to four times and a duplicate request can elicit the cached reply. Matching reply reception counts as QSO confirmation. The experiment assumes a known turnaround convention and all-lane reception.

**Scope of the traffic estimates.** The MAC uses the earlier static link budget and a 250 Hz receive filter with 40 dB nearest-lane rejection on the new grid. The ten-lane identity control uses the original 28 dB coefficient. MAC results assume adequate gain/headroom. They do not propagate the waveform fading or ADC clipping sample by sample over 36 minutes. No-net stations contend on the net's lanes without decoding the schedule for avoidance. Cold admission, dynamic formation, multi-hop relay and two simultaneous controllers are outside this mixed-load run. [Mixed traffic rows](results/coexistence.csv) · [Prior cold-admission and failover work](TRAFFIC.md)

## Reproduction

From the repository root, activate the existing QUILL numerical environment. Traffic seeds are 4100–4123. Waveform trials use NumPy seed 7501 paired by trial index 0–47 and profile.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
cd quill/research/channel
python spacing.py --seed 7501 --trials 48
python -m unittest -q test_compact_phy test_flutter test_delay_search test_multipath
cd ../net
python -m unittest -q
python identity_spacing.py identity --seed 4100 --runs 24
python identity_spacing.py coexistence --seed 4100 --runs 24
python plot_shared.py
python traffic.py --mode lanes --seed 4100 --runs 24 --output /tmp/quill-lanes-compat.csv
cmp results/lanes.csv /tmp/quill-lanes-compat.csv
```
