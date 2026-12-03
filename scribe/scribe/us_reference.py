"""Receiver-owned U.S. Census reference geography for MLAYER 11."""
import json
import math
from functools import lru_cache
from pathlib import Path

import brotli

from . import mapdraw as draw

COUNTY_LINE = (130, 137, 136, 155)
STATE_LINE = (72, 78, 102, 255)
CITY_INK = (39, 50, 54, 255)


@lru_cache(maxsize=1)
def pack():
    path = Path(__file__).resolve().parents[1] / "lib/us-reference-v1.json.br"
    states, counties, places = json.loads(brotli.decompress(path.read_bytes()))
    for regions in (states, counties):
        for _, _, _, rings in regions:
            for ring in rings:
                x = y = 0
                for i, (dx, dy) in enumerate(ring):
                    x += dx
                    y += dy
                    ring[i] = (x / 1e4, y / 1e4)
    return states, counties, places


def visible(regions, bbox):
    west, south, east, north = bbox
    for name, bounds, anchor, rings in regions:
        w, s, e, n = (v / 1e4 for v in bounds)
        shift = round((west + east - w - e) / 720) * 360
        b = max(west, w + shift), max(south, s), min(east, e + shift), min(north, n)
        if b[0] < b[2] and b[1] < b[3]:
            yield name, b, (anchor[0] / 1e4 + shift, anchor[1] / 1e4), shift, rings


def outlines(it, st, mv, regions, bbox, color, width):
    west, south, east, north = bbox
    for _, _, _, shift, rings in regions:
        for ring in rings:
            path = []
            for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
                x0, x1 = x0 + shift, x1 + shift
                if max(x0, x1) < west or min(x0, x1) > east or max(y0, y1) < south or min(y0, y1) > north:
                    if len(path) > 1:
                        draw._draw(it, st, draw._poly(path), stroke=draw._solid(color), width=width)
                    path.clear()
                    continue
                if not path:
                    path.append(draw._proj(mv, y0, x0))
                p = draw._proj(mv, y1, x1)
                if math.dist(path[-1], p) > 0.8:
                    path.append(p)
            if len(path) > 1:
                draw._draw(it, st, draw._poly(path), stroke=draw._solid(color), width=width)


def contains(rings, x, y):
    inside = False
    for ring in rings:
        for (ax, ay), (bx, by) in zip(ring, ring[1:]):
            if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                inside = not inside
    return inside


def render(it, st, mv, bounds, flags, param, guides=7):
    if mv[8] > 1:
        return
    south, north, west, east = draw._bounds(mv)
    bbox = max(west, bounds[2]), max(south, bounds[0]), min(east, bounds[3]), min(north, bounds[1])
    west, south, east, north = bbox
    if west >= east or south >= north:
        return
    states, counties, places = pack()
    states, counties = list(visible(states, bbox)), list(visible(counties, bbox))
    if not states and not counties:
        return
    x0, y0 = draw._proj(mv, north, west)
    x1, y1 = draw._proj(mv, south, east)
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    clip = draw.rrect_segs(x0, y0, x1-x0, y1-y0, 0)
    boxes = draw._labels(st, mv)
    st = dict(st, clips=tuple(st["clips"]) + ((draw.tf_segs(st["m"], clip), False),))
    local = bool(guides & 2) and east-west < 40
    if param != 1:
        if local:
            outlines(it, st, mv, counties, bbox, COUNTY_LINE, .725)
        if guides & 1:
            outlines(it, st, mv, states, bbox, STATE_LINE, 1.55)
    if not flags & 2:
        return

    def label(name, pos, size, ink, city=False):
        px, py = pos
        width = draw.text_width(name, size)
        choices = [(px-width/2, py+size/2)]
        if city:
            choices = [(px+4, py-2), (px+4, py+size+2), (px-width-4, py-2), (px-width-4, py+size+2)]
        for x, y in choices:
            rect = (x-3, y-size-3, x+width+3, y+3)
            if rect[0] < x0+2 or rect[1] < y0+2 or rect[2] > x1-2 or rect[3] > y1-2:
                continue
            if any(draw._overlap(rect, r) for r in boxes):
                continue
            if city:
                draw._draw(it, st, draw.ellipse_segs(px, py, 2.2, 2.2), fill=draw._solid(ink),
                           stroke=draw._solid((255, 255, 248, 235)), width=.8)
                boxes.append((px-3, py-3, px+3, py+3))
            draw.put_text(it, st, x, y, name, size, ink)
            boxes.append(rect)
            return True
        return False

    def region_labels(regions, state=False):
        count = 0
        for name, (w, s, e, n), anchor, shift, rings in sorted(
                regions, key=lambda r: -(r[1][2]-r[1][0])*(r[1][3]-r[1][1])):
            positions = [anchor] + [(w+(e-w)*a, s+(n-s)*b) for a, b in
                                    ((.5,.5),(.5,.78),(.27,.7),(.73,.7),(.4,.28),(.72,.3))]
            for x, y in positions:
                if w <= x <= e and s <= y <= n and contains(rings, x-shift, y):
                    if label(name.upper() if state else name, draw._proj(mv, y, x),
                             11 if state else 8, STATE_LINE if state else (77,83,81,255)):
                        count += 1
                        break
            if count == 8:
                break

    if guides & 1:
        region_labels(states, state=True)
    nearby = []
    for name, x, y in places if guides & 4 else ():
        lon, lat = x/1e4, y/1e4
        lon += round(((east+west)/2-lon)/360)*360
        if west <= lon <= east and south <= lat <= north:
            nearby.append((name, draw._proj(mv, lat, lon)))
    placed = []
    def cities(items):
        for name, p in items:
            if len(placed) == 16:
                break
            if all(math.dist(p, q) >= 25 for q in placed) and label(name, p, 9.5, CITY_INK, city=True):
                placed.append(p)
    cities(nearby[:4])
    if local:
        region_labels(counties)
    cities(nearby[4:])
