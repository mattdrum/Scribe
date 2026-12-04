# Single-hop reservation echo and hidden-station loss

**Historical experiment.** The current profile defaults to the 11 B compact echo. [Current specification](../NET_DESIGN.md#profile-bound-reservation-echo)

The **controller-assigned, single-hop reservation echo** is now the two-lane default, subject to the [alpha timing gate and sensitivity results](ECHO_MARGIN.md). With the default two reserved lanes and 48 no-net stations, the echo reduced hidden-station hits on scheduled DATA from 30 to 7 and on member beacon receptions from 204 to 30. Object delivery rose from 189 to 190 of 288 offered; sender confirmations rose from 181 to 184. The clearest gain was that previously hidden stations could learn the map and avoid a collision. [Hidden coverage and DATA loss plot](../plots/reservation_echo.png)

## What is repeated

The HF controller adds one byte to its beacon identifying the sole member allowed to echo the current map (0–11 are member indices in this trial; 255 means none). It rotates through the known roster. During cold admission, the member must already be admitted or have decoded its admission in this beacon. A missed beacon, a different delegate, or an empty roster suppresses transmission. No-net heartbeats keep their approved wire format.

The selected member sends once at second 82 of the 90 s cycle on the higher-numbered reserved lane. The last possible DATA row ends by second 82. A 12 B echo occupies 6.816 s in the model, including 1 s of **assumed** radio transitions. The last second stays reserved; 0.184 s remains before it. At most one echo uses this time in each beacon-bearing cycle. With 48 no-net stations and two lanes, 503 echoes used 3,428.448 lane-seconds across the 24 established-net runs, about 6.6% of one lane averaged over each full 36-minute run. The hardware timing budget remains open. [Alpha modem’s conducted bench mode](../../ALPHA_MODEM.md#conducted-bench-mode-after-alpha)

| Bytes | Echo field |
|---|---|
| 0 | Experimental control type 0x32 |
| 1–2 | Net ID, unsigned big-endian |
| 3 | Controller generation |
| 4–5 | Original beacon cycle, unsigned big-endian |
| 6–7 | Original two-byte reservation bitmap, big-endian |
| 8–11 | IEEE CRC-32 over bytes 0–7, big-endian |

The listener validates the length, CRC, configured net ID, bitmap, generation, original cycle, lane and time window. A valid repeat applies only to local lane avoidance. Its lease expires at the same boundary as the original beacon. A duplicate cannot extend expiry. Echoes cannot grant a turn, admit a member, trigger a takeover or authorize another echo. The study assumes a recognized net, a known rendezvous lane and common cycle timing across takeover. The type and short generation are experimental. Multiple nets, restarting counters and serial-number wrap need a protocol decision before interoperability testing.

## Measured outcomes

Each comparison below uses the same 24 seeds, 12 net members, 48 no-net stations, randomized heartbeats and one directed QSO offer per four no-net stations. An established net starts with admitted members; a cold net starts with an empty roster and reserves the rendezvous lane for narrow check-ins during uplinks. At each beacon-bearing cycle's second 89, the observer classifies a station as **hidden** if its path to the controller active that cycle is below the isolated −8 dB decode threshold. This classification is used only for scoring. A hidden station still has to receive a real simulated echo over the member-to-station path and pass the channel, half-duplex and erasure checks.

| Lanes and start | Hidden station-cycles without a map, beacon only → echo | DATA hit by hidden station | Member beacon receptions hit by hidden station | Net objects delivered | Discovery |
|---|---:|---:|---:|---:|---:|
| 2, established | 2,220 → 412 | 30 → 7 | 204 → 30 | 189 → 190 | 99.32% → 99.45% |
| 2, cold | 2,220 → 579 | 20 → 6 | 186 → 60 | 115 → 118 | 99.33% → 99.44% |
| 3, established | 2,220 → 433 | 34 → 9 | 212 → 38 | 224 → 236 | 99.24% → 99.36% |
| 3, cold | 2,220 → 625 | 33 → 7 | 204 → 60 | 164 → 178 | 99.24% → 99.35% |

There were 2,220 hidden station-cycles in each arm. In the default established case the echo supplied a live map in 81.4% of them. Among the 23,124 directly reachable station-cycles, missed or expired maps also fell, from 549 to 216. For heartbeats sent by hidden stations, blocked receptions at reachable no-net peers fell from 7,383/27,657 (26.7%) to 6,115/27,234 (22.5%). These denominators count actual transmitted heartbeat/listener opportunities during controller-active cycles. CCA deferral and changed lane selection can change the denominator.

A hidden hit counts a unique scheduled DATA reception at the controller or a unique beacon/member reception with an overlapping co-channel no-net carrier at or above the −10 dB blocking threshold from a controller-hidden station. Multiple hidden sources on one reception count once. Other loss causes may coexist. In the two-lane established case, scheduled DATA attempts totaled 1,224 before and 1,227 after. Final discovery still counts all reachable directed pairs over the full 36 minutes. Full rows also contain the 12- and 24-station cases, receiver confirmation, join and QSO outcomes. All 288 beacon-only controls reproduced the corresponding earlier reservation metrics. [Per-seed data](results/echo.csv) · [Original reservation comparison](RESERVATIONS.md)

These are static-link MAC trials with 40 dB adjacent rejection and adequate receiver headroom. Direct and relay paths have their own modeled reachability, collision state and 4% erasure draws. The result does not measure RF packet error rate, legal eligibility, or performance on an unsynchronized receiver. The bench plan is the next check on the narrow timing margin.

## Adopted timing and reproduction

HF defaults to two reserved lanes including the beacon lane, with three controller-selectable. VHF simplex uses grouped 4 s join slots in an 18 s cycle. The scheduler now computes the following schedule and DATA start using the chosen slot length throughout. The previous fallback trial used the old 3 s constant for that last calculation. The corrected 3.2 s assumed-occupancy run still admitted 287/288 stations and delivered 209 objects; mean within-run conditional join p95 changed from 858 to 859 s. [Corrected VHF trials](results/cold_vhf.csv) · [Normative receiver requirements](../../RECEIVER.md)

Run from the repository root with the QUILL Python environment. Traffic seeds are 4100–4123. The 576 echo rows cover three no-net populations, two lane counts, two admission states and paired beacon-only/echo arms.

```sh
export PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
cd quill/research/net
python echo_trials.py --seed 4100 --runs 24
python plot_echo.py
python reservation_trials.py --vhf-only --seed 4100 --runs 24
python traffic.py --legacy-vhf --seed 4100 --runs 24 --output /tmp/quill-legacy-traffic.csv
cmp results/traffic.csv /tmp/quill-legacy-traffic.csv
python -m unittest -q
```
