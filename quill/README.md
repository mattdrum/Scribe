# QUILL: Quiet Universal Instruction Link Layer (design and feasibility study)

QUILL is the companion transmission mode for SCRIBE: a message of 48 B to about 1 KB goes out as **one LDPC codeword** with a full-block interleaver,
so a receiver gets the whole message or nothing, at very low SNR (HF, QUILL-HF) or on VHF/UHF (QUILL-V). SCRIBE does not depend on it, and any other
transport (VARA, AX.25, a QR code, ...) carries SCRIBE equally well.

**Waveform status: design and feasibility only.** The PHY studies below are calculations and simulations (genie sync for HF, design targets for VHF). Nothing has been built
into a working modem or tested on the air. Read [`REPORT.md`](REPORT.md) first; its figures and tables come from the scripts in this directory.

| file | what |
|---|---|
| `REPORT.md` | the study: link budgets, candidate designs, simulated sensitivities, VHF/UHF variants, regulatory notes |
| `capacity.py` | constrained-capacity limits (Monte Carlo mutual information) -> `capacity.json` |
| `ldpc.py`, `sim.py` | LDPC codec and the message-error simulation -> `sim_results_*.json` |
| `sim_fast.py`, `refine.py`, `papr.py` | the fast level (QUILL-HF-F), crossing refinement and PAPR estimate |
| `hf_calc.py`, `vhf_calc.py` | tables and plots -> `hf_tables.md`, `fast_tables.md`, `vhf_tables.md`, `plot_*.png` |
| `real/` | a more realistic PHY/receiver simulation (sync, pilots) and its results |

Re-run: `python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt`, then the commands in the first section of `REPORT.md` (the fast simulations take about 15 minutes on 8 cores).

## Information gateway

QUILL handles addressed delivery and automatic reply policy for SCRIBE public-information requests. The document-level gateway runs locally or through a link adapter. The adapter supplies complete received bytes and a sender callsign, and accepts a reply for a destination callsign. See the [operating guide and local example](../docs/wiki/Information-Requests.md#quill-gateway).
