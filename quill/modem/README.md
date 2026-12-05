# QUILL file modem

M2 adds [nine-lane replay, heartbeats and selective-repeat DATA](M2.md), including commands and acceptance results.

## Mono receiver audio

The SCRIBE soundcard adapter feeds 8 kHz mono SSB audio to `quill.modem.ssb.AudioReceiver`. It translates the selected audio center to complex baseband, conjugates LSB, then calls the file modem's lane scanner, protected header decoder, GMSK demodulator, IRA decoder and transport receiver. A continuous stream uses overlapping 26-second windows at four-second intervals. A passive session emits verified observations and objects. It never keys a radio or emits an ACK.

`python quill/modem/browser/build.py` packages those same Python files for the app's local WebAssembly worker. On WebAssembly the Numba decorators execute their underlying Python functions. Run `python -m unittest quill.modem.test_ssb` with the reference dependencies to compare mono audio and I/Q receptions, including overlapping M2 heartbeats, addressed data, both sidebands and a frozen invalid-CRC frame.

## M1 single-lane replay

Run one opaque payload through the 250-baud HF encoder, a scheduled simulated radio, a stereo I/Q WAV file and the sample-level receiver. The file adapter uses one baseband lane and one grant per capture. Its acquisition search starts from the recorded samples. The decoder receives neither the transmit schedule nor the expected payload.

From the repository root, activate a Python environment with `quill/requirements.txt` installed. Use a new temporary directory for the following commands.

```sh
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
run_dir=$(mktemp -d)
python -c 'import sys; sys.stdout.buffer.write(b"QUILL M1\x00\xff\n")' > "$run_dir/input"
python -m quill.modem tx "$run_dir/input" "$run_dir/capture" --seed 8101
python -m quill.modem rx "$run_dir/capture" "$run_dir/output"
cmp "$run_dir/input" "$run_dir/output"
python -m unittest -q quill.modem.test_m1
```

### What the file records

- **TX.** Accept 0–112 B and emit one self-contained explicit DATA fragment (18 B header, 4 B frame CRC, whole-object CRC inside the header). M1 uses the existing unbound format with local fixture IDs. The PHY pads each information block to 134 B. M2 implements bound transfers with the 8 B compact DATA header. [Payload contract](../PAYLOAD.md)
- **Scheduler and simulated radio.** Submit a grant number, earliest key tick and inclusive clear-by tick. Schedule no earlier than the previous RX-ready tick. Reserve key-up, rendered samples, then tail/recovery before accepting a grant. A duplicate or over-budget request fails before any PTT event. The CLI grant opens at 1 s and closes at 22 s. Its 500 ms key-up and 500 ms tail/recovery are injected assumptions. The virtual clock advances without sleeping.
- **Capture.** The capture directory contains `samples.wav` (2,000 stereo PCM16 frames/s, I on the left and Q on the right at zero IF) and `index.json`. Each index pair gives an absolute start tick and sample count in WAV frame order, normally in blocks of 1,024. One tick is 0.5 ms. Audio plus a seeded complex Gaussian noise floor is peak-scaled for PCM storage; levels are relative. Gaps, overlaps, unsupported format or truncated sample data reject replay. Capture duration is bounded to 60 s. Supply a noise prefix and one burst in the acquisition window as in the fixtures.
- **RX.** Acquire the preamble, recover the protected length header, demodulate GMSK, decode IRA and check frame CRC, single-fragment layout, zero padding and whole-object CRC. A successful replay emits the opaque bytes and a JSON event with the observed onset tick. A decode failure returns nonzero and leaves the output path unused. The capture and payload destinations must be new.

### Frozen replay checks

| Capture | Expected RX outcome |
|---|---|
| [Positive WAV](fixtures/m1-seed8101/samples.wav), seed 8101 | 11 exact bytes (`51 55 49 4c 4c 20 4d 31 00 ff 0a`), onset tick 3000. Virtual PTT on at 2000, release at 42280 and RX-ready at 43280. |
| [Invalid frame CRC WAV](fixtures/m1-bad-crc-seed8103/samples.wav), seed 8103 | A frame with a one-bit CRC error was FEC-encoded normally. Replay reports `frame_crc_rejected` and withholds delivery. |

The tests regenerate both waveforms, replay committed samples, force an object CRC error under a valid frame CRC, and cover payload limits, timestamp discontinuities, truncation, noise, missed deadlines and back-to-back grants. With the rendered 12 B and 11 B echo waveforms, the simulated gate reaches the guard exactly at +184 and +440 ms respectively and suppresses each at one additional millisecond. Profile selection and delegate authorization are M3 checks. Test noise seeds are 8101–8104. Reference environment for exact PCM regeneration was Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and Numba 0.68.1.

This checkpoint exercises a single scheduled file burst. M2 now covers the nine-lane receiver, discovery and selective ARQ. Multi-station grant control and echo dispatch are M3. Physical timing and levels await the integrated alpha. [Milestone plan](../ALPHA_MODEM.md#implementation-milestones)
