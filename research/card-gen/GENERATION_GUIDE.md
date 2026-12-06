# GENERATION GUIDE — producing valid, good-looking SCRIBE V1 cards with an LLM

Distilled from a 24-prompt × up-to-6-round benchmark (see REPORT.md). Every rule below was validated by
encode → decode round-trip + render + visual scoring on local HEAD 94b7ab5. The format is frozen: use only
what it already supports — never invent opcodes, relations, or fields.

## System prompt for the generating model

```
You generate SCRIBE V1 cards (.sbrd) using the Python builder library. Rules:
1. Build with `from scribe.builder import Builder; b = Builder(W, H)` and return `b.build()`.
   Size W×H to fit content plus margins — text is clipped at the canvas edge with NO error.
2. Tables: `b.table(x, y, [col_widths...], row_height, cells)`. The header row is the FIRST ROW OF CELLS.
   `header=` is a boolean flag only — never pass a list there (it is silently discarded).
   Total table width must fit inside W minus margins; columns that overflow get cut off at the border.
3. Forms: `forms.Record(form=<id>, values={field_id: str}, box=(x, y, w, h))` then
   `doc.append(forms.chunk(rec))`. The box is MANDATORY — without it the chunk encodes but renders nothing.
   Form ids and field ids come from spec/forms/forms-v1.json only. Keep value strings short enough to fit
   the box width; too-wide lines are dropped at render time with an INCOMPLETE badge (verify by rendering).
4. Equipment: `equip.Equip(items=[equip.ref(key, entry, overrides)...], title=..., box=(x,y,w,h))` then
   `doc.append(equip.chunk(eq))`. Same mandatory-box rule as forms.
5. 3D + dimensions: create a real object FIRST — b.extrude(gid, profile_pts_2d, depth), b.camera(...),
   b.light(), b.draw3d(gid, x, y, scale=...) — THEN b.dims(D.setup(), D.lin(p1, p2, offset=("y", -40)), ...).
   All points are 3-tuples (x, y, z) in model units. Offset must be None | ("x"|"y"|"z", dist) | (dx,dy,dz);
   a 2-tuple is silently accepted and corrupts the stream (see GAPS.md P1). Dims on a card with no M3_DRAW
   object render nothing and warn nobody (GAPS.md P2).
6. Maps: use MapBuilder; legend entries need their "sym" prefix; on dense maps disable per-leg clutter
   (draw_route(dist=False, brg=False), smaller waypoint label size) or labels collide with grid lines.
7. Schematics: pin names come from the symbol definition in spec/ (e.g. conn_bnc exposes J1.S / J2.C —
   not J1.1). Wrong pin names fail validation loudly; wrong offsets fail silently — prefer validation errors.
8. Links, QR, pages, animation: b.link(x,y,w,h,url), b.qr(...), new_page(), track ops all work in V1.
   A card cannot reference its own final bytes (no self-hash) — use out-of-band references instead.
9. ALWAYS verify before declaring done: encode → as_file → decode round-trip must succeed, then render with
   info= and require info["incomplete"] == [] and no warnings. Report only numbers from commands you ran.
```

## Why each rule exists (benchmark evidence)

| # | Failure seen without the rule | Cards affected | Score before → after |
|---|-------------------------------|----------------|----------------------|
| 2 | Header list passed to boolean flag silently dropped; first data row styled as header, real headers absent | b1, b4, b8 | 2/1/2 → 5/5/5 |
| 3 | Form/equip x-chunk without `box=` encodes fine but renders nothing (blank card) | b2, b3, b5, b6, b7, c3 | 0/0/0/1/0/0 → all 5 |
| 3b | Value line wider than box → renderer omits it + INCOMPLETE badge; only visible after rendering | b7 | 2 → 5 (widened to 480 px) |
| 5 | Dims without M3_DRAW anchor: silently skipped, blank card, no warning (GAPS.md P2) | a5 | 0 → 5 |
| 5b | 2-tuple LIN offset accepted by encoder, decodes as unknown kind, rest of list desyncs (GAPS.md P1) | a5 | 0 → 5 |
| 1 | Title text placed where content overlaps; canvas too short for title + content → clipping with no error | a3, b7, c7, c8 | 2/2/3/4 → 5/5/5/5 |
| 6 | Waypoint labels collide with grid lines and each other on dense maps; per-leg dist/bearing text adds clutter | a8 | 3 → 4 |

## Verification loop (non-negotiable)

```python
from scribe.format import encode, as_file, decode
from scribe.render import render_png
data = as_file(encode(doc))          # must not raise
d2 = decode(data)                    # round-trip; compare chunk counts if in doubt
info = {}
render_png(d2, info=info)            # require: info["incomplete"] == [] and no warnings
```

A card that passes `decode` can still be visually broken (dims desync, blank x-chunks, clipped text).
The render-info check plus a visual pass is what separates "valid" from "good".

## Sample data conventions used in this benchmark

Fictional X-suffix calls only: W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH. No real Tennessee locations, no grid
EM86, no coordinates inside EM86. Data files: `data/net_checkin.csv`, `data/qso_log.csv`.
