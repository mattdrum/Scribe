# PROGRESS — AI generation of SCRIBE cards (Sage)

Live log for fresh-session pickup. Newest entries at the bottom. All numbers from commands actually run.

## Baseline
- Repo: /home/mdrummonds/Scribe (clone of https://github.com/mattdrum/Scribe.git, main)
- Local HEAD (work base): 94b7ab5cbc7a03f83283d94d6d677fa0c91ebf62
- origin/main at resume: da3dea050ec7e61d22bc24ccae195bbec6cc6656 (newer; #101 privacy-check fix in flight).
  Decision: keep working on 94b7ab5 so round-1 numbers stay comparable; forward-merge main only when opening a draft PR.
- Venv: .venv-scribe (uv, py3.12), package installed editable from repo root; CLI at .venv-scribe/bin/scribe.
- Budget gate baseline run (2026-12-06): 1281/1281 passed in ~2.4 s.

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
- Class B/C contact sheets generated (gen/sheet_B.png, gen/sheet_C.png); scoring pending.

## Next steps
1. Score class B + C visually; run editor-interaction checks (forms round-trip, TPLREF expansion, links, pages, animation).
2. Round 2: fix a3 (title), a5 (dims on real 3D base via dims.lin()/setup()), a8 (label crowding); rerun all 24.
3. GAPS.md: P1 encoder robustness gap — 2-tuple LIN offset accepted silently, desyncs decode; minimal repro. Plus other silent-acceptance cases found.
4. Iterate to stop condition (visual ≥4 + valid + two consecutive rounds <3% size improvement, or 6 rounds).
5. Deliverables: GENERATION_GUIDE.md, results.csv, gallery/ (+gallery.md), GAPS.md, REPORT.md; final budget gate must be 1281/1281.
