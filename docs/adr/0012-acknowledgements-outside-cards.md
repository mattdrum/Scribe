# 0012. Credits and licences live in the app, not in cards or transmissions

**Status:** accepted (docs); the renderer change is pending. **Spec:** §15.10. **Relates to:** ADR 0006.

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
  Rattlegram modem's licence in `app/fm/NOTICE`, crates and packages), and the map viewer's own chrome.
- **Public-domain data needs no on-picture credit.** Natural Earth, USGS The National Map and Census
  TIGER/Line are public domain: they are credited on the licences screen only.
- **Where a licence requires visible attribution, the minimum is shown, outside the card where
  possible.** OpenStreetMap (ODbL, and the OSM tile usage policy) and OpenTopoMap (CC-BY-SA) require
  attribution where their tiles are displayed. The viewer shows it as a small overlay in its own UI
  while those tiles are on screen, not as part of the rendered card. An image exported with such tiles
  inside it keeps the short credit, because the obligation travels with the tiles; an export without
  them carries none.

**Consequences.** Documentation that says "each picture carries its credit line" describes the alpha's
current behaviour, not the rule. Code changes needed (not in PR #16, because they change rendered
output and the expected PNGs):

1. Python `render.py` and Rust `view.rs`/`nebase.rs`: stop painting the Natural Earth and USGS credits;
   keep the OSM/OpenTopoMap credit only for image export, and hand it to the UI as metadata
   (`info["attributions"]`, `RenderOut.attributions`) for the viewer to show in its chrome.
2. The app: an About / Licenses screen, and a map-chrome credit for OSM/OpenTopoMap tiles.
3. Regenerate the affected expected PNGs (`conformance/valid/map.png` if it shows a credit, the gallery,
   the README hero) and update the README "Imagery credits" text.
