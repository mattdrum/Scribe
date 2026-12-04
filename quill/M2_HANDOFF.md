# QUILL M2 · isolated implementation handoff

## Two tracks, one payload boundary

- **SCRIBE owns** the alpha, app/core, the file grammar and format spec, template libraries, release workflow, and the QSL card UI. The template library (#44) and its stacked QSL card work (#45) do not depend on landing the modem.
- **QUILL owns** the PCM/IQ modem, framing, radio timing, replay and net simulation. Use a dedicated checkout and a topic branch off `quill-realism`; only change `quill/`. The QUILL research PR (#4) remains draft. Do not push to another agent's branch, force-push, target `main`, merge, or tag.
- **Integration contract:** QUILL transports exact opaque bytes; it neither understands nor modifies SCRIBE grammar, templates, or hashes. Add cross-project fixtures by exporting an ordinary SCRIBE object into a versioned QUILL test fixture, not by importing SCRIBE internals. Any future shared adapter gets a separate review on both sides. First prove the byte path with deterministic synthetic payloads.

## Implement M2

Continue the selected 250-baud HF profile and [existing M1 WAV replay](modem/README.md), not the earlier fast-waveform research. Build a virtual, directed, two-station transfer across the nine-lane sample receiver using [the payload contract](PAYLOAD.md). Recover a deterministic 1,000-byte object across nine DATA bursts. Exercise injected loss, selective retransmission, reordered and duplicate fragments, exact-byte and CRC checks, and no duplicate delivery. Verify the long-call discovery and heartbeat deferral/rate-limit behavior specified for M2 in [the alpha plan](ALPHA_MODEM.md). Report unsupported portions explicitly; don't weaken or replace the existing M1 checks. No physical rig, live PTT or on-air testing.

## Before any push

Do this from the QUILL-only checkout. Use the latest published integration ref; if it has advanced past your HEAD, review and integrate it locally before proceeding. The second diff catches tracked/staged boundary violations; the Python gate also rejects nonignored untracked files outside the project.

```sh
git fetch origin
git merge-base --is-ancestor origin/quill-realism HEAD
git diff --exit-code --no-renames origin/quill-realism...HEAD -- . ':(exclude,top)quill/**'
git diff --exit-code --no-renames HEAD -- . ':(exclude,top)quill/**'
git ls-files --others --exclude-standard -z | python -c 'import sys; bad=[p for p in sys.stdin.buffer.read().split(b"\\0") if p and not p.startswith(b"quill/")]; [print(repr(p), file=sys.stderr) for p in bad]; sys.exit(bool(bad))'
python -m unittest -q quill.modem.test_m1
```

Run each check and stop on any nonzero result, then run the new M2 tests. Push only to your named topic ref. Report the exact GitHub SHA, tested command and output, and any remaining blockers. No change in an app file, shared workflow, format spec, or release branch is required to complete M2.
