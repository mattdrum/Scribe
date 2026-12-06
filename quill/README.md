# QUILL

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/quill-icon/icon-192.png" alt="QUILL logo" width="80" height="80">

[Download the QUILL logo source](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/quill-icon/quill-icon.sbrd).

**Weak-signal modem and net control.** QUILL carries opaque application bytes. It is the waveform, modem, and traffic controller; SCRIBE is one document format it can carry.

| Start here | What it covers |
|---|---|
| [Project guide](../docs/wiki/QUILL.md) | Scope, evidence, and known limits |
| [File modem](modem/README.md) and [M2 evidence](modem/M2.md) | Offline I/Q WAV replay, acquisition, multi-lane reception, fragmentation, and selective ACKs |
| [No-net design](NO_NET.md) and [net research](research/NET_DESIGN.md) | Directed operation and scheduled operation |
| [Payload](PAYLOAD.md) and [receiver requirements](RECEIVER.md) | Link framing and receiver behavior |
| [Alpha modem plan](ALPHA_MODEM.md) and [V1 structural review](https://github.com/mattdrum/Scribe/pull/64) | Planned milestones and draft decisions |

**Research status:** Published results here are from simulation and offline file replay. Hardware timing, continuous real-time reception, and profile qualification are not established by those results. Candidate echo and lane plans in research notes are not final V1 allocations; the spec review tracks what is provisional. The SCRIBE FM/Rattlegram path is separate. No on-air workflow is documented here.

## Historical simulation and research index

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
