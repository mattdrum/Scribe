# Buying margin for the HF reservation echo

**Historical experiment.** The current profile defaults to the 11 B compact echo. [Current specification](../NET_DESIGN.md#profile-bound-reservation-echo)

**Proposed for M3: qualify the 11 B echo.** With two reserved lanes it buys 256 ms by removing one coded block. It preserves both DATA turns and the full check-in window. The existing 12 B rule and its +184/+185 ms acceptance boundary remain the interoperability baseline. Select a compact profile in advance so all participants recognize the slot and frame length. The simulations assume agreement on the profile. [Baseline experiment](ECHO_MARGIN.md)

| Profile | HF cycle placement | Waveform | Budget above 1,000 ms assumed radio transitions | Gain | Remaining at +400 ms |
|---|---|---:|---:|---:|---:|
| Approved 12 B | 82–89 s | 5,816 ms | 184 ms | — | −216 ms, suppress |
| Compact 11 B | 82–89 s | 5,560 ms | 440 ms | +256 ms | 40 ms |
| Earlier 12 B | 81.75–89 s | 5,816 ms | 434 ms | +250 ms | 34 ms |
| Next-cycle 12 B | 22–30 s of following cycle | 5,816 ms | 1,184 ms | +1,000 ms | 784 ms |

Every option retains the final silent second of the 90 s cycle. Subtract dispatch lateness and outstanding timing uncertainty from the budget before allowing PTT. Each negative residual suppresses the complete echo. The earlier slot buys a longer *usable* window by moving its start forward. Extending silence after it within the same cycle would consume margin.

- **Compact.** In the designated echo slot on the designated lane, PHY length 11 identifies the compact encoding. Transmit the 2 B net ID, 1 B generation, 2 B originating cycle, 2 B lane bitmap and 4 B CRC32 in network order. The CRC covers all seven transmitted information bytes. The receiver checks length, CRC, fields, slot and lane. The omitted 1 B type tag takes the 250-baud payload from six pilot/data blocks to five. The short and full encodings each have their own CRC. A seeded waveform check recovered the exact 11 B and independently verified its 11,120 samples.
- **Earlier.** Keep the 12 B encoding. Every third cycle, shorten the 20 s broad check-in window by 250 ms and start both DATA rows 250 ms earlier. Their second 20 s grant then ends at 81.75 s. This preserves the number of grants but changes cold-admission backoff and subsequent traffic.
- **Next cycle.** Hold an 8 s slot just after the next beacon when the controller is continuous. Both joins and DATA wait until second 30 in those cycles. One of two 20 s DATA rows drops out on broad-window cycles. The previous delegate must have the original direct assignment and hear the new grant beacon. Expiry stays anchored to the original cycle. An outage or change of controller cancels the slot. This delays lane-map coverage and can leave reserved time unused.

## Shared-traffic result

All 576 runs used the same 24 traffic seeds across four profiles, two starting conditions and three excess latencies (0, 334 and 400 ms). Each 36-minute run included 12 net members, 48 no-net stations, directed traffic, nine 300 Hz-spaced lanes, two reserved lanes, and the existing controller outage. The 334 ms point is 150 ms beyond the original cliff. Goodput counts verified bytes in completed net objects per minute of elapsed time. Discovery counts directed, reachable no-net station pairs with resolved identity by the deadline. Each column pair is **established / cold admission**.

| Profile at +334 ms | Echoes sent | Objects delivered (of 288 each) | Goodput (B/min) | Pairs discovered (%) | Hidden station-cycles without a map (%) |
|---|---:|---:|---:|---:|---:|
| Approved 12 B | 0 / 0 | 189 / 115 | 48.39 / 14.13 | 99.323 / 99.327 | 100.00 / 100.00 |
| Compact 11 B | 503 / 475 | 190 / 118 | 48.85 / 15.52 | 99.451 / 99.443 | 18.56 / 26.08 |
| Earlier 12 B | 503 / 471 | 190 / 112 | 48.85 / 13.56 | 99.451 / 99.441 | 18.60 / 27.21 |
| Next-cycle 12 B | 412 / 400 | 176 / 108 | 42.37 / 11.30 | 99.350 / 99.342 | 41.13 / 45.77 |

At nominal latency the approved echo delivered 190 / 118 objects at 48.85 / 15.52 B/min with 99.451% / 99.443% discovery. The compact option reproduced those totals at all three latencies. At +400 ms each profile retained its +334 ms delivery, discovery and echo counts. The 96 nominal and +400 ms control rows reproduced the prior sweep on every common field. At +334 ms, moving the slot to the next cycle cost 13% of established goodput and 27% of cold-start goodput against compact. The earlier slot cost 13% of cold-start goodput on these seeds, despite preserving nominal DATA capacity. All four exceeded the 99% discovery target; hidden map coverage was much more sensitive to suppression.

These are paired MAC results with a common link threshold and conditional echo reception probability for both lengths. The single compact audio round trip checks the encoding and duration. Packet error rate under fading, mixed-profile negotiation and physical rig timing remain open. A further 41 ms of combined dispatch delay and uncertainty would suppress even the compact echo at +400 ms. [Per-seed counts and discovery times](results/echo_options.csv) · [Comparison plot](../plots/echo_options.png)

From the repository root with the QUILL Python environment active:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
cd quill/research/net
python echo_options.py --seed 4100 --runs 24 --output results/echo_options.csv
python plot_echo_options.py
python -m unittest -q
cd ../channel
python -m unittest -q test_compact_phy test_delay_search test_flutter test_multipath
```

Traffic seeds are 4100–4123. The rendered compact echo test uses seed 8105.
