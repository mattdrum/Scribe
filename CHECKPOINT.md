# ADIF -> QSO report checkpoint (feature/adif-qso-generator)

- [x] 1. ADIF parser (`scribe/scribe/adif.py`) + synthetic log `scribe/tests/data/adif_synthetic_pota.adi` (36 QSOs, 5 bands, W1AW at XX-0001, FN31pr)
- [x] 2. Card generator + CLI `scribe adif2qso`; sample `samples/adif-qso-report/` (3,016 B file form vs 197,453 B PNG)
- [x] 3. Unit tests (8 new; 1,389 Python tests pass; 1,281/1,281 budgets) + 1,281 budget check
- [ ] 4. Editor template / Import ADIF (only if simple; File menu only exists on unmerged #158)

Labels: LBOX not on main -> plain MTEXT labels by default; `--labels box` draws pills with ordinary ops.
