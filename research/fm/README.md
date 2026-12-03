# SCRIBE-FM: VHF/UHF FM modem research and prototype (Dec 2, 2026)

Scratch workspace, not part of the repo. Nothing in `app/` was touched and no PRs were opened.

## Layout
- `proto/scribefm.py`: SCRIBE-FM v0, a clean-room Python OFDM modem. Use `modulate()`, `modulate_to_wav()` or `demodulate_wav()`.
- `proto/channel.py`: FM and acoustic channel simulator.
- `proto/run_tests.py`: SNR sweep. `proto/rg_compare.py` compares against real Rattlegram. `proto/airtime.py` builds the airtime table. `proto/plot.py` makes the plots.
- `rg-harness/rg.cpp`: CLI wrapper around Rattlegram's own `encoder.hh`/`decoder.hh`, compiled with `zig c++`.
- `aicodix-*/`: upstream clones (rattlegram, modem, code, disorders).
- `results/`: the plots, WAVs, JSON and tables.
- `repo/`: a fresh clone of mattdrum/Scribe at a62d5f0, used only for the sample files.

## How to re-run
    cd proto && ../venv/bin/python run_tests.py && ../venv/bin/python rg_compare.py && ../venv/bin/python plot.py

The results summary, licensing notes and integration plan are in the report sent to the parent agent.
