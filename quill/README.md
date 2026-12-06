# QUILL: Quiet Universal Instruction Link Layer (design and feasibility study)

QUILL carries opaque application bytes over HF or VHF. This branch studies two
equal-priority uses:

- **No net.** Discover listening stations, answer a heartbeat, exchange
  directed messages, optionally forward a stored message, or form a net.
  [No-net protocol and discovery results](NO_NET.md)
- **Scheduled net.** Join a controller-led round robin, send fragments in
  designated turns and recover missing fragments with selective ACKs.
  [Net protocol](research/NET_DESIGN.md) · [Traffic results](research/net/TRAFFIC.md)

The [alpha modem architecture and milestone plan](ALPHA_MODEM.md) defines the offline implementation path, integrated radio control and diagnostics, and the later conducted-only bench mode. The default two-lane HF profile includes the timing-qualified reservation echo.

The [M2 file modem](modem/M2.md) decodes nine HF lanes, exchanges heartbeats and carries bound objects up to 1,792 B with selective ACKs. The [echo comparison](research/net/ECHO_OPTIONS.md) records the approved 11 B encoding and its 256 ms timing gain.

The selected HF research candidate uses a 250-baud waveform and carries one
fragment per burst. The HF net reserves two of nine lanes by default, including the beacon lane, with a selectable three-lane option. VHF simplex uses 4 s join slots in an 18 s cycle. Modeled keyed durations are assumptions pending rig measurements. All measurements here are offline. The earlier feasibility
report describes the original single-codeword experiment.
[Normative receiver requirements](RECEIVER.md) · [Payload framing](PAYLOAD.md) · [HF fragment and flutter checkpoint](research/channel/FLUTTER.md)

| file | what |
|---|---|
| `REPORT.md` | the study: link budgets, candidate designs, simulated sensitivities, VHF/UHF variants, regulatory notes |
| `capacity.py` | constrained-capacity limits (Monte Carlo mutual information) -> `capacity.json` |
| `ldpc.py`, `sim.py` | LDPC codec and the message-error simulation -> `sim_results_*.json` |
| `sim_fast.py`, `refine.py`, `papr.py` | the fast level (QUILL-HF-F), crossing refinement and PAPR estimate |
| `hf_calc.py`, `vhf_calc.py` | tables and plots -> `hf_tables.md`, `fast_tables.md`, `vhf_tables.md`, `plot_*.png` |
| `real/` | sample-level fast-level PHY and receivers (Costas acquisition, Kalman/RTS tracking, GMSK BCJR), realism/drift/PA runs (`sim_real.py`, `acq_curve.py`, `pa_spectrum.py`, `run_jobs.py` + `jobs_*.txt`), results in `real/results/`, tables via `analyze_real.py` -> `real/results_tables.md` |

Re-run: `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`, then the commands in the first section of `REPORT.md` (the fast simulations take about 15 minutes on 8 cores).

The [locally controlled HF station draft](onair/ONAIR.md) documents operator actions, the public test technique, rig profiles, the software spectrum and the conducted bench.
