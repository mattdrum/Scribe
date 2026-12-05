# HF lane reservations and cold admission

Use **two reserved lanes** when the priority is preserving net-alone delivery in a busy passband. In the established-net experiment with 48 no-net stations, two reserved lanes delivered 189 objects against 190 alone (99.5%) with 99.32% discovery. Three lanes delivered 224 objects against 238 alone (94.1%) with 99.24% discovery. Three lanes provide higher absolute throughput. The relative target used here is at least 95% of delivery on the same lane allocation alone, alongside at least 99% discovery. Results are offline. [Delivery, discovery and admission plot](../plots/reservations.png)

## Shared traffic

Each arm offered 288 opaque objects from twelve net members over 24 paired seeds. No-net stations send randomized heartbeats and one in four also attempts a directed message/reply exchange. A delivered object passed reassembly and CRC at the controller. Confirmation additionally requires the sender to receive the final bitmap. Discovery counts reachable directed no-net pairs heard within 36 minutes, pooled across seeds.

| Reserved lanes | No-net stations | Net alone delivered | Mixed, map ignored | Mixed, map obeyed | Sender confirmed, map obeyed | Discovery, map obeyed |
|---:|---:|---:|---:|---:|---:|---:|
| 2 | 12 | 190 | 184 | 189 | 183 | 99.58% |
| 2 | 24 | 190 | 165 | 190 | 183 | 99.50% |
| 2 | 48 | 190 | 139 | 189 | 181 | 99.32% |
| 3 | 12 | 238 | 212 | 233 | 220 | 99.79% |
| 3 | 24 | 238 | 195 | 231 | 212 | 99.56% |
| 3 | 48 | 238 | 173 | 224 | 216 | 99.24% |

At 48 no-net stations, blocking of scheduled DATA fell from 324 attempts to 30 on two lanes and from 392 to 36 on three. Directed conversations receiving a reply fell from 241 to 234 of 288 offers on two lanes and from 240 to 238 on three. Individual runs vary. Both numerical targets held in 21/24 two-lane runs and 14/24 three-lane runs. In the previous checkpoint, the established three-DATA-lane net additionally used a separate beacon lane. The new ignored-map controls account for moving the beacon onto a DATA lane and charging its map bytes. [Earlier comparison](SHARED.md) · [Per-seed reservation trials](results/reservations.csv)

Each listener acquires the two-byte map only on successful local beacon reception. Geometry, half-duplex occupancy, same/adjacent-lane overlap and an independent 4% beacon erasure can prevent acquisition or renewal. A local lease lasts through two missed beacon opportunities. Heartbeats and directed requests redraw from unreserved lanes if needed. Replies use the received request lane and defer if locally reserved. After expiry, stations resume selection across all nine. Net grants and DATA retries otherwise follow the previous scheduler. The controls carry the same beacon length and use the same traffic, member and station geometries. The event model abstracts valid packet reception, CRC and controller identity checks for beacons. It encodes and validates the bitmap. One net and a common cycle clock are assumed. [Reservation wire draft](../NET_DESIGN.md#nine-lane-hf-reservation-draft)

Two sensitivities at 48 stations preserve the boundary of the result. With heartbeats alone the two- and three-lane established nets delivered 189 and 223 objects. A 22 s silent entry interval coupled with holding an old lease through the next renewal window delivered 189 and 224 with directed traffic. That extra waiting policy gave no delivery gain and is omitted from the candidate.

## Admission from an empty roster

All twelve stations start unadmitted. On HF, the controller must decode a request, queue the member, advertise its admission and have that admission heard locally. A station can use a DATA grant only after its admission and a current beacon. A missed admission can be requested again. Admissions are FIFO, at most two per beacon. During this trial the beacon lane remains available for narrow joins throughout controller receive time. The remaining one or two lanes carry simultaneous DATA. In the pre-admitted comparison above, the beacon lane can also carry DATA during its receive rows, so absolute capacity differs between tests.

HF uses 90 s cycles with a 22 s control window and a 20 s broad window every third cycle. Narrow requests use the known rendezvous lane. Broad requests require the current beacon. Candidates with a broad opportunity choose one advertised lane. Idle-channel persistence is 0.25 with 200 ms retry checks, bounded randomized exponential busy backoff, one transmitted request per station per cycle and a randomized delay after an unacknowledged request. A 12 B HF request costs 6.816 s including transitions. The primary fails in cycle eight, and the two-backup roster retains state under the earlier takeover assumptions.

| HF cold arm | Joined by 5 / 10 / 20 / 36 min, of 288 | Mean conditional join p95 | Net delivered / confirmed | Discovery |
|---|---:|---:|---:|---:|
| Two lanes, alone | 140 / 274 / 288 / 288 | 628 s | 117 / 114 | — |
| Two lanes, 48 no-net, map ignored | 107 / 220 / 281 / 288 | 954 s | 91 / 75 | 99.39% |
| Two lanes, 48 no-net, map obeyed | 136 / 265 / 287 / 288 | 701 s | 115 / 105 | 99.33% |
| Three lanes, alone | 138 / 274 / 288 / 288 | 627 s | 183 / 160 | — |
| Three lanes, 48 no-net, map ignored | 107 / 215 / 283 / 288 | 968 s | 125 / 113 | 99.26% |
| Three lanes, 48 no-net, map obeyed | 134 / 267 / 288 / 288 | 690 s | 164 / 146 | 99.24% |

For cold HF with 48 no-net stations, delivery retention was 98.3% on two lanes and 89.6% on three. Joining every station by the deadline did not guarantee every payload finished. The HF model uses the earlier static link budget, 40 dB adjacent rejection and adequate receiver headroom. These are MAC outcomes. Individual radios' timing, nonlinearities and continuous waveform fading are outside the traffic model.

### VHF simplex

The VHF test starts twelve fully hidden entrants per run, reuses the one-channel admission/ACK/turn model, and counts any keyed overlap as a failed request. Eligible groups rotate by callsign hash. A round-specific hash selects a slot in the broad window. A station needs a current beacon and enough remaining slot time for the entire modeled keyed interval. The slow-slot sensitivity also lengthens the cycle so that a complete scheduled DATA turn still fits after two check-in slots.

| Join method | Keyed / slot / cycle | Joined by 5 / 10 / 20 / 36 min, of 288 | Mean conditional join p95 | Delivered / confirmed |
|---|---|---:|---:|---:|
| Open | 1.4 / 3 / 15 s | 19 / 39 / 136 / 284 | 1,496 s | 175 / 174 |
| Grouped | 1.4 / 3 / 15 s | 160 / 263 / 287 / 288 | 603 s | 234 / 229 |
| Grouped | 2.4 / 3 / 15 s | 189 / 252 / 280 / 288 | 751 s | 226 / 223 |
| Grouped | 3.2 / 3 / 15 s | 0 / 0 / 0 / 0 | — | 0 / 0 |
| Grouped | 3.2 / 4 / 18 s | 158 / 228 / 277 / 287 | 859 s | 209 / 205 |

Keep the callsign groups. With 1.4 s keyed occupancy their overlap count was 579/893 transmitted requests, compared with 12,672/12,973 in open contention. A 3.2 s request cannot fit within the modeled 3 s timing budget. The 4 s fallback recovered 287/288 admissions. These are assumed times from PTT assertion through tail and receiver recovery. The 4 s slot in an 18 s cycle was subsequently adopted. The corrected 4 s run places DATA after the entire join window and the 2 s schedule. This changes the reported mean conditional p95 from 858 to 859 s. Admission and delivery totals are unchanged. Conditional p95 averages each run's percentile among successful joins. The deadline counts retain all unjoined stations in the denominator. [VHF cold trials](results/cold_vhf.csv)

## Receiver qualification

The [receiver draft](../../RECEIVER.md) specifies the centered 2.7 kHz usable passband and recommends fixed gain with composite headroom. In the new nine-lane trials, slow AGC with 2 s attack and 10 s release decoded 86/96 weak packets when initialized with the fixed-gain headroom reference and 0/96 when initialized for the quiet input. Both settings saw the same Watterson realizations and +30 dB neighbor. Fixed gain decoded 90/96. “Slow” by itself is insufficient.

## Reproduction

Use the QUILL numerical Python environment. Traffic seeds are 4100–4123. The slow-AGC rows reuse waveform seed 7501, trial indices 0–47 and the two mid-latitude Watterson profiles.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg
cd quill/research/net
python reservation_trials.py --seed 4100 --runs 24
python plot_reservations.py
python -m unittest -q
python identity_spacing.py coexistence --seed 4100 --runs 24 --output /tmp/quill-old-coexistence.csv
cmp /tmp/quill-old-coexistence.csv results/coexistence.csv
cd ../channel
python spacing.py --slow-agc --seed 7501 --trials 48
python -m unittest -q test_compact_phy test_delay_search test_flutter test_multipath
```
