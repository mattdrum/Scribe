# HF250 carrier memory between bursts

**Reviewed baseline at `aa23744`.** The tables below preserve the original fixed-pair results. The corrected policy and its paired evaluation appear in [the receiver recovery study](HF250_RECOVERY.md).

The baseline added a Python receive policy for a scheduled, bound contact. Each station tracks the other station from the preamble frequency of a correctly bound, CRC-valid frame. The first measurement uses the existing preamble and postamble to seed a slope. Until a second accepted frame confirms motion, the forecast displacement is limited to 15 Hz. Later measurements use the secant through the latest two accepted preambles, limited to ±1.25 physical Hz/s. Between bursts, the receiver extrapolates to its local capture time and searches ±30 Hz around that frequency. A fresh contact gets one ±400 Hz search. A failed first grant consumes it. Failures never train the predictor. The stock, marker and decision-directed decode stages retain their three-attempt cap. Nothing on air changes and earlier receivers remain compatible. [Python receiver](../../quill/modem/hf250.py) · [Scheduled file reception](../../quill/modem/M2.md#carrier-history-for-a-bound-peer)

**At −6 dB, complete 2 KiB delivery rose from 35 to 254/256 on once-centered cold IC-718 pairs and from 146 to 254/256 on blind pairs.** The two-sided exact 95% interval for each 254/256 result is 97.21–99.91%. The tracking receiver delivered all 256 objects at all three sizes and both SNRs at 10, 21 and 28 MHz.

## Fixed-pair delivery

Complete receiver deliveries out of 256, shown as **fixed search → peer tracking**.

| Rig + fading/Doppler | MHz | SNR | 200 B | 500 B | 2 KiB |
| --- | --- | --- | --- | --- | --- |
| IC-718, centered | 10 | +6 dB | 231 → 256 | 107 → 256 | 35 → 256 |
| IC-718, centered | 10 | -6 dB | 231 → 256 | 108 → 256 | 35 → 254 |
| IC-718, blind | 10 | +6 dB | 37 → 256 | 45 → 256 | 153 → 256 |
| IC-718, blind | 10 | -6 dB | 37 → 250 | 48 → 251 | 146 → 254 |
| Digital-ready | 10 | +6 dB | 256 → 256 | 256 → 256 | 256 → 256 |
| Digital-ready | 10 | -6 dB | 256 → 256 | 256 → 256 | 256 → 256 |
| Digital-ready | 21 | +6 dB | 256 → 256 | 256 → 256 | 256 → 256 |
| Digital-ready | 21 | -6 dB | 256 → 256 | 256 → 256 | 256 → 256 |
| Digital-ready | 28 | +6 dB | 251 → 256 | 253 → 256 | 256 → 256 |
| Digital-ready | 28 | -6 dB | 253 → 256 | 255 → 256 | 256 → 256 |

Each row uses 256 independent simulated station pairs per condition. The columns pair the Package F fixed search with the Package G receiver on identical IQ. The tables link each delivery to the same draw, SNR, policy, object size and four-attempt fragment cap. Both ends keep independent local receive histories. Each reverse ACK sees the opposite signed total offset evaluated 19.116 s later, as specified for this experiment. The historical F study reverses oscillator error and retains the path shift on the reverse leg. Its counts and the earlier 128-draw figures come from different comparisons. The control here reruns the F receiver under G’s channel. [Paired counts, gains, losses and two-sided exact 95% intervals](../../tools/sim/quill/cascade/peer_results/objects.csv)

The IC-718 family starts at the one-minute mark on both radios, using the manufacturer’s ±200 Hz envelope at 10 MHz. Centered pairs get one dial correction leaving ±3 Hz of error. Blind pairs retain their initial difference, up to 400 Hz in magnitude. The digital-ready pair has independent ±0.5 ppm endpoint envelopes. Pair limits at 10, 21 and 28 MHz are ±10, ±21 and ±28 Hz. The model scales the slow, 10 MHz skywave Doppler component by carrier frequency and holds the moderate Watterson tap delay/spread at 1 ms/0.5 Hz for direct comparison. Synthetic thermal time constants and path draws express hypotheses about rigs and propagation. The specification envelopes alone do not establish a distribution of real warm-up rates. [Rig assumptions and sources](HF250_CASCADE_RIG_PROFILES.md#equipment-and-propagation-models-at-10-mhz) · [Profile implementation](../../tools/sim/quill/cascade/profiles.py)

The RF source, receiver LO and path evolve continuously during each object. A station can only update from its own successfully received scheduled frame. Capture timing includes the randomized noise prefix. The forward and reverse physical probes use one representative full DATA and a representative protected ACK per draw. The M2 clock applies these observations to the distinct fragments and cumulative receipt bitmap. It retains the same assumptions about payload class and last-fragment cost as Package F. This is a file simulation. [Raw object outcomes](../../tools/sim/quill/cascade/peer_results/trials.csv.gz) · [Object-clock simulator](../../tools/sim/quill/cascade/persistent.py)

## Where frequency memory helps

We reran the first 32 centered cold pairs at −6 dB with the same first wide scan, ±30 Hz window, CRC gate and in-burst cascade. Only the forecast changed. Counts are complete deliveries out of 32. Holding the first observed carrier tests drift between grants. Holding the latest accepted carrier isolates the incremental contribution of extrapolation.

| Forecast | 200 B | 500 B | 2 KiB |
| --- | --- | --- | --- |
| First carrier, held | 31 | 20 | 6 |
| Last carrier, held | 31 | 31 | 30 |
| Linear forecast | 32 | 32 | 32 |

This small paired comparison describes the sampled trajectories. The 256-pair headline also changes the first-contact and subsequent search widths relative to F. [Ablation outcomes](../../tools/sim/quill/cascade/peer_results/ablation.csv)

In the initial implementation, trial 214 at 28 MHz and −6 dB exposed a failure on a digital-ready link. The first ACK was valid at −3.97 Hz, but its faded postamble suggested −1.25 Hz/s. After misses, the unconfirmed forecast moved from −33.50 to −65.61 to −97.72 Hz. Only one of 60 emitted ACKs arrived and the 2 KiB transfer failed. Limiting the displacement from a single observation to 15 Hz kept the next searches at −18.97 Hz. The third ACK opportunity reacquired at −2.90 Hz and established a two-frame slope of about +0.02 Hz/s. The object completed. The guard recovered that digital-ready object. In the blind cold −6 dB cell it changed 2 KiB delivery from 256/256 with the unguarded predictor to 254/256. Relative to the fixed receiver, the guarded policy gained 109 blind pairs and lost one. All headline tables use the corrected policy. The replay is available with `persistent.py digital_path --rf-mhz 28 --compare-peer --first-draw 214 --draws 1`. [Initial matrix](https://github.com/mattdrum/Scribe/actions/runs/47614795896) · [Corrected matrix](https://github.com/mattdrum/Scribe/actions/runs/47615641399)

## DATA, ACK and airtime

First scheduled DATA and first reverse ACK recovered out of 256. The historical digital + path −6 dB ACK result was 228/256 at 10 MHz. This independent seed bank measures each policy on the same IQ.

| Rig + fading/Doppler | MHz | SNR | DATA, fixed → tracked | ACK, fixed → tracked |
| --- | --- | --- | --- | --- |
| IC-718, centered | 10 | +6 dB | 255 → 255 | 249 → 256 |
| IC-718, centered | 10 | -6 dB | 248 → 248 | 220 → 226 |
| IC-718, blind | 10 | +6 dB | 19 → 256 | 24 → 256 |
| IC-718, blind | 10 | -6 dB | 23 → 249 | 21 → 223 |
| Digital-ready | 10 | +6 dB | 256 → 255 | 256 → 255 |
| Digital-ready | 10 | -6 dB | 255 → 255 | 229 → 229 |
| Digital-ready | 21 | +6 dB | 256 → 256 | 255 → 256 |
| Digital-ready | 21 | -6 dB | 255 → 254 | 225 → 225 |
| Digital-ready | 28 | +6 dB | 247 → 256 | 250 → 255 |
| Digital-ready | 28 | -6 dB | 246 → 254 | 223 → 227 |

Complete digital-ready objects showed no regression. Isolated first bursts did: at 10 MHz and +6 dB each direction dropped from 256 to 255, and at 21 MHz and −6 dB DATA dropped from 255 to 254. At 28 MHz and +6 dB an ACK loss was hidden in the net gain from 250 to 255. The 10 MHz DATA draw 245 and 10/28 MHz ACK draw 147 chose strong peaks inside the onset guard. The 21 MHz DATA draw 30 chose the wrong peak in a deep fade. The first-slot DATA and ACK probes use 256 draws each. Both are measured even when the first DATA fails. A hypothetical ACK in that case updates no live receiver state. During the object replay an ACK is emitted only after decoded DATA. Burst counts over the entire 2 KiB transfer therefore reflect actual opportunities, including repeats and early termination. Those bursts share station pairs and clocks. [First-slot intervals](../../tools/sim/quill/cascade/peer_results/first_bursts.csv)

Over a complete 2 KiB attempt with tracking, DATA and ACK counts are successful / attempted. The remaining columns compare actual ACK reception with perfect feedback on the same station pair.

| Rig + path | MHz | SNR | DATA | ACK | Both delivered | Ideal only | Mean delay s | p95 delay s | Mean extra RF s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IC-718, centered | 10 | +6 dB | 4864/4865 | 4861/4864 | 256 | 0 | 0.0 | 0.0 | 0.0 |
| IC-718, centered | 10 | -6 dB | 4973/5098 | 4301/4973 | 254 | 2 | 2.629 | 25.688 | 2.527 |
| IC-718, blind | 10 | +6 dB | 4864/4867 | 4863/4864 | 256 | 0 | 0.0 | 0.0 | 0.0 |
| IC-718, blind | 10 | -6 dB | 5300/5607 | 3996/5300 | 254 | 1 | 42.881 | 283.852 | 40.972 |
| Digital-ready | 10 | +6 dB | 4864/4866 | 4862/4864 | 256 | 0 | 0.0 | 0.0 | 0.0 |
| Digital-ready | 10 | -6 dB | 4888/4940 | 4370/4888 | 256 | 0 | 2.509 | 25.688 | 2.387 |
| Digital-ready | 21 | +6 dB | 4864/4865 | 4863/4864 | 256 | 0 | 0.0 | 0.0 | 0.0 |
| Digital-ready | 21 | -6 dB | 4889/4935 | 4363/4889 | 256 | 0 | 2.509 | 25.688 | 2.411 |
| Digital-ready | 28 | +6 dB | 4864/4864 | 4862/4864 | 256 | 0 | 0.0 | 0.0 | 0.0 |
| Digital-ready | 28 | -6 dB | 4890/4939 | 4380/4890 | 256 | 0 | 2.609 | 25.688 | 2.507 |

Each paired cost uses the observed DATA history and compares actual feedback with a receiver that hears every emitted ACK. Both use the same cumulative bitmap and four-attempt cap. Delay ends at final receiver delivery. RF occupancy counts 18.616 s per DATA and 6.072 s per emitted ACK, including the last one in both timelines. A full resend slot reserves 25.688 s with the turnaround guards. A later bitmap can absorb an ACK loss with zero extra time. The CSV reports mean, median and p95 on pairs completed under both policies. It counts pairs completed under only one policy separately. [All sizes and per-direction counts](../../tools/sim/quill/cascade/peer_results/ack_cost.csv)

At −6 dB the centered cold 2 KiB cases that completed under both feedback models averaged 2.63 s of additional delay and 2.53 s of additional RF occupancy. Blind pairs averaged 42.88 s and 40.97 s respectively. Perfect ACK reception would also have completed two additional centered pairs and one additional blind pair.

## Acquisition threshold

The correlation-energy ratio takes the maximum across every searched onset and offset. A 256-window calibration set gave peaks of 2.152 (wide) and 1.903 (±30 Hz). Candidate thresholds were raised from 2.15 to 2.35 and 2.25, respectively. In 2,048 independent held-out AWGN windows, the maxima were 2.155 and 1.980. The measured margins were 0.195 and 0.270. At 2.15 one held-out wide scan crossed the gate. At the selected thresholds zero scans crossed and zero frames were released. The one-sided 95% upper limit for zero crossings in 2,048 is 0.146% **per noise window** for each search. Alternate searches on the same window are paired.

At −6 dB on a separate blind cold IC-718 + path sample, all 256 DATA and 256 ACK first preambles crossed 2.35. Minimum signal metrics were 3.595 and 3.164. Preamble detection, decode success and authenticated origin are distinct observations. Neighboring valid signals, busy bands and non-Gaussian interference need separate qualification. A receiver with a wide grant processes the original capture before narrow lane filtering; its source has to contain the displaced spectrum. An unscheduled listener cannot infer the intended lane or peer from an unknown carrier hundreds of Hz off frequency. [Per-window metrics](../../tools/sim/quill/cascade/peer_results/acquisition.csv.gz) · [Margin experiment](../../tools/sim/quill/cascade/acquisition_margin.py)

## Cost and hardware

Median process CPU in milliseconds and peak process RSS in MiB. Native rows use hosted CPUs. The QEMU rows use four timed draws per group under Linux user-mode emulation. An A72 core model identifies the Pi 4 CPU class. A710 identifies a mobile core class. Neither environment is a physical Pi or Android handset. Physical runs remain open.

| Platform | Receive mode | DATA ms | ACK ms | 9-lane idle ms | Peak MiB |
| --- | --- | --- | --- | --- | --- |
| AMD EPYC 9V45 | first | 38.4 | 24.2 | — | 280.0 |
| AMD EPYC 9V45 | predicted | 25.5 | 13.5 | — | 280.8 |
| AMD EPYC 9V45 | idle | — | — | 2,116.7 | 257.5 |
| AMD EPYC 9V45 | idle-grant | — | — | 1,977.9 | 285.0 |
| Neoverse-V3 | first | 42.9 | 27.6 | — | 243.2 |
| Neoverse-V3 | predicted | 32.0 | 18.6 | — | 243.4 |
| Neoverse-V3 | idle | — | — | 2,150.7 | 206.3 |
| Neoverse-V3 | idle-grant | — | — | 2,021.2 | 247.2 |
| QEMU Cortex-A72 | first | 1,169.9 | 781.5 | — | 420.0 |
| QEMU Cortex-A72 | predicted | 863.9 | 530.2 | — | 369.6 |
| QEMU Cortex-A72 | idle | — | — | 57,638.8 | 298.7 |
| QEMU Cortex-A72 | idle-grant | — | — | 51,670.2 | 407.1 |
| QEMU Cortex-A710 | first | 1,307.4 | 878.4 | — | 405.9 |
| QEMU Cortex-A710 | predicted | 977.4 | 994.8 | — | 370.6 |
| QEMU Cortex-A710 | idle | — | — | 85,606.6 | 315.7 |
| QEMU Cortex-A710 | idle-grant | — | — | 48,881.1 | 413.3 |

The CPU penalty of scanning all nine idle lanes is the cost of processing the entire 26-second capture. The no-grant scan averages 8.3% of one core on hosted ARM and 8.1% on hosted x86 over the 26-second file. It does not establish active nine-lane capacity. [Native benchmark runs](https://github.com/mattdrum/Scribe/actions/runs/47615641464)

On a local Xeon Platinum 8573C, decimation, coarse search and fine acquisition alone used a median 27.8 ms CPU at ±400 Hz and 11.3 ms at ±30 Hz. The 32 paired −6 dB windows carried the same in-band ACK for both widths. This isolates search cost before header, LDPC and CRC work. [Search-only timings](../../tools/sim/quill/cascade/peer_results/search_cost.csv)

Each native benchmark group contains 16 warmed, single-threaded observations. First-contact and predicted measurements decode full weak AWGN packets near the search edge (350–400 Hz in either direction). The predicted group first hears a valid frame on the same carrier. An idle trial scans all nine lanes and all overlapping windows of a 26-second saved-bandwidth noise capture. Its granted variant includes one fresh wide-contact search. Timing excludes IQ generation and includes the complete receive call. RSS is the whole process high-water mark, including interpreter, NumPy/SciPy and JIT. The receive-only device checklist and repeat commands are in HARDWARE.md. [Raw timing and peak RSS](../../tools/sim/quill/cascade/peer_results/benchmark.csv) · [Hardware commands](../../tools/sim/quill/cascade/HARDWARE.md)

## Reproduce

Use Python 3.12 with NumPy 2.5.5, SciPy 1.18.1 and Numba 0.68.1. Run these from the checkout root. The complete experiment uses three digital frequencies and two cold profiles. Each local simulation can be sharded by draw ID. The archived summaries can also be reproduced without repeating the IQ generation.

```sh
export OPENBLAS_NUM_THREADS=1
s=tools/sim/quill/cascade
python "$s/persistent.py" cold718_path --rf-mhz 10 --compare-peer > cold-centered.csv
python "$s/persistent.py" cold718_blind_path --rf-mhz 10 --compare-peer > cold-blind.csv
for mhz in 10 21 28; do
  python "$s/persistent.py" digital_path --rf-mhz "$mhz" --compare-peer > "digital-$mhz.csv"
done
python "$s/peer_report.py" "$s/peer_results/trials.csv.gz" --out /tmp/hf250-peer-summary
python "$s/acquisition_margin.py" > acquisition.csv
python "$s/acquisition_margin.py" --search-cost > search-cost.csv
python "$s/memory_ablation.py" > memory-ablation.csv
python -m pytest -q quill/modem/test_peer_carrier.py "$s/test_clocks.py"
```

Measured replay takes paired WWV/RX888 CSVs through the same object clock. Replaying the 1,801-second synthetic calibration WAV-derived trace against a zero reference completed all three sizes at both SNRs in a one-draw integration check. Real cold rigs remain a separate measurement. Both research workflows run on relevant file changes across branches and support manual dispatch once present on the default branch. [Measured-curve command](../../tools/sim/quill/cascade/HARDWARE.md#replay-an-entire-object)

The integrity ADR remains a draft. Option C is the V1 choice. A striped digest is recorded for a possible future negotiated profile. [Draft integrity ADR](../adr/proposed-quill-object-integrity.md) · [Corrected CRC bounds and reassembly gates](HF250_RECEIVER_HARDENING.md)
