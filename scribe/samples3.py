"""Map demos: SAR/ARES overview, azimuthal-equidistant ham map, and the data they are made from."""
import math
import random

from scribe import Builder, maps
from scribe.maps import MapBuilder, e5

# Riverbend, TN (Greene County), grid EM86qe - approximate position, used only as a scenario centre.
HOME = (36.19, -82.65)
T0 = 1788256800           # fixed instant (2026-09-01 10:00:00 UTC) so the output is reproducible


def synth_track(seed=7, n=540, dt=10, step_m=9.0, digits=6):
    """A plausible 90-minute walk from the trailhead through the search sectors: heading is steered toward
    a few intermediate targets plus wander, speed ~0.9 m/s, GPS noise ~2 m, elevation = smooth hill profile
    plus 0.4 m noise. Deterministic."""
    rng = random.Random(seed)
    targets = [d(1700, 200), d(2900, -100), d(3000, 1100), d(2100, 1500), d(1650, 800), d(2400, 500)]
    lat, lon = d(1250, -300)
    pts = []
    t = T0 + 600
    ti = 0
    for i in range(n):
        ele = 560 + 55 * math.sin(i / 85) + 20 * math.sin(i / 23) + rng.gauss(0, 0.4)
        nl = lat + rng.gauss(0, 2.0) / 111195
        no = lon + rng.gauss(0, 2.0) / (111195 * math.cos(math.radians(lat)))
        pts.append((round(nl, digits), round(no, digits), round(ele, 1), t) if digits else (nl, no, ele, t))
        tl, to = targets[ti]
        if maps.dist_km(lat, lon, tl, to) < 0.05 and ti < len(targets) - 1:
            ti += 1
            tl, to = targets[ti]
        want = maps.bearing(lat, lon, tl, to)
        hdg = want + rng.gauss(0, 18)
        dd = step_m * rng.uniform(0.8, 1.2)
        lat += dd * math.cos(math.radians(hdg)) / 111195
        lon += dd * math.sin(math.radians(hdg)) / (111195 * math.cos(math.radians(lat)))
        t += dt
    return pts


# --- the SAR scenario data (all positions are illustrative, laid out around the grid-square centre)
def d(lat_m, lon_m):
    """offset in metres north/east from HOME -> (lat, lon)"""
    return (HOME[0] + lat_m / 111195, HOME[1] + lon_m / (111195 * math.cos(math.radians(HOME[0]))))


SAR_WAYPOINTS = WAYPOINTS = [   # name, symbol, north m, east m, elevation m, comment
    ("ICP", "command_post", 0, 0, 512, "Incident command post"),
    ("STAGING", "shelter", -350, 480, 505, "Staging / rehab"),
    ("TRAILHEAD", "trailhead", 1250, -300, 560, "Team 3 start"),
    ("LKP", "x_mark", 2600, 750, 640, "Last known point"),
    ("RPT", "repeater", 900, 2300, 790, "146.835 -  PL 100.0"),
    ("HOSP", "hospital", -2100, -1500, 470, "Greene Valley Med (illustr.)"),
    ("LZ", "helicopter", 400, -1900, 520, "Helicopter LZ"),
    ("WATER", "water", 1900, -900, 575, "Spring"),
    ("CP-2", "flag_blue", 2000, 100, 600, "Checkpoint 2"),
]
ROUTE = ["TRAILHEAD", "CP-2", "LKP"]
AREA_RING = [d(3500, -300), d(3300, 1500), d(1800, 1800), d(1400, 300), d(2100, -700)]


def sar_map(simplify_m=None, elev_res_m=None, with_track=True, w=800, h=600, contours=True, declination=True):
    b = Builder(w, h, bg=2)
    m = MapBuilder(b)
    cx, cy = HOME[0] + 0.0105, HOME[1] + 0.0035
    la0, lo0, la1, lo1 = maps.mercator_bounds(cx, cy, 7.6, w - 20, h - 74)
    ids = {}
    for name, sym, n, e, ele, cmt in WAYPOINTS:
        lat, lon = d(n, e)
        ids[name] = m.waypoint(lat, lon, name, sym, ele_m=ele, time=T0 + 1800, comment=cmt)
    rid = m.route([ids[n] for n in ROUTE], "Team 3 route")
    aid = m.area(AREA_RING, "SEARCH AREA 1")
    tid = m.track(synth_track(), "Team 2 GPS", simplify_m=simplify_m, elev_res_m=elev_res_m) if with_track else None

    # title bar
    b.text(12, 24, "ARES SAR EXERCISE  -  GREENE CO TN  -  EM86qe", size=15, tcolor=1, width=3)
    b.text(12, 40, "scenario is fictional; positions approximate; no basemap tiles (offline)", size=8, tcolor=3, width=1)
    # map
    m.view(10, 50, w - 20, h - 74, bounds=(la0, lo0, la1, lo1), proj="mercator", basemap="none")
    m.opt(avoid_collisions=True, units="km", coord="MGRS")
    if contours:
        m.layer("contours", interval_m=20, labels=True)       # 20 m, drawn by the receiver from its own DEM
    b.style(stroke=4, width=1, size=8, tcolor=3)
    m.grid("maidenhead", 3, labels=True)
    b.style(stroke=3, width=1, size=8)
    m.grid("latlon", 0.02, labels=True)
    # search area (hatched) with 3x3 sector grid, area annotation
    hatch = b.pal.hatch("/", 9, 0.5, "#b03030")
    b.style(fill=hatch, stroke="#b03030", width=3, size=10)
    m.draw_area(aid, name=True, area=True, grid=(3, 3))
    # range rings from the repeater
    b.style(fill=0, stroke="#7a3fa0", width=1, dash=(5, 4), size=8, tcolor="#7a3fa0")
    rl, ro = d(900, 2300)
    m.rings(rl, ro, 1, 3, "km")
    b.style(dash=())
    # recorded track coloured by elevation
    if tid:
        b.style(stroke="#444444", width=3, size=9, tcolor=1)
        m.draw_track(tid, ends=True, ramp=True, stats=True)
    # route with leg labels
    b.style(stroke="#0b5fd1", width=4, dash=(), size=9, tcolor="#0b3a8c")
    m.draw_route(rid, dist=True, brg=True, arrows=True, total=True, numbers=False)
    # waypoints
    b.style(size=10, tcolor=1)
    m.draw_waypoints(0, name=True, ele=True, size=22)
    ll = d(2600, 750)
    b.style(size=9, tcolor="#8a0f0f")
    m.coord(*ll, fmt="MGRS", label="", dot=False)
    # furniture
    m.scale("bl"); m.north("tl", 34)
    if declination:
        m.declination("tr", 64)                                # angles come from WMM on the receiver
    b.style(size=9, tcolor=1)
    m.legend("br", [("sym", "command_post", "ICP / waypoint"), ("line", b.color("#0b5fd1"), "route"),
                    ("line", b.color("#444444"), "GPS track (ele colour)"),
                    ("area", hatch, "search area"), ("dash", b.color("#7a3fa0"), "repeater range 1-3 km")])
    return b


def ham_map(w=760, h=640, *, avoid_collisions=True):
    b = Builder(w, h, bg=2)
    m = MapBuilder(b)
    b.text(644, 30, "AEQD", size=13, tcolor=1, width=2)
    b.text(644, 46, "centre EM86qe", size=8, tcolor=3, width=1)
    b.text(644, 60, "(Riverbend TN)", size=8, tcolor=3, width=1)
    m.view(8, 8, 624, 624, proj="aeqd", center=HOME, radius_deg=180, basemap="land")
    m.opt(avoid_collisions=avoid_collisions, units="km", coord="MAIDENHEAD")
    b.style(stroke=4, width=1, size=8, tcolor=3)
    m.grid("maidenhead", 1, labels=False)                      # grid lines first, their names last
    # DX lines go on before the ring labels and grid names so those can keep out of the way
    b.style(dash=(), stroke="#c01818", width=2, size=10, tcolor="#7a0000")
    for g in ("JN58", "PM95", "QF56", "JF96", "GG87", "BL11", "RE78"):
        la, lo, _, _ = maps.from_maidenhead(g)
        m.line(HOME, (la, lo), "gc", label=g, dist=True, brg=True)
    b.style(stroke="#1c4fd0", width=2, dash=(7, 3), size=9, tcolor="#1c4fd0")
    m.ray(*HOME, 90, 0, label="beam 090", brg=False, arrow=True)
    b.style(stroke=3, width=1, dash=(4, 4), size=8, tcolor=3)
    m.rings(*HOME, 5000, 3, "km")
    b.style(size=10, tcolor=1, dash=())
    m.draw_waypoints(0, name=True, size=20)
    m.coord(*HOME, fmt="MAIDENHEAD", label="Riverbend", dot=False)
    b.style(stroke=4, width=1, size=8, tcolor=3)
    m.grid("maidenhead", 1, labels_only=True)                  # field letters: only where nothing else is
    m.scale("bl"); m.north("tr", 30)
    b.style(size=9, tcolor=1)
    m.legend("br", [("line", b.color("#c01818"), "great circle to DX grid"),
                    ("dash", b.color("#1c4fd0"), "beam heading"), ("dash", 4, "range ring 5000 km")])
    return b


if __name__ == "__main__":
    from scribe import format as F
    from scribe.render import render_png
    for n, fn in (("sar", sar_map), ("ham", ham_map)):
        by = F.encode(fn().build())
        print(n, len(by))
        render_png(F.decode(by), f"/tmp/{n}.png", scale=1.5)
