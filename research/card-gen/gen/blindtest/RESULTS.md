# Blind-test results — 8 cards from GENERATION_GUIDE.md v2 only

**Provenance.** Generation agent: fresh-context subagent (delegation `deleg_4c4d1e5c`) on the local
ai3 llama.cpp stack, model `/home/mdrummonds/models/qwen38/27b/Qwen3.8-27B-UD-Q4_K_M.gguf` — no cloud
providers. Its ONLY instruction source was `research/card-gen/GENERATION_GUIDE.md` (v2); it read the
guide in full first, then studied `scribe/builder.py` and `scribe/render.py` as API reference only, and
did not open any prior-round files. Timeline: started 15:08; shared harness (`common.py`, `run_all.py`)
+ all 8 generators written by ~15:43 (LSP caught one pre-run bug in b6 — undefined `r` in the colw calc);
first-pass encode→decode→render→audit ran at 15:45 via `run_all.py`; child triage began 15:47 and it was
patching b4/b6 when its session ended mid-run (no RESULTS.md written). The parent agent (Sage) then
completed the independent review, applied the remaining fixes (marked "iter-N fix (parent)" in the
generators), and wrote this file. First-pass artifacts below are the frozen 15:45 encodings; final
artifacts for b4/b6/b7 were re-rendered from the patched generators.

**Method per card.** Machine audit = `gen/checks.py` (state hygiene / table fit / edges / overlap / dims)
on the decoded stream. Vision review = full-resolution PNG (3× scale) plus zoom crops of every flagged or
suspect region. "Transform noise" = a machine flag whose rendered position is verifiably fine because the
op sits inside `group(translate/rotate)` and checks.py v2 audits raw coordinates (see BLIND_TEST.md §4).

| Card | Subject | First pass B → final B | Techniques used (≥3 rule) | First-pass true defects | Caught by child's own critique | Slipped past (found in independent review) | Iterations to clean | Paint? |
|------|---------|------------------------|---------------------------|--------------------------|--------------------------------|--------------------------------------------|---------------------|--------|
| b1 | Morse practice K2XYZ + animated keyer | 441 → 441 | lingrad sky; radgrad glow spotlight; **animated obj+opacity track** (blinking keyer); **audio CW chunk "K2XYZ"** | none | — | none (ring/arc framing verified non-intersecting at zoom) | 0 | no |
| b2 | Sunspot cycle forecast → 2035 | 565 → 565 | lingrad sky; radgrad sun core + corona halo ×2; catmull activity curve (7 pts); marker data dots | none | — | none (two edge concerns disproven at zoom: grid line ends ~12 px inside, fill well above bottom) | 0 | no |
| b3 | Solstice sunrise, Newington CT | 429 → 429 | lingrad multi-stop dawn gradient; radgrad sun glow r=85 + disk; **3-layer silhouette ridges** with stepped fills; measured-width table (size=11 explicit) | none | — | none | 0 | no |
| b4 | V60 pour-over brewing guide | 625 → 626 | closed catmull carafe + polygon cone; marker arrow pour stream; hatch-fill coffee; rotated group chip (−2°) | **1**: grind note inherited center-align from step-number text → left half off-canvas (x=−82) [machine FAIL] | yes — fixed in its iter-2 with explicit `align="l"`; also moved chip local coords + label 12→10 to satisfy the raw-coord checker (workaround, documented) | **2**: "pour in slow circles" ran into step badge ① ("rc" obscured, gap 0 px — machine WARN on pass 1, not addressed); grind-note tail under rotated chip corner ("coarse" top obscured — invisible to raw-coord audit: transform blind spot) | child 2 + parent 1 = **3** | no |
| b5 | Perseid meteor watch | 620 → 620 | starfield via symbol + nested repeat grid (~70 stars); radgrad radiant glow; two-circle crescent moon; marker meteor streaks ×3; measured table (size=10) | none | — | none (table structure verified at zoom) | 0 | no |
| b6 | SWR meter dial, needle 1.2:1 | 468 → 468 | arc scale sweep 135°/270°; tick ring via group(translate)+repeat(drot), major ×9 + minor ×8; radial-gradient dial face; rotated readout chip | none (all 3 machine FAILs = transform noise: chip rect raw (0,0) + label raw coords inside the group — rendered position always on-canvas) | yes — iter-2 adjusted chip local coords → audit fully clean | none (needle verified between "1" and "1.5" per log interpolation; ticks on arc) | child 1 (+ pre-run LSP bug fix) | no |
| b7 | QRP power chain schematic | 594 → 592 | marker arrow rails ×2; dashed return rails scoped in group; **dot-grid pattern tile** background; hatch battery charge level | **1**: rail label "5 V / <=3 A" measures 101 px at size 10 → spanned 430..530, onto both box borders [machine WARN ×2] | no — child triage counted FAILs only and classified b7 clean | yes (parent): full-image vision flagged it; zoom confirmed ~2-3 px intrusion per side | parent 1 = **1** | no |
| b8 | Moon phase wheel, spring equinox | 578 → 578 | curved title on cubic path + p.text(align="mid"); radgrad glow behind full moon; starfield symbol + nested repeat grid; rotated diamond marker (group rotate=45°) | none (machine FAIL = diamond raw rect (−4,−4,8,8): transform noise — zoom shows it sitting cleanly on the ring; 2 date-label WARNs disproven at zoom: no collisions) | — | none (full-image "legend washed out by glow" concern disproven at zoom: every word reads clearly, only faint halo overlaps) | 0 | no |

## Set-level numbers (all from commands run this session)

- First-pass machine-audit clean: **4/8** (b1, b2, b3, b5). Adding the two cards whose flags were all
  transform noise with verified-correct renders (b6, b8): **6/8 first renders had no true visual defect**.
- True first-pass defects across the set: **2** (b4 talign leak — machine FAIL; b7 label width — machine
  WARN). Both caught by the machine audit on pass 1.
- Defects that slipped past the child's own critique loop and were fixed by the parent: **3** (b4 badge
  collision, b4 chip occlusion, b7 rail label). Two of the three were WARNs, not FAILs — the child's triage
  treated only FAILs as blocking.
- Max iterations for any card: **3** (b4); five cards needed zero.
- Technique coverage: every card ≥3 non-trivial techniques (avg 4.1). Gradients on 6/8; animation + audio
  chunk on b1; curved text path on b8; pattern tile on b7; hatch fills ×2; repeat/repeat-grid ×3; group
  transforms ×4. Paint test: **no, for all 8**.

## Per-card notes

- **b1** — the only animated card (obj(1) at (240,368), opacity track [(0,1),(0.25,0.12),(0.5,1)] =
  blinking keyer) and the only audio chunk (`cw(t,"K2XYZ")`). Static PNG cannot show motion; ops verified
  in the decoded stream. Ring/arc framing initially read as crossing the Morse row at full-image scale —
  zoom proved it sits below the row with clear separation; dividers align with group gaps.
- **b4** — the set's worst card and its most instructive: one genuine state-hygiene defect (talign leak,
  caught+fixed by the child), two layout collisions of which one was invisible to raw-coordinate auditing
  because it only exists in canvas space after the group transform. Both parent fixes verified at zoom:
  label now above the pour-line start with wide clearance; grind note right-aligned ending x=632, fully
  visible below the chip's lowest point (~y 527). Final audit: 0 FAIL / 1 WARN (known raw-coord false
  positive: title text vs chip rect in local space — resolved by the checks.py transform fix).
- **b6** — first-pass "defects" were pure checker noise; the card was visually correct from its first
  render. The child's iter-2 change moved local coordinates only (chip +10 px on canvas) to silence the
  raw-coord flags.
- **b7** — parent fix: label shortened to "5V <=3A" at size 10; measured width 67.6 px → spans 446..514,
  clear of border ink (439–441 / 519–521). Final audit fully clean; zoom verified visible clearance both
  sides. Antenna line: full-image vision claimed it was cut off at the right edge — zoom shows it ends
  ~10-15 px inside (consistent with the machine audit passing edges); false positive, no change made.
- **b8** — zero true defects; all three machine flags and one vision concern were disproven by zoom crops.
