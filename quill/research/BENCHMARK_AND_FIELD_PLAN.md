# Comparative waveform and field plan

## Published benchmarks are not a common test

| Mode | Bandwidth convention | Published sensitivity / condition | Throughput interpretation |
|---|---|---|---|
| QUILL F4 | 427 Hz OBW99 (baseline simulated data waveform) | −10.2 / −8.1 / −7.2 dB in 2500 Hz for 90% message decode with baseline AWGN / 1 Hz / 2.5 Hz settings | 1000 bytes per ~59.856 s = 16.71 B/s before MAC/ARQ/ID; no control header decode tested in legacy figures. [Baseline](../REPORT.md) |
| FT8 | 50 Hz nominal | −21 dB in 2500 Hz at 50% decoding per WSJT-X table | 77 semantic bits / 15 s = 5.13 bit/s theoretical semantic ceiling, not arbitrary file throughput; ~12.6 s keyed waveform, time slots dominate. [WSJT-X guide](https://wsjt.sourceforge.io/wsjtx-main_en.html) |
| JS8Call | 25 / 50 / 80 / 160 / 250 Hz nominal (Slow / Normal / Fast / JS8 40 / JS8 60) | Developer lists −28 / −24 / −20 / −18 / −16 dB nominal; criterion not matched to QUILL | 8 / 16 / 24 / 40 / 60 WPM developer figures, 30 / 15 / 10 / 6 / 4 s cycles; not byte-transparent goodput. [Developer guide](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) |
| VARA HF | 500 Hz / 2300 Hz ARQ profiles in historical tests; first developer description 2400 Hz nominal design | No isolated common-criterion threshold established. Historical developer 14.5 dB in 4000 Hz is for its advertised top bit rate, ~16.54 dB in 2500 Hz under flat noise, not weak-mode threshold | Historical 5629 b/s advertised uncompressed ceiling; compare measured session completion at each SNR and payload, not this ceiling. [Developer page](https://rosmodem.wordpress.com/2017/09/03/vara-hf-modem/), [Winlink IONOS test](https://winlink.org/sites/default/files/downloads/a_winlink_digital_mode_performance_comparison_based_on_the_ionis_sim_hf_vhf_channel_simulator_-_november_2_2020_0.pdf) |
| ARDOP | 200 / 500 / 1000 / 2000 Hz protocol profiles; historical 500 / 2000 Hz ARQ comparisons | No isolated common-criterion threshold established, profile/modcod/receiver matter | Historical ARQ curves are useful context, not QUILL-matched throughput. [ARDOP spec](https://winlink.org/sites/default/files/downloads/_ardop_specification.pdf), [reference implementation candidate](https://github.com/pflarue/ardop) |

**Practical implication:** FT8 and JS8Call are useful references for reaching the
operator on a weak channel, not transparent transports for a 1 KB card. VARA and
ARDOP are the relevant binary-session controls. In the [2020 IONOS study, pp. 5 and
9–10](https://winlink.org/sites/default/files/downloads/a_winlink_digital_mode_performance_comparison_based_on_the_ionis_sim_hf_vhf_channel_simulator_-_november_2_2020_0.pdf#page=5),
VARA 500 led the tested 500 Hz modes above about 10 dB in AWGN, and ARDOP and
WINMOR slowed markedly at the low-SNR multipath points. The appendix specifies
a 3 kHz HF simulator setting and multi-kilobyte transfers, with different file
sizes by mode. Its curves do not cover the same negative-SNR, one-minute,
first-frame F4 test. There is no evidence here that QUILL beats either ARQ mode
at equal PEP on a fixed 1 KB transfer.

### How to run a meaningful comparison

- **Track A (structured contact):** send unique known messages of an identical
  useful intent, e.g. callsign, addressee and signal report. Use each mode's native
  format; record required repeats and 50% and 90% correct-decode crossings. Do not
  grant FT8 77 freely usable bits. **Track B (binary delivery):** incompressible
  48 / 400 / 1000 byte payloads with end-to-end checksum. If a mode has no native
  arbitrary-binary service, mark it not applicable instead of inventing parity
  with the ARQ modes. Optionally test a separately named text armor mode.
- Pin software/firmware, mode settings, codec, SNR reference, ARQ timers and rig
  filters. Record both first-try packet error and success by a predeclared time
  limit. Sweep AWGN first, then F.1487 presets, then joint CFO/delay/sample-clock
  errors. Use reproducible seeded complex taps with the same channel draws per
  comparator where possible. Report confidence intervals and crossing brackets,
  not a threshold from a few points. Historical curves are not pooled with these.
- At flat noise, SNR`_2500` = SNR`_B` + `10 log10(B/2500)`. Track received
  calibrated power and estimate noise power spectral density over a quiet interval.
  Compare equal mean TX power first and equal RF PEP separately; include key-up/down,
  backoff, ACK turnaround, retries, ID and scheduling in **wall** goodput. Count
  only unique correct delivered payload bytes. Measure OBW99, −26 dB legal bandwidth,
  adjacent leakage and crest factor over the complete RF burst.
- Report SNR intervals, criteria and channel profiles together. Example layout:
  `mode, version, trial, channel_seed, snr_2500_db, tx_pep_dbm, tx_avg_dbm, obw99_hz,
  bw26_hz, useful_bytes, elapsed_s, first_decode, crc_ok, done_by_deadline`.
  Benchmarks include failure runs and deadlines; don't omit undelivered trials.
  [benchmark_metrics.py](benchmark_metrics.py) summarizes session CSVs with
  Wilson intervals, rejects duplicate trial seeds per test condition, and
  divides unique bytes by wall time including timeouts. Use
  `python benchmark_metrics.py sessions.csv > summary.json`; see the script's
  header for machine-readable column names and test setup. It does not run a modem.
  Run licensed VARA using an authorized installed modem; do not infer its
  implementation from the developer's rate table.

## Controlled field-test sequence

1. **Conducted, no intentional radiation.** For keyed occupancy and near/far gain measurements, use the [Alpha modem’s conducted bench mode](../ALPHA_MODEM.md#conducted-bench-mode-after-alpha). Two radios via dummy loads, sampler
   and properly rated attenuation/isolation; verify the RX input safe maximum,
   PTT deadman, operator kill, no unintended RF and RF thermal duty profile.
   Calibrate PEP, average power and receiver noise. Exercise full bursts, including
   compliant ID, across amplitude, filter and frequency offsets; confirm spectral
   limits, adjacent isolation, no clipping or desense, and lawful code path before
   any HF transmission. Prove no PTT on missed or inconsistent schedule, runaway
   retries, watchdog timeout or bad clocks. Separately inject hidden-terminal
   signals through a controlled RF combiner.
2. **Attended VHF simplex.** Two licensed stations, one planned eligible channel,
   operator present, initially fixed short check-ins and scheduling only. Monitor
   channel and defer if occupied even where the MAC has an assignment. No repeater,
   automatic fallback or third-party traffic. Compare deviation, squelch tail,
   half-duplex key-up and true RF width on both directions. Add one joiner to
   confirm concurrent contenders do not bypass the airtime limits.
3. **Attended HF.** After reviewing the data code and ID gate, begin with one lane,
   minimal necessary power and coordinated tests. Check amateur service rules,
   permitted emissions, frequency privileges and actual RF widths. Do not use
   auto-election. Measure PER vs SNR/time, frequency drift, ringing/group delay,
   delayed echo and local noise. Add lanes only after interference and RF equipment
   tests. Automated tests later only under verified §97.221 authority, after
   closed-loop fault injection and a monitored stop condition.

Use protections for RF exposure where applicable under [§97.13](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-A/section-97.13),
shared-frequency operation under [§97.101](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.101),
and minimum necessary power under [§97.313](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.313).
Log UTC and per-station ID, actual dial and RF center, channel and profile/firmware hashes,
radio/filter/deviation, TX PEP/average, SNR bandwidth and estimator, RX sample clock,
CFO/drift, preamble/header/codeword CRC status, timings, ACKs/collisions, goodput,
capture threshold, topology and stop reason. Stop on occupied channel, interference
report, repeated bad IDs, occupied/emission limit failure, radio safety fault or
uncertain control. Keep audience and payloads appropriate for amateur two-way use.
