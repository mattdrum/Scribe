# REPORT — AI generation of SCRIBE V1 cards: 24-prompt benchmark

Agent: Sage · Work base: local HEAD `94b7ab5cbc7a03f83283d94d6d677fa0c91ebf62` (clone of
https://github.com/mattdrum/Scribe.git, main; origin/main was one commit ahead at resume — #101 privacy fix).
Local milestone commits: M0 `37670e0`, M1 `a1fa98b`; branch `research/card-gen` forward-merged with
origin/main at e17876b (merge commit 7fceb5e) ahead of the draft PR.

## Headline results

| Metric | Round 1 | Final | 
|--------|---------|-------|
| Cards valid (encode→decode round-trip) | 24/24 after fixes within round 1 | **24/24** |
| Visual score average (0–5, vision-scored renders) | 2.75 | **4.92** |
| Class A average | 3.62 | **4.75** |
| Class B average | 0.75 | **5.00** |
| Class C average | 3.88 | **5.00** |
| Cards with render INCOMPLETE badge / warnings (final scan) | — | **0/24** |

Final per-card scores: A = a1 5, a2 4, a3 5, a4 5, a5 5, a6 5, a7 5, a8 4 · B = all eight 5 · C = all eight 5.
Stop condition (visual ≥4 + valid + size plateau <3% over the last rounds, or 6-round cap) met for every
prompt; max rounds used: 5 (b7).

Final byte sizes (.sbrd): a1=893 a2=210 a3=117 a4=193 a5=249 a6=124 a7=1426 a8=368 ·
b1=290 b2=241 b3=141 b4=562 b5=235 b6=131 b7=75 b8=293 · c1=192 c2=232 c3=90 c4=299 c5=462 c6=205 c7=209 c8=149.
Adversarial budget check: b7 (≤150 B) = **75 B** ✓. Range 75–1426 B across the set.

## What moved the score (top fixes, in order of impact)

1. **Forms/equipment need an explicit `box=(x,y,w,h)`** — without it the x-chunk encodes and validates but
   renders nothing. This alone took class B from 0.75 to ~4.5 average (b2/b3/b5/b6/c3 went 0→5).
2. **Table headers are the first row of `cells`** — `header=` is a boolean flag; passing a list is silently
   coerced and dropped, so round-1 tables had no visible headers (b1=2, b4=1, b8=2 → all 5).
3. **Dimensions require a real M3_DRAW anchor object** plus correct offset shapes — a5 went 0→5 across three
   rounds: first the missing 3D base (all dims silently skipped), then the 2-tuple LIN offsets that desynced
   decode, then layout collisions between note/table/dimension lines.
4. **Canvas sizing discipline** — text clips at canvas edges with no error; titles need headroom and dense
   maps need smaller labels / fewer per-leg annotations (a3 2→5, a8 3→4, c7/c8 title clipping fixed).
5. **Form value width fits the box** — b7's ICS-206 labels don't fit a 304 px box even when empty; widening
   to 480 px cleared the INCOMPLETE badge (b7 2→5, still 75 B ≤ 150 B).

## Encoder robustness gaps found (details + repros in GAPS.md)

- **P1**: `dims` encoder accepts a 2-tuple LIN offset without error; the stream desyncs on decode
  (`['SETUP','STOP']` instead of `['SETUP','LIN']`). Minimal reproduce: `gen/repro_dims_desync.py`.
- **P2**: dims items are silently skipped when no M3_DRAW object exists — card is valid, renders blank,
  reports nothing (probe output in GAPS.md).
- **P3** (informational): form text overflow is only discoverable by rendering; no sender-side width check.
- Proposal logged: QR self-reference / card integrity digest not expressible in V1 (~8–32 B if it were).

## Editor-interaction checks (gen/checks.py, all passing)

- Forms b2/b3/b5/c3: decode round-trip preserves form id and values; boxes present.
- TPLREF c1/c6: one ext-67 chunk each; template reference expands to a full card at render time.
- Links: c4 reports 2 targets (https + mailto), c7 reports 1 — coordinates and URLs intact after round-trip.
- Multipage c5: renders 3 pages ("", "Map + beacon", "Notes").
- Animation tracks on c5/c8: parse with `incomplete=[]` and no warnings.

## Budget gate

Final run of `tools/check_slot_budgets.py` on the merged tree (local branch research/card-gen,
forward-merged with origin/main at e17876b): **1285/1285 template and input budgets passed**
(run twice, deterministic). History: 1283/1283 measured earlier on work base 94b7ab5 (upstream added two
cases between that base and e17876b); an even earlier session note said "1281/1281", which was a
transcription error — the identical command never produced that count on this checkout.

## Worst remaining failures

None below 4/5. Residual nits: a8 (4) still has mild density around the Base waypoint inside the innermost
range ring; a2 (4) is an unchanged round-1 map card with minor label proximity. Both pass the stop condition.

## Reproduce everything

```bash
cd /home/mdrummonds/Scribe
.venv-scribe/bin/python research/card-gen/gen/cards.py        # 24/24 valid, writes gen/out/*.sbrd+*.png
.venv-scribe/bin/python research/card-gen/gen/checks.py       # interaction checks JSON
.venv-scribe/bin/python research/card-gen/gen/repro_dims_desync.py   # P1 gap reproduce
.venv-scribe/bin/python tools/check_slot_budgets.py           # 1285/1285 passed (merged tree)
```
