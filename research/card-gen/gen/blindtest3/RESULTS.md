# BLIND TEST ROUND 3 — RESULTS (in progress)

Cards: r1 garden growth (animated), r2 storm dashboard (animated), r3 event board (animated+formal),
r4 exam study sheet (formal), r5 operator certificate (formal), r6 aurora over shack (static + table).

## r1 — Shack garden growth card (ANIMATED)

- **prompt (verbatim):** 'Shack garden growth card — a plant motif that grows through seed → sprout → bloom stages while a sun traces an arc across the sky; month labels along a timeline strip at the bottom. ANIMATED.'
- **pre-flight:** silhouette phrase: "three soil patches holding seed-mound, two-leaf sprout and bloomed stem with eight-petal flower; arcing sun above; month strip below". Canvas 640×560 (Builder(640,560)). Zones: title band y12–56; sky/main x16–624 y60–472; timeline strip x16–624 y496–536. Techniques + budget: gradient sky backdrop (~30B), radial-glow sun (~45B), layered ground silhouettes (~25B), symbol flower def+use (~60B), animation timeline+3 obj/track sets (~120B). Table plan: no TABLE; month labels TEXT size=9 centered per 50.67px cell. State-reset plan: explicit style(width=1) after each width=4 stem, before all text; every text op passes size/font/tcolor/align.
- **first-pass defects (v1 rendered PNG):** (1) red month-cursor triangle MISSING in all frames — I drew it with `polyline` which is an open path and never fills; only a polygon fills. Confirmed absent at t=0, 6, 12 by vision. (2) stage-highlight glow ellipse (ry=80, gradient r=85) extended down over the white "SEED" label, washing its contrast slightly. Verified both from rendered pixels, not assumptions.
- **caught-by-own-critique:** cursor → switched to `b.polygon(...)`; glow → shrank to ellipse(320,396,58,70) with gradient r=72 and earlier fade stop (0.55), re-rendered and crop-verified SEED is crisp and triangle sits above JAN/DEC correctly at t=0/t=12. Also investigated a vision claim that the ground strip touched the canvas edges — disproven by full-res edge crop (ground stops 16px inside); no change made, recorded as false positive.
- **iterations:** 3 generate→verify→critique cycles (v1: 2 defects found; v2: fixed + verified, 0 new; v3: confirmation pass, 0 new → stopping rule met).
- **techniques used:** gradient sky backdrop; radial glow (sun halo); layered silhouettes (back hill + soil band); symbol def+use (8-petal flower via repeat-in-symbol); animation (timeline 12s loop + obj/track ×3) — 5 non-trivial.
- **paint test:** no — animated sun arc, cross-stage glow sweep and month cursor cannot be made in Paint; even the static frame needs gradient sky + radial halo + symbol petals.
- **animation check:** properties: obj1 rot −50°→+50° (sun along arc), obj3 tx −170/0/+170 held-in-thirds (stage highlight), obj2 tx 0→557 (month cursor). Frames sampled t=0.0, 6.0, 12.0 → r1_t0/r1_t6/r1_t12.png. Verdict: visible motion in all three properties as designed (sun left→center→right; glow seed→sprout→bloom; cursor JAN→DEC); no artifacts — no missing elements, stray strokes or state bleed in any frame.
- **rubric scores:** geometry 2 · legibility 2 · shape fidelity 2 · state hygiene 2 · margins & edges 2 · technique use 2 · byte efficiency 2 (940 B). **PASS** vs pass bar (all ≥1; hygiene/margins/technique = 2).

---

## r2 — Storm tracking dashboard (ANIMATED)

- **prompt (verbatim):** 'Storm tracking dashboard — a precipitation echo drifting across range rings on a schematic radar display, plus a rain gauge with a moving indicator and the current barometer reading. ANIMATED.'
- **pre-flight:** silhouette phrase: "circular PPI scope with three range rings + green/yellow/red echo blob drifting; vertical rain-gauge tube with sliding pointer; semicircle barometer dial with needle". Canvas 640×520. Zones: title y12–56; scope center (205,285) r=170 → x35..375 y115..455; right column x400..624 (gauge tube x428..458 y110..330 + scale; dial center (540,180) r=52; legend y360..374). Techniques + budget: radial-gradient scope disc (~35B), repeat×12 degree ticks in group at scope center (~35B), markers(end="arrow")+dash drift vector (~20B), animation timeline+obj/track ×5 (echo tx/ty, sweep rot cycle, water ty, pointer ty) (~160B). Table plan: no TABLE; scale labels TEXT size=7 explicit. State-reset plan: dash=(6,4)→reset dash=(); markers set→reset b.markers(); clip only inside group() so CLIPRECT pops; alpha via 8-digit hex (no ALPHA state); every text op gets explicit align (lesson from r1/r2 talign inheritance).
- **first-pass defects (v1 rendered PNG):** ONE class: `talign` STATE INHERITANCE — legend labels LIGHT/MOD/HEAVY were drawn without explicit `align=`, inheriting center-align from the title, so each label was centered on x+20 and its first ~10 px overlapped its own color swatch (checks.py WARN ×3: "TEXT@op165 bbox (422,366,454,372) crosses filled rect (418,360,432,374)"). Same latent inheritance affected range labels 5/10/15 (straddled the vertical crosshair), gauge scale numbers and "980". Verified by decoding ops + geometry; vision at downscale had missed it — machine audit caught what eyes didn't.
- **caught-by-own-critique:** added explicit `align=` to every text op in the card (legend l, range labels l, scale numbers l, 980 r); re-rendered: checks.py now "clean (0 failures, 0 warnings)"; crop-verified legend gap and range-label placement at full res.
- **iterations:** 3 generate→verify→critique cycles (v1: talign defect found via audit; v2: fixed + verified 0 new; v3: end-frame confirmation "no defects" → stopping rule met).
- **techniques used:** radial gradient scope glow; repeat context ×12 (degree ticks); markers+dash drift vector; animation with cycle rotation + multi-object tracks — 4 non-trivial.
- **paint test:** no — rotating sweep, drifting echo and rising gauge pointer are animated; static frame needs radial-gradient disc + nested catmull blob intensities.
- **animation check:** properties: obj4 echo tx 0→90 / ty 0→60 (SE drift); obj5 sweep rot 0→360 cycle=True (one full PPI rotation per loop); obj6+obj7 water/pointer ty 139→104→64 (= level 3.6→5.2→7.0 mm). Frames t=0, 6, 12 → r2_t0/r2_t6/r2_t12.png. Verdict: motion exactly as designed (echo upper-left → center → lower-right; sweep up → down → up; gauge fills to ~7mm with pointer tracking surface); no artifacts in any frame — echo stays inside outer ring, pointer aligned to water line at all three times.
- **rubric scores:** geometry 2 · legibility 2 · shape fidelity 2 (PPI scope reads instantly) · state hygiene 2 (post-fix: every style op explicit or reset) · margins & edges 2 · technique use 2 · byte efficiency 2 (906 B). **PASS**.

---

## r3 — Shack event board (ANIMATED + FORMAL/STRUCTURED LAYOUT)

- **prompt (verbatim):** 'Shack event board — formal split-flap departure-board aesthetic (rows of dark cells), upcoming shack events listed in rows, with an animated highlight bar that sweeps down the rows over the timeline. ANIMATED + FORMAL/STRUCTURED LAYOUT.'
- **pre-flight:** silhouette phrase: "dark split-flap panel: three-column ruled grid of six dark cells per row with hinge seams, header band DATE/EVENT/STATUS, amber highlight bar sweeping down". Canvas 640×520. Zones: title y12–56; frame rect(20,66,600,400) → x20..620 y66..466; header cells y78..102 (DATE x32 w120 | EVENT x160 w310 | STATUS x478 w130); 6 rows h=44 gutter 6, tops y=112+i*50 → last bottom 406; footer text y=436. Techniques + budget: repeat×6 loop drawing all 18 cells + 18 hinge seams (~250B saved), animation stepped highlight sweep obj/track (~90B), layered panel structure frame+header+grid (~60B). Table plan: no TABLE — hand-drawn form-style grid. State-reset plan: no dash/markers/gradient state used; strokes ≤2; every text op explicit size/font/tcolor/align (r2 lesson); highlight alpha via 8-digit hex #f2c14e4d.
- **first-pass defects:** none true — machine gates clean on first pass (730 B, checks "clean (0 failures, 0 warnings)", all frames incomplete=[]). One ALLEGED defect from the t=0 full-frame critique ("EVENT column looks center-aligned, jagged left edge") was investigated with a full-res crop of the middle column and DISPROVEN: all six event strings start on exactly the same vertical axis (align="l" at x=170 as coded) — downscale false positive.
- **caught-by-own-critique:** nothing to fix; one claim disproven by pixel evidence (recorded above). Also pre-empted two footguns before rendering: repeat() kwarg is `dy` not `dty` (TypeError on first run, fixed), and TRACK keys must be strictly increasing in time — my first key-builder emitted duplicate times, restructured to hold+jump pattern.
- **iterations:** 2 generate→verify→critique cycles (one generation; static-frame critique pass + animation-frame pass, both zero new defects → stopping rule met).
- **techniques used:** repeat context ×6 (entire cell grid); animation stepped sweep (duplicate-key hold/jump track); layered panel structure — 3 non-trivial.
- **paint test:** no — the highlight bar animates down the rows; static frame's split-flap seam texture + precise column grid is ledger work, not Paint work.
- **animation check:** property: obj1 ty stepped 0→50→100→150→200→250 (row 1..6), ~2 s per row with 0.05 s jumps over a 12 s loop. Frames t=0, 6, 12 → r3_t0/r3_t6/r3_t12.png. Verdict: bar on row 1 at t=0, exactly row 4 (APR 04) at t=6, exactly row 6 (MAY 02) at t=12; each frame shows a single precisely-aligned bar — no ghosting, double bars or bleed into header/adjacent rows.
- **rubric scores:** geometry 2 · legibility 2 · shape fidelity 2 (split-flap read is immediate) · state hygiene 2 · margins & edges 2 · technique use 2 · byte efficiency 2 (730 B — smallest card of the round). **PASS**.

---

## r4 — Ham license exam study sheet (FORMAL/STRUCTURED LAYOUT, form-style)

- **prompt (verbatim):** 'Ham license exam study sheet — a formal ruled grid of questions and answers with section headers, a score box, and reference margin notes. FORMAL/STRUCTURED LAYOUT (form-style).'
- **pre-flight:** silhouette phrase: "cream ledger page in a double-rule frame: numbered question grid with dotted answer blanks under two section headers, ruled answer-key box bottom-left, right margin column with double-bordered score box and ruled reference notes". Canvas 640×560. Zones: title y12–56; doc frame x20..620 y64..534; content col x32..462 (Section A + B rows, answer-key box); margin col x480..608 (score box rect(484,84,120,76), REF NOTES ruled items, instructor-initials line); vertical divider at x=474. Techniques: repeat context ×4/×3 per-row geometry (~80 B saved), dash-pattern dotted leaders (set/reset pairs), layered document structure with double-bordered score box. No TABLE op — hand-drawn form-style grid. State-reset plan: every text op explicit size/font/tcolor/align (r2 lesson).
- **first-pass defects (v1 rendered PNG):** 3 text overflows — v1 machine FAIL ("TEXT@op133 bbox … outside the 640x560 canvas") plus 2 divider crossings in the question grid. All width-related: unmeasured strings at tsize 9 wider than their columns.
- **caught-by-own-critique:** 3 — pre-measured every string with hershey.place()/advance_width before re-render; all three overflows fixed by shortening/reshaping text, machine audit then clean.
- **iterations (child):** 2 generate→verify→critique cycles.
- **techniques used:** repeat context ×4/×3; dash-pattern leaders; layered document structure — 3 non-trivial.
- **paint test:** no — a hand-ruled ledger with dotted blanks, double-bordered score box and aligned margin column is form work Paint does not do at this fidelity.
- **independent review (parent):** full-res vision found a FOURTH overflow the child's pre-measurement missed: "SSB BANDWIDTH: ~3 kHz" measured 130 px from x=484 → ends x=614, past the ruled column edge x=604 by 10 px (verified with `advance_width(0, s, 7)` = 130.0; zoom-crop vision at first read it as clean — pixel measurement decided). Fixed in blind_r4.py: label shortened to "SSB BW: ~3 kHz" (87.3 px, ends x=571, 32.7 px clearance); re-rendered 1047 B, checks.py clean, zoom-crop verified all four REF NOTES lines fit with margin. Note for the record: thin-line/divider crossings are outside checks.py's model (it audits filled shapes/tables/text) — this class needs vision + measurement.
- **rubric scores:** geometry 2 (post parent fix) · legibility 2 · shape fidelity 2 · state hygiene 2 · margins & edges 2 · technique use 2 · byte efficiency 2 (1047 B). **PASS**.

---

## r5 — Amateur radio operator certificate for K2XYZ (FORMAL/STRUCTURED LAYOUT, form-style)

- **prompt (verbatim):** 'Amateur radio operator certificate document for K2XYZ — ornamental border, typed fields (call sign, class, date), a drawn seal, formal typography. FORMAL/STRUCTURED LAYOUT (form-style).'
- **pre-flight:** silhouette phrase: "parchment certificate in a double-rule frame with corner brackets: centered title block, three typed fields on dotted leaders (call sign / class / date), circular drawn seal with antenna glyph at lower left, signature squiggle over a rule at lower right". Canvas 640×480. Zones per generator header (frame rect(16,16,608,448) + inner bronze rule; title y70..110; fields with dotted leaders x250..490; seal center (170,352); signature squiggle x380..540). Techniques: layered ornamental frame (~40 B), drawn seal motif — concentric circles + antenna glyph + typed call (~45 B), dash-pattern dotted leaders with per-use set/reset (~15 B), catmull signature squiggle (~25 B). All strings pre-measured with hershey.place() before first render.
- **first-pass defects (v1 rendered PNG):** 1 visual-only — field values floated above their dotted leaders and K2XYZ crowded its label; machine audit was clean on v1 (no shape crossings, only positioning taste).
- **caught-by-own-critique:** 1 — repositioned values onto the leader lines and gave K2XYZ clearance; crop-verified after fix.
- **iterations (child):** 3 generate→verify→critique cycles.
- **techniques used:** ornamental frame, drawn seal, dash leaders, catmull squiggle — 4 non-trivial.
- **paint test:** no — the drawn seal with concentric rings + antenna glyph plus dotted-leader form fields is beyond Paint's primitives at this fidelity.
- **independent review (parent):** full-res vision: CLEAN — values sit on leaders, K2XYZ clear of label and leader, border intact, seal geometry clean, typography hierarchy readable. No changes needed; 564 B, checks.py clean.
- **rubric scores:** geometry 2 · legibility 2 · shape fidelity 2 (certificate reads instantly) · state hygiene 2 · margins & edges 2 · technique use 2 · byte efficiency 2 (564 B — second-smallest of the round). **PASS**.

---

## r6 — Aurora over the shack roofline at Newington CT (static + table)

- **prompt (verbatim):** 'Aurora over the shack roofline at Newington CT — layered building silhouettes under an aurora glow in the night sky with stars; small table of best viewing hours for March.'
- **pre-flight:** per generator header (written by child, executed by parent): night-sky gradient, catmull aurora ribbons, symbol starfield ×14, layered building silhouettes, TABLE op for March viewing hours. Canvas 640×520.
- **first-pass defects (v1 rendered PNG):** none — the generator (written but never executed by the child before its iteration cap) ran clean on the parent's first execution: encode→decode round-trip OK, render incomplete=[] with no warnings, checks.py "clean (0 failures, 0 warnings)", 763 B.
- **caught-by-own-critique:** n/a — zero defects found in the independent full-res review: silhouettes read as distinct depth layers; aurora ribbons flow clear of stars and title without washing anything; starfield even with no clumping or text overlap; viewing-hours table crisp, no cell overflow, fully clear of the illustration; title/subtitle centered with ample margins.
- **iterations (parent):** 1 (single execution + audit + full-res critique — stopping rule met on first pass).
- **techniques used:** gradient night sky; catmull aurora ribbons; symbol starfield ×14; layered silhouettes; TABLE op — 5 non-trivial.
- **paint test:** no — layered depth via value-stepped silhouettes under a ribboned glow with a data table is not Paint work at this size.
- **rubric scores:** geometry 2 · legibility 2 · shape fidelity 2 (roofline + aurora read instantly) · state hygiene 2 · margins & edges 2 · technique use 2 · byte efficiency 2 (763 B). **PASS**.

---

## SET SUMMARY

- **Total iterations:** child ran 13 generate→verify→critique cycles across r1–r5 (3+3+2+2+3); parent added 3 (r4 fix, r1 contrast fix, r6 first run + critique).
- **First-pass defect counts (child's own measurement):** r1 = 2, r2 = 1 class (talign inheritance, 5 text ops), r3 = 0 true (1 alleged, disproven by crop), r4 = 3 overflows (machine FAIL + divider crossings), r5 = 1 visual-only, r6 = n/a at child's cap (ran clean on parent's first execution: 0).
- **Escapes caught only in the parent's independent review:** 2 — (a) r1 stage-label contrast under the glow core measured ~2.3:1 in every focused frame (child had shrunk the glow and crop-verified SEED, but pixel sampling showed all three labels equally affected at their own focus frames; fixed with solid backing chips, +27 B → 967 B); (b) r4 "SSB BANDWIDTH" margin note overflowed its ruled column by 10 px despite the child's pre-measurement pass (fixed: "SSB BW", ends x=571). Both classes are now rules in GENERATION_GUIDE.md v2.
- **Animation verification (parent, frame strips at t=0/6/12):** r1 — sun arc left→center→right, glow sweep SEED→SPROUT→BLOOM, month cursor JAN→JUN→DEC; no artifacts. r2 — echo drifts NW→SE across rings, gauge pointer rises ~3.5→7 mm, sweep rotates; no artifacts, all labels legible in every frame. r3 — highlight bar row 1 → row 4 → row 5 (t=0/6/12), single precisely-aligned bar per frame, no ghosting or bleed. All three PASS on motion + artifact checks.
- **checks.py / guide findings:** no checks.py bugs this round — it correctly caught r2's talign overlap (WARN ×3) and r4's canvas overflow (FAIL). Two documented blind spots confirmed: thin-line/divider crossings and text-over-glow contrast are not modeled; both now carry explicit vision+measurement instructions in the guide (§5.2, §1 text-width plan).
- **Guide feedback applied (v2 addendum):** talign hygiene rule (§2); measure-every-string text-width plan for dense/formal cards (§1); pixel-sampled contrast check with backing-chip remedy for text over glows, in every relevant animation frame (§5.2); repeat() kwarg names and strictly-increasing TRACK key times added to §6 footguns; §7 system prompt updated to match.
- **Overall honest assessment:** the guide v2 held up on the harder material — 3 of 6 cards (r3, r5, r6) were machine-clean on first pass with zero true defects, and every defect that occurred belonged to a class the guide already warned about or now codifies. The two escapes were both "measured-but-incomplete" failures: the child pre-measured but missed one string (r4), and crop-verified one frame while its siblings' focus frames stayed affected (r1). The new rules target exactly that gap — measure EVERY string, sample EVERY relevant frame.
