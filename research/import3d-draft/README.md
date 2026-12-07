# 3D import, 3D object library, native primitives, compounds, glass/glow (DRAFT prototype)

Draft only: not for merge to main, no tags. Design record: `library/DESIGN-RECORD-DRAFT.md`.

Scripts expect the original layout `/workspace/scribe-02/import3d/` and the SCRIBE Python package at
`/workspace/scribe-ui/scribe` (they add those paths themselves). Texture paint-plan code is read from
`/workspace/scribe-02/textures/paintplan.py` (read only).

How to run (from `/workspace/scribe-02/import3d`):
- `python3 run_import.py` – import budget table -> `out/import_results.json`
- `python3 render_budget_tiles.py` – `out/import_contact_sheet.png`
- `python3 paint_plans.py` – paint granularity -> `out/paint_granularity_v2.json`
- `python3 library_sheet.py` – `out/library_contact_sheet.png`, `out/primitives_contact_sheet.png`
- `python3 compound_sheet.py` – `out/compound_glass_glow_sheet.png`
- `python3 library/compound_cost.py` – compound sizes, explode
- `python3 library/library_costs.py` – library size, Lite subset
- `python3 library/prim_face_order.py` – M3_PRIM face order / groups
- `python3 library/glowflags.py` – glow flags list sizes
