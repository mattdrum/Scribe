# 0006. The basemap lives on the receiver

**Status:** accepted. **Spec:** §15, §21 ("Map layers and the basemap are local data; a stream only
names them").

**Context.** A map tile costs kilobytes; a track or waypoint costs bytes. Sending map pixels over a
slow link defeats the format. Full OpenStreetMap tile data was judged overkill for the alpha.

**Decision.** A stream carries only the overlay (waypoints, routes, tracks, areas, rings, grids) and
the view extent. The receiver draws the basemap from data it holds: built-in Natural Earth land
(library 8, public domain) everywhere, plus optional regional packs (the Tennessee pack is the first)
that an operator can install ahead of an emergency. When a pack or tile is missing the viewer draws a
labelled placeholder and still draws the overlay.

**Consequences.** Messages stay small and render the same offline. Two receivers may show different
basemap detail under the same overlay; the overlay positions are exact. Regional pack expansion is
frozen until after the alpha.

**Credits (Matthew's decision).** Because the basemap is the receiver's data, so are its credits and
licences: they go in the app's menu, on the About screen, only. Never in a card, never in a
transmission, and nothing on screen over the map: Natural Earth, TIGER/Line, SRTM and USGS are public
domain, so no on-picture credit is required. The native core (desktop, Android, web) omits the credit
plate by default (`RenderOpts::attributions`, false unless a caller asks; when painted, every plate
element has the SVG class `scribe-attribution` so it can be found structurally). It returns the credits
of the data a picture used as `credits` in its render result, and the app's **About** dialog lists
them with every bundled data set and the modem's licence.
The Python reference renderer still paints the plate (follow-up, ADR 0012). See ADR 0012.
