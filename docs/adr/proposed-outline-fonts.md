# Proposed ADR — Outline fonts: pinned receiver-side families selected by FONT id

**Status:** proposed for Matthew's decision. **Revision 3 (7 Dec 2026):** Matthew approved real fonts and asked for many more options, then said: "No optional packs. Include it all." All 48 families are bundled in library 11 (§5a). Reserved-font-name subsets are renamed "SCRIBE <Name>". Library numbering is settled: 11 fonts, 12 stickers, 16 math. Matthew has already approved the direction ("go for it"): real outline fonts become the authoring default for text, and Hershey stays as the fallback for tiny viewers. **Nothing here is frozen on the wire until this ADR is accepted.** FONT ids 0–19, library 1, the decoder default (`FONT 0`) and the 1,281 template-payload budgets are unchanged. The ids, library 11 and capability bit named below are provisional. This PR ships a working prototype (Python renderer, pinned files, editor picker, tests and this contact sheet) so the decision can be judged on real output.

**Origin.** Matthew, on the hollow "bold" callsign lettering: "why is every scribe font a pen path? Why not real fonts?" Then: fonts should be "just a code you transmit as a modifier" — "Why would we draw them when we could just send plain text data with a font modifier?"

**Relationship to what already exists.** This ADR does **not** invent a second typography system. SCRIBE already sends UTF-8 text plus a `FONT` id. Themes already carry "a font and weight per text style" (`title head body mono script`). [ADR 0013](0013-template-registry-v1.md) already reserved theme switch key 4, *type style*, with the values `0 default, 1 serif, 2 sans, 3 mono, 4 Hershey stroke, 5 condensed`. The ROADMAP already names Noto under the OFL. What was missing — and what this ADR fills in — is the pinned receiver-side outline table those IDs and that switch resolve to, plus a deterministic metric rule, a fallback, and an editor that can pick real bold and italic.

![Contact sheet comparing Hershey and the pinned outline families](img/outline-fonts-contact-sheet.png)

*Renders from the Python reference renderer and the pinned subsets in `scribe/fonts/outline-v1/`. Not normative. Sample text uses only W1AW, K2XYZ, WA4XAB and W1QTH.*

---

## 1. Summary

- On the air, SCRIBE already does what Matthew asked for: a word is UTF-8 plus a one-byte `FONT` id. No glyph shapes are transmitted. Today every id 0–19 names a built-in Hershey *stroke* font. Hershey "bold" faces (futuram, timesrb, …) fake weight with parallel strokes, so a thick pen looks hollow, and the 1960s glyph data is faceted.
- **Proposal:** keep that wire model. Allocate FONT ids **20–39** as a new receiver-side table of pinned, open-licensed outline families (Noto Sans, Noto Serif, Noto Sans Mono, Dancing Script, Noto Sans Condensed), with Regular, Bold, Italic and Bold Italic as separate IDs. A card that says `FONT 21` / `TEXT "W1AW"` costs the same bytes as `FONT 1` / `TEXT "W1AW"`.
- New text in the editor defaults to **FONT 20** (Noto Sans Regular). The decoder default stays **FONT 0** (futural), so every existing card renders as it does today.
- A receiver without the outline table draws the nearest Hershey face and shows a short notice. viewer-minimal still only has to ship Hershey font 0.
- Library **11** (`outline-fonts` v1) pins each file by SHA-256. It is **not** added to libset 1. The advisory capability bit is **2^21**, unset by default. (2^20 is already provisionally used by the [label-box proposal](proposed-label-box.md).)

## 2. What is already V1, and what is new

Already V1 (do not reopen):

| Mechanism | Where | What it does today |
|---|---|---|
| Text is UTF-8 plus a `FONT` id | SPEC §§4–6, opcode 13 | The modifier is the font id. Glyphs are not on the wire. |
| FONT ids 0–19, library 1 | SPEC §6, `scribe/scribe/format.py` `FONTS` | Hershey stroke faces. Library hash is over those 20 faces. **This table is not extended.** |
| Decoder default `font 0`, size 20 | SPEC §4, `DEFAULT_STATE` | Each D chunk starts here. Changing this would rewrite every card that never sent `FONT`. |
| Unknown FONT ids fall back to 0 | `hershey._font_id`, `test_font_cache_admission.py` | Already silent. This ADR adds a *visible* notice only when an outline id was asked for and the table is missing. |
| `TSIZE` is cap height | SPEC §4 | Hershey scale = size / 21. Outline faces use the same rule with their OS/2 cap height. |
| Theme font + weight per style | SPEC §31.1, `scribe/themes.py` | The 14 alpha themes store a Hershey font id and a *stroke width* (not a typographic weight) for `title head body mono script`. |
| ADR 0013 switch 4, type style | ADR 0013 §7.3 | Wire values 0–5 as above. The encoder already carries the switch. Until this ADR, no renderer applied it (only switch 6, map, was implemented). |
| Unicode outside Hershey | SPEC §9 | "other characters are drawn with any receiver font at the same cap height (shape not normative)." The Cairo backend already calls an unpinned `"Noto Sans CJK JP"`. |
| Noto, OFL | ROADMAP Phase 5 licensing | Named as an expected asset licence, not yet a pinned table. |
| Embedded fonts | SPEC §9 | Listed as a heavy extension, "rarely needed." This ADR does **not** embed fonts in the card. |
| No `TWEIGHT` / italic opcode | SPEC §5 | There is no style modifier besides `FONT`. Theme "weight" is a Hershey pen width. |
| viewer-minimal | SPEC §18 | Must implement Hershey font 0 only. |
| LBOX cap bit | [proposed-label-box.md](proposed-label-box.md) | Provisionally 2^20. This ADR uses 2^21. |

New in this proposal:

- Library 11 and FONT ids 20–39, pinned by exact source version + SHA-256 of each subset file.
- Authoring default FONT 20 for newly placed text.
- `outline.map_type_style` / `apply_type_style` actually implements switch 4, hooked into Python template expansion. Existing cards (no switch 4) are unchanged.
- Filled outline glyphs in the Python renderer, including `TEXTPATH`.
- A visible Hershey fallback notice.
- Editor family picker with real Bold and Italic.
- Advisory capability bit 2^21, unset by default.

The frozen starter-pack artwork is **not** rebuilt in this PR, so the 1,281 TPLREF payload budgets stay at +0 B. Themes can move their default font ids to 20–39 in a later pack version, once this ADR is accepted.

## 3. Evidence: what is wrong today

| Problem | Where it shows | Source |
|---|---|---|
| "Bold" is hollow | Hershey futuram / timesrb / rowmand draw each letter two or three times. A thick pen does not merge the strokes. | Panel 1 of the contact sheet; a real callsign card |
| Curves are faceted | Hershey glyphs are ~21 units tall with straight segments. | SPEC §4, Hershey data |
| The workaround is a heavy pen on a single-stroke face | Solid, but still faceted, and "Bold" in the editor is easy to get wrong. | Panel 3; the rebuilt CQ card used futural + a heavy pen |
| Non-Hershey Unicode is not pinned | "any receiver font" — Cairo hard-codes `Noto Sans CJK JP` if the system has it. Widths are not normative. | SPEC §9; `render.py` `utext` |
| ADR 0013 already promised serif / sans / mono / condensed | The switch is on the wire; no face table stands behind it. | ADR 0013 §7.3 |
| Theme "weight" cannot make a true bold | It is a stroke width applied to a stroke font. | `themes.py` `weights` |

## 4. Design

The recommended design is: **plain text plus a FONT id, now allowed to name a pinned outline face.** No new core opcode, no new `XOP`, no font bytes on the air.

A new core opcode would be rejected by today's decoders ("unknown opcode … stream invalid"). Extending `FONT`'s existing `u id` does not change the grammar: an old decoder already accepts `FONT 21` and, today, silently draws font 0. That is why fallback can be graceful.

Alternatives considered:

| Alternative | Why not |
|---|---|
| New style modifier opcode (`TWEIGHT`, `TITALIC`) | No such op exists, and a new core op would break old decoders. Family + style already fit in the FONT id, which is how Hershey itself encodes "bold" and "italic" (timesr / timesi / timesib). |
| High bits of the FONT id as a style field | Conflicts with the 0–19 table and with ULEB size. Four consecutive IDs per family is simpler. |
| Embed a font, or a subset, in the card | SPEC §9 already calls this heavy. A Latin face is tens of kilobytes — more than a whole card. It also breaks the "modifier only" rule Matthew set. |
| Use whatever font is installed on the receiver | Layout would differ on every machine, which is the problem SPEC §9 already has for non-Hershey Unicode. Labels and pills would overrun. |
| Remap FONT 0–19 to outline faces | Breaks every existing card and the library 1 hash. **No.** |
| Change the decoder default from FONT 0 to FONT 20 | Same breakage for cards that never sent a FONT op. **No.** The *editor* defaults to 20 and writes the op. |
| Put outline fonts in library 1 v2 | Changes the library 1 hash and pressures viewer-minimal to ship a megabyte of TTFs. A new library keeps Hershey pins intact. |
| Must-understand capability | Old viewers would reject the card. The text is still readable in Hershey. |

## 5. ID allocation and style encoding

FONT is already `u id` (one ULEB byte for any id 0–127).

| IDs | Family | Regular | Bold | Italic | Bold Italic |
|---:|---|---:|---:|---:|---:|
| 0–19 | Hershey (unchanged) | — | — | — | — |
| 20–23 | Noto Sans (authoring default) | 20 | 21 | 22 | 23 |
| 24–27 | Noto Serif | 24 | 25 | 26 | 27 |
| 28–31 | Noto Sans Mono | 28 | 29 | 30 → 28 | 31 → 29 |
| 32–35 | Dancing Script | 32 | 33 | 34 → 32 | 35 → 33 |
| 36–39 | Noto Sans Condensed | 36 | 37 | 38 | 39 |
| 40–211 | 43 more bundled families (see §5a); 40–127 one byte, 128+ two bytes | | | | |
| 212+ | free, append-only (§5a) | | | | |

Noto Sans Mono and Dancing Script have no italic source. IDs 30, 31, 34 and 35 are **aliases** of the upright of the same weight, so a Bold+Italic click in the editor is always a valid id. A later face with a true italic can break the alias in a new library version; the id stays allocated.

**No new style opcode.** Bold and italic are the +1 and +2 offsets in each block of four. The editor exposes them as Bold and Italic checkboxes that rewrite the FONT id.

ADR 0013 switch 4, already on the wire, is the template-level family override:

| Value | Meaning | Recommended action |
|---:|---|---|
| 0 | default | Leave the theme's font ids alone. |
| 1 | serif | Remap to 24–27, keeping bold/italic inferred from the current id. |
| 2 | sans | Remap to 20–23. |
| 3 | mono | Remap to 28–31. |
| 4 | Hershey stroke | If the id is 20–39, use the nearest Hershey face; otherwise leave it. |
| 5 | condensed | Remap to 36–39. |

Theme "weight" (a stroke width) is **not** overloaded as typographic bold when a FONT id is already a Bold face. When inferring bold from a Hershey id, the bold Hershey faces are 1, 3, 6, 8 and 10; the italic faces are 7 and 8. The helper is `scribe.outline.remap_font_id` / `apply_type_style`. Python template expansion applies it when switch 4 is present and is a no-op otherwise.

## 5a. Expansion: 48 families, all bundled (revision 3)

Matthew approved real fonts but asked for many more choices than five. Then he said: **"No optional packs. Include it all."** The outline library (library 11) therefore has **48 families**. All of them ship with every receiver that draws outlines, the way the core did before. Nothing is fetched or installed separately. The original five families keep ids 20–39. Every family is SIL OFL 1.1 or Apache 2.0, and every one is subset, built and pinned in this PR. **All sizes below are measured from the shipped subsets, not estimated.**

### Families by style

| Style | Families (Regular id, where shipped) |
|---|---|
| Sans | Noto Sans 20 (core), Inter 40, Roboto 44, Source Sans 3 48 (shipped as "SCRIBE Sans"), IBM Plex Sans 52, Atkinson Hyperlegible 56 |
| Serif | Noto Serif 24 (core), Libre Baskerville 60, Lora 64 (shipped as "SCRIBE Serif"), Merriweather 68 (shipped as "SCRIBE Book"), EB Garamond 72 |
| Mono | Noto Sans Mono 28 (core), JetBrains Mono 76, IBM Plex Mono 80, Source Code Pro 84 (shipped as "SCRIBE Code"), Roboto Mono 88 |
| Condensed | Noto Sans Condensed 36 (core), Roboto Condensed 92 (Apache), Barlow Condensed 96, Oswald 100 |
| Slab | Roboto Slab 104 (Apache), Zilla Slab 108, Bitter 112 |
| Rounded | Nunito 116, Comfortaa 120 (shipped as "SCRIBE Round"), Fredoka 124 |
| Display | Bebas Neue 128, Anton 132, Cinzel 136, Staatliches 140 |
| Script | Dancing Script 32 (core; shipped as "SCRIBE Hand"), Pacifico 144, Great Vibes 148, Lobster 152 (shipped as "SCRIBE Script") |
| Handwriting | Caveat 156, Patrick Hand 160, Kalam 164 |
| Stencil | Allerta Stencil 168 (shipped as "SCRIBE Stencil"), Black Ops One 172 |
| Typewriter | Courier Prime 176, Special Elite 180 (Apache) |
| Retro / pixel | Press Start 2P 184 (shipped as "SCRIBE Pixel"), VT323 188, Pixelify Sans 192 |
| Technical / label | B612 196, Orbitron 200 (shipped as "SCRIBE Tech"), Rajdhani 204, Chakra Petch 208 |

Single-weight or no-italic faces alias the missing styles to the nearest real face. Bold Italic tries Bold, then Italic, then Regular. As a result, a Bold or Italic click always yields a valid id. Aliases are listed in each manifest.

### Id scheme

- **Blocks of four**, at base, +1 Bold, +2 Italic and +3 Bold Italic, exactly as in §5. There is no new opcode and no style bits. A family is identified by `(id − 20) div 4`.
- **Append-only. Ids are never reused or renumbered.** A family that is withdrawn keeps its block, which then falls back to Hershey.
- **One byte (ids 20–127): 27 families.** These are the core plus the reading faces (text pack) and the condensed, slab and rounded faces. They are the faces most likely to appear on everyday cards. **Two bytes (ids 128 and up):** display, script, handwriting, stencil, typewriter, pixel and technical faces. Each costs one extra byte for each `FONT` op that names it.
- **Next free id: 212.** The space up to 16,383 (two ULEB bytes) leaves room for about 4,040 more families. Suggested growth bands: **212–1023** for further curated Latin families and **1024–2047** for script coverage (Noto Cyrillic, Greek, CJK and others). Above 2047 is reserved.
- `scribe/fonts/outline-packs/catalog.json` is the id registry. `next_free` records the next free id.

### Bundled size

The directories are style groups inside the one library. They are a convenience for building, not separately installable packs.

| Style group (directory) | Ids | Families / files | Subset TTFs | tar.xz |
|---|---|---|---:|---:|
| original five (`outline-v1/`) | 20–39 | 5 / 16 | 442 KB | 172 KB |
| reading faces: sans, serif, mono (`outline-packs/text/`) | 40–91 | 13 / 52 | 1,978 KB | 720 KB |
| condensed, slab, rounded, display (`outline-packs/display/`) | 92–143 | 13 / 33 | 1,019 KB | 398 KB |
| script, handwriting (`outline-packs/script/`) | 144–167 | 6 / 8 | 318 KB | 147 KB |
| stencil, typewriter, pixel, technical (`outline-packs/specialty/`) | 168–211 | 11 / 23 | 730 KB | 282 KB |
| **total bundled with every full receiver** | **20–211** | **48 / 132** | **4,487 KB (4.3 MiB)** | **1,698 KB** |

Every file uses the same Latin-plus-symbols subset. Manifests and full licence texts add about 0.4 MB uncompressed. Merriweather is the largest family, at 496 KB for four files. By Matthew's decision it stays.

The directory name `outline-packs/` is historical. Every file in it is bundled and pinned like the original five.

### Fallback and Lite

1. Ids 0–19: Hershey, as today.
2. Id 20 or more, with the bundled face present and its pin matching: draw the outline.
3. **Every other id of 20 or more falls back visibly to Hershey.** The notice is shown once per picture and depends on the case:
   - bundled file missing, for example from a damaged install: *"Drawn with the built-in stroke font (the Inter font file is missing from this receiver)."*
   - unallocated id, for example 212 or 5000: *"(FONT 212 is not a known outline font)"*
   - pin mismatch: the existing pin notice
   - **Lite receiver:** *"(Lite receivers use Hershey only)"*
   
   The nearest Hershey face is recorded per family in the catalog: serif and slab use 5–8, script and handwriting use 9–10, and everything else uses 0–1.
4. **Lite receivers use Hershey only.** This applies to the profile in `scribe-02/lite/08-lite-profile.md`. They never load library 11, so its cost on a Lite receiver is 0 bytes. In the prototype, `SCRIBE_RECEIVER_PROFILE=lite` or `outline.set_receiver_profile("lite")` selects this.

Before this revision, unknown ids of 40 or more fell silently to font 0. Now they produce a notice, as the brief asks. Hershey's own behaviour, mapping unknown ids to font 0, is unchanged.

### Pins and licences

- Each group manifest pins every shipped file by SHA-256 and byte count. It also pins each source file (the Google Fonts variable or static font) by SHA-256, unique name and version, and records the axes used. The loader refuses a file that does not match its pin.
- Each source records its licence (`OFL-1.1` or `Apache-2.0`), its copyright line and any **Reserved Font Name**. Full licence texts are in `scribe/fonts/outline-v1/licenses/` and `scribe/fonts/outline-packs/<group>/licenses/`. Credits appear in `web/licenses.html`, not on the card.
- **Reserved Font Names, renamed (Matthew's decision).** Ten families declare an OFL Reserved Font Name: Dancing Script, Lora, Merriweather, Source Sans 3 and Source Code Pro (RFN "Source"), Comfortaa, Lobster, Allerta Stencil, Press Start 2P and Orbitron. Because subsetting is a modification under OFL, these subsets were first renamed "SCRIBE <Name>". That form still contained the RFN, so Matthew chose SCRIBE-only names for all ten (table below). The rename covers the font name table (family, full, PostScript, unique-id and typographic names), the catalog `display_name`, the editor picker and a note in each family's licence file. Ids are unchanged. The pins in the manifests are updated to the renamed files. Script: `tools/rename_rfn_subsets.py`, which is idempotent.

  **RFN names (Matthew's naming call, 7 Dec 2026).** Each RFN below is the one written in the family's own OFL.txt in the repo. The earlier "SCRIBE <Name>" form kept the RFN inside the shipped name, so every RFN family now gets a SCRIBE-only name:

  | Original family (credit) | RFN in its OFL.txt | Shipped name | Shipped name contains the RFN? |
  |---|---|---|---|
  | Dancing Script (The Dancing Script Project Authors; Pablo Impallari) | 'Dancing Script' | **SCRIBE Hand** (32) | no |
  | Lora (The Lora Project Authors; Cyreal) | "Lora" | **SCRIBE Serif** (64) | no |
  | Merriweather (The Merriweather Project Authors; Eben Sorkin) | "Merriweather" | **SCRIBE Book** (68) | no |
  | Source Sans 3 (Adobe) | ‘Source’ | **SCRIBE Sans** (48) | no |
  | Source Code Pro (Adobe; Paul D. Hunt, Teo Tuominen) | ‘Source’ | **SCRIBE Code** (84) | no |
  | Comfortaa (The Comfortaa Project Authors; Johan Aakerlund) | "Comfortaa" | **SCRIBE Round** (120) | no |
  | Lobster (The Lobster Project Authors; Impallari Type) | "Lobster" | **SCRIBE Script** (152) | no |
  | Allerta Stencil (Matt McInerney) | Allerta | **SCRIBE Stencil** (168) | no |
  | Press Start 2P (The Press Start 2P Project Authors; CodeMan38) | "Press Start 2P" | **SCRIBE Pixel** (184) | no |
  | Orbitron (The Orbitron Project Authors; Matt McInerney, The League of Moveable Type) | "Orbitron" | **SCRIBE Tech** (200) | no |

  None of the new names clashes with another catalog family name. Ids are unchanged and the pins are updated (`tools/rename_source_subsets.py`). The rename covers the font name tables, the catalog `display_name`, the editor picker and the contact sheet. The original family name and author credit stay in each family's licence note ("<Shipped name> is based on <original> by <authors>") and in this table. Keeping them there is allowed under the OFL and required for attribution.
- **Missing glyphs.** Each catalog family lists the subset characters it lacks (`missing_glyphs`). Those characters are drawn with Hershey font 0 at the same cap height. Most families lack only a few arrows or maths symbols. Allerta Stencil (64 missing, including `# ^ _ { } ~`), Orbitron (57, including `^`) and Rajdhani (27) have the largest gaps.
- Rebuild: `python tools/build_outline_font_packs.py`, then `python tools/rename_rfn_subsets.py` and `python tools/update_outline_catalog.py`. These do not touch the original five. Regenerate the editor table with `python tools/gen_outline_fonts_js.py`.

### Numbering (0.2 plan)

The library and capability bit follow `/workspace/scribe-02/01-numbering-plan.md`: **library 11** `outline-fonts` holds all 48 families, and **advisory capability bit 2^21** is unset by default. Library 11 is not in libset 1.

Library numbering is settled by the PM (7 Dec 2026):

| Library | Owner |
|---|---|
| 11 | outline fonts (this ADR) |
| 12 | stickers (ADR 0017, moved from 11) |
| 13 | flags |
| 14 | tunes |
| 15 | 3D objects |
| 16 | math (ADR 0017, moved from 12) |

The ADR 0017 text is updated on branch `docs/adr0017-library-renumber`, and the FLAG ADR note is updated in this PR. Both are docs-only.

The library 11 hash in the prototype still covers only the original five (`outline-v1`). Folding the other 43 families into the hash is a follow-up, listed in §14.

## 6. Core family set, licences and pinning

Recommended set (all SIL Open Font License 1.1; no Apache face is required for this table):

| Role | Face | Source version | Why this one |
|---|---|---|---|
| Sans (default) | Noto Sans | 2.015 | Already named in the ROADMAP; covers the Latin ham set; matches switch 4 "sans". |
| Serif | Noto Serif | 2.015 (italic 2.013) | Matches switch 4 "serif". Same metrics family as the sans. |
| Mono | Noto Sans Mono | 2.014 | Matches switch 4 "mono" and the theme `mono` style. No italic; ids 30–31 alias (JetBrains Mono, also OFL, is the alternative if a true italic is wanted later). |
| Script | Dancing Script | 2.001 | A handwriting face for the theme `script` style. No italic; ids 34–35 alias. |
| Condensed | Noto Sans, width 75 | 2.015 | Matches switch 4 "condensed". |
| Slab, display and more | bundled | — | See §5a: 43 more families in ids 40–211. |

Each shipped file is a **static Latin+symbols subset** (Basic Latin, Latin-1, typographic punctuation, and the SPEC symbols `° ± ⌀ Ω λ`, plus a short currency/math set). Ligatures are dropped so a string's width is glyph advances plus pair kerning only. Hinting is stripped. The sixteen files plus the manifest total about **468 KB**. A full unsubset Noto Sans variable font is ~2 MB per face; we do not ship those.

Pinning, following ADR 0004 / the V1 freeze rules:

- The variable *source* is recorded in `scribe/fonts/outline-v1/manifest.json` by unique name, version string and SHA-256.
- Each shipped subset is pinned by SHA-256. The Python loader refuses a face whose file does not match and falls back to Hershey with a pin-mismatch notice.
- Library 11's 4-byte hash is the SHA-256 of the sorted `id:file:sha256` rows and the aliases. A `REQLIB` can pin it. Library 11 is **not** in libset 1, so existing stream headers do not change.
- Licences live in `scribe/fonts/outline-v1/licenses/` and are credited in the app (`web/licenses.html`), not in the card (ADR 0012).
- Rebuild with `python tools/build_outline_fonts.py`. A change of glyphs, features or source version is a new library version, not a silent edit.

## 7. Metrics, line breaking and TEXTPATH

- **Cap height = `TSIZE`.** For an outline face the scale is `size / OS/2.sCapHeight` (714 for the Noto faces in this table, 720 for Dancing Script). Alignment (left / centre / right, baseline / middle / top) is the same rule as Hershey, so a mixed card lines up on the cap line.
- **Advance and kerning are normative** and come from the pinned file (`hmtx` plus GPOS/`kern` pair adjustments). Receivers must use the pinned file, not a system copy of "Noto Sans". A conformance vector can hash a list of advances.
- **No automatic wrapping, no ligatures in V1.** The sender still breaks lines. Width of a string is the sum of advances plus pair kerning. This is slightly less "fancy" than a full shaper, and it is testable without HarfBuzz.
- **`TEXTPATH`** uses the same advances. Each glyph is centred on the path tangent and filled, then the path is consumed, just as today. A receiver without the outline table falls back to Hershey along the same path (widths will differ). Panels 7 and 8 of the contact sheet.
- Coordinate space is unchanged: y grows down, so glyph outlines are y-flipped at draw time.

## 8. Fallback, capability and old viewers

Recommended degrade path, in order:

1. If the FONT id is 0–19, or the outline table is not needed, draw Hershey as today.
2. If the id is 20–39 and the pinned face is present and the SHA-256 matches, draw that face.
3. If the table is missing, or a file fails its pin: draw the **nearest Hershey face** (sans → futural/futuram, serif → timesr/timesrb/timesi/timesib, script → scripts/scriptc, mono and condensed → futural/futuram) and add the notice *Drawn with the built-in stroke font (this receiver has no outline font table).* once per picture. Do not reject the card.
4. If the outline face is present but a character is missing: draw that character in Hershey font 0 at the same cap height, if Hershey has it; otherwise use the existing "any receiver font" rule (shape still not normative).

Capability: provisional bit **2^21** (2,097,152), class **ignorable, advisory**, **unset by default**, the same pattern as bits 8,192–524,288 and the proposed LBOX bit. Setting it grows the `caps` varint and would make a pre-§3.1.1 decoder treat it as must-understand, so the default encoder must not set it. Old viewers already accept `FONT 21` and draw font 0; the new notice is the only visible change we add for them, and they will not show that notice until they are upgraded.

viewer-minimal: no change. It may ignore ids 20–39 the way it already ignores unknown ids, or adopt step 3 when it next ships. It must not be required to carry the 468 KB table.

## 9. Templates, themes, FIELD, Unicode

- **FIELD, TABLE, TEXT, TEXTPATH** all honour the current `FONT` state, as they do today. A field in a template is just text with that state.
- **Themes.** The 14 alpha themes still point at Hershey ids. That is deliberate in this PR, so compiled pack bytes and the 1,281 budgets do not move. After acceptance, a later pack version should point `title/head/body` at Noto (sans or serif by theme), `mono` at Noto Sans Mono, and `script` at Dancing Script, using the Bold id when the theme wants a heavy title. Theme "weight" then stays as a stroke width for lines and ornaments, not as a way to fake bold text.
- **Switch 4** is implemented on expand in the Python pack, so a sender can already request sans/serif/mono/condensed/Hershey on a by-reference card without a pack rebuild. Unknown switches remain ignored (ADR 0013).
- **Unicode coverage** of the V1 table is Latin plus the symbols listed in the manifest — enough for callsigns, English QTH, RST, and `° ± ⌀ Ω λ`. Cyrillic and other scripts remain the known gap ADR 0013 already recorded: store and forward the UTF-8, draw a system fallback, do not rewrite the bytes. A later library version can add a Noto CJK or Noto Sans Cyrillic face under ids 40+ without touching this table.

## 10. Receiver size and renderer work

| Receiver | Recommended behaviour | Cost |
|---|---|---|
| Python reference | Implemented in this PR (`scribe/scribe/outline.py`). Filled paths via fontTools, no fontconfig. | 468 KB of files; fontTools is already a dependency. |
| Desktop / web / Android apps (Rust) | Port after acceptance. Until then, the Pages WASM preview still strokes Hershey for ids 20–39 (it already clamps unknown ids to 0). The editor picker still *writes* the right id, so a card opened in the Python renderer or a later Rust build looks as designed. | Same 468 KB in the app bundle. A `ttf-parser` (or equivalent) plus a fill path is the work. |
| viewer-minimal / microcontroller / **Lite** | Hershey only; never loads the bundled outline library. Visible fallback notice. | 0 bytes. |
| Full receiver (all 48 families bundled) | Ships library 11 in full. | 4.3 MiB subset TTFs (1.7 MB tar.xz). |
| Plotter / stroke-only output | May keep Hershey even when the table is present, but only if it still reports the outline capability as unsupported and shows the notice. Widths will differ. | 0 bytes. |

## 11. Editor UX

- New text is placed with `FONT 20` (or the current family/style in the Draw panel). The decoder default is not changed.
- The Draw panel and the text property row show a **family** list (Noto Sans, Noto Serif, Noto Sans Mono, Dancing Script, Noto Sans Condensed, plus a "Hershey stroke" group for ids 0–19) and **Bold** / **Italic** checkboxes that move between the four style IDs. Mono and Script italics alias as in §5.
- "Bold" means the Bold face, never a thicker pen on a double-stroke Hershey face. If the user picks a Hershey "bold" face (futuram, timesrb, …) the editor may warn that the letters can look hollow; the recommended bold for new text is an outline Bold id.
- A compact control: the family name and the two checkboxes, not a flat list of 40 ids.

The Pages canvas preview will not show the outline faces until the Rust renderer is ported (§10). The Python reference and the contact sheet do.

## 12. Test vectors that would be needed

Official `spec/vectors` entries are **not** added in this PR (they become normative on merge, and the allocations are still provisional). The prototype covers the same ground in `scribe/tests/test_outline_fonts.py`:

- Manifest SHA-256 pins match the files; library 11's 4-byte hash is stable; library 11 is not in libset 1.
- Every id 20–39 resolves (including aliases); ids 0–19 are still Hershey; id 40 still falls back to font 0 with no new notice.
- Advances are deterministic; `AV` kerning is tighter than `A`+`V`; the ink height of `H` at `TSIZE 40` is within 10 % of 40 (the cap-height rule).
- Switch 4 remapping, including a nested `REPEAT`, and identity when the switch is 0 or absent.
- A FONT 21 render of `CQ W1AW` differs from FONT 1 and from FONT 20.
- A receiver without the table draws Hershey and surfaces the fallback notice.

When this ADR is accepted, add vectors (allowed sample text only: W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH) for: `FONT 20` + `TEXT "W1AW"` at size 20 (bytes and advance list); `FONT 21` vs `FONT 1`; a `TEXTPATH` on a known cubic; a missing-table fallback; and a switch-4 sans remap of a theme that still names a Hershey id.

## 13. Release-notes line (for the "Under review" list)

- Proposed outline font table (FONT ids 20–39, library 11): pinned Noto Sans / Serif / Mono, Dancing Script and Noto Sans Condensed, with real bold and italic, as the authoring default for new text. Hershey ids 0–19 and the decoder default are unchanged. Tiny viewers fall back to the nearest Hershey face. [ADR draft](docs/adr/proposed-outline-fonts.md).

## 14. Decisions for Matthew

The direction is already approved. These are the concrete choices this draft recommends, one list, for confirmation before anything is allocated in the registry or the starter pack is rebuilt.

1. **Authoring default FONT 20, decoder default stays FONT 0 (recommended).** Existing cards do not move. The alternative — remapping 0–19 or changing the decoder default — would break V1.
2. **Ids 20–39 in blocks of four (Regular / Bold / Italic / Bold Italic), no new style opcode (recommended).** This is how Hershey already encodes style, and it costs 0 extra bytes.
3. **48 families, all bundled (decided by Matthew).** There are no optional packs. Merriweather stays. The ten RFN families are renamed "SCRIBE <Name>". Missing glyphs fall back to Hershey and are listed in the catalog.
4. **Library 11, not library 1 v2, and not in libset 1 (decided; stickers move to 12, math to 16).** Pin by SHA-256. A later pack version, not this PR, can point themes at the new ids.
5. **Advisory capability bit 2^21, unset by default (recommended).** Same pattern as the other recent additions. 2^20 is left for LBOX.
6. **Implement ADR 0013 switch 4 against this table (recommended, and done in the Python prototype).** That is the existing mechanism, not a parallel one.
7. **Visible Hershey fallback, never a rejection (recommended).** Missing characters fall back to Hershey, then to the existing "any receiver font" rule.
8. **Port the Rust / WASM / desktop renderer in a follow-up PR (decided: follow-up, not now).** Rust and web still draw Hershey for outline ids. Python draws all 48 families. This PR is the Python reference, the pins, the editor picker and the ADR. The Pages preview will still show Hershey until that port lands.
9. **Do not rebuild the starter pack or touch the 1,281 budgets in this PR (recommended).** Rebuild themes to outline IDs in a later pack version after acceptance.
10. **Library 11 hash over all 48 families (follow-up).** The prototype hash still covers the original five.

## 15. Reproducing the numbers

Pinned files, manifest and licences: `scribe/fonts/outline-v1/` (core) and `scribe/fonts/outline-packs/` (style groups, `catalog.json`; rebuild `python tools/build_outline_font_packs.py`). Rebuild: `python tools/build_outline_fonts.py`. Contact sheet: `python tools/make_outline_font_sheet.py`. Runtime: `scribe/scribe/outline.py`. Tests: `scribe/tests/test_outline_fonts.py`. Sample data only: W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH, Newington CT and FN31pr.
