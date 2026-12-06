# Proposed native HF250 receiver port

**Status.** Draft for Matthew’s approval. This review concerns a possible port of the Package F Python receiver. The reviewed Python behavior and fixtures would be the reference for any implementation. The first release boundary would be scheduled file-buffer reception on native targets. A browser integration would have a separate owner checkpoint. SMPL remains first post-alpha. [Package F reference and measurements](https://github.com/mattdrum/Scribe/blob/cb652cad71fd5f60c20790672d57fce915acd14a/docs/research/HF250_CASCADE_RIG_PROFILES.md)

## Problem and scope

The Rust core on main decodes SCRIBE documents. The QUILL HF250 IQ modem currently runs in Python. Adding a bounded IQ decoder is a new subsystem. Its output is a transport frame with integrity evidence, which the caller hands to the existing M2 transport. The caller must still validate its station binding, cumulative ACK semantics, reassembly and application-level trust. Receiver-only frequency correction uses the existing preamble and postamble, pilots, framing and FEC. Air bytes and legacy receivers remain compatible.

## Suggested module boundaries

| Proposed owner | Responsibility and test boundary |
| --- | --- |
| Pure Rust HF250 receive library adjacent to the QUILL modem | Bounded sample admission, decimation and one shared acquisition. Use explicit sample-clock units at the boundary between 2 ksample/s IQ and the 1 ksample/s decimated stream. No file handles, device APIs, callbacks into Python or transmitter dependencies in the DSP library. |
| Framing and FEC modules inside that library | Existing pilot layout, protected length, GMSK soft demodulation, deinterleaving and the existing LDPC matrix/iteration cap. Generate fixed coefficients from a pinned reference, record their hashes and compare regeneration in CI. Agree on numerical parity before optimizing FFTs, floating point precision, BLAS or SIMD. |
| Frequency estimates and retry controller | One stock attempt, one linear two-marker retry, then one decision-directed retry of the original buffered samples. Stop on a CRC-valid correctly typed frame at any stage. Separate scratch space from the input. Expose attempt counts so short-circuit behavior can be tested and timed. |
| Native integration boundary | Make the receiver available through a small Rust-core native API. The native shell could call it on an already buffered file window on a bounded worker. Return an event to the same transport admission path. No UI redesign, radio hardware, automatic TX, or direct resource installation is needed. Review invocation permissions, concurrency and buffer ownership before exposing a shell command. |
| Browser/WASM integration | The owner reviews size, scratch memory, cancellation, worker scheduling, target support and the reproducible artifact diff. Consider a separate receive worker/module if adding the DSP to the current viewer single-binary download is too expensive. The owner decides artifact and release packaging after native parity and profiling. |

One candidate layout is a receive-only crate under `quill/` with `src/lib.rs` for the bounded API, `acquire.rs` for filtering and onset search, `frame.rs` and `ldpc.rs` for frame decoding, and `tracking.rs` for the two correction strategies. A thin adapter in `app/core` could expose it to `app/src-tauri` behind a native feature. The browser artifact owner would separately review the worker API, any dependency from `web/scribe-wasm`, and the generated `app/web/scribe_core.wasm`. These paths illustrate ownership for review.

## Shared behavior at the Python/Rust boundary

The Python oracle is `receive(samples, wire=None, binding=(1, 1), *, policy="cascade")`. The proposed Rust API would accept a borrowed sample slice, an optional scheduled frame length, session/source binding and policy, returning the same four result fields. Bindings travel with the call so native workers can process separate sessions independently.

| Input or result | Proposed contract to validate against Python |
| --- | --- |
| IQ input | Contiguous mono complex baseband at 2,000 samples/s or an adapter for little-endian PCM16 interleaved I, Q. Divide signed samples by 32,768. Reject malformed byte lengths, non-finite samples and out-of-range capture windows before allocating DSP buffers. Retain the existing 26 s/52,000-complex-sample maximum. |
| Schedule | Compact DATA is 124 information bytes and ACK is 15. The receiving station supplies the bound session and source as 16-bit identifiers. An unscheduled search must first establish a valid header before treating a lane as DATA or ACK; keep heartbeat and explicit/unbound formats on their own paths until separately reviewed. |
| Result | Accepted information bytes or no accepted frame, onset in original **input** samples, final stage and attempts (0–3). Unit-test byte equality, CRC binding, alignment, padding and frame-type validation. No resource acquisition side effects. |
| Limits | A shared acquisition, at most three demodulations and the existing 60 LDPC iterations per attempt. Define byte reservations and worker concurrency before enabling simultaneous lanes. A truncated postamble, invalid header or bad FEC/CRC cannot manufacture a successful frame. |

An implementation can use idiomatic Rust types internally. The test manifest would express these inputs and outcomes without freezing a native ABI, a browser message format or a new on-air field.

## Parity and review gates

1. Pin the reviewed Python commit, dependencies, seeded IQ cases and fixture digests. Replay the same bytes through both normal receive entry points. Use the current stock, marker-only win, decision-directed-only win and three-attempt rejection PCM16 witnesses. Include wrong bindings, malformed lengths, blank/noise windows, nonzero padding and stale-CRC frames.
2. Compare all scheduled DATA/ACK outcomes on the rig and engineering matrices at ±6 dB. Match accepted bytes, erasures, input-sample onset where reported, number of attempts and winning stage. Also compare full-object delivery and timing clocks at 200 B, 500 B and 2 KiB with identical transport draws. Threshold disagreements need a minimized IQ fixture and stage-local evidence. A small floating-point difference can change whether LDPC converges before iteration 60. Aggregate success rates alone cannot settle parity.
3. Check broad random-input handling and resource ceilings alongside the positive vectors. Return failures through the normal API. Keep architecture-specific accelerations opt-in for investigation until scalar and optimized output match the oracle. Any proposed change to the Python reference needs its own evidence and approval before moving the target.
4. Qualify the native port on the release toolchain. Require the existing Python, Rust core/FM, Playwright and 1,281-case template-budget gates, plus native behavioral parity and device measurements. Browser owners review their artifact independently.

## Proposed ARM performance budget

These are proposed acceptance targets for the port. The native ARM64 Neoverse-N2 **Python** reference provides context. In the +6 dB combined-stress benchmark the cascade used a median 109.3 ms of process CPU for DATA and 44.3 ms for ACK, with a 242.6 MiB process high-water mark. N2 timing does not establish Pi or Android performance. [Python benchmark data](https://github.com/mattdrum/Scribe/blob/cb652cad71fd5f60c20790672d57fce915acd14a/tools/sim/quill/cascade/benchmark.csv)

| Metric | Proposed device gate and rationale |
| --- | --- |
| Warm single-lane latency | On a physical 64-bit Pi 4 and a recent ARM64 Android phone, target p95 ≤250 ms for DATA and ≤100 ms for ACK, measured wall time for the full selected policy. Target p99 ≤400 ms for a worst-case three-pass window including queue delay, leaving 100 ms in the nominal 500 ms turnaround for scheduling and transport. The guard is a shared time budget. |
| CPU and memory | Target p95 ≤250 ms of single-core CPU per complete scheduled DATA window and ≤100 ms per ACK. Propose ≤32 MiB of live decoder workspace per lane and ≤64 MiB incremental process high-water over the idle native host for one lane. Measure both the empty host and the complete receiver. Include filter buffers, FFT plans, LDPC messages and allocator high-water. |
| Measurement | At least 256 independently generated windows per direction/condition for p95, at least 1,000 targeted three-pass windows for p99. Separate cold startup from warmed timings. Report actual device/SoC, OS, governors, temperatures, compiler flags, background load, thermal throttling, CPU and wall quantiles and peak RSS. Run repeated batches from files without any transmitter. |
| Concurrent lanes | Profile the real scanning mix including simultaneous occupied lanes. Nine times a single-lane p95 can exceed the turnaround. Bound the queue and measure latency under competing bursts; choose the supported simultaneous count from data before claiming real-time service. Browser timing and WASM linear-memory growth require a separate budget. |

**Decision requested.** Approve, amend or defer the native-only implementation boundary, parity contract and provisional device gates. Decide when the browser artifact owner should join design review and which real devices constitute acceptance. The proposal adds documentation only.
