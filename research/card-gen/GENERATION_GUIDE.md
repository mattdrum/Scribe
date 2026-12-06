# GENERATION GUIDE — producing valid, good-looking SCRIBE V1 cards with an LLM

Version 2 (2026-12-06). Distilled from three benchmark rounds: round 1 = 24 prompts × up to 6 fix
rounds; round 2 = 12 fresh concepts; round 3 = 6 new harder concepts (animated + formal/form-style
layouts) run by a blind child agent. Every rule below was validated by encode → decode round-trip +
render + full-resolution visual review on local HEAD. Byte costs in §toolbox were **measured** with
`gen/probe_toolbox.py` (one instance per feature, file form, delta vs empty canvas) — re-run it if the
encoder changes. The format is frozen: use only what it already supports — never invent opcodes,
relations, or fields.

## 0. Ground rules

1. Build with `from scribe.builder import Builder; b = Builder(W, H)` and return `b.build()`.
   Size W×H to fit content plus margins — text is clipped at the canvas edge with NO error.
2. **Every number you report comes from a command you ran in this session** (size, score, count).
   Quote the command; never transcribe from memory or notes.
3. Sample data: fictional X-suffix calls only (W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH); Newington CT /
   FN31pr for location references. Never real Tennessee locations, EM86 coordinates, or the banned
   sample names in GAPS/REPORT.
4. "Send parameters, not pictures": prefer draw commands over embedded bitmaps; basemaps are never
   sent — the receiver draws them from local cache/online.

## 1. Pre-flight design checklist (do this BEFORE writing any code)

- [ ] **Subject → motif.** Name the main visual in one silhouette phrase ("three notched clover
      lobes on a stem", "sun over two hill layers"). If you can't name it, pick a different subject
      angle — shape fidelity is judged by that silhouette at thumbnail scale.
- [ ] **Canvas first.** Choose W×H for the content; write `Builder(W,H)`. All later layout math uses
      those exact numbers — never an assumed/remembered canvas size (round 2's n3 was laid out for
      720 px on a 640 px canvas).
- [ ] **Layout zones.** Title band / main zone / table-or-data zone, with explicit x,y,w,h and ≥8 px
      margin from all four edges. Tables get their own zone that no other shape enters.
- [ ] **≥3 techniques.** Pick at least three non-trivial techniques from §toolbox suited to the
      subject (a QSL card: gradient sky + radial glow sun + symbol starfield; a log table: pattern
      header band + markers on trend lines + animated cursor). List them and their byte budget now.
- [ ] **Table plan.** For every table: columns, widths computed from measured text width at the
      chosen size (not guessed), explicit `size=` on the call, and a style reset immediately before it.
- [ ] **Text-width plan (dense/formal cards).** Free TEXT glyphs run ~0.94×size per character — far
      wider than intuition. For information-dense or form-style layouts, measure **every** string with
      `scribe.hershey.advance_width(fid, s, size)` before placing it and confirm end-x stays inside its
      column (round 3 r4: one unmeasured margin note overflowed its ruled column by 10 px and escaped
      both the machine audit and the critique pass — measuring only the strings you suspect is not
      enough). TABLE ops are covered by checks.py; free text is not.
- [ ] **State-reset plan.** Mark where thick strokes (>2 px) or special fills/text colors end; each
      mark gets an explicit `b.style(...)` reset before body text or tables (§state hygiene).
- [ ] **Data check.** Only allowed sample data present; no real callsigns/locations.

## 2. State hygiene (the #1 round-2 failure class)

SCRIBE streams are **stateful**: fill, stroke, width, tcolor, font, tsize, dash, markers persist
until changed. Two proven traps:

- `render.text()` strokes every glyph at the current `width` — a motif line drawn with `width=12`
  turns later captions into pill-shaped smears and table grids into thick colored blobs (round 2's
  n7/n8). **Rule: after any op that sets width > 2 or an unusual fill/tcolor, emit an explicit
  `b.style(width=1, ...)` before body text and every table.**
- Defaults are not what you think: `tsize` defaults to **20**, not 12. Tables without explicit
  `size=` render huge and overflow columns (round 2's n9/n11). **Rule: always pass `size=` to
  `table()`** and verify fit with `gen/checks.py`.
- `talign` persists across text ops like everything else — one missed reset re-anchors every later
  text op (left/center/right) and shifts the whole layout silently. checks.py cannot flag it unless
  a shifted label happens to cross a filled shape (round 3 r2: five text ops drifted, caught only by
  luck). **Rule: pass `align=` explicitly on every text op** — or reset talign immediately after any
  block that changes it. Treating it as "set once" is how layouts drift between iterations.

Scope transforms with `with b.group(...)` — they push/pop automatically. Never rely on a default you
haven't checked; if in doubt, set it explicitly.

## 3. Toolbox (measured byte costs)

Baseline empty canvas = 20 B file. Costs below are deltas measured by `gen/probe_toolbox.py`.
A **new custom color** costs +7 B on first use (COLOR op), then free for every later use; a new
canvas background color is +5 B. Reusing palette slots and previously defined colors/gradients is
free — define once, reference everywhere.

| Feature | Measured cost | Notes |
|---|---|---|
| rect / circle / ellipse / line | 9–11 B each | primitives are cheap; compose them |
| rounded rect (r=) | +1 B over rect | |
| arc (90°) | 12 B | full-circle arcs for dials, orbits |
| polyline / polygon (6 pts) | ~20 B (~3.4/pt) | coarse — fine for panels, NOT for organic motifs |
| path cubic ×2 segments | 24 B (12/seg) | the workhorse for curves; `p.cubic(c1,c2,end)` |
| path catmull closed (6 pts) | 22 B | smooth organic outlines from few points |
| text "Hello" @ tsize=20 | 13 B (+4 per font/size change) | glyphs stroked at current width — see §2 |
| texpath on a cubic curve | ~29 B total | curved titles, labels along routes |
| table (3 rows × 2 cols, size=9) | 28 B (~7/row + header styling) | explicit `size=` always; fit-checked by checks.py |
| form field slot | 9 B each | forms/equip x-chunks need `box=` or render nothing |
| linear gradient (2 stops, new colors) + filled rect | 36 B → **~15–20 B for the gradient itself** | skies, waterfalls, depth fades — define once |
| radial gradient + circle | 28 B | suns, moons, glows, lens flares |
| hatch fill (diagonal) def + rect | 24 B → **~7 B per pattern def** | texture: ripples, fabric, terrain shading |
| pattern tile (dot grid 16×16) def + rect | 21 B → **~4–5 B per pattern def — cheapest fill in the format** | starfields-as-fill, confetti paper, water |
| alpha state + shape | ~12 B total | layered silhouettes / soft halos (stack alphas) |
| dash state + line | 16 B | dashed routes, borders, "cut here" lines |
| markers (arrow ends) + line | 16 B | flow direction on schematic paths |
| group transform (translate+rotate) rect | 18 B → ~8 B per scoped element | tilted signs, rotated motifs, auto push/pop |
| symbol def (10-pt star) + use ×3 | 59 B → **~29 B def + ~10 B/use** | repeat any motif: clover leaves, snowflakes, stars |
| repeat context ×5 circles | 15 B → **~2–3 B per instance** | tick marks, confetti, starfields — nearly free |
| clip rect + shape | 14 B | mask motifs into shapes (roundel windows) |
| QR code (short data) | 14 B, grows with payload | links, contact info |
| link rect (short URL) | 28 B | clickable regions |
| animation: obj + timeline + track (tx) | 37 B; ~+10–15 per extra track/prop | sweeping needles, moving dots, fades |
| audio: CW "CQ" at t=0 | **13 B** — short sounds are nearly free | callsign beacons, Morse IDs, chimes |
| map: view + 2 waypoints + route + draw_route | 90 B | basemap bytes = 0 (receiver-side) |
| map furniture: rings / scale / north / legend | ~+40–60 B over the base map | `legend()` paints must be resolved slots: pass `b.color("#...")`, not a hex string |
| 3D: extrude + camera + light + draw3d (4-pt profile) | 42 B (+~5/profile pt) | parts, terrain blocks; dims anchor here |
| dims (XOP-64 items on an M3_DRAW part) | ~10–20 B per dimension | offsets are 3-tuples `(kind,x,y)` — a 2-tuple corrupts the stream (GAPS P1); requires a preceding draw3d or renders blank (GAPS P2) |
| image op (2×2 png) | 88 B + full payload | last resort only (§0.4) |
| layer_def + ops on pass 1 | 18 B per layer | paint-order control, masks |
| multi-page (second page, G chunk) | 36 B + page content | stateful documents: QSL + map + log |

### Technique recipes (the "not Paint" list)

Each recipe below is a combination of measured items; costs are the sum. A card that uses ≥3 of
these for its subject clears the §1 technique gate and fails the Paint test.

1. **Gradient sky/sea backdrop** — `lingrad` top→bottom 2–3 stops over the full canvas: ~20–40 B.
   Instant atmosphere; no bitmap needed.
2. **Radial glow (sun/moon/lamp)** — `radgrad` white→color→transparent-ish + circle: ~28–45 B.
   Stack 2 alphas for a soft halo (~+12 B).
3. **Layered silhouettes (hills, trees, crowd)** — 2–3 polygon layers back-to-front with stepping
   fill values and `alpha`: ~15–40 B. Depth from value + alpha, not detail.
4. **Texture fills** — pattern dot/diagonal tile def (~5 B) or hatch (~7 B) on a rect: water ripples,
   grass, fabric, starfield-as-fill. The cheapest "richness" in the format.
5. **Starfield / confetti / snow** — small `symbol` def + `repeat` ×N with jittered positions:
   ~30 B + 2·N. Twenty stars ≈ 70 B total; reads as a night sky, impossible in Paint at that size.
6. **Rotated/tilted elements** — `group(translate=..., rotate=...)`: ~8–18 B per element. Tilted
   signs, angled antennas, dynamic compositions.
7. **Curved title text** — cubic path + `p.text(..., align="mid")`: ~29 B. Arc titles on roundels,
   labels along routes or orbits.
8. **Animated element** — obj + timeline + track: ~37 B for one property (sweeping waterfall cursor,
   orbiting satellite dot, blinking beacon). One moving element is enough to sell "alive".
9. **Audio ID** — `audio().cw(t, "W1AW")` or text-to-speech: ~13–40 B. A QSL card that *speaks* the
   callsign; a net card with a chime at check-in time.
10. **Map with furniture** — view + waypoints + route (~90 B) + rings/scale/north/legend (+40–60).
    Basemap stays receiver-side: zero bytes of imagery for a real map.
11. **3D part** — extrude + camera(yaw,pitch) + light + draw3d: ~42 B. Enclosures, brackets, terrain;
    dims (§dims footguns) anchor to it.
12. **Multi-page document** — `new_page()`: 36 B + content per page. QSL front / map back / log third.
13. **QR + link pair** — ~42 B: scannable contact block with a clickable region around it.

## 4. Self-critique rubric (score every card, full resolution)

Score each axis 0–2. Judge from the rendered PNG at FULL resolution per card — not just contact
sheets; sub-thumbnail defects (smears, clipped glyphs) hide in sheets.

| Axis | 0 = fail | 1 = passable | 2 = good |
|---|---|---|---|
| **Geometry** | collisions/clipping/overlap anywhere | minor crowding, nothing broken | clean zones, annotations clear of geometry |
| **Legibility** | unreadable text or table overflow | readable at full res only | readable at thumbnail AND full res; good contrast |
| **Shape fidelity** | motif unrecognizable as its subject | recognizable with effort | silhouette reads instantly (the §1 phrase) |
| **State hygiene** | leaks into text/tables (smears, thick grids) | machine checks pass but resets are ad hoc | explicit resets at every state boundary; group-scoped transforms |
| **Margins & edges** | any element <8 px from an edge or past it | ≥8 px everywhere, unbalanced | balanced layout, breathing room |
| **Technique use** | 0–2 techniques / Paint-test = yes (could be made in Paint) | exactly 3, one feels bolted on | ≥3 suited to subject; "Paint?" → no |
| **Byte efficiency** | >50% of bytes in decoration that doesn't serve the subject | reasonable | every technique earns its cost; size proportional to content |

**Pass bar:** all axes ≥1; state hygiene, margins, and technique use must be 2 (machine-verifiable).
Any axis at 0 = automatic fix round. Log each score per card in results.csv — "valid" is not "good".

## 5. The required loop: generate → verify → critique → fix

```python
from scribe.format import encode, as_file, decode
from scribe.render import render_png
data = as_file(encode(doc))          # must not raise
d2 = decode(data)                    # round-trip
info = {}
render_png(d2, info=info)            # require: info["incomplete"] == [] and no warnings
```

Then, in order — a card is **not done** until every gate passes:

1. **Machine audit:** `gen/checks.py` (state hygiene at text/table ops, table cell fit vs column
   widths at the effective tsize/font, edge margins ≥8 px, bbox overlaps between tables/text and
   panel shapes, dims well-formedness + M3_DRAW anchor). Green or fix.
2. **Full-resolution vision critique** of each card against the §4 rubric — every axis, written out
   per card before moving on. This is where shape fidelity and "Paint?" get judged; machine checks
   cannot see a two-leaf shamrock. For any text sitting over a gradient/glow (and in EVERY animation
   frame where the glow centers on it), sample the actual pixel color under the label and compute
   contrast — do not eyeball it: round 3 r1's stage labels measured ~2.3:1 under the glow core, which
   reads as "fine" at downscale but fails legibility; the fix was a solid backing chip behind each
   label (a few rects, ~+30 B). checks.py does not model contrast or thin-line crossings — these two
   classes are yours to catch.
3. **Fix everything found**, re-render, re-audit.

**Stopping rule:** stop when the pass bar holds AND two consecutive rounds find zero new defects —
or after 4 iterations, whichever first. If you hit the iteration cap with failures remaining, do not
declare done: log the residue in GAPS.md and report it honestly (defect, why it persists, what would
fix it). A card that is "valid but ugly" is a failed deliverable for this project's purpose.

## 6. Footguns (each one cost a fix round or worse)

- `table(header=[...])` — `header=` is a **boolean flag**; a list coerces to True and your header
  data silently vanishes. Headers are row 0 of `cells`.
- Table `tsize` defaults to **20**. Always pass `size=`; verify fit (checks.py does).
- Symbol ids, animation object ids, field fids are **bare ints** — no name tables:
  `b.symbol(1) ... b.use(1, x, y)`; `with b.obj(1, pivot):` + `b.track(1, "tx", ...)`.
- `maps.legend()` paints must be resolved slots: pass `b.color("#ff0000")`, not a hex string.
- `style(font=...)` takes an **int font id** (index into `FONTS`), not a name.
- Dims offsets are 3-tuples `(kind, x, y)`; a 2-tuple is silently accepted and desyncs the stream
  (GAPS P1). Dims with no preceding M3_DRAW render blank with no warning (GAPS P2).
- Forms/equipment x-chunks without `box=` encode fine and render nothing. Form lines wider than the
  box are dropped at render time with an INCOMPLETE badge — only visible after rendering; widen or
  shorten values, then re-render.
- Text glyphs stroke at the current line width (§2). Thick motif strokes near text = smears.
- `repeat()` instance kwargs are **`dx/dy/drot_deg`** — anything else (e.g. `dty`) is a TypeError,
  not a silent no-op; read the signature before your first use.
- Animation TRACK key times must be **strictly increasing**. For hold-then-jump motion emit distinct
  keys with repeated *values* (`(0,-170),(4,-170),(8,0)`), never duplicate times — duplicates make
  the builder reject or mis-order the track.
- Canvas background color: `Builder(W,H,bg="#1a1026")` costs +5 B and is worth it for contrast.

## 7. System prompt for a fresh generating agent (paste this whole block)

```
You generate SCRIBE V1 cards (.sbrd) with the Python builder library, following GENERATION_GUIDE.md
v2 exactly. Hard rules:
1. Pre-flight first (§1): silhouette phrase, canvas from Builder(W,H), layout zones with ≥8 px
   margins, ≥3 techniques chosen from §toolbox with byte budget, table plan (explicit size=, widths
   measured), state-reset plan; for dense/formal cards a text-width plan — measure every free-text
   string with scribe.hershey.advance_width() before placing it. Write the checklist result in a
   comment before code.
2. State hygiene (§2): after any width>2 or unusual fill/tcolor op, emit explicit b.style(width=1,...)
   before body text and every table; always pass size= to table(); scope transforms with group();
   pass align= explicitly on every text op (talign persists — never rely on it).
3. Use ≥3 non-trivial techniques suited to the subject (recipes in §3); aim for "could you make this
   in Paint?" → no. New colors cost 7 B each on first use — define once, reuse.
4. Verify loop (§5): encode→decode round-trip; render with info= and require incomplete==[]; run
   gen/checks.py (state hygiene, table fit, edges, overlaps); full-resolution rubric critique (§4)
   per card, all axes written out; for text over glows/gradients sample pixels under the label in
   every relevant animation frame and fix contrast with backing chips if <~4.5:1; fix everything;
   stop only on the stopping rule.
5. Footguns (§6): header= is a boolean flag; tsize defaults to 20; symbol/obj ids are ints; legend
   paints are resolved slots (b.color(...)); font= is an int id; dims offsets are 3-tuples and need a
   preceding draw3d; forms/equip need box=.
6. Sample data: fictional X-suffix calls only (W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH); Newington CT /
   FN31pr for locations. No real Tennessee places, no EM86 coordinates.
7. Report only numbers from commands you ran, with the command quoted. A card is done when machine
   checks + full-res rubric pass — not when it decodes.
```
