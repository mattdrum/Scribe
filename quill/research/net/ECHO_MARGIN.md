# Alpha acceptance test for echo timing

**Historical experiment.** The current profile defaults to the 11 B compact echo. [Current specification](../NET_DESIGN.md#profile-bound-reservation-echo)

The **default two-lane HF net enables the complete 12 B, single-hop reservation echo**, subject to its designation and a pre-PTT timing check. A missing or over-budget measurement suppresses the frame for that cycle. This preserves the CRC, cycle and expiry fields and leaves the final 1 s guard available. The alpha modem will own the decision for CAT, serial PTT and VOX before audio or a key command can leave the application. [Alpha acceptance test](../../ALPHA_MODEM.md#echo-acceptance-test)

The 5,816 ms waveform plus 1,000 ms of assumed transitions occupies 6,816 ms of a 7,000 ms window. The margin is **184 ms above the assumed transitions**. With a 1,150 ms transition bound, 20 ms of timing uncertainty and 15 ms of dispatch lateness, the required time is 7,001 ms and the echo is dropped. Measure PTT-to-waveform and end-to-clear/recovery separately so that the nominal 1,000 ms is replaced, not added twice.

## Fixed-latency simulation

The paired sweep covers 0–400 ms of additional transition latency in 25 ms steps plus 183, 184 and 185 ms. Each setting uses twelve net members, 48 no-net stations, both cold and established starts, and the 24 original traffic seeds. All delegates share the same hypothetical transition bound. Dispatch is on time with zero added timing uncertainty in this sensitivity study. Each admitted echo occupies its full adjusted time in the event queue, including empty carrier. Suppression occurs after the beacon has already advertised the assignment.

| Extra latency | Transition bound | Margin before suppression | Established TX / suppressed | Cold TX / suppressed |
|---:|---:|---:|---:|---:|
| 0 ms | 1,000 ms | +184 ms | 503 / 0 | 475 / 0 |
| 100 ms | 1,100 ms | +84 ms | 503 / 0 | 475 / 0 |
| 183 ms | 1,183 ms | +1 ms | 503 / 0 | 475 / 0 |
| 184 ms | 1,184 ms | 0 ms | 503 / 0 | 475 / 0 |
| 185 ms | 1,185 ms | −1 ms | 0 / 488 | 0 / 462 |
| 200 ms | 1,200 ms | −16 ms | 0 / 488 | 0 / 462 |
| 400 ms | 1,400 ms | −216 ms | 0 / 488 | 0 / 462 |

At 184 ms extra latency the established net delivered 190 objects, with 412 of 2,220 hidden station-cycles lacking a live map and 7 scheduled DATA receptions hit by hidden stations. At 185 ms and above it delivered 189, with 2,220 hidden station-cycles lacking a map and 30 DATA receptions hit. Echo suppression changes later collisions and which delegates hear the next beacon, so the number eligible to send also changes. These are MAC simulation outcomes. Actual rig latency, its distribution and timing uncertainty await the integrated alpha's conducted bench mode. [All 960 per-seed rows](results/echo_margin.csv) · [Margin and transmissions plot](../plots/echo_margin.png)

From the repository root, use the existing QUILL Python environment. Seeds are 4100–4123.

```sh
export PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
cd quill/research/net
python echo_margin.py --seed 4100 --runs 24
python plot_echo_margin.py
python -m unittest -q
cd ../channel
OPENBLAS_NUM_THREADS=1 python -m unittest -q test_compact_phy test_delay_search test_flutter test_multipath
```
