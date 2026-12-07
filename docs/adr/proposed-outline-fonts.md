# Proposed ADR — Outline fonts: pinned receiver-side families selected by FONT id

**Status:** proposed for Matthew's decision. Matthew has already approved the direction ("go for it"): real outline fonts become the authoring default for text, and Hershey stays as the fallback for tiny viewers. **Nothing here is frozen on the wire until this ADR is accepted.** FONT ids 0–19, library 1, the decoder default (`FONT 0`) and the 1,281 template-payload budgets are unchanged. The ids, library 11 and capability bit named below are provisional. This PR ships a working prototype (Python renderer, pinned files, editor picker, tests and this contact sheet) so the decision can be judged on real output.

**Origin.** Matthew, on the hollow "bold" K4MBD lettering: "why is every scribe font a pen path? Why not real fonts?" Then: fonts should be "just a code you transmit as a modifier" — "Why would we draw them when we could just send plain text data with a font modifier?"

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
| "Bold" is hollow | Hershey futuram / timesrb / rowmand draw each letter two or three times. A thick pen does not merge the strokes. | Panel 1 of the contact sheet; Matthew's K4MBD card |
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
| 40–127 | reserved for later outline faces (still one byte) | | | | |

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

## 6. Family set, licences and pinning

Recommended set (all SIL Open Font License 1.1; no Apache face is required for this table):

| Role | Face | Source version | Why this one |
|---|---|---|---|
| Sans (default) | Noto Sans | 2.015 | Already named in the ROADMAP; covers the Latin ham set; matches switch 4 "sans". |
| Serif | Noto Serif | 2.015 (italic 2.013) | Matches switch 4 "serif". Same metrics family as the sans. |
| Mono | Noto Sans Mono | 2.014 | Matches switch 4 "mono" and the theme `mono` style. No italic; ids 30–31 alias (JetBrains Mono, also OFL, is the alternative if a true italic is wanted later). |
| Script | Dancing Script | 2.001 | A handwriting face for the theme `script` style. No italic; ids 34–35 alias. |
| Condensed | Noto Sans, width 75 | 2.015 | Matches switch 4 "condensed". |
| Slab / display | *not in V1* | — | Reserved in 40+. A display face is easy to add later; it is not needed to fulfil switch 4. |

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
| viewer-minimal / microcontroller | Omit library 11. Step 3 fallback. | 0 bytes. |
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
3. **The five-family set in §6 (recommended):** Noto Sans, Noto Serif, Noto Sans Mono, Dancing Script, Noto Sans Condensed. JetBrains Mono instead of Noto Sans Mono if you want a true mono italic in V1. A slab/display face waits for ids 40+.
4. **Library 11, not library 1 v2, and not in libset 1 (recommended).** Pin by SHA-256. A later pack version, not this PR, can point themes at the new ids.
5. **Advisory capability bit 2^21, unset by default (recommended).** Same pattern as the other recent additions. 2^20 is left for LBOX.
6. **Implement ADR 0013 switch 4 against this table (recommended, and done in the Python prototype).** That is the existing mechanism, not a parallel one.
7. **Visible Hershey fallback, never a rejection (recommended).** Missing characters fall back to Hershey, then to the existing "any receiver font" rule.
8. **Port the Rust / WASM / desktop renderer in a follow-up PR (recommended).** This PR is the Python reference, the pins, the editor picker and the ADR. The Pages preview will still show Hershey until that port lands.
9. **Do not rebuild the starter pack or touch the 1,281 budgets in this PR (recommended).** Rebuild themes to outline IDs in a later pack version after acceptance.

## 15. Reproducing the numbers

Pinned files, manifest and licences: `scribe/fonts/outline-v1/`. Rebuild: `python tools/build_outline_fonts.py`. Contact sheet: `python tools/make_outline_font_sheet.py`. Runtime: `scribe/scribe/outline.py`. Tests: `scribe/tests/test_outline_fonts.py`. Sample data only: W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH, Newington CT and FN31pr.
