"""Recreate the F03 route test using fictional points.

The external report describes the four names/order, but its sample ZIP was not
available. Coordinates, secondary route and track are constructed here.
Run from repository root with PYTHONPATH=scribe.
"""
import json
from pathlib import Path

from scribe import format as F
from scribe.builder import Builder
from scribe.maps import MapBuilder


def make():
    card = Builder(256, 192)
    route = MapBuilder(card)
    route.view(0, 0, 256, 192, bounds=(-0.45, -142.55, -0.35, -142.40))
    route.waypoint(-0.41010, -142.50020, "Gate", ele_m=3.2, comment="Head & tail", wid=7)
    route.waypoint(-0.41120, -142.49030, "Pond", wid=2)
    route.waypoint(-0.41230, -142.48040, "Grove", wid=9)
    route.waypoint(-0.41340, -142.47050, "Finish", wid=1)
    route.waypoint(-0.39000, -142.51000, "Spare", wid=4)
    route.route([7, 2, 9, 1], name="Trial & return")
    route.route([9, (-0.41920, -142.44440), 7], name="Branch")
    route.track([[(-0.41, -142.51, 4.0, None), (-0.42, -142.49, 6.3, None)],
                 [(-0.44, -142.42, 11.4, None)]], name="Two legs")
    route.draw_route(1)
    return F.encode(card.build(), file=True).hex()


if __name__ == "__main__":
    path = Path(__file__).with_name("f03-route.json")
    path.write_text(json.dumps({"hex": make()}, indent=2) + "\n")
