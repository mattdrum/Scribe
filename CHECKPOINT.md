# ADIF -> QSO report checkpoint (feature/adif-qso-generator)

- [x] 1. ADIF parser (`scribe/scribe/adif.py`) + synthetic log `scribe/tests/data/adif_synthetic_pota.adi` (36 QSOs, 5 bands, W1AW at XX-0001, FN31pr)
- [x] 2. Card generator + CLI `scribe adif2qso`; sample `samples/adif-qso-report/` (2,951 B file form vs 227,595 B PNG)
- [x] 3. Unit tests (8 new; 1,389 Python tests pass; 1,281/1,281 budgets) + 1,281 budget check
- [x] 4. Editor template: "QSO report" added to app/web/examples catalog (Gallery templates, category QSL and templates). No File menu on main (only on unmerged #158), so no Import ADIF entry.

Labels: LBOX not on main -> plain MTEXT labels by default; `--labels box` draws pills with ordinary ops.
