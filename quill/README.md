# QUILL: Quiet Universal Instruction Link Layer (design and feasibility study)

QUILL is the companion transmission mode for SCRIBE: a message of 48 B to about 1 KB goes out as **one LDPC codeword** with a full-block interleaver,
so a receiver gets the whole message or nothing, at very low SNR (HF, QUILL-HF) or on VHF/UHF (QUILL-V). SCRIBE does not depend on it, and any other
transport (VARA, AX.25, a QR code, ...) carries SCRIBE equally well.

**Status: design and feasibility only; paused (2026-12-02) while SCRIBE is finished, see the status note in `REPORT.md`.** Everything here is a calculation or a simulation (genie sync for HF, design targets for VHF). Nothing has been built
into a working modem or tested on the air. Read [`REPORT.md`](REPORT.md) first; its figures and tables come from the scripts in this directory.

| file | what |
|---|---|
| `REPORT.md` | the study: link budgets, candidate designs, simulated sensitivities, VHF/UHF variants, regulatory notes |
| `capacity.py` | constrained-capacity limits (Monte Carlo mutual information) -> `capacity.json` |
| `ldpc.py`, `sim.py` | LDPC codec and the message-error simulation -> `sim_results_*.json` |
| `sim_fast.py`, `refine.py`, `papr.py` | the fast level (QUILL-HF-F), crossing refinement and PAPR estimate |
| `hf_calc.py`, `vhf_calc.py` | tables and plots -> `hf_tables.md`, `fast_tables.md`, `vhf_tables.md`, `plot_*.png` |
| `real/` | sample-level fast-level PHY and receivers (Costas acquisition, Kalman/RTS tracking, GMSK BCJR), realism/drift/PA runs (`sim_real.py`, `acq_curve.py`, `pa_spectrum.py`, `run_jobs.py` + `jobs_*.txt`), results in `real/results/`, tables via `analyze_real.py` -> `real/results_tables.md` |

Re-run: `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`, then the commands in the first section of `REPORT.md` (the fast simulations take about 15 minutes on 8 cores).
