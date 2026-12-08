# Checkpoint — outline fonts expansion on PR #161

Branch `docs/adr-outline-fonts`. Do not merge, tag or force-push.

## Done before this checkpoint
- 222eff7d: normal merge of origin/main (local, not yet pushed at start of this session).
- Built 4 optional packs (43 new families, ids 40–211) beside the unchanged bundled core (5 families, ids 20–39): `scribe/fonts/outline-packs/`.
- `scribe/scribe/outline.py`: lazy per-face loading, optional packs, Lite profile = Hershey only, visible notices for missing pack / unknown id / Lite / pin mismatch.
- Tests: 24 passed in `scribe/tests/test_outline_fonts.py`.
- Editor picker grouped by style; licence page lists pack families.
- Catalogue sheet: `docs/adr/img/outline-fonts-catalogue.png`.

## Still to do
- Revise the ADR (families by style, id scheme, core + packs and sizes, fallback / Lite, pins and licences, numbering).
- [done] One contact sheet: docs/adr/img/outline-fonts-contact-sheet.png
- Budget check 1,281.
- Push normally.
