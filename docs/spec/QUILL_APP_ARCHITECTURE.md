# SCRIBE app architecture: QUILL listening, manual audio, and station control

**Status: review draft, not a protocol decision.** Based on main at `f16456f` and
the [#64 framing draft at 983d2f1](https://github.com/mattdrum/Scribe/blob/983d2f1aee0fb80a8b789b6cf6aab99389158bf0/QUILL_SPEC_V1.md).
No implementation, RF enablement, allocated fields, dependencies, or freeze.
Separate from the form/editor drafts. The first proposed milestone is
receive-only and file-based.

## What the operator should get

Put one **Chat** surface in public web, Android, and desktop SCRIBE. Listen to
a compatible signal through the device input or open a recording. Decode and
view supported chat, cards and forms without a station service, account, or
upload. Keep received items in a separate inbox or transcript; nothing arriving
over audio may replace an open drawing. A phone plus an HT, with no control
cable, is the field acceptance scenario, not an existing capability.

| Capability | Operator experience | Authority and limits |
|---|---|---|
| **Listen** | Open recording, or explicitly start and stop live audio. Show lane/profile, input state, and readable validated traffic. | No playback of transmit samples, ACK, presence, discovery transmission, or PTT. Monitor observation is not net participation. |
| **Manual audio** (held) | Choose a peer; preview exact line, attachment size and estimated playback time. Operator keys the HT physically and starts one bounded burst in SCRIBE. Show playback completion or interruption. | QUILL chooses whether the intent is admissible; the operator owns PTT. No rig commands, automatic ACK/heartbeat, retry, voice-triggered keying, automatic relay, or unattended queue. One explicit action per emitted burst. |
| **Connected station** (held) | Same conversation UI connects to an authorized standalone QUILL instance, for direct contacts or nets. | QUILL owns timing, audio gate, keying, tuning, transfer state and optional controller role. SCRIBE can request/cancel, not key or schedule. |

“Manual” is a capability set, not a second waveform or an independent
traffic protocol. “Standalone” is a deployment option, not a requirement
to read traffic. A monitor shows only the traffic it actually decoded. A
late listener might miss an identity, session binding, fragment, or schema;
an addressed transfer is not a public transcript just because it is not
encrypted. Use **Binding not observed**, **Incomplete transfer**, or
**Unsupported profile** rather than inventing a sender or implying the link
carried no traffic.

## Ownership and reuse

- **QUILL** is the on-air mode, modem, and traffic controller. Keep one
  profile-aware QUILL engine and one reference vector set. The library
  owns PHY, validated frames, routing/transfer metadata, reassembly,
  authorization, and any link/session state required for the selected role.
  Build role-specific adapters rather than independently reimplementing
  framing or modem logic in JavaScript. Keep the Python research modem
  as the oracle; don't choose the production port or dependencies before
  streaming and parity evidence and the existing M3 approval.
- **SCRIBE app** owns composition, conversation history, consent/preview,
  supported content rendering, and editorial replies. It supplies a peer
  intent and bounded opaque bytes. It receives bytes with explicit
  integrity/receipt state. Text is a candidate plain-text payload, not
  a drawing wrapped around every line. QUILL's type hint is advisory;
  no new hint value, text grammar, or size allocation in this draft.
  Admit .sbrd through existing receive limits and verify framing/chunk CRCs
  before identity or reference actions. No automatic link navigation,
  resource install, tool execution, or content retry. Treat calls, IDs
  and text from audio as untrusted; CRC/ACK is not authentication.
- **Local adapter boundary** (logical only, versioned independently of RF):
  commands for capabilities, explicit listen/stop, import samples,
  submit/cancel intent; events for attachment/text receipt, observation
  status, link status and monotonic audio progress. Include origin,
  recognized profile, time/source quality, integrity and delivered bytes
  separately from UI labels. Dedup by qualified transfer context, not
  text or callsign. Distinguish **Queued**, **Audio played**, **Link
  acknowledged**, and **Not confirmed**; none means read or accepted.
- **Native host / browser adapters** own device permission, sample route,
  clock, buffering and teardown. Browser: local file replay and opt-in
  microphone, Worklet for limited capture work; bounded, terminable WASM
  worker for decoding. Desktop/Android: use the same Chat view and a native
  audio adapter where measurement favors it. Adapt the public `web/` build
  explicitly: it is not the Tauri `app/web/` entry point. Lazy-load the
  decoder, keep the UI responsive, process audio on device; do not
  record, upload or save raw audio by default. No public webpage control
  of a local rig in the first scope. Any later bridge needs explicit
  pairing and origin/access control, not an open localhost transmit API.
- **Boundaries under failure.** Bound file reads, queue and WASM memory,
  event/receipt sizes and history. Use mono PCM only where a profile
  accepts it; recognize I/Q as separate input and never silently downmix
  it. Record sample-rate and discontinuity; expose gaps rather than
  advancing the grant clock over dropped audio. On route change, focus
  loss, suspend or stale profile, fail closed for output, invalidate
  stale intent and require fresh action. No restart/reconnect replays a
  Send. For a future keyed adapter, physical PTT has one station-side
  owner, bounded key time and an independent release/failure test.

## What the evidence supports and what it doesn't

1. [M2 replay](../../quill/modem/M2.md) finds nine overlapping lanes on
   centered stereo I/Q and reassembles a 1,000 B opaque object under its
   reference conditions. A directed test only delivered the body to the
   addressed endpoint; it did not prove that a cold monitor can read all
   replies. [PAYLOAD](../../quill/PAYLOAD.md) documents an explicit
   binding for compact DATA, and [NO_NET](../../quill/NO_NET.md) uses
   identity, sensing and directed session behavior. Do not bypass them
   to build a “one button” UI. If a truthful, manually advanced direct
   exchange cannot fit the existing profile, keep the app receive-only
   until a separately reviewed QUILL proposal resolves it. Never silently
   invent a stateless text frame or force a grant. #64 makes VHF
   non-actionable for grants and marks waveform/timing unqualified.
   An HT-first manual **direct** profile is therefore a research target,
   not the current HF nine-lane waveform retargeted to FM.
2. There is existing radio UI plumbing to learn from: the packaged viewer's
   [web adapter](../../app/web/radio/receiver.js) and its
   [Worklet](../../app/web/radio/rx-worklet.js), plus
   [native FM UI](../../app/web/fm.js). They belong to the existing FM
   bulletin/Rattlegram path, not a QUILL decoder or proof of QUILL
   interoperability. Keep that path explicitly labeled and unchanged.
   Reuse UI/lifecycle patterns only; measure front-end quality before
   selecting any resampler or copying a timing assumption.
3. [W3C Media Capture and Streams](https://www.w3.org/TR/mediacapture-streams/)
   defines permission/secure context and capture constraints/settings;
   [Web Audio](https://www.w3.org/TR/webaudio/) defines audio rendering and
   worklets. Request echo cancellation, noise suppression and automatic
   gain control off where supported and record actual settings. On Android,
   the [official AudioSource reference](https://developer.android.com/reference/android/media/MediaRecorder.AudioSource#UNPROCESSED)
   says the unprocessed source can fall back to the default. Neither
   reported settings nor a requested sample rate prove a transparent
   signal path. Test low-cost phone/HT combinations against a reference
   recording, with a wired audio reference only in a separately approved
   bench stage. Acoustic-only capture can have filtering, clipping, AGC,
   first-symbol loss, speaker/mic geometry and route-dependent latency.
4. Airtime is sample count divided by render rate, including framing;
   measure transition and operator time separately. The research
   [HF heartbeat](../../quill/NO_NET.md#compact-listening-heartbeat-and-multi-lane-discovery)
   alone models 6.328 s before radio transitions. Do not market a 2–3 s
   line based on text byte count or extrapolate the heartbeat to HT chat.
   Compare actual 20/60/120-byte UTF-8 lines and a small SCRIBE object:
   cold vs warm binding, bytes by layer, bursts, end-to-end elapsed time,
   and missing/unacknowledged cases. A CRC pass is transport integrity,
   not a promise of who read a message.
5. Before any emissions, review [station control](https://www.ecfr.gov/current/title-47/section-97.109),
   [automatic digital control](https://www.ecfr.gov/current/title-47/section-97.221),
   [station ID](https://www.ecfr.gov/current/title-47/section-97.119),
   [authorized transmissions](https://www.ecfr.gov/current/title-47/section-97.111),
   [prohibited transmissions](https://www.ecfr.gov/current/title-47/section-97.113),
   [emission standards](https://www.ecfr.gov/current/title-47/section-97.307)
   and [data emission codes](https://www.ecfr.gov/current/title-47/section-97.309)
   against the actual band/profile, equipment, and behavior. Use the
   existing [regulatory memo](../../quill/research/REGULATORY.md) to record
   the decision. Physical PTT does not settle ID, emissions, permitted
   content or which other station behavior is automatic. Do not describe
   a callsign hash as sufficient ID. No TX, conducted or on air, is
   approved by this document.

## Sequence and acceptance checks

1. **A: Replay-only prototype.** Build fixtures with known output for a
   text candidate, a complete card/form, a data frame with unknown
   binding, a missing final fragment, a bad CRC, and a repeated receipt.
   Play the same seeded WAVs through native and WASM and require exact
   received payload bytes/status and the same receipt count. Keep .sbrd
   opening a user action. No microphone, station discovery over RF,
   or audio output in this first delivery. Reuse qualified fixtures
   where they exist; mark text/profile vectors experimental.
2. **B: Live listening (new approval).** Exercise Android, desktop and
   public web (including representative mobile browsers): permission
   denial/recovery, offline file fallback, start/stop, suspend/resume,
   document edits while listening, routing and queue overflow. Compare
   file vs realtime under 30 minutes of deterministic replay, logging
   dropped blocks, CPU, memory high-water and latency; propose a pass
   gate of no lost blocks at nominal load and no additional missed valid
   fixtures versus reference. Validate on actual devices, not just
   Chromium phone emulation. If capability fails, retain file-only.
3. **C: Manual output, simulated first (new approval).** Demonstrate the
   same app intent against a recorder/virtual sink and a reference
   receiver. Include timing/headroom/route changes, double-tap, Stop,
   reconnect, and an unsynced or out-of-window intent. Require zero
   output before explicit authorization and no duplicate or resumed
   burst on error. Compare direct manual state progression with the
   existing no-net handshake. Require a separately approved profile,
   device evidence and regulatory signoff before any radio use. Net
   participation and software PTT are not part of this cut.
4. **D: Standalone station integration (M3 approval still required).**
   Mock radio and use virtual clock first. Reuse the same UI contract;
   make station scheduling and PTT outcomes observable. Verify expired
   grants, disappeared client, scheduler restart, and duplicate intent
   do not key or replay. No reconnection ever restores TX authority.

## Questions for independent review

1. Can an RX-only client recover enough public identity/binding to meet
   the listening promise? Pin examples that are viewable and examples
   that must stay incomplete. Is there a cheaper truthful fallback?
2. Can the current no-net design support explicit manual sends without
   automatic signaling, or would that require a QUILL ADR? Confirm that
   VHF grants remain disabled. Challenge whether manual audio deserves
   an HT-first qualification, not a promise to ship.
3. Is the QUILL/app seam testable on both web surfaces and native hosts
   without duplicating the modem or exposing rig control? Check bounds,
   device teardown, send/ACK labels, and the existing FM feature boundary.
4. Which offline evidence is missing before approving A, and what would
   make the phone-plus-HT path a bad default? Report blockers first.
