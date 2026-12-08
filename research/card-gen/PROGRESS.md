# PROGRESS — AI generation of SCRIBE cards (Sage)

Live log for fresh-session pickup. Newest entries at the bottom. All numbers from commands actually run.

## Baseline
- Repo: /home/mdrummonds/Scribe (clone of https://github.com/mattdrum/Scribe.git, main)
- Local HEAD (work base): 94b7ab5cbc7a03f83283d94d6d677fa0c91ebf62
- origin/main at resume: da3dea050ec7e61d22bc24ccae195bbec6cc6656 (newer; #101 privacy-check fix in flight).
  Decision: keep working on 94b7ab5 so round-1 numbers stay comparable; forward-merge main only when opening a draft PR.
- Venv: .venv-scribe (uv, py3.12), package installed editable from repo root; CLI at .venv-scribe/bin/scribe.
- Budget gate on this checkout deterministically reports **1283/1283 passed** (run twice, identical). The "1281/1281"
  recorded in an earlier session was a transcription error — no files outside research/card-gen were ever modified here.

## Milestone M0 — round 1 complete (previous session)
- TOOLS.md written before generating anything ✓; prompts.md defines the 24 benchmark requests.
- All 24 cards: encode → validate (round-trip decode) → render PNG → measure. Round-1 bytes:
  a1=893 a2=210 a3=125 a4=193 a5=253 a6=124 a7=1426 a8=381 b1=271 b2=235 b3=135 b4=534
  b5=229 b6=125 b7=71 b8=270 c1=192 c2=232 c3=84 c4=292 c5=450 c6=205 c7=221 c8=162
- Class A visual scores (vision on contact sheet): a1=5 a2=4 a3=2 a4=5 a5=0 a6=5 a7=5 a8=3.
  - a3: title clipped, parts small.
  - a5: dims XOP-64 renders only over the last M3_DRAW (3D) object — card had none → all items skipped;
    plus LIN offsets were 2-tuples where encoder expects ('x'|'y'|'z',dist) or (dx,dy,dz) → stream desyncs on decode.
  - a8: waypoint labels crowd each other and grid lines; route "Total" text clipped at left edge.

## Milestone M1 — benchmark complete, deliverables written (this session)
- Class B/C round-1 scores (vision): b1=2 b2=0 b3=0 b4=1 b5=0 b6=1 b7=0 b8=2; c1=5 c2=5 c3=0 c4=4 c5=5 c6=5 c7=3 c8=4.
  Root causes: form/equip x-chunks need an explicit `box=(x,y,w,h)` or they encode but render nothing;
  table headers must be the first row of `cells` (passing a list to the boolean `header=` flag is silently coerced).
- Round 2: fixed a3/a5/a8 + all B/C box/header issues → re-ran all 24 (valid), re-scored.
  Scores after r2: a3=5, a5=1, a8=2; B: b1–b6,b8=5, b7=2; C: all 5/5.
- Round 3: a5 note/table placement (score 2), a8 de-cluttering — smaller grid, waypoint size 11, route dist/brg off → a8=4.5→4.
- Round 4: a5 canvas 640×500, title y=28, note anchored clear of part → **a5=5**.
- Round 5: b7 — renderer badge "INCOMPLETE: Form text omitted: too wide to fit" (ICS-206 labels don't fit 304px);
  widened card to 480×460, shortened sample values → **b7=5**, still 75 B ≤ 150 B adversarial budget.
- Final state: **24/24 valid; every card visual ≥4/5** (A avg 3.62→4.75, B 0.75→5.00, C 3.88→5.00; overall 2.75→4.92).
  Final bytes: a1=893 a2=210 a3=117 a4=193 a5=249 a6=124 a7=1426 a8=368 b1=290 b2=241 b3=141 b4=562
  b5=235 b6=131 b7=75 b8=293 c1=192 c2=232 c3=90 c4=299 c5=462 c6=205 c7=209 c8=149.
- Editor-interaction checks (gen/checks.py): forms b2/b3/b5/c3 decode round-trip with values preserved;
  TPLREF c1/c6 carry one ext-67 chunk each; links on c4 (2) and c7 (1) report targets; c5 renders 3 pages;
  animation tracks on c5/c8 parse with incomplete=[] and no warnings. Full render scan: **0/24 cards**
  produce an INCOMPLETE badge or warning in the final state.
- GAPS.md written: P1 dims LIN 2-tuple offset silent desync (repro: gen/repro_dims_desync.py, verified output);
  P2 dims without M3_DRAW context render blank with no notice (probe output captured); P3 form-width overflow
  only discoverable by rendering; QR self-reference proposal. Builder footguns (table header= list coercion,
  templates.example() returning slots) documented in GENERATION_GUIDE.md.
- Deliverables: results.csv (24 rows, r1 vs final), gallery/ (24 .sbrd + 24 .png + gallery.md with measured sizes),
  GENERATION_GUIDE.md, GAPS.md, REPORT.md. Final budget gate: **1283/1283 passed** on HEAD 94b7ab5.

## Next steps
- Draft PR: branch `research/card-gen` created, origin/main (e17876b) forward-merged (merge commit 7fceb5e),
  generator re-run on merged tree (24/24 valid, bytes unchanged), budget gate **1285/1285** ×2, final contact
  sheets committed. Push + DRAFT PR pending GitHub auth on this host (no gh CLI / no credentials found).
