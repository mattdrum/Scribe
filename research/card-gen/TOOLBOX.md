# SCRIBE V1 drawing toolbox — full inventory with measured byte costs + tool gaps

Evidence: every cost below was measured by `gen/probe_toolbox.py` (one instance per feature on a bare
640×520 canvas, file form, delta vs the 20 B empty baseline) and cross-checked against
`spec/appendix-opcodes.md`, `spec/starter/COSTS.md`, `spec/library/COMPACT-COSTS.md`. Re-run the probe
if the encoder changes. A new custom color costs +7 B on first use (COLOR op), then free; a new canvas
background color is +5 B. The 16 standard palette slots are preinstalled (free).

## Primitives & geometry

| Feature | Measured cost | Notes / spec ref |
|---|---|---|
| rect | +10 B | `P u u` |
| rounded rect | +11 B | r= adds 1 byte |
| circle | +9 B | cheapest shape |
| ellipse | +10 B | |
| line / polyline (6 pt) | +11 / ~+20 B | ~3.4 B per extra point |
| polygon closed (6 pt) | ~+20 B | coarse — panels, not organic motifs |
| arc (90°) | +12 B | `P u s s`, 1/1024-turn angles; dials/orbits |
| path cubic ×2 segments | +24 B (12/seg) | the curve workhorse (`p.cubic`) |
| path catmull closed (6 pt) | +22 B | smooth organic outlines from few points |
| clip rect + shape | +14 B | masks motifs into windows |

## Paint, state & effects

| Feature | Measured cost | Notes |
|---|---|---|
| new custom color (first use) | +7 B | COLOR op; reuse is free |
| canvas bg color | +5 B | `Builder(W,H,bg=...)` |
| linear gradient def (2 stops, 2 new colors) | ~+15–20 B for the def (+rect fill measured at +36 total) | skies/waterfalls/depth; define once |
| radial gradient def + circle | +28 B total | suns/moons/glows |
| hatch def (diagonal, 7 styles: - / \ + x dots …) | ~+7 B per def (+rect = +24 total) | only via `b.pal.hatch(...)` — no direct op helper |
| pattern tile def (16×16 dot grid) | **~+4–5 B per def** (+rect = +21 total) — cheapest fill in the format | only via `b.pal.pattern(w,h,ops)`; ops are raw op tuples |
| alpha state | ~+2 B over a plain shape (measured +12 for alpha+colored rect) | layered silhouettes / halos by stacking |
| dash state | ~+5 B (dash list length dependent) | dashed routes/borders |
| markers (arrow ends, size 8) | ~+5 B | flow direction on paths/lines |

## Text & tables

| Feature | Measured cost | Notes |
|---|---|---|
| text "Hello" @ tsize=20 | +13 B | glyphs stroke at current line width (render.py L958) — state leak vector |
| font change + size change on text | +4 B | `style(font=<int id>)` — FONTS index, not a name; 14 standard Hershey fonts incl. scripts/cursive |
| texpath (text along cubic path) | ~+29 B total | curved titles/labels; consumes the path (`p.text(...)`) |
| table (3×2, size=9) | +28 B (~7/row) | `header=` is a boolean flag — headers are row 0 of cells; tsize defaults to **20** if not passed |
| form field slot | +9 B each | forms/equip x-chunks need `box=` or render nothing (INCOMPLETE badge on overflow lines) |

## Composition & reuse

| Feature | Measured cost | Notes |
|---|---|---|
| group transform (translate+rotate) rect | ~+8–18 B per scoped element | auto push/pop; the safe way to scope state/transforms |
| symbol def (10-pt star) + use ×3 | +59 B → **~29 B def + ~10 B/use** | ids are bare ints, no name table (`b.symbol(1)` … `b.use(1,x,y,scale=…)`) |
| repeat context ×5 circles | +15 B → **~2–3 B per instance** | tick marks/confetti/starfields — nearly free repetition |
| layer_def + ops on pass 1 | +18 B per layer | paint-order control / masks |
| multi-page (second page, G chunk) | +36 B + page content | stateful documents |

## Interaction & media

| Feature | Measured cost | Notes |
|---|---|---|
| QR code (short data) | +14 B, grows with payload/module size | `b.qr(x,y,module,data)` |
| link rect (short URL) | +28 B | clickable regions; renderer reports targets in info["links"] |
| animation: obj + timeline(3s) + track(tx) | +37 B; ~+10–15 per extra property/track | object ids are bare ints (`b.obj(1, pivot)`); ease names from format.EASE |
| audio: CW "CQ" at t=0 | **+13 B** — short sounds nearly free | `a = b.audio(); a.cw(t, text)`; A-chunk; TTS available too (audio.py) |

## Maps & 3D

| Feature | Measured cost | Notes |
|---|---|---|
| map view + 2 waypoints + route + draw_route | +90 B | basemap bytes = **0** — receiver draws from local cache/online ("send parameters, not pictures") |
| map furniture: rings / scale bar / north arrow / legend | ~+40–60 B over base map | `legend()` paints must be resolved slots: pass `b.color("#…")`, not a hex string |
| map extras available in MapBuilder | declination, grid, coord labels, areas, tracks (gtrack), rays, text-on-map | all small; see maps.py L840+ |
| 3D: extrude + camera(yaw,pitch) + light + draw3d (4-pt profile) | +42 B (+~5/profile pt) | mode bits: shade/edges |
| dims items on an M3_DRAW part | ~10–20 B per dimension | XOP 64; offsets must be `None \| ("x"\|"y"\|"z", d) \| (dx,dy,dz)` — a numeric 2-tuple encodes fine and desyncs the stream (GAPS P1); no M3_DRAW anchor → renders blank silently (GAPS P2) |
| image op (2×2 png) | +88 B overhead + full payload | last resort only; prefer draw commands |

## Tool gaps — things the format supports but the builders make awkward

These are real, verified against code (not guesses). None need fixing for this project's purpose; they
are logged so a generating agent doesn't burn rounds rediscovering them. GAPS.md carries the P1/P2 dims
entries and the form-width entry; this table is the full list.

| # | Gap | Evidence | Workaround / cost of workaround |
|---|---|---|---|
| T1 | **ORBIT opcode has no builder method.** Spec defines ORBIT (orbital ellipse + body position) but `builder.py` exposes nothing for it; only the low-level map helpers in maps.py can approximate. | grep ORBIT in scribe/scribe/*.py → zero builder methods | Hand-emit via `b.cur.add("ORBIT", …)` with raw args, or draw an arc+ellipse manually (~12–30 B) |
| T2 | **CHART/DATASET has no high-level helper.** Charts require building DATASET records and CHART ops by hand (no `b.chart()`). | builder.py: no chart method; spec appendix lists CHART + DATASET opcodes | Manual record construction per spec §charts, or draw the curve as a path (~12 B/segment — what round-1 a4 effectively did) |
| T3 | **Hatch/pattern fills only reachable through `b.pal()`.** No direct `b.hatch()` / `b.pattern()`; you must create a palette slot then reference it. | builder.py: hatch/pattern defined on Palette class only | Fine in practice (slot reuse is free), but the two-step API surprises agents — expect a first-pass error if the guide doesn't say so |
| T4 | **`maps.legend()` does not resolve paints.** The "dot"/"line"/"area" entries take paint *slots* (ints); passing a hex string crashes at encode (`u8` on str). | maps.py L985-989 passes non-sym args through raw; probe crashed until `b.color(…)` was passed | Pass `b.color("#hex")`; costs the color's +7 B if new |
| T5 | **Symbol / animation-object ids are bare ints** with no name table — `b.symbol("star")` or `b.obj("o1", …)` crash at encode (`u` on str). | probe_toolbox.py crashed twice on exactly this; SYMDEF/USE/OBJ/TRACK all take `u` | Use integer ids and keep your own mapping in a comment |
| T6 | **`style(font=…)` takes an int font id**, not a name — `font="cursive"` crashes at encode. | probe crashed on string font; FONTS list in format.py is the lookup table | `FONTS.index("cursive")` or hardcode the index (11) with a comment |
| T7 | **Field fids are ints** (`b.field(x, y, 1)`); passing a name crashes. | FIELD op = `P u`; probe crashed on "call" | Keep a fid→name dict in comments |
| T8 | **No bbox/measure API for text.** Column widths and margins must be computed with `hershey.place()` (or by rendering) — there is no `b.text_width()`. This is why table overflow was the round-2 epidemic. | builder.py: no measurement helper; render does its own layout | Use `_, w = hershey.place(font, s, 0, 0, tsize, 0)` (what gen/checks.py now automates) |
| T9 | **State is global and leaky by design** — there is no per-op "reset" flag; the only scoping primitive is `group()` for transforms. Stroke width/fill/tcolor persist across ops until changed. | render.py state machine (st dict carried through all D-chunk ops); round-2 n7/n8 smears are the consequence | Explicit `b.style(width=1, …)` at every boundary; now enforced by gen/checks.py `state_hygiene` |
| T10 | **Canvas size is not re-checked anywhere.** Text/shapes past W/H clip silently with no warning. | render clips at canvas edge (no error path); round-2 n3/n6 off-canvas elements were caught only post-hoc | gen/checks.py `edges` now reads W/H from the decoded doc and fails on violations |

## Post-alpha proposals — ranked (no wire-format changes)

Ranked by (a) severity of the failure mode when unaddressed — silent corruption first — then (b) how
many benchmark rounds/agent iterations each gap burned. All items are builder/encoder/renderer-side;
V1 stays frozen. Costs are line-count estimates from reading the cited code, not effort quotes.

| Rank | Proposal | Evidence / why it ranks here | Est. cost |
|---|---|---|---|
| 1 | **Validate dims LIN offset in `dims.encode_items()`** (reject anything but `None`, `("x"\|"y"\|"z", d)`, or a 3-tuple with `ValueError`) — GAPS P1 | The only verified path that silently *corrupts* an otherwise valid card: round-1 a5 scored 0/5, every dimension gone, no diagnostic anywhere. Worst severity-per-line in the list. | ~10 lines |
| 2 | **`maps.legend()` auto-resolves paints** (hex str → `b.color()` slot) — T4 | Crashes at encode (`u8` on str); burned a probe iteration and will burn every agent that reads the spec's example literally. Same shape as ranks 5–7 but crashes, not just surprises. | ~10 lines |
| 3 | **Warn when dims items are skipped for lack of M3_DRAW** (renderer notice / INCOMPLETE) — GAPS P2 | Silent blank render: card encodes + validates fine, dimensions simply don't exist on screen. A one-line warning in the renderer closes it. | ~5 lines |
| 4 | **Off-canvas diagnostics**: `render`/`scribe info` reports ops whose footprint leaves W/H — T10 | Round-2 n3/n6 off-canvas elements were caught only post-hoc by vision; the format clips silently. Warning-only, zero behavior change for correct cards. (gen/checks.py covers it out-of-band today.) | ~15 lines |
| 5 | **`b.text_width(s, font=, size=)` measurement helper** wrapping `hershey.place()` — T8 | Root cause of the round-2 table-overflow epidemic (0/12 clean): agents cannot measure text without reaching into `scribe.hershey`. Also enables builder-side cell-fit warnings. Biggest first-pass-quality lever in the list. | ~5 lines + docs |
| 6 | **Name-string resolution for bare-int ids**: symbols, fonts, field fids — T5/T6/T7 | Three separate encode-time crash sites with one shape (`u` on str); each cost a probe iteration. A small name→int resolver in the builder (FONTS table already exists) removes the whole class; keep int passthrough for back-compat. | ~20 lines |
| 7 | **Direct `b.hatch()` / `b.pattern()` helpers** as thin wrappers over `b.pal` — T3 | Two-step palette-slot API surprises agents (first-pass error expected without a guide note). Wrapper is trivial; keeps the slot-reuse economics unchanged. | ~10 lines |
| 8 | **`b.orbit(...)` builder method for the ORBIT opcode** — T1 | Spec-defined, zero builder exposure; satellite/orbital cards (round-2 n2) must hand-draw ellipse+body or emit raw ops. Format already supports it — pure builder gap. | ~15 lines |
| 9 | **`b.chart(...)` high-level DATASET/CHART helper** — T2 | Round-1 a4 drew its 30-point curve as path segments (~12 B/seg) because no chart helper exists; a dataset-based chart is both cheaper and semantically correct. Larger build, so ranked below the cheap wins. | ~60–80 lines |
| 10 | **Scoped-style context manager** (`with b.style(width=1):` auto-restores on exit) — T9 | State leaks are by-design (global st dict); round-2 n7/n8 smears followed. A builder-side save/restore makes hygiene structural instead of disciplinary; gen/checks.py's `state_hygiene` remains the backstop. | ~15 lines |

Suggested order: 1–4 in one small "silent-failure" patch (all diagnostics/validation, no behavior
change for correct cards), then 5+6 as an agent-ergonomics pass, 7–10 whenever a card need surfaces.

## What is NOT in V1 (do not attempt)

- No bitmap filters (blur/gradient-maps), no per-pixel effects — gradients/hatch/pattern are the full
  texture vocabulary.
- No self-reference: a card cannot embed its own final bytes/hash (use out-of-band references).
- No interactivity beyond: links, QR, forms/equipment slots, animation timelines, audio, multi-page.
