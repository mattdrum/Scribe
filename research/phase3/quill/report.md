# QUILL Phase 3: offline measurements

Source pins: [#64 at 22511c5](https://github.com/mattdrum/Scribe/blob/22511c55f566d7c43841a8d6bdb5c59916eaebef/QUILL_SPEC_V1.md), [ADR 0026](https://github.com/mattdrum/Scribe/blob/d19a136d9470372c11efcefed86d8b63bd05709d/docs/adr/0026-quill-reservation-echo-and-opaque-transport.md), and [QUILL #4 at 9275dab](https://github.com/mattdrum/Scribe/tree/9275dab03f7a77641455fc59c16d013a03c649e3/quill). No profile or PHY is qualified. No hardware, radio, TX, code/registry change or new format assignment. The Phase 3 branch does not require merging #4.

| Gate | Evidence / recommendation |
|---|---|
| **P3-Q-BOOT** | Five exact synthetic historical common-prefix frames cover empty counts, at and beyond candidate parser caps, unknown admission status, and truncation. A separate symbolic policy oracle covers known, absent and wrong profile. Keep a separately recognized bootstrap and pre-dispatch bounds; 3 backups/12 admissions/6 grants are *test limits*, not an operating configuration. Numeric discriminator, headroom and complete V1 bootstrap/count-tail grammar are **TBD**. |
| **P3-Q-FIT** | The existing generic 250-baud encoder emitted 9.912/18.872/27.064/33.976/44.216 s of samples for 48/126/198/258/348 information bytes, before any guard or transition. The lengths are synthetic budget specimens, not decodable V1 control frames. Against the modeled 22 s window the 126 B analysis point fits waveform-only; 198 B (6 grants + 12 admissions + 2 ACKs) does not. Use 126 B as a **comparison point**, not a limit. Account for guard/cold acquisition and defer queues instead of assuming simultaneous maxima; final caps and cadence **TBD**. The historical VHF 80 B/s + 350 ms arithmetic (0.950–4.700 s) is an abstract model, not a VHF PHY. |
| **P3-Q-RESERVE** | Keep HF-only **8 B**, two-bit ascending map-index and b2 ignore-only. Verified synthetic 0092/index 2 succeeds, 0082/index 2 and index 3 fail, and wrong profiles including a VHF SCHEDULE cannot authorize or refresh. Pinned research map parser rejects high padding; draft V1 oracle ignores it. Use a separate future discriminator, numeric value **TBD**; no 9 B body built or parsed, and no in-profile repurposing. |
| **P3-Q-AUTH** | Oracle cases include unknown or expired clock, uncommitted/stale map, wrong cycle, missing ACK index, reboot, takeover and rollover/low-bit ambiguity. Require exact fresh full-generation/current-cycle binding to the validated committed map. The historical c+3 avoidance lease is not a grant lifetime. Clock/wrap/resync, short-ID/ACK-index lifetime and precise bounds remain **TBD**. No actionable VHF grant. |
| **P3-Q-ECHO** | Existing reference waveform generation for a tagged 12 B fixture measured **5.816 s**. Modeled total transitions + uncertainty + dispatch must fit **1,184 ms** in 7 s, or 184 ms above assumed 1 s without using the final guard. Cases cover at/past, missing bound, wrong tag/CRC and low-byte alias; keep all **disabled**. Recounted 1,152 archived paired simulation results: both sizes failed 64/64 at +12 dB in both 10/30 Hz cells. No 11 B substitution or low-byte inference; hidden listener/context and real guard evidence **TBD**. |
| **P3-Q-OPAQUE** | Actual reference codec measured 22/12 B explicit/prebound overhead per fragment and 15 B per ACK. 1,000 B (nine fragments) costs **1,198/1,108 B** logical or **1,206/1,116 B** with reference fixed padding; 1,792 B costs 2,144/1,984 B. Tested empty/max/reversed delivery, wrong binding and wrong-key/out-of-range ACK, lost-ACK idempotence, valid individual frame CRC but incorrect whole CRC or inconsistent length. Bad length is rejected at fragment admission by this codec; bad whole CRC never emits the last outstanding bit or delivers. Both codecs preserve a fictional SCRIBE-ID1 known answer. Recommend explicit baseline, compact only with validated live binding. Negotiation bytes, peer/net authority and restart/failure signaling **TBD**, not priced at zero. |
| **P3-Q-RF-SAFETY** | Existing offline M1 codec recovered exact bytes from generated mono 8 kHz/16-bit near-clean-dither and one +25 dB AWGN fixture at tick 2,000; noise-only had no trigger. Preserve #64 matrix as proposed test targets only, not a result. Full seeded FER/WAV for all profiles/channels, CCA, clocks, RF timing and guards/ID/duty remain **unqualified/TBD**. Symbolic clock-loss fixture demonstrates refusal, not hardware timing. |

Reran the older discrete-event models at 12 stations, 24 cycles, two seeds, no/partial/full hidden terminals (90 s/25 s HF, 18 s/3 s VHF, wide every third cycle). HF p95 join was 165–336 s without hidden terminals versus 668–1,129 s fully hidden; fully hidden collisions 57–83%. VHF abstract model joined 10–12/12 fully hidden, with 82–88% contention collisions. Goodput, offered load and Jain fairness are in the JSON. These are legacy abstract profiles, not the new framing or qualified throughput.

## Reproduction

Use the extracted QUILL tree at the exact #4 pin. Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and Numba 0.68.1 were used. The four stock research unittest modules passed **19 tests**.

```sh
Q=$(mktemp -d)
git -C /path/to/Scribe-with-pinned-commit archive 9275dab03f7a77641455fc59c16d013a03c649e3 quill | tar -x -C "$Q"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python research/phase3/quill/measure.py --quill "$Q/quill" > /tmp/quill-phase3.json
cmp /tmp/quill-phase3.json research/phase3/quill/results.json
(cd "$Q/quill/research/net" && python -m unittest -q test_compact test_echo test_net_sim test_reservation)
```

[Results and vectors](results.json) include 21 symbolic authority/control, 5 historical framed control, 10 real transport, 7 echo and 3 PCM cases. The optional `--wav-dir` regenerates the synthetic WAVs locally; digest, calibration metadata and expected bytes are recorded in the JSON. No binary captures are included. This is Python/reference research only, not clean-room or cross-implementation conformance.
