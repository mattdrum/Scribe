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
