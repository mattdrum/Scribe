# Symbol audit re-check — 2026-12-06

Re-check of the [#95 visual audit](https://github.com/mattdrum/Scribe/pull/95) redraw candidates and remaining black fills or outlines, per the [PR #140 symbol follow-ups](https://github.com/mattdrum/Scribe/pull/140). Base: `main` at `da3dea0`. Draft [#141](https://github.com/mattdrum/Scribe/pull/141) (compact Yagi/repeater separation) is not in this base and is out of scope here.

## Scope

- The three #95 redraw candidates: dish antenna, fire truck, food waypoint (registered IDs 544, 547, 555).
- Remaining black fills or outlines after the theme-aware ink work landed in [#97](https://github.com/mattdrum/Scribe/pull/97) and [#101](https://github.com/mattdrum/Scribe/pull/101): the library-9 SCHEM expander forced-black issue and USE 277 (junction).
- Non-black weak paints recorded by the audit (blue-on-black and navy-on-black flags, other dark-map linework) are outside this re-check's wording and remain as originally recorded.

## Method

Each candidate was drawn on both theme papers at three sizes through the Rust receiver renderer (`render_doc` → SVG → resvg raster), the same decode-and-render path the WASM preview uses:

- Light paper `#ffffff`, ink reference `#1b2733` (theme *modern*).
- Dark paper `#111820`, ink reference `#e6edf3` (theme *dark*).
- Waypoint symbols at 8, 16 and 32 units against the native 32-unit box; junction at the same three sizes.

Contrast is measured as the maximum per-channel deviation from the paper colour over the central quarter of each render (765 = full inversion). The Python reference renderer (Cairo) was unavailable in this environment, so pixel evidence comes from the Rust receiver instead; for the SCHEM ink question the SVG output itself is exact and was inspected directly.

`mapsyms.py` has no changes since the audit commit `aceb8cc`, so any difference from the original verdicts can only come from renderer-side work (#97/#101), not artwork edits.

## Results

| Candidate | Light paper | Dark paper | Original #95 verdict | Re-check outcome |
|---|---:|---:|---|---|
| Dish antenna (544) | 765 — full contrast | **73 — black artwork, ~9% of range** | Redraw | **Still fails on dark paper. Carry forward.** |
| Fire truck (547) | 765 | 692 — red and white body visible; black outline lost | Redraw (shape: "striped box on wheels") | Passes the background test on both papers. The shape complaint is unchanged because the artwork is unchanged. Carry forward as a design question, not a contrast failure. |
| Food waypoint (555) | 765 | 692 — white plate rim visible; inner black lines lost | Redraw (shape: "III in a plate") | Same treatment as fire truck: passes the background test, shape complaint unchanged. Carry forward as a design question. |
| USE 277 junction | 498–765 by size | **45–73 — black dot on dark paper** | Fix (explicit palette-black fill) | **Still fails on dark paper. Carry forward.** This is the only non-SCHEM black-paint row left in the inventory. |
| SCHEM library parts (library 9) | `#1b2733` ink | `#e6edf3` ink | Fix (expander forced palette black; bodies disappeared on dark paper) | **Resolved.** The expander is theme-aware in both renderers: the Rust receiver emits light ink on dark paper and dark ink on light paper, and the Python expander carries the caller ink. Verified end-to-end with a resistor + npn sample document rendered on both papers. |

Pixel detail for the failing cases (dark paper `#111820`): the dish's largest render contains only black `(0,0,0)` and near-black antialiasing in its central region — 104 pure-black pixels at size 32; the junction dot is likewise pure black. Neither reads as a mark on the dark map.

The fire truck and food keep their recognisable colour content (red `#ff0000`, white `#ffffff`) on dark paper; only their black linework drops out, which matches the audit's "black linework … weak on the dark map" note rather than a body-disappearance failure.

## Evidence

[contact-sheet.png](recheck-2026-12/contact-sheet.png) — five rows (dish / fire truck / food / junction / schematic), six columns per row: light paper at 8, 16, 32 units, then dark paper at the same sizes. The schematic row shows the resistor + npn sample on light paper (left three tiles) and dark paper (right three).

## WIDTH hold

No default `WIDTH` change is made here, and nothing in this re-check moves toward `WIDTH` 2. ADR 0047 does not exist on main (`docs/adr/` ends at 0046), so the hold stands until it is proposed and decided.

## Verification

- `python tools/check_slot_budgets.py`: **1,281/1,281** template and input budgets passed (unchanged from base).
- Python suite (`pytest scribe/tests scribe/scribe/transport/tests`), run locally at this head: 931 passed, 9 skipped, 170 failed — every failure is `ModuleNotFoundError: No module named 'cairo'` (no Cairo headers in this environment). Note for the integrator: on hosted CI the base commit `da3dea0` already reports its `pytest` check as **failed** while build, core, desktop, Android and deploy are green, so that red state predates this re-check. This PR adds no code, so it cannot affect the suite either way.
- No format changes: this re-check adds documentation and one evidence image only; no registered bodies, hashes, waypoint IDs or wire-format bytes change.
