"""Emit a synthetic receiver map for the UI comparison. No real station is used."""

from scribe.builder import Builder
from scribe.format import encode
from scribe.maps import MapBuilder

b = Builder(320, 240, bg="white")
m = MapBuilder(b)
m.view(12, 12, 280, 200, bounds=(2, -2, -2, 2), proj="equirect", basemap="none")
m.opt(units="mi", coord="DDM", halo=False, date="2025-01-01")
a = m.waypoint(-0.7, -1, "A")
c = m.waypoint(0.8, 1, "B")
route = m.route([a, c], "Route")
track = m.track([(-0.7, -1, 10, None), (0, 0.2, 20, None), (0.8, 1, 30, None)], "Track")
area = m.area([(-0.8, -1), (-0.3, -0.7), (-0.9, -0.3)], "Area")
m.draw_waypoints()
m.draw_route(
    route, dist=True, brg=True, arrows=True, total=True, numbers=True, geodesic=True
)
m.draw_track(track, ends=True, ramp=True)
m.draw_area(area, grid=(5, 0))
m.rings(0, 0, 10, 2)
for label, mode in [("Straight", "straight"), ("Geodesic", "gc"), ("Rhumb", "rhumb")]:
    m.line(
        (-0.7, -1), (0.8, 1), mode=mode, label=label, dist=True, brg=True, arrow=True
    )
m.ray(0, 0, 45, length=50, arrow=True)
m.grid(step=1, dashed=True)
m.scale()
m.north()
m.legend("br", [("line", 1, "Route")])
m.coord(0, 0, label="Centre")
m.text(0.4, 0.6, "Note")
m.declination(date="2025-01-01")
m.layer("emops")
print(encode(b.build(), file=True).hex())
