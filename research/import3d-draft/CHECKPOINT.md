# Checkpoint (executor, 3D import / library / M3_PRIM)

- 18:4x paint granularity measurement done earlier (out/paint_granularity.json; group column invalid: each face was its own group -> redo with named groups/regions)
- prims.py: fillet box now emits bottom before top (matches plain box).
- library/prim_face_order.py: proposed canonical M3_PRIM face order aligned with textures ADR §8.4 (lathe/extrude rules); wedge re-ordered to front(+x), back(-x), bottom, slope, back-face.
- TODO: library paint plans w/ named groups; compounds costs + explode; library contact sheet; primitives sheet; glass/glow sheet; design record; draft branch push.
- paint_plans.py written (out/paint_granularity_v2.json): library entries with named groups; imported meshes with paint regions, group-map cost counted. Finding: without a group map (library models) group form wins for textured defaults; for imported meshes the group map costs as much as facet-RLE, so facet forms win.
- compounds: library/compound_cost.py (library body, card ref, inline flattened, explode). Sheets: library_sheet.py -> out/library_contact_sheet.png, out/primitives_contact_sheet.png; compound_sheet.py -> out/compound_glass_glow_sheet.png
- glow: library/glowflags.py (flags list at end of M3PAINT body)
- library summary: library/library_costs.py -> out/library_summary.json
- draft branch worktree: /workspace/wt-import3d on draft/import3d-library (from origin/main)
- design record draft: library/DESIGN-RECORD-DRAFT.md
