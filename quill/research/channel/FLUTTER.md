# 250-baud HF fragments and flutter fallback

Normal HF uses the 250-baud BT=0.25 GMSK candidate and a short fixed IRA
codeword for one 112 B payload fragment. The experimental flutter fallback
keeps that Gaussian pulse and clock. It holds one binary frequency choice
for four symbols (16 ms per coded bit). This trades airtime for a receiver
that can distinguish tones without tracking fast-changing complex path gains.
It is a scheduled DATA fallback; heartbeat discovery uses the normal
single-lane 250-baud profile. The normal and flutter keyed times are 19.640 s
and 54.624 s for the identical 134 B protected frame.

| Two-path condition | Relative delay / Doppler power spread | −8 dB, normal → flutter | 0 dB | +12 dB |
|---|---|---:|---:|---:|
| Mid disturbed control | 2 ms / 1 Hz | 24 → 23 | 24 → 24 | 24 → 24 |
| High latitude, moderate | 3 ms / 10 Hz | 0 → 24 | 0 → 24 | 0 → 24 |
| High latitude, disturbed | 7 ms / 30 Hz | 0 → 16 | 0 → 24 | 0 → 24 |

Each count is exact, frame-CRC-verified DATA out of 24 bursts. SNR is in
2,500 Hz. A scheduled fallback is worth carrying for these models. The
30 Hz cell still loses eight fragments at −8 dB. Use positive ACKs and a
bounded retry count; retain the object for another opportunity if retries
run out. Start with explicit peer/controller selection based on repeated
normal DATA failures, and revert by agreement. Reliable announcement,
automatic switching, control reception during flutter and real polar
performance have not been demonstrated.

**Comparison.** Both arms carry identical packet bytes, forward-error code
and interleaver. The normal comparator has the actual start, carrier, path
spacing and Doppler covariance; it estimates gains from pilots, skips header
validation and scores the decoded body. These advantages make its failures
informative. The fallback gets only a scheduled arrival window and noise-only
prefix. It searches 0.7–1.3 s on a 1 ms grid and −30 to +30 Hz on a 5 Hz grid
against a balanced 64-dwell sync sequence. It scores tone-energy contrast,
then integrates 8 ms per bit beginning 6 ms into its dwell at ±62.5 Hz about
the selected carrier. Soft decisions go to the same 60-iteration IRA decoder.
There is no separate fallback PHY header; the grant names the fixed profile.
The original transport header and frame CRC remain protected by the FEC.

The fallback uses 2,000 complex samples/s, four Gaussian symbols per bit,
20 ms end ramps, a seed-445 training sequence, seed-0 IRA graph and seed-7
interleaver. Common fades and noise are generated at the longer padded length
for both arms. Each burst starts between 0.8 and 1.2 s with a constant carrier
offset within ±25 Hz. Each SNR reuses the same random draws. Sample-clock
error, carrier drift, out-of-window starts, correlated paths and field
recordings remain outside this spot test. Independent fragments do not
establish a whole-object success probability on a long correlated fade.

**Bandwidth and grants.** The normal full-fragment maximum mean-referenced
−26 dB width was 300.8 Hz and the fallback maximum was 260.7 Hz. Worst
short-window levels outside ±250 Hz were −36.0 and −41.6 dB respectively.
For each DATA waveform we tested 24 random bodies and three fixed patterns
over both analysis resolutions. The 28 B normal heartbeat over 27 identities
reached 297.9 Hz and −37.0 dB. These are ideal single-lane baseband
measurements. [Method](../bandwidth/README.md) · [Spectrum data](flutter_spectrum.csv)

**Follow-through.** The seed-1853 three-path diagnostic was rerun after this
fallback test; every result matched the previously committed replay. At −8
and +12 dB, supplied relative delays recovered 12/24 and 18/24; supplying
the first arrival too recovered 17/24 and 24/24. The open weak-SNR issue
remains. [Three-path results](three_path_diagnostic.csv)

The follow-up traffic run substitutes 21 s normal or 56 s flutter grants
under the previous 90 s cycle and separate 14 s control assumption. Reserve
1 s at the end of a cycle. Two normal data rows fit; on normal cycles one
flutter row fits, and on a broad join cycle no 56 s row fits. Across the
same 288 offered objects, normal delivered 178 (149 sender confirmed) and
flutter delivered 99 (83 confirmed). Both admitted 271 stations. Both used
the **same assumed 85% per-attempt DATA success** to isolate scheduling cost.
Those figures do not estimate polar net throughput. The cost model still
assumes a separately viable control PHY. [Traffic data](../net/results/hf250.csv)

## Reproduce

From the repository root with the pinned research environment:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
cd quill/research/channel
python -m unittest -v test_flutter
python flutter.py --seed 7301 --frames 24
python flutter_spectrum.py
python heartbeat_rx.py
python three_path_diagnostic.py
cd ../net
python -B -m unittest -v
python -B traffic.py --mode hf250 --seed 4100 --runs 24
python -B traffic.py --mode no-net --seed 4100 --runs 24
python plot_profiles.py
```

Two low-noise round trips reassembled a 1,000 B object across all nine bursts,
one pass per profile. [Per-fragment scores](flutter.csv) ·
[Flutter and discovery plot](../plots/flutter_discovery.png)
