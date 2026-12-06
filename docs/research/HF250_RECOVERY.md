# HF250 receiver recovery on scheduled grants

The Python receiver policy was frozen at `efe4e76` before generating the held-out station pairs. It changes acquisition and carrier history in the receiver. Old receivers, the waveform, the preamble/postamble, transport fields and CRC stay compatible. Both endpoints keep independent clocks and histories. [Receiver](../../quill/modem/hf250.py) · [Historical G table at aa23744](HF250_PEER_TRACKING.md) · [Study protocol](../../tools/sim/quill/cascade/evaluate_recovery.py)

## Reviewed failure witnesses and cost

| Bank 735129 | Old coarse peak | Corrected result | Median full-grant CPU, old → new |
|---|---|---|---:|
| DATA draw 245, 10 MHz, +6 dB | 48.49 at hop 2 beat the admissible 47.53 | Exact, first candidate | 30.5 → 44.2 ms |
| ACK draw 147, 10 MHz, +6 dB | 40.73 at hop 6 beat 37.74 | Exact, first candidate | 26.9 → 26.7 ms |
| ACK draw 147, 28 MHz, +6 dB | 37.99 beat 37.55; the 250→255 aggregate masked this loss | Exact, first candidate | 26.9 → 26.9 ms |
| DATA draw 30, 21 MHz, −6 dB | Fade put a 3.130 peak above the true ~3.069 peak | Exact, second distinct candidate, two decoder attempts | 64.5 → 60.4 ms |

The receiver masks coarse hops 0–40 before ranking. A global search retains an alternate outside the primary peak’s five-hop/eight-bin lobe. Both candidates and the marker/decision-directed recovery share at most three decoder attempts. A first-attempt success stops processing. An unbound or CRC-invalid result cannot spend the next grant’s wide acquisition. The headline CPU numbers are 16 warmed single-thread medians on the local x86 host, including the complete receive call. The table includes the cost of actually decoding a rescued burst. [Full timing observations](../../tools/sim/quill/cascade/recovery_results/cost.csv) · [Witness tests](../../tools/sim/quill/cascade/test_recovery.py)

Recovery searches ±400 physical Hz until a valid bound frame, then uses ±30/60/120/400 according to misses and elapsed seconds times oscillator-rate uncertainty. Initially that uncertainty is 1.25 Hz/s. The confirmed absolute slope innovation is bounded to 0.15–1.25 Hz/s. The first marker slope is bounded to ±1.25 Hz/s and has no displacement cap. Odd misses hold the measured carrier and even misses extrapolate until two observations establish the rate. After three misses the receiver searches the nominal ±400 Hz range. Both cold blind DATA and ACK forecasts can follow 28 Hz per 25.688-second slot. Draws 94 and 174 and the 28 MHz draw 214 now complete the 2 KiB trial. [Prediction rules](../../quill/modem/M2.md#carrier-history-for-a-bound-peer)

A stronger or weaker same-preamble neighbor at ±300 Hz can win acquisition. A CRC and peer binding must match before release or training. When a foreign decode wins, the alternate can come from beyond half a lane to avoid replicas of the same preamble. Tests cover both relative power orders, both directions and subsequent acquisition of the legitimate peer after a foreign-only grant. A same-binding signal on an adjacent lane and a sufficiently displaced intended signal can produce identical IQ. Lane provenance in that case needs trusted scheduling or additional information. [Bound-neighbor tests](../../quill/modem/test_peer_carrier.py)

## Synthetic threshold evidence

Each cell uses 2,048 paired independent idle windows at each search width. The coherent carrier has uniform ±400 Hz offset and 10 dB power above unit total complex noise. Poisson impulses start four times per second with 1–20 affected samples and ten times the baseline RMS. The frozen trigger uses 2.25 for ±30 Hz and 2.35 for wider searches. Every crossing went through the full bounded CRC and binding path.

| Idle population | ±30 / 2.25 | ±60 / 2.35 | ±120 / 2.35 | ±400 / 2.35 | False released frames |
|---|---:|---:|---:|---:|---:|
| AWGN | 0 | 0 | 0 | 0 | 0 |
| AWGN + carrier | 0 | 0 | 0 | 0 | 0 |
| AWGN + impulses | 344 | 334 | 542 | 1,048 | 0 |

For 0/2,048 the exact one-sided 95% upper bound is 0.146% per window. The review's extreme-value estimate at 2.35 is about 2×10⁻⁵ per wide AWGN window. A separate generalized extreme-value fit to these 2,048 maxima gives 6.45×10⁻⁷. Extrapolated tails are sensitive to the fit. Neither figure bounds impulsive preamble triggers. A blind station can search wide on every grant. Across four such AWGN opportunities the review estimate gives about 8×10⁻⁵ for any crossing, and the conservative union of the empirical upper bounds is 0.584%. The largest observed wide metrics were 2.219, 2.127 and 4.235. No idle group released a packet. Paired widths and cutoffs do not multiply the independent sample size.

The signal sweep uses 128 fresh blind cold-rig draws per direction and SNR. It counts both acquisition crossings and exact packet decodes at each threshold. Under deep fading, crossing the preamble threshold is much easier than recovering the complete packet. At −6 dB both thresholds crossed on all 128 DATA and ACKs; 120 DATA and 100 ACKs decoded at 2.35. The CSV includes each integer SNR from −12 through −4, both thresholds, all widths and both directions. [Threshold table](../../tools/sim/quill/cascade/recovery_results/thresholds.csv) · [Per-window evidence](../../tools/sim/quill/cascade/recovery_results/threshold-trials.csv.gz) · [Reproduction script](../../tools/sim/quill/cascade/recovery_thresholds.py)

Number of first-contact preamble crossings / exact decodes out of 128 using identical IQ for the two cutoffs.

| dB | DATA 2.25 | DATA 2.35 | ACK 2.25 | ACK 2.35 |
|---:|---:|---:|---:|---:|
| -12 | 125 / 24 | 123 / 24 | 124 / 28 | 123 / 29 |
| -11 | 125 / 51 | 125 / 51 | 126 / 42 | 126 / 42 |
| -10 | 127 / 79 | 127 / 79 | 127 / 56 | 127 / 57 |
| -9 | 128 / 94 | 128 / 94 | 128 / 73 | 128 / 73 |
| -8 | 128 / 104 | 128 / 105 | 128 / 79 | 128 / 79 |
| -7 | 128 / 116 | 128 / 116 | 128 / 92 | 128 / 92 |
| -6 | 128 / 120 | 128 / 120 | 128 / 100 | 128 / 100 |
| -5 | 128 / 121 | 128 / 121 | 128 / 109 | 128 / 109 |
| -4 | 128 / 122 | 128 / 122 | 128 / 114 | 128 / 114 |

## Object delivery, ACKs and airtime

The three object sizes reuse the same IQ in each slot. Each cell has independent station pairs across draws. Sizes, competing policies, DATA/ACK opportunities and the two SNRs within a draw are paired observations. Counting the three sizes as three independent tests would inflate the sample size. The stopwatch ends on final DATA delivery and separately prices a perfect-ACK counterfactual; both-complete comparisons, one-sided completions and total occupied-time deltas are reported in the CSVs.

### Reviewed bank

256 draws per cell, bank 735129. Each count is reviewed policy → corrected policy. The last two columns are paired first-slot DATA and ACK probes, including hypothetical ACKs when first DATA failed. The object replay emits a real ACK only after a decoded DATA.

| Rig + path | MHz | dB | 200 B | 500 B | 2 KiB | First DATA | First ACK |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cold IC-718, centered | 10 | -6 | 256 → 256 | 256 → 256 | 254 → 256 | 248 → 235 | 226 → 219 |
| Cold IC-718, centered | 10 | 6 | 256 → 256 | 256 → 256 | 256 → 256 | 255 → 252 | 256 → 256 |
| Cold IC-718, blind | 10 | -6 | 250 → 256 | 251 → 256 | 254 → 256 | 249 → 239 | 223 → 213 |
| Cold IC-718, blind | 10 | 6 | 256 → 256 | 256 → 256 | 256 → 256 | 256 → 254 | 256 → 256 |
| Digital ready | 10 | -6 | 256 → 256 | 256 → 256 | 256 → 256 | 255 → 254 | 229 → 227 |
| Digital ready | 10 | 6 | 256 → 256 | 256 → 256 | 256 → 256 | 255 → 256 | 255 → 256 |
| Digital ready | 21 | -6 | 256 → 256 | 256 → 256 | 256 → 256 | 254 → 254 | 225 → 226 |
| Digital ready | 21 | 6 | 256 → 256 | 256 → 256 | 256 → 256 | 256 → 256 | 256 → 256 |
| Digital ready | 28 | -6 | 256 → 256 | 256 → 256 | 256 → 256 | 254 → 253 | 227 → 227 |
| Digital ready | 28 | 6 | 256 → 256 | 256 → 256 | 256 → 256 | 256 → 256 | 255 → 256 |

[Point estimates, paired gains/losses and exact 95% intervals](../../tools/sim/quill/cascade/recovery_results/735129/objects.csv) · [First-burst intervals](../../tools/sim/quill/cascade/recovery_results/735129/first_bursts.csv) · [ACK opportunities, elapsed time and occupied airtime](../../tools/sim/quill/cascade/recovery_results/735129/ack_cost.csv)

Cold IC-718, blind 2 KiB at −6 dB: mean ACK delay 42.881 → 2.709 s, p95 283.852 → 25.688 s. The mean counts 254 and 256 pairs completing under their respective observed and ideal ACK paths. Corrected actual DATA and ACK opportunities were 4891/5019 and 4333/4891.

Cold IC-718, centered 2 KiB at −6 dB: mean ACK delay 2.629 → 2.509 s, p95 25.688 → 25.688 s. The mean counts 254 and 256 pairs completing under their respective observed and ideal ACK paths. Corrected actual DATA and ACK opportunities were 4889/5021 and 4321/4889.

### Independent held-out bank

1024 draws per cell, bank 930671. Each count is reviewed policy → corrected policy. The last two columns are paired first-slot DATA and ACK probes, including hypothetical ACKs when first DATA failed. The object replay emits a real ACK only after a decoded DATA.

| Rig + path | MHz | dB | 200 B | 500 B | 2 KiB | First DATA | First ACK |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cold IC-718, centered | 10 | -6 | 1021 → 1024 | 1021 → 1024 | 998 → 1020 | 992 → 961 | 877 → 833 |
| Cold IC-718, centered | 10 | 6 | 1024 → 1024 | 1024 → 1024 | 1024 → 1024 | 1023 → 1013 | 1023 → 1019 |
| Cold IC-718, blind | 10 | -6 | 994 → 1024 | 998 → 1024 | 1012 → 1022 | 990 → 961 | 889 → 829 |
| Cold IC-718, blind | 10 | 6 | 1023 → 1024 | 1023 → 1024 | 1024 → 1024 | 1023 → 1014 | 1024 → 1018 |
| Digital ready | 10 | -6 | 1024 → 1024 | 1024 → 1024 | 1023 → 1023 | 1016 → 1014 | 899 → 889 |
| Digital ready | 10 | 6 | 1024 → 1024 | 1024 → 1024 | 1024 → 1024 | 1022 → 1024 | 1024 → 1024 |
| Digital ready | 21 | -6 | 1024 → 1024 | 1024 → 1024 | 1024 → 1024 | 1006 → 1007 | 893 → 888 |
| Digital ready | 21 | 6 | 1024 → 1024 | 1024 → 1024 | 1024 → 1024 | 1022 → 1024 | 1024 → 1024 |
| Digital ready | 28 | -6 | 1024 → 1024 | 1024 → 1024 | 1022 → 1022 | 1011 → 1009 | 900 → 892 |
| Digital ready | 28 | 6 | 1024 → 1024 | 1024 → 1024 | 1024 → 1024 | 1023 → 1024 | 1024 → 1024 |
| Cold IC-718, 2× warm-up | 10 | -6 | 945 → 1024 | 945 → 1024 | 896 → 1023 | 905 → 861 | 878 → 782 |
| Cold IC-718, 2× warm-up | 10 | 6 | 964 → 1024 | 964 → 1024 | 964 → 1024 | 962 → 921 | 1024 → 991 |
| Digital ready, 160 Hz step | 28 | -6 | 1019 → 1019 | 0 → 1023 | 0 → 1023 | 1011 → 1009 | 900 → 892 |
| Digital ready, 160 Hz step | 28 | 6 | 1024 → 1024 | 0 → 1024 | 0 → 1024 | 1023 → 1024 | 1024 → 1024 |
| Cold IC-718, recentered at 90 s | 10 | -6 | 1022 → 1024 | 735 → 1024 | 715 → 1024 | 992 → 961 | 877 → 833 |
| Cold IC-718, recentered at 90 s | 10 | 6 | 1024 → 1024 | 720 → 1024 | 698 → 1024 | 1023 → 1013 | 1023 → 1019 |

[Point estimates, paired gains/losses and exact 95% intervals](../../tools/sim/quill/cascade/recovery_results/930671/objects.csv) · [First-burst intervals](../../tools/sim/quill/cascade/recovery_results/930671/first_bursts.csv) · [ACK opportunities, elapsed time and occupied airtime](../../tools/sim/quill/cascade/recovery_results/930671/ack_cost.csv)

Cold IC-718, blind 2 KiB at −6 dB: mean ACK delay 42.466 → 2.966 s, p95 294.128 → 25.688 s. The mean counts 1012 and 1022 pairs completing under their respective observed and ideal ACK paths. Corrected actual DATA and ACK opportunities were 19567/20119 and 17213/19567.

Cold IC-718, centered 2 KiB at −6 dB: mean ACK delay 4.118 → 3.501 s, p95 25.688 → 25.688 s. The mean counts 998 and 1020 pairs completing under their respective observed and ideal ACK paths. Corrected actual DATA and ACK opportunities were 19589/20118 and 17251/19589.

**First-DATA trade-off.** On the same cold blind −6 dB held-out bank the first DATA probe fell from 990 to 961/1,024, even as 200 B delivery rose from 994 to 1,024. The probe counts the initial grant. Reacquisition and later granted retries contribute to the complete-object result.

**First-ACK trade-off.** On the −6 dB blind cold bank, first-slot ACKs fell from 889 to 829/1,024 (61 paired losses and one gain). All 61 lost cases previously needed the decision-directed third attempt. The corrected policy used its three attempts; in a diagnostic replay, giving the primary candidate all three restored all 61 at the decision-directed stage. Wider reacquisition on subsequent grants still improved completed objects and their delay. At twice the modeled thermal rate, first ACK fell from 878 to 782/1,024, while 2 KiB completion rose from 896 to 1,023. Keep the attempted-candidate trade-off visible when pricing a real ACK turn. The shipping selector stayed frozen. [Per-draw lost-ACK attribution](../../tools/sim/quill/cascade/recovery_results/lost_ack.csv)

The reviewed-policy rerun reproduced all 7,680 original peer observations field for field, including object counts, opportunities and clocks. Raw paired rows number 15,360 on the reviewed bank and 98,304 on holdout. The holdout includes digital ready at 10/21/28 MHz, blind and once-centered cold pairs, faster warm-up, a +160 Hz frequency step at 80 s and a cold-pair retune at 90 s. Keep these off-nominal conditions distinct from manufacturer guarantees. The frozen selector has no access to generator truth or the first-contact FA calibration bank.

[Paired object observations](../../tools/sim/quill/cascade/recovery_results/trials.csv.gz) · [Run and artifacts](https://github.com/mattdrum/Scribe/actions/runs/47621291954) · [Audit and regenerate all tables](../../tools/sim/quill/cascade/audit_recovery.py)

### Independent primary-candidate comparison

Research bank 8124937 compares the frozen receiver with disabling only the secondary wide-search candidate. This leaves up to three attempts on the primary peak. Source and seed were frozen together at `7d0bede` before the run. Both policies use the same IQ and separate carrier histories. There are 256 fresh station pairs per profile at both SNRs, three correlated object sizes, and 9,216 verified object rows. There was no tuning or shipping change.

| Paired results, frozen → primary only | First ACK at −6 dB | 2 KiB delivered at −6 dB | Added ACK delay, mean / p95 (s) | First ACK at +6 dB |
|---|---:|---:|---:|---:|
| Cold blind 10 MHz | 206 → 217 | 256 → 256 | 3.913 / 25.688 → 3.813 / 25.688 | 254 → 255 |
| Cold centered 10 MHz | 200 → 217 | 255 → 255 | 4.533 / 25.688 → 4.130 / 25.688 | 255 → 256 |
| Digital + path 28 MHz | 222 → 222 | 256 → 256 | 3.412 / 25.688 → 3.412 / 25.688 | 256 → 256 |

The primary allocation improved cold first ACK and first DATA on this bank. Complete 2 KiB delivery counts and the 95th-percentile delay held across the three profiles. At +6 dB both policies delivered every 2 KiB object. The previous deep-fade second-candidate rescue remains a separate behavioral distinction. The standalone first-slot ACK probe includes hypothetical ACKs after a lost DATA and never trains a live peer on those observations. Added delay pairs actual and perfect-feedback completions within policy. The summary includes all sizes, both SNRs, first DATA/ACK counts, exact binomial first-ACK intervals and the paired delay denominator. Reproduce with `python tools/sim/quill/cascade/primary_study.py PROFILE`, then use the summary script on the combined archive. [Summary](../../tools/sim/quill/cascade/primary_results/summary.csv) · [Paired trials and analysis](../../tools/sim/quill/cascade/primary_results/) · [Workflow and artifact](https://github.com/mattdrum/Scribe/actions/runs/47662112740)
