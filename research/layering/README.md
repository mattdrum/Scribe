# Phase 1c probes (offline)

Findings: [V1 layering validation](../../docs/V1_LAYERING_VALIDATION.md). This folder is lab-only. Its toy envelope, IDs and type vector are **not** normative SCRIBE code, format allocations, shared conformance vectors or transmitter instructions. All new sample content is fictional.

From repo root (Python 3.10+; no dependencies for the synthetic viewer/binary/OTA probes):

```sh
PYTHONDONTWRITEBYTECODE=1 python research/layering/core_probe.py
PYTHONDONTWRITEBYTECODE=1 python research/layering/corpus_probe.py
PYTHONDONTWRITEBYTECODE=1 python research/layering/ladder_probe.py /tmp/layer-ladder
PYTHONDONTWRITEBYTECODE=1 python research/layering/ota_probe.py
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s research/layering -p 'test_*.py'
PYTHONDONTWRITEBYTECODE=1 python research/layering/semantics.py /tmp/layer-semantics
```

The two output directories contain all **49 synthetic SVGs**. A small representative selection is checked in under `goldens/`. Use the ordinary project Python dependencies to exercise the existing slot budgets and valid fixtures: `python research/layering/budget_probe.py --repo .`. The budget command does not regenerate fixtures. The separate raster measurement uses Pillow and reports versioned timings in [RASTER.md](RASTER.md). No on-air or wired tests, hardware timing, production fuzzing, or full independent V1 byte decoder were run.
