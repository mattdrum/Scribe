# SCRIBE and QUILL V1 roadmap

**Current status.** SCRIBE [v0.1.0-alpha](https://github.com/mattdrum/Scribe/tree/v0.1.0-alpha) shipped on December 6, 2026. The [alpha scope](ALPHA.md) describes that baseline. Follow [0.2 development and deferrals](docs/roadmap/NEXT-VERSION-CHECKPOINT.md) and [open issues](https://github.com/mattdrum/Scribe/issues) for current work. The original planning checkboxes below reflect earlier review checkpoints.

Alpha permanently locks the approved V1 wire formats; pre-alpha commits and simulations are not freezes. Correctness comes before schedule. Unresolved design questions block the freeze, not the review. A checked box means done with evidence; unchecked boxes say **In progress** or **Not started**. Owners are proposed in this draft; one owner per row. The maintainer decides wire changes, phase transitions, merges, tags and when to mirror this roadmap into GitHub milestones.

## Working rules

Review first and get maintainer approval at each checkpoint before starting a new phase. Branch from `main`, open a draft PR with the initial push, and never stack on another agent’s unmerged branch. Update existing branches by merging `main` forward, never by rewriting history or force-pushing. Wire changes require an ADR, conformance vectors and a release-notes line. Slots-only template bytes must fit the permanent alpha budget. Use fictional data or public reference calls only. No on-air or wired transmission; any future conducted test needs separate authorization. Every checkpoint lists commits, PRs, CI status and skipped work.

## Phase 0: Cleanup

| Status | Owner | Item |
|---|---|---|
| [x] Done | Niko | Roadmap and README link published for maintainer review in [draft #59](https://github.com/mattdrum/Scribe/pull/59). |
| [x] Done | Niko | Park `quill/m3-niko` and `quill/m4-niko`. No new pushes, deletions or development. |
| [x] Done | Niko | [#4](https://github.com/mattdrum/Scribe/pull/4): merged main forward at `9275dab`; M1/M2 summary records high-latitude flutter failures and unmeasured real-time behavior. |
| [x] Done | Niko | [#4](https://github.com/mattdrum/Scribe/pull/4) `9275dab`: [Python, vectors and budget](https://github.com/mattdrum/Scribe/actions/runs/47396560921), [viewer/desktop/Android including macOS retry](https://github.com/mattdrum/Scribe/actions/runs/47396561102) and [Pages](https://github.com/mattdrum/Scribe/actions/runs/47396560948) passed. Ready for maintainer review; not merged. |
| [ ] Not started | Maintainer | [#4](https://github.com/mattdrum/Scribe/pull/4): review and merge after readiness; not a V1 freeze or M3 approval. |
| [x] Done | Niko | [#44](https://github.com/mattdrum/Scribe/pull/44): merged main forward at `b42acb2`; conflicted WASM rebuilt from combined sources. |
| [x] Done | Niko | [#44](https://github.com/mattdrum/Scribe/pull/44) `b42acb2`: [Python, vectors and budget](https://github.com/mattdrum/Scribe/actions/runs/47397065270), [viewer/desktop/Android including macOS retry](https://github.com/mattdrum/Scribe/actions/runs/47397065212) and [Pages](https://github.com/mattdrum/Scribe/actions/runs/47397065217) passed. Stays draft pending its own checkpoint. |
| [x] Done | Niko | [#41](https://github.com/mattdrum/Scribe/pull/41) `f896ac9` plus inline test fix `2a7556b`: Lexicon remains fictional; historical regression fixtures are unchanged. [Hosted CI](https://github.com/mattdrum/Scribe/actions/runs/47404821844) passed privacy, vectors, 931 Python tests, 26 keyed references and all 1,281 budgets. Viewer packaging pending at checkpoint; PR stays draft. |
| [x] Done | Niko | Report all three PRs and CI, with the six parked commits mapped to [ALPHA_MODEM.md](https://github.com/mattdrum/Scribe/blob/quill-realism/quill/ALPHA_MODEM.md). |

### Parked QUILL work (not in #4)

| Commit | Mapping to M3/M4 |
|---|---|
| `6c7e1d4` | Offline HF admission, echo, expiry and takeover; VHF audio simulation. |
| `e55f26a` | Existing M2 DATA driven by an M3 scheduled grant. |
| `0c97652` | Experimental beacon, claim and identity I/Q reference; not a normative wire layout. |
| `1a03cd1` | Offline selective retry and controller failover with a missing DATA ACK. |
| `c98fce3` | Offline identity-only cold admission followed by scheduled DATA. |
| `bb254e7` | Partial M4 only: mock CAT/serial/VOX, Bench CLI and traces. |

No draft PR was opened for these branches. None of this work is production real-time M3, transmitted validation or a V1 standard.

## Phase 1: V1 gap audit

Read-only review with one docs-only draft, `docs/V1_GAP_AUDIT.md`. Read ADRs 0001–0017, the spec and QUILL docs. Separate **LOCKED** (with vector coverage), **RESERVED** (exact values and ranges) and **UNDECIDED** (freeze blockers). Recommend a disposition and its unused cost (target: 0 B) for each gap; report the five biggest blockers. Do not write new ADRs yet.

| Status | Owner | Item |
|---|---|---|
| [ ] Not started | Niko | Raster/photo codec and audio clips (royalty-free, patent-unencumbered only). |
| [ ] Not started | Niko | Two-way replies and forms (net check-ins, ICS-style forms, QSL confirm). |
| [ ] Not started | Niko | Links and pages: object IDs, cross-references, caching and updates, URI scheme. |
| [ ] Not started | Niko | Container identity: magic bytes, version field, MIME type, file extension. |
| [ ] Not started | Niko | Integrity: checksums plus a reserved signature block (no signing pre-alpha; no encryption, per Part 97). |
| [ ] Not started | Niko | SCRIBE↔QUILL binding: object identity, fragmentation, versioning, retries, caching across stations (M2's session binding is pre-agreed, not specced). |
| [ ] Not started | Niko | Partial reception: progressive render, important content first, graceful degradation on missing fragments. |
| [ ] Not started | Niko | Forward compatibility: every op skippable by length; version and capability rules; vectors where V1 decoders skip unknown future ops. |
| [ ] Not started | Niko | Experimental range: reserved private/experimental opcode and id range, plus a registry file for official allocations. |
| [ ] Not started | Niko | Editability round-trip: a human-readable project/source format that keeps full editable structure (named objects, chart data, LaTeX, diagram text, keyframes) and compiles to wire; received wire decompiles to editable source with ops keeping their meaning (no flattening). Define source-only vs transmitted. |
| [ ] Not started | Niko | Security and privacy: no executable or scripted content, ever; links never auto-fetch; Builder defaults to coarse location (ADR 0015). |
| [ ] Not started | Niko | Text: encoding, Unicode NFC, bidi/RTL and complex scripts (support or explicitly out of scope), font coverage, compression and dictionaries, time epoch and zones. |
| [ ] Not started | Niko | Decoder limits and device profiles: max object size, memory, render time for e-ink, phone, Pi-class; malformed and truncated input behavior. |
| [ ] Not started | Niko | Ecosystem: QSL/log fields map cleanly to ADIF; gateways (Winlink/APRS/JS8) noted as future. |
| [ ] Not started | Niko | Delta updates: send only what changed against a previously received object (by object ID + content hash), e.g. hourly wx maps, net status boards. Define base-object reference, patch ops, and behavior when the base is missing. |
| [ ] Not started | Niko | Frozen built-in tables: every built-in table (emoji shortcuts, textures, units, symbol and sticker libraries, Hershey fonts, math metrics, layout constants) is part of V1. Each must be immutable per version or content-hashed, so an old message renders the same forever. |
| [ ] Not started | Niko | Origin metadata: optional header for author callsign, creation time, object version, and hop/TTL for store-and-forward dedup (0 B when absent). |
| [ ] Not started | Niko | Transport independence: SCRIBE must run over any byte transport (QUILL, VARA, AX.25 packet, JS8, LoRa, satellite). Define a minimal transport binding (framing, max fragment size, object ID, ack hooks) so SCRIBE is usable before QUILL ships. |
| [ ] Not started | Niko | Measurable targets: write down what "done right" means before freeze: bytes per reference template, decode and render time per device profile, QUILL decode threshold (dB SNR in 2500 Hz) and throughput per profile versus FT8/JS8 baselines. |

Resolve the old SMPL/architectural-freeze sequencing against the new V1 alpha lock in this audit. Until then, neither the former roadmap nor an experimental op is evidence of a frozen format.

## Phase 2: Decisions and normative specs

| Status | Owner | Item |
|---|---|---|
| [ ] Not started | Maintainer | Rule on the audit before ADR work. |
| [ ] Not started | Engineering | Short ADRs for each gap Matthew approves. |
| [ ] Not started | Engineering | Consolidate into normative SPEC_V1.md and QUILL_SPEC_V1.md: every byte layout, default, error rule, reserved range. Vectors are the test suite; the spec wins disagreements. |
| [ ] Not started | Niko | Review both normative specs against the decisions and vectors; the specs win disagreements. |

## Phase 3: Efficiency pass

| Status | Owner | Item |
|---|---|---|
| [ ] Not started | Engineering | Corpus of fictional-data cards: QSL, net/ICS forms, wx and station plots, maps, schematics, charts, math, diagrams, text bulletins. |
| [ ] Not started | Engineering | Measure op, slot and value frequencies. |
| [ ] Not started | Engineering | Format-level tuning (locks V1): shortest codes for the most common ops; defaults equal to the most common values (0 B unused); check varint, delta and quantization widths; evaluate a static text dictionary (ham terms, callsign patterns, common words) and optional whole-stream entropy coding (e.g. range coder) as a flagged container option. Each change gets an ADR with before/after bytes, a green budget gate, and Matthew's approval. |
| [ ] Not started | Engineering | Encoder-level (non-locking): Builder optimizer for op merging, symbol reuse and default elision. Report its gains separately. |
| [ ] Not started | Engineering | Report corpus bytes before/after, savings per category, and rejections with reasons. |
| [ ] Not started | Maintainer | Approve each proposed wire-level efficiency change before it locks V1. |

## Phase 4: Quality gate

| Status | Owner | Item |
|---|---|---|
| [ ] Not started | Niko | Clean-room decoder built from the spec alone decodes every vector byte-for-byte. |
| [ ] Not started | Engineering | Python, Rust and WASM byte-identical, plus round-trip property tests. |
| [ ] Not started | Engineering | Fuzz all decoders: no crashes, hangs or unbounded memory; defined errors. |
| [ ] Not started | Engineering | Golden-image render tests per op (desktop, Android, web). |
| [ ] Not started | Engineering | Budget gate green. |
| [ ] Not started | Engineering | Synthetic V2 streams skipped cleanly by V1 decoders. |
| [ ] Not started | Engineering | Partial-reception tests (dropped and reordered fragments render as defined). |
| [ ] Not started | Engineering | Device-profile tests against the limits. |
| [ ] Not started | Engineering | Fallback: every object yields a plain-text summary (from ALT) and renders to PNG/SVG. |
| [ ] Not started | Engineering | Source↔wire round-trip tests (no flattening). |
| [ ] Not started | Niko | QUILL: channel-sim FER regression vs baselines, real-time timing tests, transmitter safety (max TX per slot, duty-cycle limits, fail-safe PTT release on crash or timeout), conducted bench qualification once the alpha modem is ready, pending separate authorization. |

## Phase 5: Internal alpha freeze

| Status | Owner | Item |
|---|---|---|
| [ ] Not started | Niko | Prepare the Part 97 memo: verify public documentation, prohibited obscuring of meaning and music restrictions, band-specific data bandwidth, identification and automatic-control requirements against current rules. Note IARU band plans and differences outside the US. |
| [ ] Not started | Niko | Licensing: spec license (suggest CC BY 4.0), confirm the code license and asset compatibility (Noto OFL, Hershey, Apache-2.0 stickers); check SCRIBE/QUILL for name collisions in existing ham software. |
| [ ] Not started | Niko | Reproducible builds and an SBOM (no signing until Matthew approves). |
| [ ] Not started | Niko | FROZEN.md: what V1 locks vs what stays renderer-only, every gate item passed and linked. Link every gate before asking the maintainer to sign off. |
| [ ] Not started | Maintainer | Approve `FROZEN.md` and authorize a tag separately. No public release is implied. |

## QUILL track

| Status | Owner | Item |
|---|---|---|
| [x] Done | Niko | [#4](https://github.com/mattdrum/Scribe/pull/4) contains simulation-only M1/M2. Its channel models do not demonstrate high-latitude flutter performance or real-time operation. |
| [ ] Not started | Niko | After PR #4 merges and the maintainer approves: M3 real-time alpha modem per ALPHA_MODEM.md (real-time 9-lane soundcard RX/TX, Hamlib CAT, PTT via CAT/VOX/serial, diagnostics, conducted bench mode). |
| [ ] Not started | Niko | Before coding, write REUSE.md: ft8_lib (MIT) for timing and sync, codec2/FreeDV (LGPL) for real-time streaming, Hamlib (LGPL) for CAT/PTT, PortAudio/sounddevice for audio. WSJT-X, JS8Call and fldigi (GPL) are design reference only, no copied code. Verify licenses and obtain maintainer approval for each dependency. |
| [ ] Not started | Niko | Reservation-map fallback (soft-state expiry plus beacon map refresh). Document high-latitude flutter as a known limit. |
| [ ] Not started | Niko | QUILL frame formats, echo, beacon, lane plan and profile signaling freeze with V1. |
| [ ] Not started | Niko | Time sync: document the clock accuracy QUILL needs and how stations sync without internet (GPS, or time discipline from the net beacon). Define tolerance and what happens when out of sync. |
| [ ] Not started | Niko | Listen before talk: channel-busy detection before any TX, including thresholds and backoff; verify which regulatory conditions apply in the Part 97 memo. |
| [ ] Not started | Niko | Conformance audio: publish reference WAV vectors (per profile, clean and impaired) so other implementers can test interop. |

## Project process and public docs

| Status | Owner | Item |
|---|---|---|
| [ ] In progress | Niko | Track one owner per item here. Update the roadmap at checkpoints; mirror to milestones only after maintainer approval. |
| [ ] Not started | Niko | Draft CONTRIBUTING.md (ADR, vectors and registry), SECURITY.md (private decoder vulnerability reporting), and issue/PR templates. |
| [ ] Not started | Engineering | Prioritize EmComm (ARES/RACES): ICS-213 and ICS-205 style reference templates and corpus cases. |
| [ ] Not started | Niko | Separate docs draft: concise README explaining SCRIBE and QUILL, one measured showcase (bytes and modeled airtime), status, quick start and links. |
| [ ] Not started | Niko | Restructure wiki: Getting started, Concepts, Format reference (ADR index until normative spec), QUILL, Editor, Contributing and FAQ. Reconcile terminology, links and duplicate pages. |
| [ ] Not started | Niko | Give the maintainer the old-to-new and deleted page map; publish only fictional examples. |

## Editor and public release (after alpha)

| Status | Owner | Item |
|---|---|---|
| [ ] Not started | Engineering | docs/EDITOR_DESIGN.md (Matthew reviews before implementation): template-first forms; three synced views (canvas, properties, source text); schema-driven inspectors generated from op specs so new encodings get an editor almost free; one searchable insert palette with live previews and byte cost; sub-editors for charts, math, diagrams, animation/tone timeline, symbol libraries; live byte and air-time meter with savings suggestions; receiver previews (mono, e-ink, high contrast, colorblind, partial reception); undo/redo, layers, snapping. |
| [ ] Not started | Engineering | AGENTS.md plus a source-format JSON schema so agents generate source that humans then tweak. |
| [ ] Not started | Engineering | Usability tests with real hams (e.g. new user makes a QSL card in under 2 minutes). |
| [ ] Not started | Engineering | Public release also needs: a showcase gallery, a no-install browser demo, short demo videos, a public alpha group of hams (collect design misses, not just bugs), and a V2 change-proposal process. |
| [ ] Not started | Maintainer | Review the editor design before implementation and approve the public release separately. |

This draft proposes process and ownership; it changes no bytes, test vectors, firmware or transmission behavior.
