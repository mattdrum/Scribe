# HF250 drift retry, decision tracking and ACK cost

**Compatibility.** Nothing on air changes. Both options operate entirely in the receiver on the existing HF250 preamble, header, payload pilots, postamble, DATA and ACK bytes. Old receivers stay compatible and retain their original performance. A station can upgrade its receive path independently. The studies below evaluate simulated IQ captures. [Package D diagnosis](HF250_STRESS_DIAGNOSIS.md) · [Package F cascade, rig profiles and complete-object delivery](HF250_CASCADE_RIG_PROFILES.md)

**Select the decision-directed retry for further receiver research when the oscillator trajectory is unknown.** At −6 dB it recovered 177/256 warm-up and 173/256 wandering DATA bursts. The marker retry recovered 38 and 11. At +6 dB the decision-directed loop recovered 246 and 247 in those same cases. Its worst observed DATA result across the four headline conditions and both SNRs was 118/256, versus 11/256 for the marker retry. This choice gives weight to surviving each trajectory. The simpler two-marker fit is still preferable for a known linear weak link. Under combined stress at −6 dB it delivered 215/256 against 118/256. A field-weighted choice needs a distribution of real oscillator trajectories. Both receivers remain simulations. SMPL stays first post-alpha.

## Drift ceiling and changing drift

The matrix pairs stock, marker retry and decision-directed tracking on the same 256 independent channel realizations per cell. Each draw supplies independently faded forward DATA and reverse ACK, with different packet bytes and noise across draws. The channel is moderate Watterson HF. All receivers see the same scheduled length, matched peak power, random onset and initial offset in ±8 Hz. SNR is peak power divided by noise in 2,500 Hz. Reusing a draw across rates, policies and SNRs supports paired comparisons. Each DATA entry gives the exact delivery count out of 256 followed by its two-sided 95% Clopper–Pearson interval for delivery probability. [All DATA and ACK rates, paired wins and confidence intervals](../../tools/sim/quill/hardening/physical.csv)

| Oscillator or stress | SNR | Stock DATA | Marker retry DATA | Decision-directed DATA |
| --- | --- | --- | --- | --- |
| Linear 0.50 Hz/s | +6 dB | 0 (0.0–1.4%) | 253 (96.6–99.8%) | 248 (93.9–98.6%) |
| Linear 0.50 Hz/s | -6 dB | 0 (0.0–1.4%) | 238 (89.1–95.8%) | 175 (62.3–74.0%) |
| Warm-up | +6 dB | 0 (0.0–1.4%) | 57 (17.3–27.9%) | 246 (92.9–98.1%) |
| Warm-up | -6 dB | 0 (0.0–1.4%) | 38 (10.7–19.8%) | 177 (63.1–74.7%) |
| Wander | +6 dB | 0 (0.0–1.4%) | 12 (2.4–8.0%) | 247 (93.4–98.4%) |
| Wander | -6 dB | 0 (0.0–1.4%) | 11 (2.2–7.6%) | 173 (61.5–73.3%) |
| Combined | +6 dB | 0 (0.0–1.4%) | 253 (96.6–99.8%) | 250 (95.0–99.1%) |
| Combined | -6 dB | 0 (0.0–1.4%) | 215 (78.9–88.3%) | 118 (39.9–52.4%) |

Across the requested range the marker retry recovered 250–256 of 256 DATA bursts per +6 dB point and 231–252 at −6 dB. Using 90% observed delivery as a descriptive threshold, its first sampled sub-90% point was 1.3 Hz/s at +6 dB (199/256) and 1 Hz/s at −6 dB (219/256). The first sub-50% point was 1.4 and 1.35 Hz/s, respectively. The table shows the falloff around the estimator's 1.25 Hz/s clamp. Adjacent samples share draws and the experiment does not locate an exact physical cutoff.

| Absolute linear drift (Hz/s) | Marker DATA at +6 dB (of 256) | Marker DATA at −6 dB (of 256) |
| --- | --- | --- |
| 0.50 | 253 | 238 |
| 0.75 | 251 | 233 |
| 1.00 | 247 | 219 |
| 1.25 | 242 | 212 |
| 1.30 | 199 | 163 |
| 1.35 | 131 | 112 |
| 1.40 | 57 | 58 |
| 1.50 | 0 | 1 |
| 2.00 | 0 | 0 |

The primary linear sweep uses both signs of every magnitude from 0 through 0.5 Hz/s in steps of 0.025. The extension tests 0.75, 1, 1.25, 1.30, 1.35, 1.40, 1.5 and 2 Hz/s. The marker receiver fits a single slope, bounded to ±1.25 Hz/s, from the two existing markers. In the **warm-up** case the drift rate steps from ±0.50 to ±0.05 Hz/s halfway through each burst, with continuous frequency at the transition. The **wander** case adds a sinusoidal offset of 2 Hz amplitude and 20 s period with independent random phase, shifted to start at zero relative offset. The **combined** case uses Package D’s ±0.5 Hz/s drift, 0.1% impulsive samples at 10× noise amplitude, and 0 dB-saturation Rapp amplifier. The other cells isolate oscillator motion. [Signal generation and decision loop](../../tools/sim/quill/hardening/experiment.py)

![Exact DATA delivery over the requested linear range and the ceiling extension](../../tools/sim/quill/hardening/linear.png)

![DATA and ACK under changing oscillator rate and slow wander](../../tools/sim/quill/hardening/curved.png)

The alternative makes a hard decision on each unknown GMSK payload symbol. It aligns timing on known header pilots, removes the initial carrier, matched-filters the principal component, then feeds the decision’s phase error back into a second-order symbol-spaced loop. Known header symbols and pilots anchor the loop. It smooths the frequency estimates with a 63-symbol median, de-rotates the buffered samples and retries the same header, LDPC and CRC once. The loop uses the configured scheduled length to regenerate the public header. It receives no transmitted payload decisions, true frequency, drift law or channel taps. Both policies retain an already CRC-valid stock decode. The comparative sweep shares the stock pass. Stand-alone timing runs each policy separately. [Marker estimator](../../tools/sim/quill/stress/receiver.py) · [Decision-directed estimator](../../tools/sim/quill/hardening/experiment.py)

## Complete objects and the cost of a missing ACK

Exact 2,048 B receiver deliveries out of 10,000 paired object replays. Brackets give 95% probability bounds from the 256 physical draws per direction. Bounds are rounded. The full table includes 200 B, 500 B and 2,048 B, plus receiver and sender times for each SNR and drift point. [All object sizes and clocks](../../tools/sim/quill/hardening/objects.csv)

| Condition | SNR | Stock | Marker retry | Decision-directed |
| --- | --- | --- | --- | --- |
| Linear 0.50 Hz/s | +6 dB | 0 [0.00–<0.01%] | 10,000 [99.97–100.00%] | 10,000 [99.97–100.00%] |
| Linear 0.50 Hz/s | -6 dB | 0 [0.00–<0.01%] | 9,804 [74.93–100.00%] | 7,268 [20.52–92.56%] |
| Warm-up | +6 dB | 0 [0.00–<0.01%] | 1 [0.00–0.34%] | 10,000 [99.92–100.00%] |
| Warm-up | -6 dB | 0 [0.00–<0.01%] | 0 [0.00–<0.01%] | 7,460 [22.52–93.36%] |
| Wander | +6 dB | 0 [0.00–<0.01%] | 0 [0.00–<0.01%] | 9,999 [99.94–100.00%] |
| Wander | -6 dB | 0 [0.00–<0.01%] | 0 [0.00–<0.01%] | 7,297 [25.22–91.70%] |
| Combined | +6 dB | 0 [0.00–<0.01%] | 10,000 [99.97–100.00%] | 10,000 [99.97–100.00%] |
| Combined | -6 dB | 0 [0.00–<0.01%] | 8,860 [18.95–99.70%] | 1,228 [0.03–39.57%] |

M2 sends 112-byte fragments and a cumulative ACK bitmap. Losing one ACK leaves the sender’s bitmap stale. A later ACK can confirm several previously received fragments at once. Retransmission uses the still-unconfirmed fragment indices, with up to four attempts per fragment. The receiver may already hold the original bytes. A 2,048 B object uses 16 fragments in a 1,792 B transfer and three more in a 256 B transfer. The first transfer must be confirmed before the second starts. Receiver delivery stops the clock at the last byte. Sender confirmation includes the last half-second turnaround and 6.072 s ACK. Each duplicate DATA/response slot costs 25.688 s. [M2 transport](../../quill/research/net/transport.py) · [Delivery and confirmation replay](../../tools/sim/quill/hardening/analysis.py)

With the original Package D marker DATA bank and its **61/64 valid ACKs**, imperfect feedback added **1.380 s** on average to 2 KiB receiver delivery relative to perfect feedback, paired on completed objects. The new combined-stress bank produced 251/256 valid marker ACKs at +6 dB and 160/256 at −6 dB. Their paired 2 KiB penalties were 0.565 s and 17.886 s. In the original 61/64 case, median sender confirmation for 2 KiB rose from 487.6 to 513.3 s, while median receiver delivery held at 481.0 s. The stock-feedback rows model a marker-capable DATA receiver with a legacy ACK receiver.

| Bank, SNR | Bytes | ACK receiver | Delivered / confirmed of 10,000 | Receiver p50 / p95 (s) | Sender p50 / p95 (s) | Mean receiver Δ vs marker ACK (s) |
| --- | --- | --- | --- | --- | --- | --- |
| D, +6 dB | 2,048 | Marker | 9998 / 9998 | 481.0 / 532.4 | 513.3 / 538.9 | 0.0 |
| D, +6 dB | 2,048 | Perfect | 10000 / 10000 | 481.0 / 532.4 | 487.6 / 538.9 | -1.38 |
| D, +6 dB | 2,048 | Stock | 7132 / 3656 | 660.8 / 1200.3 | 770.1 / 1335.3 | 229.885 |
| E, +6 dB | 200 | Marker | 10000 / 10000 | 44.3 / 44.3 | 50.9 / 50.9 | 0.0 |
| E, +6 dB | 200 | Perfect | 10000 / 10000 | 44.3 / 44.3 | 50.9 / 50.9 | -0.013 |
| E, +6 dB | 500 | Marker | 10000 / 10000 | 121.4 / 147.1 | 127.9 / 153.6 | 0.0 |
| E, +6 dB | 500 | Perfect | 10000 / 10000 | 121.4 / 147.1 | 127.9 / 153.6 | -0.005 |
| E, +6 dB | 2,048 | Marker | 10000 / 10000 | 481.0 / 506.7 | 487.6 / 513.3 | 0.0 |
| E, +6 dB | 2,048 | Perfect | 10000 / 10000 | 481.0 / 506.7 | 487.6 / 513.3 | -0.565 |
| E, +6 dB | 2,048 | Stock | 7416 / 3145 | 686.5 / 1354.4 | 795.8 / 1463.7 | 286.61 |
| E, -6 dB | 2,048 | Marker | 8860 / 8392 | 583.8 / 686.5 | 590.3 / 718.8 | 0.0 |
| E, -6 dB | 2,048 | Perfect | 9873 / 9873 | 558.1 / 660.8 | 564.6 / 667.4 | -17.886 |
| E, -6 dB | 2,048 | Stock | 0 / 0 | — / — | — / — |  |

With otherwise perfect DATA, losing the first three ACKs in a 2,048 B transfer pair leaves receiver delivery at 481.000 s. The fourth ACK confirms all four fragments. Losing the ACKs for fragments 14, 15 and 16 of its first transfer forces **one** full fragment repeat before transfer two starts. Delivery rises to 506.688 s. Neither pattern restarts the whole object.

The timing comparisons use 10,000 paired M2 replays per cell with common fragment/attempt indices, the original DATA mask and normal ACK slot duration even in the perfect-feedback counterfactual. The sender-confirmed and receiver-delivered denominators are in the CSV. Timing quantiles use completions only. Paired mean delay uses the intersection of successes. Channels are independently redrawn between attempts. Persistent fades or a different retry policy could change these times. [All sizes, both clocks and duplicate counts](../../tools/sim/quill/hardening/ack_cost.csv)

**How to read the object intervals.** The headline object bounds reflect the finite physical sample. For a one-transfer object with n fragments, independent DATA success probability p and four attempts, receiver delivery has probability g(p)ⁿ, where g(p) = 1 − (1 − p)⁴. Transforming an exact binomial interval for p gives a 95% interval. For 2 KiB let b be the probability of successful DATA and ACK in the same slot. Simultaneous 97.5% marginal intervals give a conservative 95% enclosure from g(b_low)¹⁶g(p_low)³ to g(p_high)¹⁹. The lower event guarantees confirmation of the first transfer and delivery of the second. The actual bitmap can confirm earlier. The upper event requires every DATA fragment to arrive. At high ACK loss the enclosure can be wide. The replays estimate the point value and timing. The analysis checks both its delivery clock and attempts against the reference reassembler. [Full object table](../../tools/sim/quill/hardening/objects.csv)

## Wrong decodes and integrity

In 32,768 scheduled DATA/ACK inputs there were 23,715 second-pass attempts per policy. The marker retry accepted 0 wrong frames and the decision-directed retry accepted 0. The natural-error audit re-ran every marker retry whose LDPC output reached transport validation and failed it, plus any incorrect acceptance. A candidate is CRC-evaluable when its decoded fields locate the checksum. Many failed retries never produced a codeword. Draws recur across sweep settings, so the pooled attempt count does not give an independent binomial bound.

For a larger wrong-decode sample, a separate control kept each transport CRC and changed random payload bytes **before** LDPC encoding. Each receiver decoded actual stressed samples with 256 independent physical draws per direction. This tests the transport check on incorrect decoded bytes under a known substitution. It does not estimate how often noise alone makes LDPC converge to those bytes. The last column is the one-sided 95% upper bound conditional on an evaluable wrong candidate in that control. [Every monitored CRC decision](../../tools/sim/quill/hardening/crc_audit.csv.gz) · [Physical raw outcomes](../../tools/sim/quill/hardening/trials.csv.gz)

| Population | Retry | Frame | Wrong codewords | CRC evaluable | CRC passed | Wrong delivered | 95% upper |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Natural | Marker | DATA | 0 | 0 | 0 | 0 | — |
| Natural | Marker | ACK | 14 | 14 | 0 | 0 | — |
| Stale CRC | Marker | DATA | 256 | 256 | 0 | 0 | 1.16% |
| Stale CRC | Marker | ACK | 250 | 250 | 0 | 0 | 1.19% |
| Stale CRC | Decision-directed | DATA | 247 | 247 | 0 | 0 | 1.21% |
| Stale CRC | Decision-directed | ACK | 256 | 256 | 0 | 0 | 1.16% |

The PHY header uses CRC-16/CCITT. The DATA and ACK transport check is **32-bit IEEE CRC-32**. Compact DATA includes the agreed binding in its CRC input. M2 also stores a **CRC-32 of the complete transfer body** in each fragment and checks it on reassembly. The inbox also requires a consistent type hint, logical length and stored body CRC across fragments for the same transfer. It rejects conflicting bytes at a repeated index and requires the full receipt bitmap before checking the reassembled body. Those gates can reject an otherwise CRC-valid frame, but they are not an independent whole-object hash. A wrong body whose frame CRC happens to pass can still fail the complete-body CRC. The same polynomial is used twice, so some fixed-length payload error patterns are invisible to both. Multiplying the two probabilities as independent 32-bit tests would overstate protection. The two M2 pieces of a 2 KiB example are checked separately. A higher-layer resource with an independently trusted SHA-256 manifest is checked against that digest when its caller implements that check. The simulation's byte-for-byte reference comparison is scoring instrumentation. [Transport validation](../../quill/research/net/transport.py) · [Header CRC](../../quill/research/drift/framing.py) · [Resource manifest verification](../../scribe/scribe/dictupdate.py)

For an erroneous candidate with a uniformly random checksum syndrome, the expected false pass is 2⁻³², about 2.33 × 10⁻¹⁰. At the four-attempt transport cap there are 8, 20 or 76 DATA slots per 200 B, 500 B or 2 KiB object. The later three-stage receiver can test three candidates in each slot. The corresponding conservative union estimates for **any wrong DATA candidate** are 24/2³² = 5.59 × 10⁻⁹, 60/2³² = 1.40 × 10⁻⁸ and 228/2³² = 5.31 × 10⁻⁸, assuming a uniform syndrome for each wrong candidate. These bounds do not require independence between retries. Counting three potential ACK candidates in every slot doubles the estimates. For a single already-wrong reassembly with a trustworthy stored CRC and uniform independent body syndrome, a 32-bit object check likewise passes about once in 2³². Actual end-to-end undetected delivery depends on the joint error pattern and channel. The physical sample cannot resolve a one-in-billions rate.

## Decode time and peak memory

Median process CPU time in milliseconds per scheduled burst, eight timed draws per group. The last column is peak process memory across all four groups. At +6 dB, the decision-directed retry added about 2 ms of DATA CPU over the marker retry on each native machine. Emulator timings describe these host runs only and cannot predict handset or Pi real-time margins.

| Platform | Policy | +6 DATA (ms) | +6 ACK (ms) | −6 DATA (ms) | −6 ACK (ms) | Peak MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Xeon, native | Stock | 120.9 | 42.4 | 115.0 | 30.8 | 222 |
| Xeon, native | Marker retry | 151.9 | 57.1 | 138.6 | 51.3 | 221 |
| Xeon, native | Decision-directed | 153.6 | 59.0 | 157.9 | 50.7 | 235 |
| Neoverse-N2, native | Stock | 84.3 | 33.2 | 85.9 | 23.2 | 272 |
| Neoverse-N2, native | Marker retry | 108.8 | 43.8 | 104.0 | 37.1 | 240 |
| Neoverse-N2, native | Decision-directed | 110.6 | 44.2 | 114.7 | 36.9 | 249 |
| Cortex-A72, emulated | Stock | 1,759.7 | 703.0 | 1,928.0 | 615.5 | 419 |
| Cortex-A72, emulated | Marker retry | 3,622.3 | 1,496.8 | 3,724.8 | 1,271.9 | 395 |
| Cortex-A710, emulated | Stock | 2,189.3 | 799.4 | 2,286.2 | 590.1 | 431 |
| Cortex-A710, emulated | Marker retry | 4,564.8 | 1,752.2 | 4,594.2 | 1,514.6 | 391 |

Each policy ran single-threaded OpenBLAS in a separate process. Identically seeded file fixtures cover eight draws at each of −6 and +6 dB for both DATA and ACK under combined stress. A clean frame primes the full decoder and an extra stressed frame warms the policy before each timed group. The raw CSV gives process CPU, elapsed wall time, exactness and Linux maximum resident set size in KiB. Reported peak MiB is the maximum per policy across the benchmark process, including Python, NumPy/SciPy, JIT, modem setup and input buffers. Stock timing stops when the existing PHY returns information bytes. Retry timing includes transport CRC validation. JIT and setup paths can give stock a higher peak than a retry policy. The native x86 host was a Xeon Platinum 8573C. The native Linux ARM64 CI runner reported Neoverse-N2. Both emulated configurations ran ARM64 Linux Python under QEMU user-mode 10.0.13 on the x86 host. Cortex-A72 is the Pi 4 core class and Cortex-A710 is a mobile core model. Their CPU and RSS measurements include host emulation. A physical Pi and an Android handset were unavailable. [Per-decode measurements](../../tools/sim/quill/hardening/benchmark.csv) · [Native ARM job](https://github.com/mattdrum/Scribe/actions/runs/47605861131)

## Reproduce

Use Python 3.12, NumPy 2.5.5, SciPy 1.18.1, Numba 0.68.1 and Matplotlib 3.11.2. From the checkout root:

```sh
s=tools/sim/quill/hardening
export OPENBLAS_NUM_THREADS=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/quill-mpl
mkdir -p /tmp/hf250-e
python "$s/analysis.py" "$s/trials.csv.gz" --out /tmp/hf250-e
cmp /tmp/hf250-e/physical.csv "$s/physical.csv"
cmp /tmp/hf250-e/objects.csv "$s/objects.csv"
cmp /tmp/hf250-e/ack_cost.csv "$s/ack_cost.csv"
python "$s/plot.py" --data /tmp/hf250-e/physical.csv --out /tmp/hf250-e
python "$s/experiment.py" | gzip -n > /tmp/hf250-e/fresh.csv.gz
python "$s/integrity.py" natural --traces "$s/trials.csv.gz" > /tmp/hf250-e/natural.csv
python "$s/integrity.py" stale_crc --policy marker > /tmp/hf250-e/negative-marker.csv
python "$s/integrity.py" stale_crc --policy dd > /tmp/hf250-e/negative-dd.csv
python "$s/benchmark.py" prepare /tmp/hf250-e/iq
for p in stock marker dd; do
  python "$s/benchmark.py" run /tmp/hf250-e/iq --policy "$p" > "/tmp/hf250-e/time-$p.csv"
done
```

For the emulated measurements use an AArch64 Python 3.12.16 executable, matching AArch64 wheels with llvmlite 0.50.0, an ARM64 glibc 2.41 sysroot and separate Numba caches per CPU. Run each policy in a fresh process, substituting `cortex-a710` for the mobile-core measurement.

```sh
qemu-aarch64 -cpu cortex-a72 -L "$arm_sysroot" \
  -E LD_LIBRARY_PATH="$arm_sysroot/usr/lib/aarch64-linux-gnu" -E PYTHONPATH="$arm_site" \
  -E OPENBLAS_NUM_THREADS=1 -E NUMBA_CPU_NAME=generic -E NUMBA_CACHE_DIR=/tmp/numba-a72 \
  "$arm_python" "$s/benchmark.py" run /tmp/hf250-e/iq --platform qemu-cortex-a72 --policy marker
```
