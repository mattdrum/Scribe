# ADIF -> QSO report checkpoint (feature/adif-qso-generator)

- [x] 1. ADIF parser (`scribe/scribe/adif.py`) + synthetic log `scribe/tests/data/adif_synthetic_pota.adi` (36 QSOs, 5 bands, W1AW at XX-0001, FN31pr)
- [x] 2. Card generator + CLI `scribe adif2qso`; sample `samples/adif-qso-report/` (2,951 B file form vs 227,595 B PNG)
- [x] 3. Unit tests (8 new; 1,389 Python tests pass; 1,281/1,281 budgets) + 1,281 budget check
- [x] 4. Editor template: "QSO report" added to app/web/examples catalog (Gallery templates, category QSL and templates). No File menu on main (only on unmerged #158), so no Import ADIF entry.

Labels: LBOX not on main -> plain MTEXT labels by default; `--labels box` draws pills with ordinary ops.

# LBOX implementation checkpoint (branch feature/label-box-0.2)

Numbering: XOP ext 70 (alpha carrier), native 0xD1 (0.2 skippable block; alpha 0xD1 is IMAGE, so only
recorded, not emitted), advisory bit 2^20. No clash with FLAG (0xD0 / XOP 71 / 2^22) or TUNE (0x95/0x96).

- [x] (1) encoder: scribe/scribe/lbox.py (payload encode/decode), Builder.lbox(), format.py constants
- [x] (2) Python decoder and renderer: XOP 70 hook, modal + one-shot groups (canvas TEXT/FIELD), MTEXT, MWPT, GEOMARK labels, anchors, nosym, ink. Open: shape-0 halo, icon in ink paint (drawn with symbol's own paint), tail base not cut from outline.
- [x] (3) vectors: lbox_pill, lbox_callout, lbox_malformed in spec/vectors
- [x] (4) Rust core decoder/renderer (app/core/src/lbox.rs) + browser WASM rebuilt; Python tests in scribe/tests/test_lbox.py
- [x] (5) editor Label Box tool (shape select, Auto ink)
- [x] (6) release-notes line + registry rows (ext 70, bit 2^20)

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
- [done] ADR revised (§5a)
- [done] One contact sheet: docs/adr/img/outline-fonts-contact-sheet.png
- [done] Budgets 1281/1281 green; 24 outline tests pass
- [done] Pushed normally; PR #161 draft, not merged

## Session 2 (PM decisions + "No optional packs. Include it all.")
- [done] Loader: optional-pack install switch and "pack not installed" notice removed; all 48 families bundled. Hershey fallback kept for unknown ids, pin failure, missing file, Lite.
- [done] RFN rename: 10 families renamed "SCRIBE <Name>" in name tables (tools/rename_rfn_subsets.py), catalog display_name, licence notes. Ids unchanged; pins updated.
- [done] Catalog: all families bundled, display names, missing_glyphs per family.
- [done] Editor picker and contact sheet use display names, no pack tags.
- [done] ADR 0017 renumbered on branch docs/adr0017-library-renumber (9862082d); FLAG ADR note fixed.
- [done] ADR §5a (bundled, 4.3 MiB total), release notes, licences page.
- [done] 25 tests pass; budgets 1281/1281; pushed. CI: see report.
- [done] (session 3) CI: pages smoke failed because web/build.mjs did not ship web/outline-fonts.js -> fixed in cab45828. tests: appendix-libraries.md drift (library 11 row missing) -> regenerated, library 11 range set to 20-211. Hash still covers original five (follow-up in ADR §14.10).
- [open] tools/build_outline_font_packs.py still writes the old 'packs' catalog shape; a rebuild must be followed by tools/update_outline_catalog.py (the ADR rebuild line already says so).

## Session 4 (RFN check)
- [done] Source Sans 3 / Source Code Pro (OFL RFN 'Source') renamed to SCRIBE Sans / SCRIBE Code: name tables, catalog display_name, licence notes, ADR, release notes, editor table, contact sheet. Ids unchanged; pins updated (132/132 match). Tool: tools/rename_source_subsets.py.
- [open] The other 8 RFN families still ship as 'SCRIBE <Name>', which contains their RFN. Needs new names from Matthew.
- [done] Draft PR #169 for docs/adr0017-library-renumber, base docs/adr0017-parametric (ADR 0017 branch; not main, since ADR 0017 is not on main).
- [done] Budgets 1281/1281, 25 outline tests, appendix check ok.

## Session 5 (Matthew's naming call)
- [done] Other 8 RFN families renamed: Lora -> SCRIBE Serif, Merriweather -> SCRIBE Book, Comfortaa -> SCRIBE Round, Lobster -> SCRIBE Script, Dancing Script -> SCRIBE Hand, Allerta Stencil -> SCRIBE Stencil, Press Start 2P -> SCRIBE Pixel, Orbitron -> SCRIBE Tech. No clashes with catalog names. Ids unchanged; 132/132 pins match. Name tables, catalog, editor picker, contact sheet, ADR RFN table, release notes, licences page. Licence notes and ADR keep original name + credit ('based on ...').
- [done] Appendix library 11 hash fb65f0a8 -> 57bab599 (Dancing Script is in the core hash).
- [done] Budgets 1281/1281, 25 outline tests, appendix check ok.
