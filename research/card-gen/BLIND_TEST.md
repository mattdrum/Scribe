# Blind test — guide v2 vs round-2 first-pass behavior

**Setup.** A fresh-context agent (local ai3 llama.cpp, Qwen3.8-27B GGUF; no cloud) received ONLY
`GENERATION_GUIDE.md` v2 plus 8 short prompts on subjects never used in rounds 1–2. It generated all 8
cards, ran the guide's verify loop (encode→decode→render(info=)→checks.py audit), and iterated per its own
critique until stopped by session timeout mid-fix-loop; the parent agent (Sage) completed independent
review and the remaining fixes. Full per-card record: `gen/blindtest/RESULTS.md`.

## 1. First-pass comparison vs round 2

| Metric | Round 2 set (n1–n12, guide v1-era habits) | Blind test (b1–b8, guide v2 only) |
|--------|-------------------------------------------|-----------------------------------|
| Cards with first-pass defects | **12/12** — systematic table overflow on every card (DEFAULT_STATE tsize=20 inherited; no explicit `size=`), plus state leak into tables/captions (n7/n8), collision + margin (n3, n12) | **2/8 true defects**: b4 talign leak (grind note off-canvas), b7 rail label onto box borders. No systematic class — every table was built with measured widths + explicit size + pre-call style reset |
| Machine-audit clean on first pass | 0/12 (all failed `check_table_fit` at effective tsize) | **4/8** (b1, b2, b3, b5); 6/8 had no true visual defect in the initial render (b6/b8 flags were all transform noise — see §4) |
| Defects caught by the agent's own critique loop before independent review | n/a (round 2 was generated pre-loop; fixes came from external QA) | b4 talign leak fixed in its iter-2; b6 coordinate adjust in its iter-1. **3 defects slipped past** it (b4 badge collision, b4 chip occlusion, b7 label — all WARNs or transform-blind-spot; child triage counted FAILs only) |
| Max iterations to a clean card | 5 (round-1 history, b7 benchmark) | **3** (b4: child 2 + parent 1); five cards zero |

**Reading.** The two systematic round-2 failure classes — table text overflow from inherited tsize and
state leaking into tables/captions — did not recur at all. That is exactly what guide v2's explicit rules
target ("always pass explicit `size=` to `table()`", "style reset immediately before every table/text
block", the `common.text_w` measured-width helper, machine audit inside the loop). The residual first-pass
defects were individual layout miscalculations (one alignment state, one unmeasured label width), i.e. the
class of error the render→critique loop exists to catch — and both were flagged by the machine audit on
pass 1.

## 2. Creativity / toolbox breadth (the "could you make this in Paint?" bar)

- **Paint test: no, for all 8/8** (rounds 1–2 corpus was effectively yes).
- Gradients on 6/8 cards (lingrad sky ×4, radgrad glow/sun/dial/moon ×5); the two gradient-free subjects
  (b4 coffee guide, b7 schematic) are flat-color by design intent.
- First uses in the corpus: **animation** (b1 obj+opacity track), **audio chunk** (b1 CW of K2XYZ),
  **curved text on a path** (b8 arched title), **pattern tile background** (b7 dot-grid paper),
  repeat/repeat-grid starfields ×3, hatch fills ×2, group transforms ×4.
- Every card met the ≥3 non-trivial-techniques rule (avg 4.1).

## 3. What guide v2 got right / still missing

Worked: explicit-size tables, pre-table state resets, measured text widths before placement, machine audit
inside the loop (both true first-pass defects were machine-flagged on pass 1), per-card full-res vision
discipline at review time.

Still missing (controls to add):
- **WARNs are not blocking in agent triage.** The child treated only FAILs as defects; all three slipped
  defects were WARNs or blind spots. Guide should say: *any WARN must be resolved or explicitly waived with
  a zoom-verified reason before the card is declared done.*
- **Raw-coordinate auditing** (below) both produced false alarms and hid one real collision.

## 4. Checker limitation found by the blind test — group transforms

`checks.py` v2 audits raw op coordinates, but `group(translate/rotate/scale)` content only has meaning in
canvas space after the transform is applied. Consequences observed:

- **False FAIL/WARN (7 flags across b4/b6/b8):** chip rect at local (0,0)/(10,10) and its labels flagged as
  off-canvas or on-edge; diamond marker raw rect (−4,−4,8,8) flagged outside canvas. Every one was verified
  by zoom vision to render correctly inside the canvas.
- **Hidden true defect:** b4's grind note ran under the rotated chip's corner — undetectable in raw coords
  because the two ops never intersect locally; they only collide after the group transform is applied.

**Fix (implemented in this commit):** `gen/checks.py` now tracks PUSH/POP + TRANSLATE/SCALE/ROTATE/MATRIX
state while walking the decoded stream — importing the same `mul`/`apply` helpers from `scribe.render` so
checker and renderer cannot drift — and audits every shape/text/table bbox in canvas space. Verified:

- selftest extended to 9 probes (exit 0): a group-translated rect at local (-4,-4) is no longer falsely
  flagged, and a table that only collides *after* its translate is now caught; all original probes still fire.
- Blind-test finals re-audited: **8/8 clean** (b4's title-vs-chip false positive gone).
- Old 36-card corpus re-audited: failures dropped **19 → 10**; every remaining failure is a real, documented
  defect class (off-canvas text/shapes, cell overflow — and the n7 WIDTH=24 smear is still caught), i.e. the
  fix removed false positives without losing any true detection.

**Residual, now fixed (follow-up commit):** axis-aligned bboxes of *rotated* rects overestimated their
footprint — b4's final grind note (verified collision-free by vision) raised a WARN-level graze with the
chip's rotated corner. The checker now audits every shape/text/table by its TRUE canvas-space polygon:
exact 4 corners for rects and text, 32-gons for circles/ellipses, sampled arcs for their actual sweep,
with Sutherland–Hodgman clipping for convex pairs (AABB fallback only when a non-convex polygon is
involved). Verified: new selftest probe reproduces b4's exact geometry and passes with zero warnings;
b4 final re-audits 0 failures / 0 warnings; old corpus failure set unchanged (same 10 real defects).
OBJ/OBJ_END animation pivots remain out of scope (static frame only); gradient-filled shapes remain
excluded from overlap checking as before.

## 5. Verdict

Guide v2 + checks.py v2 moved first-pass quality from **0/12 clean** (round 2) to **4–6/8 clean with only
2 true defects**, eliminated both systematic failure classes, and produced a corpus that fails the Paint
test on every card — including format features (animation, audio, curved text, patterns) no prior round had
touched. Remaining work is checker-side (transform tracking), not generator-side.
