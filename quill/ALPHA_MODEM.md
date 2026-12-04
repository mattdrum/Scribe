# QUILL alpha modem architecture and milestone plan

**Approved architecture. M1 file replay is implemented and tested offline.** Build one local modem application for two equal-priority activities: exchanging opaque SCRIBE objects in a directed QSO, and joining or controlling a scheduled net. Build replay, radio control and diagnostics into that application. The first alpha milestone sequence runs against files, a virtual clock and simulated radios. Conducted measurements wait for the integrated alpha. Any later live test requires Matthew's separate decision and the documentation and regulatory review already identified in the research memo. [Regulatory research](research/REGULATORY.md)

## Runtime architecture

Use one protocol engine for file replay and the eventual conducted bench mode. Swap the sample source/sink, clock and radio adapter at the application boundary. Give the sample callback a bounded ring buffer and sample counter. Keep CAT traffic, file writes, decoding and UI rendering off that callback. Record overruns and discontinuities so the scheduler can invalidate affected timing estimates.

| Component | Input and responsibility | Output or failure behavior |
|---|---|---|
| Audio/IQ and timebase | Read timestamped complex IF or real audio at a declared rate, center and sideband. Convert to the modem rate. Map sample count to monotonic time; track UTC/cycle epoch separately for rendezvous. | Timestamped RX blocks and scheduled TX samples. A gap, clock jump or excessive uncertainty invalidates clock-dependent grants. |
| RX engine | Channelize HF into nine simultaneous lanes on 300 Hz centers, from −1200 to +1200 Hz. Per lane, acquire preamble, estimate timing/frequency, decode protected header and FEC, check CRC, then parse the declared frame type. VHF has one simplex receive path. | Validated frames with lane, sample interval, SNR referenced to 2,500 Hz and decoder status. Failed/partial frames go to diagnostics. The 2.7 kHz centered IF and receiver gain requirements apply. [Receiver requirements](RECEIVER.md) |
| TX engine | Accept one authorized frame and PHY profile, build header, pilots, coding and complete sample buffer before its dispatch deadline. Quote the actual rendered sample count and duration to the scheduler. HF candidate uses the 250-baud waveform. | A bounded, single-lane burst with a latest start and clear-by time. Cancel on a missed deadline or stale grant. VHF join performance currently comes from MAC timing experiments; select and verify a VHF control waveform in loopback before hardware qualification. |
| No-net operation | Send rate-limited 16 B heartbeats on fresh random free lanes. Long calls send full identity first and every second actual transmission. Maintain the heard list, SNR, freshness, QSO-wanted flag and unique hash resolution. Listen before a request, answer a heard station, exchange replies, close the QSO and resume discovery. | Directed contact and optional advertisement of net formation. Suppress conflicting heartbeats during a QSO. The initial alpha demonstrates direct delivery; optional store-and-forward remains a later capability with its own automatic-control review. [No-net specification](NO_NET.md) |
| Net scheduler | Decode beacons, join from cold, assign round-robin turns and expire grants. HF uses 90 s cycles, two reserved lanes including the beacon by default, three controller-selectable, narrow check-in and periodic broad windows. VHF uses callsign-grouped 4 s join slots in an 18 s cycle. Hand-raises and controller-absent fallback use sensing, randomized exponential backoff and p-persistence. | One authorized TX intent with epoch, lane and deadline. A station can move from discovery/QSO to a net. Two or three backups observe two or three missed beacons, resolve a tie by lowest callsign hash, announce the new generation and issue fresh grants. Reject old-generation schedules. [Net design](research/NET_DESIGN.md) |
| Reservation handling | A valid local beacon updates its lane map and expiry. The default two-lane profile enables the 12 B single-hop echo for a designated member that heard the current beacon. The three-lane option may enable the echo explicitly. | A valid echo informs local lane avoidance through the original expiry. It confers no scheduling authority. The pre-PTT timing decision below applies to every echo. [Echo fields and hidden-station results](research/net/ECHO.md) |
| Payload handoff | Accept destination, opaque bytes, explicit length, whole-object CRC and optional type hint. Bind session/source before selecting the 8 B compact fragment header. Enforce existing 112 B chunks, up to 16 fragments, frame CRC and selective ACK/retry limits. | Deliver exact verified bytes and hint once per transfer; distinguish received/reassembled from sender-confirmed. Persist active binding, bitmap and completed keys for idempotent retries or invalidate and negotiate a fresh session after state loss. No SCRIBE parsing or format changes. [Payload contract](PAYLOAD.md) |

**Proposed process boundary.** Start with one local modem service and a UI client. The service owns the sample clock, transfer store, scheduler and radio handle. The client submits commands and subscribes to timestamped events over a local interface; restarting the UI must not replay a queued key command. Use the existing Python PHY and MAC research modules as reference vectors. Profile the nine-lane decoder at the chosen sample rate before fixing the implementation language of its hot path. Admission into M4 requires sustained real-time replay without dropped sample blocks on the target host; log the host and audio buffer size.

### Radio control and PTT ownership

A single radio service owns tuning, PTT and the audio transmit gate. The UI requests an operation through the scheduler. The radio service performs a final deadline check before emitting any action that can key a rig. Use a file/simulated adapter by default. The real adapter is a planned part of the alpha; this checkpoint opens no device and contacts no radio service.

- **Hamlib CAT via rigctld.** Use a configurable local endpoint and selected VFO. Discover capabilities, read back frequency, mode, passband and PTT state where available, and surface unsupported operations. Serialize commands, bound their timeouts and verify the intended tuning/mode before allowing a burst. After a disconnect, discard the pending grant and reconcile actual rig state before a fresh request.
- **One PTT method per rig profile.** CAT requests key/unkey through Hamlib. Serial PTT drives a selected RTS or DTR line with explicit polarity and an unkeyed startup state. VOX gates the playback stream; its lead and hang are measured with the rig and include any empty carrier. VOX qualification requires an independent carrier witness. Muting idle output, including application sounds on the chosen device, is part of the transmit gate.
- **Half-duplex sequence.** Receive → validate grant/budget → arm → key or start VOX audio → play one complete frame → release → observe tail/recovery → receive. Stop, timeout, audio underrun or adapter failure cancels queued TX, silences audio and requests release on the selected path. An unconfirmed release leaves TX inhibited and prompts the operator to use the local PTT inhibit. Keep commanded, reported and externally observed state distinct.
- **Rig profile.** Key measured bounds by rig/firmware, band and mode, PTT backend, audio path/buffer, squelch/VOX, filter and gain. A changed relevant setting invalidates its timing qualification. Replay can inject an explicitly labeled assumption; a physical echo requires a current measurement for that configuration.

### Built-in diagnostics UI

The proposed **Operate** view combines the heard list, directed messages and transfer status with the current controller, cycle, lane map, own grant and echo decision. Show whether bytes were delivered or acknowledged. Give the operator an obvious stop/inhibit control.

The **Diagnostics** view shows a timestamped waterfall with lane centers, reserved lanes and the active decode; wideband and per-lane levels with units; peak/headroom, overload flags and ADC rail-hit counts; AGC settings and measured gain changes; and a filterable decode log with sync, header, FEC and CRC outcomes. The timing strip aligns PTT command and physical edge, RF envelope, waveform boundaries, carrier clearance, squelch and the first successful recovery probe. Show the echo window, computed margin and suppression reason even when no carrier appears. A CAT acknowledgment alone cannot measure RF latency. Label unavailable witnesses as unknown.

The modem's **Bench** view will select a fixture, rig profile, direction and capture set. It reuses the normal TX/RX pipeline, radio state machine and diagnostics recorder. Store original audio/IF/IQ, optional synchronized scope/logic traces, event log and per-trial manifest with common trigger, sample rates, calibration, settings, waveform/fixture hash, seed, expected bytes, guard decision and decode outcome. Support importing external instrument traces. A saved session must replay in the same application with the file adapter.

## Echo acceptance test

The complete 12 B frame renders **11,632 samples at 2,000 samples/s = 5,816 ms**. Its window runs from second 82 through the start of the final guard at second 89. The assumed RF transitions occupy 1,000 ms, leaving **184 ms**. This is a simulator allowance pending rig measurements.

Immediately before PTT, compute the following in milliseconds. Round each allowance upward.

```text
occupied = 5816 + transition_bound
margin   = 7000 - occupied - uncertainty - dispatch_lateness
```

Use an upper bound for PTT request to first usable waveform sample plus waveform end to the later of carrier-clear and required RX-ready. Include empty carrier and buffering. Add unaccounted clock/measurement allowance once. Dispatch lateness is elapsed time after the assigned start. An early attempt waits. Send the entire echo only with current designation, a qualified configuration and margin ≥ 0. **Suppress the whole echo before PTT** if the measurement is missing, stale, invalid or too large. Keep the final guard intact; the approved profile uses the full 12 B frame. Other stations still use locally heard beacons and existing map expiry.

For acceptance, exercise the actual TX gate with a mock CAT, serial or VOX backend. At +184 ms extra radio latency, zero lateness and zero uncertainty, the full frame must finish by second 89. At +185 ms no PTT command, asserted serial line or VOX audio may occur. At 1,100 ms measured transitions, 50 ms uncertainty and 34 ms lateness, send; at 35 ms lateness, suppress. Also test a missing measurement, a missed original beacon, a duplicate/stale echo and an empty-carrier tail. Log expected and observed decisions. [Paired 0–400 ms sensitivity](research/net/ECHO_MARGIN.md)

The 11 B candidate raises the allowance from 184 to 440 ms with the same guard. Keep the 12 B boundary test above. If the compact profile is selected for M3, add the equivalent +440 ms send and +441 ms suppression checks on the negotiated profile. [Timing alternatives and traffic costs](research/net/ECHO_OPTIONS.md)

## Implementation milestones

| Milestone | Deliverable and exit check |
|---|---|
| 1. [File-backed modem](modem/README.md) · complete | Specify the timestamped sample/frame interfaces. Run HF encoder → WAV/IQ → receiver in one application. Verify exact bytes and CRC on frozen fixtures, deterministic replay, corrupted-frame rejection and sample-gap reporting. |
| 2. Lanes, discovery and objects | Add the nine-lane receiver, directed messages, long-call identity, fragmentation and selective ARQ. Recover a 1,000 B opaque object across nine bursts with injected loss, duplicates and reordered fragments. Verify deduplication and that heartbeat rate limits survive deferral. |
| 3. Net and timing | Add HF cold admission, grants, reservations, echo, backup takeover and net formation. Select a VHF control/data framing candidate and show exact-byte audio loopback plus one-channel admission on the 4 s/18 s schedule. Replay hidden stations and a controller loss. The complete echo boundary test above gates this milestone. |
| 4. Integrated alpha | Add the radio service, all three PTT backends, normal UI, built-in diagnostics and Bench view. Test against a scripted rigctld peer, simulated serial lines, VOX audio sink and synthetic synchronized captures. Exercise disconnects, failed release, clipping, recovery timeouts and guard suppression. Export and replay a full diagnostic session. This is the first alpha eligible for a **later** conducted evaluation. |
| 5. Post-alpha conducted qualification | Once Matthew elects to bench the integrated modem, use its Bench view on the closed fixture below. Qualify settings and directions independently and record measured bounds. Keep failed or incomplete configurations ineligible for guarded echoes. |
| Later live-test decision | Matthew reviews the conducted results, outstanding regulatory questions and public documentation. No live test is scheduled in this plan. |

## Conducted bench mode after alpha

This section incorporates the rig captures into the modem plan. It specifies a future mode of the alpha application. No standalone harness or present rig run is required.

**Connection.** Disconnect all antennas. Route the TX port through a directional sampler to a shielded, correctly rated 50 Ω dummy load. Route only the coupled port through calibrated attenuators to a receive-only instrument/rig. Terminate unused ports, inhibit reverse PTT, and check peak input power against each instrument's safe rating with the receiver disconnected. Observe load duty limits. The AGC sweep can use a cabled generator with radio TX inhibited. Stop for uncertain isolation or excess input power.

**Capture checklist for the Bench view**

- [ ] Save both rig profiles, direction, firmware, audio/CAT or serial settings, VOX/squelch parameters, gain/filter settings, loss budget, sample clock and fixture identity. Synchronize PTT/logic, sampled RF and audio/IQ with a split trigger. Measure timing offset and uncertainty.
- [ ] Capture quiet lead-in, software PTT request, physical edge where available, first usable RF/modulation, last modulation, PTT release, last blocking carrier and RX-ready probe in both directions. Set the carrier threshold above idle and below a carrier that blocks the receiver. Bracket readiness with progressively earlier weak, known probe frames; retain failed probes.
- [ ] Exercise cold and warm starts, back-to-back VHF check-ins and empty-carrier tails. Report command jitter, transition sums, median, p95, p99, maximum, failed decodes and overruns. Start with 30 characterization trials per configuration. For a qualification screen, use at least 300 trials including both cold and warm conditions per tested direction. Zero overruns in 300 independent trials gives an approximate 1% upper 95% exceedance bound; a 0.1% claim would require at least 2,995 independent zero-overrun trials.
- [ ] Replay calibrated noise-only, isolated wanted and nine-lane near/far fixtures. Use identical seeded Watterson bursts, ±10 Hz offsets, both ±1200 Hz edges, −4 dB wanted SNR in 2,500 Hz and a +30 dB neighboring station. Capture wideband peaks, rail hits, compression and weak-lane decodes. Compare fixed gain against initialized slow AGC, including quiet-to-strong and blocker-removal steps. Mark any upstream stage whose headroom cannot be observed. [Reference receiver trials](research/net/SHARED.md)
- [ ] Export all raw traces, RF powers, packet/CRC outcomes, timing bounds, failures, excluded settings and replay manifest. Label simulator assumptions and physical measurements separately.

**Proposed pass/fail decisions for the Bench view**

| Check | Pass criterion for the tested configuration |
|---|---|
| PTT and recovery | Every expected clean frame decodes; carrier clears and required receivers recover inside the applicable slot, including measured uncertainty and additional timing guard. Record zero slot overruns in the qualification screen. A missing timing witness yields **insufficient evidence**. |
| HF echo | Apply the 7,000 ms inequality above with the measured upper transition bound. A suppressed, unqualified echo is correct modem behavior; the rig configuration remains unqualified to send that echo. An assertion of PTT/VOX on a failed timing check fails the modem. |
| VHF join | Measured upper occupancy plus outstanding guard ≤4,000 ms on each tested rig direction. Check the second broad-window slot and the subsequent schedule and DATA boundary. The simulated 1.4, 2.4 and 3.2 s durations remain assumptions. |
| IF, AGC and headroom | Verify a centered 2.7 kHz usable passband and acquisition on both outer lanes. Require zero overload flags, zero observed ADC rail hits and no observed analog compression for the stated input envelope. For a proposed alpha screening threshold, require at least 86/96 exact weak heartbeat decodes across the paired near/far set, including at least one successful decode on each outer lane. Report the per-edge and per-profile counts. The simulated fixed-gain reference was 90/96. The 86/96 threshold is a proposed hardware screen, not a measured rig capability. [Normative receiver requirements](RECEIVER.md) |

A failed timing or clipping check retains the failing capture. Qualification can be repeated under a new profile with revised gain, PTT path or buffering. IF-only injection qualifies only the stages downstream of that injection point.
