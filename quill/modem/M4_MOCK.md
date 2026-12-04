# M4 checkpoint: mock radio service and offline Bench

This is the first **offline** radio-service checkpoint, not the integrated
radio release. Only an in-memory mock is accepted. There are no sockets,
serial ports, GPIO, audio devices, real PTT or equipment in this test path.
All clocks, signals, command replies and switching times are simulated.

From a repository checkout with QUILL's requirements installed:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
d=$(mktemp -d)
python -m quill.modem bench-sim --ptt cat --trace "$d/pass.json"
python -m quill.modem audit-sim "$d/pass.json"
python -m quill.modem bench-sim --ptt serial --scenario late --trace "$d/late.json"
python -m quill.modem bench-sim --ptt vox --scenario release-failure --trace "$d/fault.json"
python -m unittest -v quill.modem.test_virtual_rig_m4
```

CLI exit 0 means virtual receive-ready; 1 means transmit suppressed without
key, serial assertion or audio; 2 means an injected backend fault requiring
explicit simulated recovery. Trace paths are exclusively created and never
overwrite an existing diagnostic. The audit confirms the accepted grant
summary and terminal events; it is not a physical timing certification.

## What was exercised

- A currently accepted M3 grant binds station, net, generation and cycle to
  one virtual transmit opportunity. A missed direct beacon cannot supply
  the corresponding reservation echo permission. A superseded authority,
  expired timing bound or consumed grant fails closed.
- Run the **actual generated QUILL reference echo waveform** behind all
  three simulated paths. The CAT mock observes `T 1`/`T 0` and expected
  `RPRT 0` responses; the serial path records RTS and the VOX path records
  only a mock audio authorization and memory event. At the compact
  +440 ms and legacy +184 ms boundaries the simulated radio clears by
  second 89; one millisecond later neither PTT nor audio occurs.
- Missing grant, guard overflow, stale timing and invalid/clipping samples
  are rejected before effect. A command with an unknown result consumes its
  grant. An audio error still attempts release. A failed or unverified
  release latches a fault, revokes authority and must pass an explicit
  idle probe before recovery. Recovery is disarmed; it does not resume TX.
- The JSON diagnostics preserve virtual ticks, scheduling and suppression
  reasons, backend events, release failures and the receive-ready or fault
  terminal state. Simulated events are explicitly marked `offline_mock`.

## Still to do before integrated alpha

The production adapters and desktop UI have not been enabled. Next qualify
scripted rigctld disconnect/reconnect behavior at the transport boundary,
tie the same service into the long-session capture path, add the live
diagnostics/Bench display, and then review before any actual conducted
qualification. This implementation does not authorize a wired or RF test.
