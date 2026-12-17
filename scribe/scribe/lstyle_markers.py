"""v02-12 §7 end markers. Geometry is in local grid units before the path transform."""
from dataclasses import dataclass, replace

from . import linegeom as g
from .lstyle_kinds_a import KINDS, Piece, _section, paint_chains

_PAIRS = ((1, 2), (3, 17), (5, 13), (6, 7), (8, 9), (20, 21))
_FLIP = {a: b for pair in _PAIRS for a, b in (pair, pair[::-1])}

# Distance to the line attachment in units of marker size. Open outlines
# meet the carrier at their rear edge and leave the background visible.
_BACK = {1: .9, 2: 1, 3: .5, 5: .5, 7: .6, 8: .7, 9: .7,
         11: .9, 12: .9, 13: 1, 14: 1.55, 15: .55, 17: 1,
         20: .5, 21: .7, 29: .3}


def default_size(kind, fields, width):
    row = KINDS.get(kind, {})
    params = {v["code"]: v["default"] for v in row.get("params", ())}
    base = 4*width
    for key in (("DS",) if row.get("ds_marker") else ("PS", "GAP")):
        if key in params:
            wire = fields.get("params", {}).get(key)
            if wire is None and key == "GAP" and fields.get("geometry"):
                wire = fields["geometry"][0]
            base = params[key] if wire is None else wire/2
            break
    return min(63.5, max(base, 2*width))


@dataclass(frozen=True)
class End:
    kind: int
    size: float
    offset: float
    inset: float


def ends(kind, fields, width):
    record = fields["markers"]
    default = default_size(kind, fields, width)
    result = []
    for name, flip in (("start", 32), ("end", 64)):
        marker = record[name + "_type"]
        if record["mflags"] & flip:
            marker = _FLIP.get(marker, marker)
        size = record[name + "_size"]/2 if name + "_size" in record else default
        if 0 < marker <= 33 and size > 0:
            inset = record["inset"]/2 if "inset" in record else _BACK.get(marker, 0)*size
            result.append(End(marker, size, record.get(name + "_offset", 0)/2, inset))
        else:
            result.append(None)
    return tuple(result)


def trim_spine(spine, ends):
    start, end = (m.inset if m else 0 for m in ends)
    if start + end >= spine.length:
        return None
    return _section(spine, start, spine.length-end)


def covered(spine, ends):
    """True when the insets remove the whole carrier."""
    start, end = (m.inset if m else 0 for m in ends)
    return start + end >= spine.length


def _slice(points, t0, t1):
    """The part of a polyline between two fractions of its arc length."""
    steps = [g.length(g.sub(q, p)) for p, q in zip(points, points[1:])]
    total = sum(steps)
    if total == 0:
        return points
    d0, d1 = t0*total, t1*total
    out, walked = [], 0.
    for (p, q), n in zip(zip(points, points[1:]), steps):
        s0, s1 = walked, walked + n
        walked = s1
        if n == 0 or s1 < d0 or s0 > d1:
            continue
        if not out:
            out.append(g.lerp(p, q, (d0-s0)/n) if d0 > s0 else p)
        out.append(g.lerp(p, q, (d1-s0)/n) if d1 < s1 else q)
    return out


def _clip_half(points, origin, normal):
    """Sutherland-Hodgman clip of a closed polygon to dot(P - origin, normal) >= 0."""
    out = []
    if not points:
        return out
    side = [g.dot(g.sub(p, origin), normal) for p in points]
    for i, p in enumerate(points):
        j = (i + 1) % len(points)
        q, sp, sq = points[j], side[i], side[j]
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            out.append(g.lerp(p, q, sp / (sp - sq)))
    return out


def _clip_band(spine, points, lo, hi):
    if lo > 0:
        x, y, tx, ty = spine.at(lo)
        points = _clip_half(points, (x, y), (tx, ty))
    if hi < spine.length:
        x, y, tx, ty = spine.at(hi)
        points = _clip_half(points, (x, y), (-tx, -ty))
    return points


def trim_pieces(spine, pieces, ends):
    """Clip generated pieces to the inset carrier. Dashes, gradients and width
    profiles keep the distance domain of the full path."""
    start, end = (m.inset if m else 0 for m in ends)
    if not start and not end:
        return pieces
    a, b = start, spine.length - end
    out, joined = [], False
    for p in pieces:
        if p.filled and p.start != p.end and not spine.closed:
            # Continuous filled bands are clipped to the surviving interval.
            lo, hi = max(a, p.start), min(b, p.end)
            pts = _clip_band(spine, p.points, lo, hi) if lo < hi else []
            keep = len(pts) >= 3
            if keep:
                out.append(replace(p, points=pts, start=lo, end=hi,
                                   continues=p.continues and joined and lo == p.start))
            joined = keep and hi == p.end
            continue
        if p.start == p.end or p.closed or p.filled:
            keep = a <= (p.start + p.end) / 2 <= b
            if keep:
                out.append(replace(p, continues=p.continues and joined))
            joined = keep
            continue
        lo, hi = max(a, p.start), min(b, p.end)
        if lo >= hi:
            joined = False
            continue
        if (lo, hi) == (p.start, p.end):
            out.append(replace(p, continues=p.continues and joined))
            joined = True
            continue
        span = p.end - p.start
        pts = _slice(p.points, (lo-p.start)/span, (hi-p.start)/span)
        if len(pts) < 2:
            joined = False
            continue
        out.append(replace(p, points=pts, start=lo, end=hi,
                           continues=p.continues and joined and lo == p.start,
                           start_tangent=p.start_tangent if lo == p.start else None,
                           end_tangent=p.end_tangent if hi == p.end else None))
        joined = hi == p.end
    return out


def trim_drafting(spine, pieces, ends, zoom):
    """61/62/64 have built-in heads at the authored tips, independent of §7."""
    start, end = (m.inset if m else 0 for m in ends)
    kept = []
    for p in pieces:
        if p.start == p.end:
            kept.append(p)
            continue
        a, b = max(start, p.start), min(spine.length-end, p.end)
        if (a, b) == (p.start, p.end):
            kept.append(p)
        elif a < b:
            pts = g.flatten(_section(spine, a, b).cubics, zoom)
            kept.append(replace(p, points=pts, start=a, end=b))
    return kept


def _cut_points(points, distance):
    """Remove a prefix of the drawn polyline, returning any distance left over."""
    if distance <= 0:
        return points, 0
    for i, (a, b) in enumerate(zip(points, points[1:])):
        length = g.length(g.sub(b, a))
        if distance < length:
            return [g.lerp(a, b, distance/length), *points[i+1:]], 0
        distance -= length
    return [], distance


def trim_waves(pieces, ends):
    # Each strand has its own arc length. Paint-stop splits continue that strand.
    out = []
    for chain in paint_chains(pieces):
        for reverse, marker in enumerate(ends):
            if not marker or not marker.inset:
                continue
            rem = marker.inset
            if reverse:
                chain.reverse()
            kept = []
            for p in chain:
                pts, rem = _cut_points(p.points[::-1] if reverse else p.points, rem)
                if pts:
                    kept.append(replace(p, points=pts[::-1] if reverse else pts))
            chain = kept[::-1] if reverse else kept
        if chain:
            out.extend([replace(chain[0], continues=False), *chain[1:]])
    return out


def frames(spine, waves=None):
    """Return the two (tip, inward unit tangent) frames on the untrimmed path."""
    if waves:
        # A multi-strand wave has one marker per end, attached to its first strand.
        strand = next(paint_chains(waves))
        first, last = strand[0], strand[-1]
        if first.start_tangent is not None and last.end_tangent is not None:
            return ((first.points[0], first.start_tangent),
                    (last.points[-1], g.mul(last.end_tangent, -1)))
        # Zero period selects the unmodulated rail.
    a, b = spine.cubics[0], spine.cubics[-1]
    return (a[0], g.tangent(a, 0)), (b[3], g.mul(g.tangent(b, 1), -1))


def geometry(marker, frame, width, zoom=1):
    """One end in paint order, with separate closed/fill flags for hollow glyphs."""
    tip, inward = frame
    tip = g.sub(tip, g.mul(inward, marker.offset))
    normal = g.right(inward)
    size, k = marker.size, marker.kind
    pieces = []

    def draw(points, closed=False, filled=False, extra=0):
        pts = [g.add(tip, g.add(g.mul(inward, x*size), g.mul(normal, y*size))) for x, y in points]
        pieces.append(Piece(pts, 0, 0, .5 if filled else width+extra, closed=closed, filled=filled))

    def circle(x, radius, filled):
        ring = g.circle(x*size, 0, radius*size, zoom)
        pts = g.flatten(ring.cubics, zoom)
        draw([(a/size, b/size) for a, b in pts[:-1]], True, filled)

    def bar(x, half, extra=0):
        draw([(x, -half), (x, half)], extra=extra)

    if k in (1, 2):
        draw([(0, 0), (1, .38), (1, -.38)], True, k == 1)
    elif k in (3, 17, 29):
        circle(0 if k == 29 else .5, .3 if k == 29 else .5, k != 17)
    elif k in (4, 10):
        bar(0, .5, .6 if k == 4 else .5)
        if k == 10:
            draw([(0, 0), (.6, 0)])
    elif k in (5, 13):
        draw([(0, 0), (.5, .35), (1, 0), (.5, -.35)], True, k == 5)
    elif k in (6, 16, 28):
        x, y = (.7, .5) if k == 28 else (1, .45)
        draw([(x, y), (0, 0), (x, -y)])
    elif k in (7, 15):
        y, x = (.45, .6) if k == 7 else (.4, .55)
        draw([(0, 0), (1, y), (x, 0), (1, -y)], True, True)
    elif k in (8, 9):
        draw([(0, -.35), (.7, -.35), (.7, .35), (0, .35)], True, k == 9)
    elif k in (11, 12):
        draw([(0, 0), (1, .5 if k == 11 else -.5), (1, 0)], True, True)
    elif k == 14:
        for x in (0, .75):
            draw([(x, 0), (x+.8, .38), (x+.8, -.38)], True, True)
    elif k == 18:
        draw([(-.4, -.5), (.4, .5)], extra=.4)
    elif k == 19:
        draw([(-.35, -.35), (.35, .35)])
        draw([(-.35, .35), (.35, -.35)])
    elif k in (20, 21):
        points = []
        for i in range(10):
            radius, t = (.2 if i % 2 else .5), .5+i/10
            points.append((.5+radius*g.cos_turn(t), radius*g.sin_turn(t)))
        draw(points, True, k == 20)
    elif 22 <= k <= 26:
        if k in (22, 25, 26):
            draw([(0, .45), (.8, 0), (0, -.45)])
            draw([(.8, 0), (1.6, 0)])
        if k in (23, 25):
            bar(.55, .45, .3)
        if k in (24, 26):
            circle(1.05 if k == 26 else .55, .25, False)
        if k == 24:
            bar(.95, .45, .3)
    elif k == 27:
        for x, half in ((0, .55), (.3, .35), (.6, .15)):
            bar(x, half, .3)
    elif k == 30:
        # Rounded plug nose and a flat rear edge across the carrier.
        draw([(.5*(1-g.cos_turn(i/32-.25)), .5*g.sin_turn(i/32-.25))
              for i in range(17)], closed=True, filled=True)
    elif k == 31:
        draw([(.5*(1-g.cos_turn(i/32)), .5*g.sin_turn(i/32)) for i in range(17)])
    elif k == 32:
        draw([(.35, .5), (0, .5), (0, -.5), (.35, -.5)])
    elif k == 33:
        draw([(0, 0), (0, .9)])
        draw([(0, .9), (.25, .6), (.5, .9), (.25, .3)], True, True)
    return pieces
