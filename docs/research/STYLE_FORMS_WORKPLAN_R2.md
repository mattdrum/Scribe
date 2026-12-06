# Style library and forms r2 (instruction for Niko)

Paste everything below this line to Niko. It **supersedes** "Style library r1" (sent 2026-12-05 07:07) and the "Art regions" delta (07:10), both folded in; §7 maps every item to its WP. Original text: `/workspace/briefs/sent/style_library_r1_and_art_delta.md`. Written 2026-12-05 (America/New_York). Repo: `mattdrum/Scribe`. `origin/main` was `2351da8` when this was written (docs-only merges #73/#74 after f16456f); re-check before you start.

---

## 1. Mission

Build the SCRIBE style library and forms support in **seven ordered work packages (WP0–WP6)**. Each WP is **one separate draft PR** containing: (a) ADR text where it touches the wire or a registry, (b) conformance vectors and tests, (c) one line in `RELEASE_NOTES_DRAFT.md`. Styles and themes ship in every app and are **frozen forever once assigned, so curation comes before ids**. Matthew has approved the direction; he has **not** approved any slot id, template id, style id or wire byte. Ids are assigned only after he approves the WP1 addendum (§4, WP1).

Inputs (research, ratified): `QSL_STYLE_CATALOG_V1.md` (130 styles: 52 existing, 78 new; gaps G1–G23) and `TEMPLATE_CATALOG_V1.md` (137 templates: 79 existing, 58 new; 112 styles: 46 existing, 66 new; 70 forms; gaps G24–G51, G45 withdrawn). Commit both unchanged to **`docs/research/QSL_STYLE_CATALOG_V1.md`** and **`docs/research/TEMPLATE_CATALOG_V1.md`** in the WP1 PR (docs only). Each begins with a "Ratification (2026-12-05)" box; where a table disagrees with the box, **the box wins**.

## 2. Guardrails (apply to every WP)

1. **Draft PRs only.** No merge, no tag, no release, no force-push, no history rewrite, no closing of other people's PRs. **Forward-only**: new branches off current `main`; port code with new commits; never rebase or amend a pushed branch.
2. **No wire change outside an ADR.** Any new byte, type, slot, header key, relation or opcode needs ADR text first, with vectors, in the same PR or an earlier one. Do not "just add" a slot.
3. **No id before approval.** Slot, type, template, style and form ids in the catalogs are provisional. Until Matthew approves the WP1 addendum on its PR (including the **provisional slot layout** in WP1: 199 `drill`, 200–222 QSL, 223–230 `art1`–`art8`, 231–271 template/forms), code may use them only behind a clearly named provisional table that CI marks `provisional` and that cannot reach a release build.
4. **No TX.** Nothing in these WPs transmits. No SSTV audio, no modem work (parked as a later non-core idea). Forms and styles produce files, images, PDFs and text only.
5. **Fictional sample data only**: invented calls (`N0CALL`, `K4XYZ`), invented places ("Riverbend", "Shelter 2"). **Never** the owner's callsign, home town or grid, or any real person's name, address or grid in samples, goldens, previews, tests or docs. Run `tools/check_preview_privacy.py` (added by privacy PR #81, which supersedes #41) in every PR; if #81 hasn't merged yet, base on it or say so in the description.
6. **Budget gate must hold, CI green.** `tools/check_slot_budgets.py` (per-template alpha payload budgets, `spec/library/alpha-slot-budgets.json`, parity cases) must pass with **no regression**. Matthew's figure of **1,281** is the number of **budget cases the repo's check reports**; run it at the start of WP0, **record the real count** and the result in every PR description (before/after), and fail loudly if the count shrinks or a budget is exceeded. A saving elsewhere never offsets an overrun (ADR 0013 "Hard byte budget").
7. **#67 receive limits apply** (single fuel ledger, checked arithmetic, ADR 0009/0042/0045/0046, `#![deny(clippy::arithmetic_side_effects, indexing_slicing)]` in the Rust core, text caps, bounded table work). Every new decode, render, hash, layout or form path is charged to the ledger and has a hostile-input vector (oversize, deep nesting, overflow, unknown id, unknown algorithm, truncated).
8. **Credits only on About.** No author or owner credit lines in README, samples, docs, ADRs, release notes or card art.
9. **Recent decisions in force:** #64 items **A2a** (text charset: ASCII plus `°` `±` `µ` `Ω` `Δ`), **A2b**, and **ADR 0047** (default stroke width) are approved. ADR 0047 changes the default stroke width and would change 117 of 169 shipped previews, so: find out whether style/object hashes or previews depend on it; if they do, **do not freeze style hashes (WP3) before 0047 is implemented**, and say so in the WP3 description. Form labels with units use only the A2a charset.
10. **Stop points** (post the PR link and wait for Matthew's written approval on the PR): **S1** after WP1; **S2** after WP2 (its wire items); **S3** after the WP3 curation gallery (before ids/hashes are frozen). Work that does not depend on the pending approval may continue.
11. Do not stack on the tangled forms line (#71, #72, #76, `fix/form-review-recovery`, `review/forms-only-72-9278585`). Branch from `main`. If your editor work overlaps them, cross-reference in the description and ask; do not merge or absorb them.

## 3. PR conventions

- Branch `wp/r2-<n>-<slug>`; title `[draft] r2 WP<n>: <summary>`; base `main`. A dependent WP may be stacked on the previous WP branch **only** when it needs its code; say "stacked on #N" at the top of the description (an earlier stack, #49–#57, became unmergeable when its root was closed: avoid deep stacks; at most one level).
- Description template: **Purpose**; **Files**; **ADR sections**; **Vectors added/changed** (names); **Budget gate** (`N cases before / after`, result); **#67 audit table** (new input path → limit → ledger charge → hostile vector); **Fictional-data grep result**; **Provisional ids used** (if any); **Open questions for Matthew**.
- `RELEASE_NOTES_DRAFT.md`: add exactly one line per PR under the existing section style, e.g. `- Style library: <what changed> (draft, WP<n>).`
- Conformance vectors go in `conformance/` and `spec/library/` in the repo's existing layout, with a `--check` that fails on renumbering, removal, or a changed hash without a version bump (`library_manifest_append_only`).
- Report to the parent after each PR: PR number and link, files changed, gate result, open questions.

## 4. Work packages

Order: **WP0 → WP1 → (S1) → WP2 and the WP3 generator code in parallel → (S2, S3) → WP3 freeze → WP4 → WP5**; **WP6** can start at any time with its reproduction test, but its wire part waits for the ADR.

### WP0. Refresh #44 and #45 forward-only onto current main; re-audit under #67

Why: the style-library implementation (`style_library.py`, `style_program.py`, `library-v1.sbtl`, alias/fallback vectors) exists **only** in unmerged #44 (4 commits, 37 files, ~90 behind) and #45 (QUILL QSL cards, stacked on #44, changes `tplref` order). Both predate #67.

Do:
1. New branch from `main`; port #44's work as new commits (**WP0a**), then #45's (**WP0b**, stacked on WP0a). Leave #44/#45 open and untouched; mention them in the descriptions.
2. Known conflicts: `decode.rs`, `starter.rs`, `view.rs`, `app.js`, `scribe_core.wasm`, `tplref.py`. **Rebuild** the WASM; never hand-merge binaries. Keep alias/fallback semantics exactly as #44; **do not change the frozen alias table here** (the G23 fix is WP1).
3. Re-audit against #67 (guardrail 7). `style_program.py` runs layout programs: bound steps, nesting, memory and output, charge the ledger, add hostile vectors (oversize program, loop, unknown opcode, hash mismatch, unknown hash/signature algorithm id, alias cycle, missing fallback). Deliver the audit table in the description.
4. Re-run the budget gate; record case count and result. Re-run all conformance; add nothing to the wire.
5. Check the refreshed samples and goldens for personal data; use fictional data; keep `tools/check_preview_privacy.py` passing.
Acceptance: green CI, gate unchanged (count recorded), audit table complete, no wire change, #44/#45 behaviour reproduced by their original vectors.
Release note: `Style library: ported the ADR 0013 library implementation onto main under the #67 limits (draft, WP0).`

### WP1. ADR 0013 addendum (P0 gaps from both catalogs): STOP S1

One ADR PR (`docs/adr/0013-...` addendum; keep the file name convention, e.g. `0013a-template-registry-addendum.md`, and link it from `docs/adr/README.md`) plus `docs/research/` catalogs, **proposed** vectors marked `provisional`, no id assignment. It must define, with encodings, sizes and failure behaviour:

| item | source | content |
|---|---|---|
| G23 alias fix | QSL | correct §5.3 to §7.1 numbers (alias 11 → LOG 3; 12–13 → PORTABLE 3–4; 21–22 → QSL 11–12; 23–24 → QSL 9–10); test that every alias resolves to a style whose name matches the alias name. **Must land before the alias table freezes** |
| G1 address | QSL | slot `address` (and `email`), **by reference** (print from the receiver's copy of the sender's station card); on-air carriage is an **explicit opt-in** per card |
| G2 | QSL | **own type** for the SSTV report (type 60 `rsv`; the ratification calls it the "RST own type"); `rst` is unchanged; `rsv_s`, `rsv_r` slots |
| G3, G4, G5, G13 | QSL | `sstv_mode` enum; type 61 `calls` + `operators`; `ref_name`; QSL-route/`QSL_REQ`/`genref` enum appends (OQRS etc.) |
| G16 art regions (r1 delta **item 0**) | QSL + delta | ADR addendum "custom art regions" (draft, vectors, release-notes line). A style may declare **named art regions**: `hero`, `corner`, `sidebar`, `background`, `sticker`, plus `strip` and ×n instances (QSL G16); each declares **position, size, aspect, z-order and clip** (rect / rounded / circle / roundel) and is **bound to an image-type slot**. Reserve generic art slots **`art1`–`art8`** beyond logo (171) and photo (172) in the future-core range (provisional 223–230). **Empty behaviour per region:** `collapse` (layout reflows), `orn` (theme ornament fills it), or `editor-only placeholder`; **a received card never shows an empty placeholder** ("your art here"). **Vector fill** (library symbol, SYMDEF, hash) is **Core**; **raster is Standard**, and Core shows a placeholder plus ALT text. The template budget gate must still pass. **Generation (WP3) does not start until Matthew approves this addendum (S1)** |
| G49 | forms | dynamic region kinds `chart`, `map`, `badge` and their inputs (renderer-generated, no bytes on air) |
| G17 frames | QSL | frame registry (id → w×h; 1 = 320×240, 2 = 320×256, 3 = 640×496, 4 = label strip 640×160, as proposed) and a `frame` switch |
| G19 date | QSL | switch 12 value 4 = `DD Mon YYYY`, default for every QSL-set style; wire stays days-since-2020 |
| G41 types | forms | types **62 `flags`** and **63 `states`** (the last two reserved core ids; anything else goes to 64+ via wc 3) |
| G29 / D12 drill | forms | slot **199** `drill` (real / exercise / test) on all EmComm, FORM, WX, STATUS templates; renderer banner rule in every style; ack copies it; relays may not drop it |
| G40 slots | forms | **Provisional layout, for Matthew's WP1 approval:** 199 `drill`; 200–222 QSL; 223–230 `art1`–`art8`; **231–271** the 41 other new slots (`TEMPLATE_CATALOG_V1.md` §4.3). The two catalogs collided at 223 before this; the layout supersedes the "200–264" shorthand because the total needs 200–271 plus 199. Present it as a table (slot, key, type, size, owner template(s), cost) marked **provisional**; any change is his call |
| G32 carrier (D1) | forms | template **120** `form` + `form_id` is the generic carrier; **aliases only for 5** forms (ICS 202, ICS 213RR, HICS 213, ARC Daily Shelter, Damage Survey), proposed 150–154; no id `120+n`; third-party forms use namespaced ids **≥256** (D7) |
| G42 / D11 | forms | style-set rule fixes: STATION `station-compact`, SAT `sat-compact`, NET styles for templates 103, 104 and 106 (traffic-list, schedule-board; 106 points at existing NET 1/9) |
| G33, G35, G38, G39, G47 | forms | damage/structure enums; SKYWARN field appends (slots only; field list in WP2/WP4); netci `loc`/`tactical`; netci flag byte; `gen_exch` society bit |
| switches | both | key 13 `face` (QSL G18), key 14 `coords` (decimal / DM / DMS / MGRS / grid, display only) |
| P1/P2 gaps | both | list as **reserved, not allocated** unless a style shipped in WP3 needs them; ask Matthew per item. Deferred by default: G43 recurrence, G46 registry (see WP4), G37 picker metadata (WP2) |

Also include: the full table "gap → WP" (so nothing is lost), size/budget impact per new slot, and the statement that **no id is final until Matthew approves**.
Vectors: encode/decode and hostile cases for types 60–63, `drill`, `art*`, frame switch, date value 4, netci flag byte; alias-name test; `provisional` marker.
Acceptance: ADR renders, links resolve, vectors pass with ids in a provisional table, budget gate unchanged, no id used outside it.
**S1:** post the PR; wait for approval; only then replace the provisional table with final ids in a follow-up commit.
Release note: `ADR 0013 addendum (draft): P0 registry gaps, alias fix, new types and slots, drill marker, art regions (WP1).`

### WP2. Forms ADR (new ADR; take the next free number after 0047, check #46/#47/#64 first): STOP S2

Covers every form-wire and dictionary item. Each needs encoding, defaults and failure behaviour:

- **Layout descriptor (G24, D2):** `layout` per form in `forms-v1.json`: pages (size, orientation), blocks (field id, number, rectangle in 1/100 in), repeating regions (`max_rows`, `header_repeat`, continuation), page-count rule. **The descriptor is authoritative** for screen, print and tests; FEMA AcroForm fill is an **export only** (WP4).
- **Value types:** `checkbox` and `checks:<list>` (G25); `sign` = typed name + position + datetime (G26); `figure` (G36); typed table columns and pagination (G27).
- **Signatures and approval (D5, G26, G28):** a typed name is **the sender's statement only**. Approval is a **separate signed message** with REF relation `approve`; add `deliver` (NTS HXC/HXD); a REF selector kind `form-field` (form id + field id) so a reply can point at block 7. Viewer wording must not call typed text an approval. Edit ADR 0003 wire text only here, with vectors (an ack stays 12 B).
- **Drill/real marker (D4, G29):** forms in the 20 v1 set **require an explicit choice** before send; no default. Banner `EXERCISE – NOT REAL` in every style, including compact and thread.
- **Required/optional, validators, computed (D14, G30):** per field `required` (always / on-reply / if:<field>=<value>), `min/max`, `pattern`, `unit`, `computed` (`word_count`, `sum`, `row_count`, `now`). Block send on a required miss for the 20 v1 forms; warn for the rest.
- **PII (D10, G50):** per-field `pii` flag; composer warns before send ("amateur transmissions are public and cannot be encrypted"); patient/casualty/victim forms stay Tier C with a **no-names mode**; badge card carries no credential claim.
- **Dated label tables (D8, G34):** enum labels carry a `table_version` date; messages record the version; the preview shows the labels for that version (HX list revised 2025-11-16).
- **Units (D9, G44):** forms keep the **sender's units** (mph, inches); display conversion uses switch 11 only; conversion never rewrites stored values.
- **Edition (G31), carrier (D1), third-party namespace (D7):** `edition` after `form_id`; field ids append-only; unknown edition shows raw fields and a banner; unknown form id ≥256 shows the raw list and an install hint; never crashes.
- **Picker metadata (G37):** category, tier, tags, issuer, edition date (not on air).
Vectors: round-trip of each new value type; hostile (oversize table, bad checkbox index, truncated sign, unknown edition, unknown form id, unknown `table_version`); `approve`/`deliver` REF cases; golden bytes for the 20 forms land in WP4.
**S2:** wait for approval before implementing the wire items; the dictionary/validator code that adds no wire may proceed.
Release note: `Forms ADR (draft): layout descriptor, checkbox, signatures and approve, drill marker, validators, PII flag, dated labels, units (WP2).`

### WP3. Style generator, theme pool and curated library: STOP S3

Goal: a generator, not hand-drawing. Separate draft PR(s) after WP1 (and after #70, already merged).

1. **Generator** (`tools/` + tests). Layout archetypes: header/body/footer splits, hero call, hero map, photo region, ticket, badge, postcard, split, sidebar, banner, certificate, compact/kv, and **art-region archetypes** (hero art, corner art, side panel, full background, sticker spots), the latter as a **significant share of the QSL, PORTABLE, EVENT, STATION and CQ pools**. × block arrangements × orientation (**L, P, square**) × region switches. It emits candidate styles per ADR 0013 §7.1, **painting only with theme role slots** so every theme applies. The catalogs are the **checklist, not the pool**.
2. **Pool targets (candidates, before the gate):** QSL **300+**; PORTABLE **150+**; CQ, QSO, LOG, CONTEST, EVENT, STATION, SAT **50+ each**; NET, WX, STATUS, EMCOMM **20+ each**; **FORM: only `form-official` and `form-compact` come from the generator**. The other new FORM styles (`form-phone`, `form-thread`, `form-blank-print`, `form-summary-card`) are hand-specified from the layout descriptor (WP2/WP4), not pooled. **Themes:** implement the **18 proposed (15–32)** and generate **about 40 more candidates** (seasonal, regional, club, contest, high-contrast, e-ink, night-ops), plus `sstv-hicon` (≤4 flat colours) and the era themes `early-radio` and `mid-century` (QSL G21). Verify the theme ids the template catalog names (high-visibility, weather-alert) against the ADR's theme list.
3. **Automated quality gate**: every candidate × **every template in its set** × representative themes, with **min-length, typical and max-length field values**: no clipping or overlap, text inside bounds, **contrast minimum WCAG AA for text**, a compact/kv style present per set (ADR §7.1), **Python/WASM render parity**, **byte cost recorded**; failures are **rejected automatically**. Also: 29 px print safe margin, bureau layout (their call top-right, 45 px bottom clear), SSTV minimum text size and luma contrast, form-official geometry equals the descriptor, drill banner on every EmComm/FORM style, fictional data only. **Art regions:** test each region **empty** (the declared empty behaviour), **with a library symbol**, **with inline vector art**, and **with raster in Core vs Standard** (Core shows placeholder plus ALT).
4. **Coverage gate:** every catalog row keeps at least one surviving curated style. All **8 Tier C QSL styles are kept** (telegram-L, typewriter-L, logbook-L, label-strip, hamfest-badge-P, aero-L, bunker-L, castle-L); nothing is dropped without Matthew's word. **SSTV (ratified):** picture layouts only (frames 320×240 / 320×256 / 640×496); no audio, no modem, no TX.
5. **Curation gallery:** a **contact sheet (PNG)** and an **HTML page with filters by set, archetype, orientation and theme** of the passing candidates, with fictional data and the gate verdicts, as a PR artifact (not part of the library). **Report the gallery link and its SHA, then STOP (S3) for Matthew's picks.** Do **not** assign ids or freeze before he approves.
6. **After approval, freeze:** assign ids (**existing ids and the alias table never change; QSL ids append from 26**, new ids in each set append after the carried ones per QSL §4.2 and `TEMPLATE_CATALOG_V1.md` §4.2). Most used and most distinctive take **1–127 (1 B)**; the rest **128+**; Tier C and variants are what overflow. Each style and theme gets a **version and SHA-256 hash** (alg id 1); write **`spec/library/styles-v1.json` and `spec/library/themes-v1.json`**, the signed manifest (ADR 0013 §8) with `--check` for append-only, conformance vectors and the release-notes line. **Library-size check:** measure the bundled library, confirm it grows with **styles + themes, not their product**, and **report the number**. Do not freeze before the WP1 ids are approved and (guardrail 9) ADR 0047 is accounted for.
7. **26 legacy aliases** keep mapping **exactly as ADR 0013 §5.3 says, as corrected by the ratified G23 fix in WP1** (the only permitted change); a test checks all 26 resolve to the right (template, style) pair.
8. **Contest registry (D13, G46):** `contest_id → exchange kinds, serial rule, multipliers` as data; templates stay generic.
Acceptance: gate and coverage reports in the description; pool counts per set versus targets; manifest check green; budget gate unchanged (real count recorded); an unknown style id or hash falls back per ADR §5.2 and never crashes. **No wire change beyond ADR 0013 and its addenda.**
Release note: `Style library: generator, theme pool, quality gate and curated library with frozen ids, versions and hashes (draft, WP3).`

### WP4. The 20 v1 forms: descriptors, goldens, exports

Forms: the 10 in dictionary 4 (ICS 213, 214, 205, 205A, 206, 211, 309, 201, ARRL Radiogram, SKYWARN) **plus the 10 Tier A** (ICS 202, 203, 204, 213RR, 210, HICS 213, ARC Daily Shelter, Winlink-style Field Situation Report, Damage Survey, Hospital Status), field lists in `TEMPLATE_CATALOG_V1.md` §2.1–2.3. For each:
- layout descriptor (blocks, pages, repeating regions) measured from the official source; required map; validators; computed fields; PII flags; dated enum tables;
- **golden bytes** (encoded form body; ICS 213 filled ≈ 140 B and reply ≈ 66 B, radiogram ≈ 119 B, SKYWARN ≈ 79 B at f16456f; re-measure, do not hard-code), **rendered goldens** for form-official, form-compact, form-phone, form-thread and form-summary-card (fictional data), and a PDF golden;
- **aliases at 150–154** for the 5 chosen forms; the other 15 ride on template 120;
- **PDF export:** render from the descriptor (all 20). **FEMA AcroForm fill** as an export for forms FEMA publishes fillable (the ICS set; the radiogram, SKYWARN, HICS 213, ARC, FSR, Damage Survey, Hospital Status and ICS 309 have no FEMA PDF): **confirm FEMA's terms and the field names before bundling anything**; prefer fetching at export time or asking the user for the PDF over shipping it;
- **Winlink export is text and PDF only in v1 (D6):** "copy as Winlink text" matching the pack's text template (labels in order). **No XML, no import in v1.**
- third-party forms (the Winlink pack, 131 entries) are cited by field names only; copy no third-party layout.
Also in scope: SKYWARN field appends (G35), log export mapping spec for ADIF/Cabrillo (G48, spec only).
Acceptance: each form round-trips encode/decode; goldens stable; hostile vectors; PDF for ICS 213 is letter portrait with 10 blocks, ICS 205 landscape, ICS 211 17×11; budget gate unchanged.
Release note: `Forms: 20 v1 forms with layout descriptors, goldens, PDF export and Winlink-style text export (draft, WP4).`

### WP5. Forms composer in the editor (phone-first)

Implement the nine workflow steps of `TEMPLATE_CATALOG_V1.md` §3.1 and make **AT-F01…AT-F25** (§3.3) pass as automated tests (Playwright in `web/smoke/`; reuse the repo's harness): W1 pick (favourites, recent, categories, search), W2 fill (one widget per value type: text, date/time with now and UTC/local, freq with band check, enum, lat/lon with MGRS/grid shown, table grid, checkbox, sign, figure), W3 validate, W4 Real/Exercise/Test, W5 preview (official / compact / phone; page count, byte size, frames, airtime from the real encoder and the §33 formula `(frames×7+2)×0.18 s`), W6 save/send as file with autosave, W7 receive/view (unknown edition and unknown form id handled), W8 reply (REF to the original, approve as a separate signed message), W9 export (PDF, print, blank, Winlink text, CSV). **Phone-first**: 360 px layout, thumb reach, keyboard and screen-reader path (AT-F25). **Art picker (from the art-regions delta):** per art region of the chosen style, an editor control offering **library symbols**, **draw your own into the region** and **import an image**, with the **byte cost shown** and the Core/Standard consequence (raster needs Standard; Core shows placeholder plus ALT); empty-region behaviour previewed as the receiver will see it (never a placeholder on a received card). May be split into its own draft PR (WP5b) if large. Fictional data only. Build on `main`, not on #71/#72/#76 (guardrail 11). Report which AT tests pass, which are blocked by which WP, and any editor code that already existed.
Release note: `Editor: Forms composer, pick to export, phone-first, with acceptance tests AT-F01–F25 (draft, WP5).`

### WP6. Wind-rounding bug (64 vs 65 mph)

Bug (measured at f16456f): the `wind` slot stores whole knots, so **64 and 65 mph both become 56 kt**; a SKYWARN or WX report cannot round-trip. Steps: (1) failing test first (64 and 65 mph must stay distinct after encode/decode and display); (2) locate the loss (slot encoding vs UI input vs conversion); (3) fix with **no wire change** if possible: forms already keep mph (D9), so native templates must remember the sender's unit at input and never re-derive it; (4) if lossless native carriage needs a wire change (a `unit_sent` bit or a finer wind unit, QSL/forms G44), write that as ADR text (it belongs in WP1/WP2) and wait; do not change bytes outside it. Same check for precipitation inches vs mm. Budget gate unchanged.
Release note: `Fix: wind speeds entered in mph no longer collapse to the same knot value (draft, WP6).`

## 5. Gap → WP map

WP1: G1–G5, G13, G16, G17, G19, G23 (QSL), G29 (drill, slot 199), G32, G33, G38, G39, G40, G41, G42, G47, G49; WP2: G24–G28, G30, G31, G34, G36, G37, G44 (ADR), G50; WP3: G18, G20–G22 (QSL P1), D11 styles, D13/G46; WP4: G35, G48, G51 (text/PDF only), forms; WP5: editor workflow; WP6: G44 bug. QSL P1/P2 gaps G6–G12, G14, G15: slots listed as reserved in WP1; allocate only if a shipped style needs them. Deferred: G43.

## 6. Facts still marked "verify": source each before baking into code, goldens or ADR text

1. **NTS handling instructions** (revised 2025-11-16): full current HX table; whether a fifth precedence letter exists; ARL numbered-text list; the radiogram check-count rule.
2. **Contest exchanges:** ARRL DX roles (W/VE vs DX stations); every row of the registry against the current rules (WPX, IARU HF society, NAQP, CWT, Sweepstakes, WFD); Cabrillo spec (the page refuses curl; open it in a browser) and ADIF mapping.
3. **CoCoRaHS** field list; **NWS** reporting thresholds and the spotter-guide additions (tornado ground time/width/path, wall cloud, funnel).
4. **AMSAT** status categories and report fields.
5. **FEMA PDFs:** terms of use for bundling or filling; AcroForm field-name stability across editions; ICS **block counts and block rectangles** per form (re-measure from the PDFs; earlier block counts were not re-counted after the widget measurement).
6. **HICS** (CA EMSA) edition and terms; **Red Cross** form numbers (the "5266" number was not confirmed), 5739/6409 layouts and branding terms; **ARC/Winlink** templates are third-party (field names only).
7. **Winlink:** text-body format samples from real Winlink Express output; XML schema per form (needed only for post-v1 import); pack licence.
8. **Law/policy text:** 47 CFR §97.113 and §97.309 wording for the composer notice; PII guidance for patient and casualty forms (the no-names mode).
9. **MARS / ACP-125 / SHARES** layouts: no authoritative public source found; clean-room or drop.
10. **APRS101** field lengths (status ≤62, comment ≤43, message ≤67, id ≤5): re-read the PDF (403 to curl).
11. **QSL catalog items:** SSTV legibility numbers and the 16-line header on 320×256 frames; QRP/MARS rows; eQSL sizes (third-party summary); IARU R2/VERON card sizes; Japanese and EME pages were read as excerpts only.
12. **Repo facts:** the real **budget-case count** the check reports today (Matthew: 1,281) and which script defines it; `style_program.py` limits under #67; theme ids for high-visibility and weather-alert; ADR numbers free after 0047; whether ADR 0047 changes object hashes.

## 7. Where r1 and the Art regions delta went

Source text: `/workspace/briefs/sent/style_library_r1_and_art_delta.md`. Nothing is dropped; where r1 conflicts with a later ratification, the ratification wins and the line says so.

| r1 / delta item | now in |
|---|---|
| r1 1 generator from archetypes × arrangements × orientation (L, P, square) × region switches, theme role slots only | WP3 §1 |
| r1 2 pool targets (QSL 300+, PORTABLE 150+, others 50+ / 20+, FORM official + compact only); themes 15–32 plus ~40 candidates | WP3 §2 (FORM: the other new FORM styles are hand-specified, a ratified catalog addition) |
| r1 3 gate: min/typical/max values, no clipping or overlap, bounds, WCAG AA, compact/kv, Python/WASM parity, byte cost, auto-reject | WP3 §3 |
| r1 4 contact sheet PNG + HTML with filters; do not assign ids before approval; report link and SHA | WP3 §5, guardrail 10 (S3) |
| r1 5 ids 1–127 most used, 128+ rest; version + hash; `styles-v1.json`, `themes-v1.json`; vectors; release line; library-size check | WP3 §6 (existing ids and QSL append-from-26 rule take precedence) |
| r1 6 26 legacy aliases exact | WP3 §7 (only the ratified G23 correction, made in WP1) |
| r1 closing: fictional data, no wire change beyond ADR 0013, 1,281 budgets, CI green | guardrails 2, 5, 6 |
| delta item 0 art-regions ADR addendum (regions, slots, empty behaviours, Core vs Standard, budget gate, stop for approval) | WP1 row "G16 art regions"; S1 |
| delta → item 1 art-region archetypes in QSL, PORTABLE, EVENT, STATION, CQ pools | WP3 §1 |
| delta → item 3 test region empty / symbol / inline vector / raster Core vs Standard | WP3 §3 |
| delta → editor milestone art picker with byte cost | WP5 |

## 8. Final report from you (per PR and at the end)

For each WP: PR link; files changed; vectors added; gate case count before/after; #67 audit table; open questions; which `verify` items you sourced (with URLs) and which remain.

## 9. Matthew's Dec 5 additions (ratified direction; no numeric approval)

- Replace the retired default QSL sample call across sources, derived
  artifacts, conformance fixtures and expectations. K2XYZ is the explicitly
  reconfirmed exception for that existing family, not new fictional examples.
  Treat regenerated sample bytes/sizes, not a wire change, as a separate
  forward-only sample maintenance draft off main; retain all 1,281 budget cases.
- WP1: propose any, curated or fixed style palette policy in ADR 0013a
  with fallback, canonical hash inputs and vectors. Extend the one existing
  starter theme model (12 roles and append-only IDs). Styles own layout and
  artwork; existing themes retain fonts, frames, ornaments and treatment.
  A local dark/light variant changes role colors only. Propose future
  reservations by family and style set; do not assign IDs.
- WP3: include all QSL-R2-01 through QSL-R2-13 families from the supplemental
  catalog. Verify every candidate palette in dark and light; for each actual
  text/background pair require 4.5:1 and check essential nontext cues at
  3:1. Test artwork on its actual backing surface. Report failed pair and
  appearance, not just a single overall theme score.
- At each WP checkpoint commit 3–4 studies to `docs/review/`, rendered in
  both appearances with source `.sbrd`, file bytes, transport and airtime
  assumptions, contrast evidence, and catalog mapping. Do not present
  offline sample airtime as a qualified QUILL result.

## 10. S1 resubmission visual direction

Use the existing classic-l Parchment card as the benchmark, not a flat
style mock. Use curves, gradients, hatches and repeating patterns, stroke
caps/joins/dashes, layered texture and reusable SYMDEF/USE motifs while
keeping margins, one strong callsign line and clear QSO fields. Summit:
shaded layered ridges, snowcap and a reusable radio mast with concentric
arcs. Island: a palm, level horizon, reef line and waves (not peaks).
Vintage inherits starter parchment fibers, double frame and flourishes.
The PCB studies add trace-only and populated boards (angled traces,
mounting holes, vias/pads and silk; populated version adds SMD,
IC, crystal, connector and RF hardware). Both use the same starter
role map and board-themed colors. The catalog now tracks the PCB variants.
Every later family needs recognizability and composited contrast in both
appearances, plus full file and by-reference cost measured separately.
The S1 sheet uses existing drawing ops; full generator/pool/gallery remains WP3.

S1 polish is limited to **Summit, Island, Vintage, PCB Traces and PCB
Assembly**. Keep the Parchment control and native exploratory files for
comparison; all remaining families are stubs, not S1 implementation.
The four board treatments not shown on this sheet are role-map candidates,
not new authored card layouts. Stop for written S1 review before WP2.
