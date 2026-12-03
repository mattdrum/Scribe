# 0012. Credits and licences live in the app, not in cards or transmissions

**Status:** accepted. Native core and app done; the Python reference renderer is a follow-up. **Spec:** §15.10. **Relates to:** ADR 0006.

**Context.** The receiver draws basemaps and tiles from its own data (ADR 0006). Both renderers then
paint a credit line on the picture: "Natural Earth (public domain)" for the bundled basemap, and the
tile source's credit ("Basemap: USGS The National Map, public domain", "© OpenStreetMap contributors
(ODbL)", OpenTopoMap CC-BY-SA) for raster tiles (`scribe/scribe/render.py` `paint_attributions`,
`app/core/src/view.rs` `paint_attributions`, `app/core/src/nebase.rs`, `tiles.rs`, `tiles.py`). A card is
the sender's content; acknowledgement text that nobody asked for makes it noisier, and the receiver's
licences are not the sender's message.

**Decision (Matthew's rule).** Credits, licences and other acknowledgement-only content are only as
visible as required.

- **Never in a transmission.** A stream never carries attribution or licence text, and no part of the
  spec requires one. (This is already true: the stream names a basemap code; the credit comes from the
  receiver.)
- **Never drawn into a card by default.** Acknowledgements belong to the app UI: an About / Licenses
  screen listing every bundled data set and library (Natural Earth, TIGER/Line, Hershey fonts, the
  Rattlegram modem's licence in `app/fm/NOTICE`, crates and packages).
- **Public-domain data needs no on-picture credit.** Natural Earth, USGS The National Map and Census
  TIGER/Line are public domain: they are credited on the licences screen only.
- **Matthew's decision for the app: the menu / About screen only.** No credit is drawn over the map,
  including for tiles. The About dialog lists Natural Earth, TIGER/Line, SRTM, Hershey, the USGS,
  OpenStreetMap and OpenTopoMap tile sources and the Rattlegram licence, plus the credits the current
  picture used. (OpenStreetMap and OpenTopoMap licences ask for attribution where their tiles are
  displayed; with credits only on the About screen, those two optional tile sources would need a
  review before they are offered by default. The default tiles are USGS, public domain.)

**Consequences.** The README sentence that says "each picture carries its credit line" describes the
Python reference renderer only, until the follow-up below. Done in PR #16: the Rust core (`view.rs`) keeps its plate code but omits it by default
(`render_with_opts(..., RenderOpts { attributions: true })` paints it; every painted element carries
the class `scribe-attribution`, the same structural marker the web preview's omit option uses) and
returns `credits` in its render result (`Rendered.credits`, the `credits` field of the WASM/Tauri
JSON); `app/web` has an **About** button and dialog. `tests/attribution.rs` checks both modes. No golden file changed: the Rust tests compare sizes and parity, and
`conformance/` PNGs come from the Python renderer.

Follow-ups (they change reference images):

1. Python `render.py` `paint_attributions`: stop painting; return the credits in `info["credits"]`.
2. Regenerate the expected PNGs that show a credit (`conformance/valid/map.png` and other map vectors,
   the gallery, the README hero) and rewrite the README "Imagery credits" sentence that says each
   picture carries its credit line.
3. Decide whether OpenStreetMap and OpenTopoMap stay selectable without an on-screen credit.
