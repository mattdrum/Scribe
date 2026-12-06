# Compact frames and ten-lane no-net discovery

Use a fresh random lane for each heartbeat as the HF research profile. At 48 stations and a four-minute minimum interval, a wideband listener discovered 99.90% of reachable directed pairs across the simulation. Fixed callsign-hash lanes reached 99.31% and had longer delays. A station keys one 250-baud signal. A listening station processes ten centers concurrently within a modeled 2.7 kHz passband.

## Bytes and grants

| Quantity | Previous | Compact |
|---|---:|---:|
| Fragment header | 18 B | 8 B |
| Header plus per-frame CRC | 22 B | 12 B |
| Nine fragments carrying 1,000 B, before padding or ACKs | 1,198 B | 1,108 B |
| Maximum DATA information block including both CRCs | 134 B | 124 B |
| Full DATA burst, normal / flutter | 19.640 / 54.624 s | 18.616 / 50.624 s |
| Heartbeat, callsign up to seven characters, including CRC | 28 B | 16 B |
| Heartbeat burst / reservation including radio transitions | 7.608 / 8.608 s | 6.328 / 7.328 s |

An 8-bit object ID is local to a confirmed session and source. The existing 15 B selective ACK still names that binding explicitly. With 12 stations offering 288 objects over 24 runs, the normal profile delivered 178 and confirmed 149 under both formats. The flutter profile moved from 99 delivered and 83 confirmed to 123 and 115. Rounding the shorter flutter burst and modeled transitions to a 52 s slot allows a grant row during broad check-in cycles. Both compact profiles fit the 60 s limit. [Fragment fields](../../PAYLOAD.md) · [Grant results](results/hf250_compact.csv)

## Discovery capacity

Each cell gives the percentage of reachable directed station pairs heard at least once in 36 minutes, pooled over 24 seeds. Placements and random timing draws are paired across configurations. All rows include timing jitter. The main comparison uses reversibly packed callsigns. Stations have random initial phases on a 30 s slot grid, with one extra slot between opportunities to preserve the stated minimum after jitter. A busy check defers the station until its next opportunity.

| Minimum interval | Stations | 28 B, one lane | 16 B, one lane | 16 B, ten random lanes | 16 B, ten fixed hash lanes |
|---|---:|---:|---:|---:|---:|
| 120 s | 12 | 95.58% | 98.74% | 100.00% | 100.00% |
| 120 s | 24 | 82.51% | 90.87% | 100.00% | 99.88% |
| 120 s | 48 | 45.08% | 58.54% | 99.98% | 99.76% |
| 240 s | 12 | 97.09% | 99.09% | 99.89% | 99.93% |
| 240 s | 24 | 84.52% | 92.83% | 99.89% | 99.63% |
| 240 s | 48 | 64.51% | 74.12% | 99.90% | 99.31% |

| Stations, 240 s minimum | Blocked reception opportunities, one / ten random | Pair discovery p95, one / ten random / ten fixed |
|---:|---:|---:|
| 12 | 26.6% / 8.2% | 1,183 / 419 / 417 s |
| 24 | 40.3% / 10.4% | 1,597 / 526 / 565 s |
| 48 | 63.5% / 15.2% | 1,875 / 609 / 937 s |

The p95 is the mean of each run's p95 among discovered pairs. Coverage accounts for pairs still missing at the deadline. Blocked receptions include half-duplex transmit time, co-channel overlap and adjacent-lane interference. CCA deferrals count separately. The static torus link budget uses −8 dB SNR in 2,500 Hz for isolated reachability, −4 dB for lane sensing after 250 ms and −10 dB for a same-lane blocker. Any overlapping transmission disables that station's receiver on every lane. Adjacent users contribute summed leakage power against the receiver's 250 Hz noise budget. More distant lanes are omitted from the traffic model.

At 48 stations and 240 s, reducing assumed adjacent rejection from 28 to 15 dB gave 99.83% coverage, 17.9% blocked receptions and 701 s p95. Assigning 25% of stations 8–12 character calls instead gave 97.98% coverage and 916 s p95 at 28 dB. These stations send a full 28 B identity every fourth sequence opportunity, averaging 19 B per offered heartbeat. Across those 24 runs, listeners discarded 7,936 otherwise decodable references without a unique recent identity. [Identity format](../../NO_NET.md) · [Discovery rows](results/lanes.csv) · [Capacity plot](../plots/compact_lanes.png)

## Can the receiver separate 250 Hz centers?

Twelve offline scenes each contain ten overlapping compact packets at centers −1125 to +1125 Hz, starts randomized between 0.8 and 1.2 s, random carrier phase and offsets within ±10 Hz. Each lane decoder searches the same buffered composite through a 2.7 kHz front end and its own 125 Hz low-pass filter. The weak signal level is −8 dB SNR in 2,500 Hz in AWGN.

| Scene | Exact packets |
|---|---:|
| Isolated controls through the lane filters | 120 / 120 |
| Ten simultaneous, equal power | 120 / 120 |
| Ten simultaneous, alternating neighbors 18 dB stronger | 120 / 120, including 60 / 60 weak packets |

Individual mean-referenced −26 dB widths were **290.0–295.9 Hz**. Their spectra overlap on 250 Hz centers. Integrated adjacent rejection ranged from 28.58 to 32.72 dB. Across noiseless ten-station composite spectra, the outermost observed −26 dB edges were −1287.1 and +1275.4 Hz, within the modeled ±1350 Hz receiver passband. These measurements describe the simulated signals and filters. Fading, larger near/far ratios, receiver AGC, overload, analog passband shape and real-time processing throughput remain unmeasured for this lane bank. [Per-lane samples and edges](../channel/lane_bank.csv) · [Offline receiver](../channel/lane_bank.py)

## Reproduction

From the repository root, use the QUILL Python environment documented in [the channel experiments](../channel/README.md). The 24 traffic seeds are 4100–4123. The waveform trials use NumPy seeds [7401, trial index] for indices 0–11.

```sh
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg PYTHONDONTWRITEBYTECODE=1
cd quill/research/net
python -m unittest -q
python traffic.py --mode no-net --seed 4100 --runs 24 --output /tmp/quill-discovery-v1.csv
cmp /tmp/quill-discovery-v1.csv results/discovery.csv
python traffic.py --mode lanes --seed 4100 --runs 24
python traffic.py --mode hf250-compact --seed 4100 --runs 24
python plot_lanes.py
cd ../channel
python -m unittest -q test_compact_phy test_flutter test_delay_search test_multipath
python lane_bank.py --seed 7401 --trials 12
```
