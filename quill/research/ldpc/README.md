# QUILL priority 4: matched-airtime 5G NR LDPC screen

This test runs the real QC-LDPC matrices, not a surrogate random code. These are
candidate FECs for a QUILL payload, not a claim of over-the-air 5G compatibility.
The main comparison is standard-selection **BG1** versus the current **IRA**.
Forced **BG2** segmentation tests a potential QUILL-specific candidate.

## Conditions and math

- Each trial protects the same 8,096 random information bits (1,000 B payload
  plus 12 B baseline overhead). Each code sends exactly 25,300 coded bits
  (rate 0.32). Pilot density, radio framing, and channel model do not change.
- [ETSI TS 138 212 v17.13.0](https://www.etsi.org/deliver/etsi_ts/138200_138299/138212/17.13.00_60/ts_138212v171300p.pdf),
  §§5.1, 5.2.2, 5.3.2, 5.4.2 and 7.2.1–2: at A=8,096 and effective rate 0.32,
  BG1 is the normal graph when that value is used as the selection rate.
  Add CRC24A for B=8,120; one block, Z=384, systematic K=8,448 with 328
  shorteners, and 66Z=25,344 coded positions after the standard first-2Z
  puncture. Rate matching RV0 skips the shortened bits, uses the 25,016
  available positions, and repeats the first 284 positions. Test vectors are
  cross-checked against the separately implemented py3gpp rate matcher.
- The forced BG2 candidate uses Z=288 and three blocks with CB CRC24B and
  one final-block padding bit before its CRC per py3gpp. Its RV0 output
  lengths are 8,433, 8,433, and 8,434 bits. Do not interpret this forced graph /
  arbitrary transport size as a standard NR transport configuration.
- Decoding: QUILL's layered log-domain sum-product decoder for every code,
  at most 60 iterations per code block, input LLRs clipped to ±30. Recovered
  NR LLRs are 0 at punctures, summed at repeated positions, +50 at known-zero
  fillers. Checks with an unobserved degree-one parity variable are omitted
  by marginalization; the variable can always satisfy its one check.
  A frame fails if the parity check does not converge or any expected
  protected information/CRC bit is wrong. Count BG2 frames, not code blocks.
  Same iteration cap does not mean identical compute cost.
- Binary AWGN: real BPSK with symbols ±1 and independent Gaussian noise at
  variance `1/(2 R 10^(EbN0_dB/10))`; ideal input LLR `2y/variance`.
  This isolates coding and does not model the F4 demapper.
- F4: baseline GMSK BT=.25, 500 coded symbols/s, 8 pilot positions per 64,
  full baseline waveform generation and pilot/BCJR soft demapper; 1.12-s
  preamble and 0.88-s simulated header slot, 452 × 64 data/pilot symbols
  (total 59.856 s). SNR is referenced to 2,500 Hz. The clean F4 run is AWGN;
  the fading run uses the original equal-power two-path model with 2 ms
  delay and nominal 1 Hz spread, **not** the new ITU profile implementation.
  Both use genie preamble position and CFO, with pilot tracking active.
- Paired payload and channel randomness across codes at each point; fixed
  interleaver seed 7 and default trial seed 41207. Error bars are marginal
  exact 95% binomial intervals; no paired-difference significance test.
  No claim of a measured 10% error crossing with this short run.

## Run

Run in this directory, in an isolated Python 3.12 environment. An optional IRA
cache makes repeat runs faster. Do not reuse it across IRA parameter changes.

```sh
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
export NUMBA_CACHE_DIR="${TMPDIR:-/tmp}/quill-numba"
python compare_ldpc.py --test --ira-cache /tmp/quill-ira8096.npy
python compare_ldpc.py --ira-cache /tmp/quill-ira8096.npy --channel awgn --n 24 --snr=-.5,0,.5,1,1.5,2 --output awgn.csv
python compare_ldpc.py --ira-cache /tmp/quill-ira8096.npy --channel f4-clean --n 12 --snr=-11,-10.5,-10,-9.5,-9 --output f4-clean.csv
python compare_ldpc.py --ira-cache /tmp/quill-ira8096.npy --channel f4-1hz --n 12 --snr=-9,-8.5,-8,-7.5,-7 --output f4-1hz.csv
python compare_ldpc.py --ira-cache /tmp/quill-ira8096.npy --channel f4-clean --n 36 --seed 41208 --models ira,bg1 --snr=-10.5 --output f4-clean-confirm.csv
python compare_ldpc.py --ira-cache /tmp/quill-ira8096.npy --channel f4-1hz --n 36 --seed 41208 --models ira,bg1 --snr=-9 --output f4-1hz-confirm.csv
python plot_ldpc.py awgn.csv f4-clean.csv f4-1hz.csv f4-clean-confirm.csv f4-1hz-confirm.csv
```

The parity matrix entries and encoder are loaded from the
[py3gpp distribution](https://github.com/catkira/py3gpp), not vendored.
No dependence on the SCRIBE grammar.

## Original 60-iteration screen

| Operating point | QUILL IRA frame errors | Standard BG1 | Forced BG2 |
|---|---:|---:|---:|
| Binary AWGN, 0 dB information Eᵦ/N₀ | 23/24 | 2/24 | 13/24 |
| Binary AWGN, +0.5 dB information Eᵦ/N₀ | 0/24 | 0/24 | 0/24 |
| F4 clean, −10.5 dB (2.5 kHz) | 26/48 | 1/48 | 2/12 |
| F4 1 Hz, −9.0 dB (2.5 kHz) | 32/48 | 25/48 | 5/12 |
| F4 1 Hz, −8.5 dB (2.5 kHz) | 4/12 | 3/12 | 6/12 |

BG1 is the first candidate to carry forward. The equal-airtime clean F4
result persisted on a disjoint 36-frame seed (IRA 18/36, BG1 1/36),
but the fade advantage is smaller and uncertain. The plot pools independent
replicates where both CSVs contain the point. An observed 0/12 still has an
exact upper 95% FER bound of 26.5%.
Do not replace IRA or claim a dB sensitivity improvement yet. Before locking
a mode, evaluate a finer SNR grid with ≥100 frames per point under realistic
acquisition, tuned LLRs, drift, the ITU channel presets and at several
slot-sized payload lengths. Then benchmark absolute decoder wall time and
memory on target hardware, and compare with an equal compute budget.

Reference graph costs: IRA has 74,885 active check edges per codeword.
BG1 has 121,344 (~1.62× IRA), and forced BG2 has 103,860 across all
three blocks (~1.39× IRA). Average decoder iterations at −10.5 dB clean
F4 were 50.73 (IRA), 15.67 (BG1), 21.58 (forced BG2; mean per segment);
the edge-iteration proxy therefore favored BG1 at that point despite its
larger graph. It does not include GMSK demapper, graph memory, or actual
processor timings.

## Matched-iteration checkpoint

The higher iteration cap recovered nine clean frames for IRA. BG1 decoded
all 100 clean frames within 60 iterations. In the legacy fade, both codes
recovered three more frames at the higher cap, preserving a 22-frame gap.
At 200 iterations every frame IRA decoded was also decoded by BG1.

| F4 channel and SNR in 2,500 Hz | Code | Failures at 60 | Failures at 200 | Mean iterations at 60 | Mean iterations at 200 |
| --- | --- | ---: | ---: | ---: | ---: |
| AWGN, −10.5 dB | IRA | 42/100 | 33/100 | 46.86 | 94.83 |
| AWGN, −10.5 dB | BG1 | 0/100 | 0/100 | 15.41 | 15.41 |
| Legacy 1 Hz, −9 dB | IRA | 64/100 | 61/100 | 47.20 | 133.38 |
| Legacy 1 Hz, −9 dB | BG1 | 42/100 | 39/100 | 35.46 | 90.61 |

Each operating point uses 100 new paired payloads and channel realizations.
For each code and frame the two decoder calls receive identical soft bits.
Iterations are averaged over every frame, including failures. The larger
BG1 graph visits about 1.62 times as many check edges per iteration as IRA.
These two spot measurements support carrying BG1 forward with known sync.
Measuring a sensitivity gain in dB requires an SNR sweep around the target
error rate. The exact two-sided 95% interval for 0/100 failures extends to
3.62%. [Per-frame results](matched_iterations.csv) · [Frame error plot](../plots/ldpc_matched_iterations.png)

Run from this directory using Python 3.12 and the dependencies pinned in
`requirements.txt`. The run used Python 3.12.14. The trial seed is 41209,
the F4 interleaver seed is 7, and the IRA graph seed is 0. Each trial seeds
NumPy with the trial seed, channel index (clean 0, fading 1) and frame index.

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export NUMBA_CACHE_DIR=/tmp/quill-baseline-run/numba
mkdir -p /tmp/quill-baseline-run/ldpc
python compare_ldpc.py --test --ira-cache /tmp/quill-baseline-run/ldpc/ira8096.npy
python matched_iterations.py --frames 100 --seed 41209 --ira-cache /tmp/quill-baseline-run/ldpc/ira8096.npy
python plot_matched_iterations.py matched_iterations.csv ../plots/ldpc_matched_iterations.png
```
