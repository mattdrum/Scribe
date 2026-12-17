"""Grammar-2 paint coordinates and pixel-centre samplers (v02-09 §§2, 3, 6)."""
import json
from functools import lru_cache

from .resources import RESOURCE_ROOT

Q = 65536
I64_MAX = (1 << 63) - 1
I64_MIN = -(1 << 63)
PFX_NOTE = "Paint transform limit exceeded. Later transforms in this chunk are skipped."
CONIC_NOTE = "Conic stop limit exceeded. Using the first 16 stops."


def encode(w, args):
    slot, flags, *values = args
    if not 0 <= flags < 32:
        raise ValueError("reserved PFX flags")
    w.u(slot)
    w.u8(flags)
    writers = [writer for bit, writer in ((1, w.s), (1, w.s), (2, w.s), (4, w.u), (8, w.u))
               if flags & bit]
    for writer, value in zip(writers, values, strict=True):
        writer(value)


def decode(r):
    slot, flags = r.u(), r.u8()
    if flags >= 32:
        raise ValueError("reserved PFX flags")
    return (slot, flags, *(read() for bit, read in ((1, r.s), (1, r.s), (2, r.s), (4, r.u), (8, r.u))
                           if flags & bit))


def parameters(op):
    flags = op[2]
    values = iter(op[3:])
    ox, oy = (next(values), next(values)) if flags & 1 else (0, 0)
    angle = next(values) if flags & 2 else 0
    sx = next(values) if flags & 4 else 256
    sy = next(values) if flags & 8 else sx
    return ox, oy, angle & 1023, max(1, sx), max(1, sy), bool(flags & 16)


def sincos(angle):
    from .texgen import SIN
    return int(SIN[angle & 1023]), int(SIN[(angle + 256) & 1023])


def magnitude(values):
    return max(abs(int(values.min())), abs(int(values.max())))


def rotate(x, y, angle):
    s, c = sincos(angle)
    if max(magnitude(x), magnitude(y)) >= 1 << 46:
        x, y = x.astype(object), y.astype(object)
    return (x * c + y * s) >> 15, (y * c - x * s) >> 15


def round_div(n, d):
    import numpy as np
    return np.sign(n) * ((np.abs(n) + d // 2) // d)


def inverse(matrix):
    """Quantize the inverse's linear coefficients to Q16, half away from zero."""
    def clamp(v):
        return max(I64_MIN, min(I64_MAX, v))
    a, b, c, d, tx, ty = (clamp(round(v * Q)) for v in matrix)
    det = a * d - b * c
    if not det:
        return (0,) * 6
    def coef(v):
        n = v * Q * Q
        return clamp((1 if n * det >= 0 else -1) * ((abs(n) + abs(det) // 2) // abs(det)))
    return coef(d), coef(-b), coef(-c), coef(a), tx, ty


def coordinates(params, matrix):
    ox, oy, angle, sx, sy, anchor = params
    inv = inverse(matrix) if anchor else None
    def transform(x, y):
        import numpy as np
        if inv:
            a, b, c, d, tx, ty = inv
            bound = max(magnitude(x) + abs(tx), magnitude(y) + abs(ty))
            if bound * max(1, abs(a) + abs(c), abs(b) + abs(d)) >= 1 << 62:
                x, y = x.astype(object), y.astype(object)
            x, y = x - tx, y - ty
            u, v = round_div(a*x + c*y, Q), round_div(b*x + d*y, Q)
            x, y = np.clip(u, I64_MIN, I64_MAX), np.clip(v, I64_MIN, I64_MAX)
        if max(abs(ox), abs(oy)) * Q + max(magnitude(x), magnitude(y)) >= 1 << 62:
            x, y = x.astype(object), y.astype(object)
        x, y = rotate(x - ox * Q, y - oy * Q, angle)
        if max(magnitude(x), magnitude(y)) >= 1 << 54 or max(sx, sy) >= 1 << 62:
            x, y = x.astype(object), y.astype(object)
        def scaled(n, d):
            return np.clip(round_div(n * 256, d), I64_MIN, I64_MAX).astype(np.int64)
        return scaled(x, sx), scaled(y, sy)
    return transform


def forward(params, matrix):
    from .render import IDENT, mul
    ox, oy, angle, sx, sy, anchor = params
    s, c = sincos(angle)
    unit = 32768 * 256
    return mul(matrix if anchor else IDENT, (c*sx/unit, s*sx/unit, -s*sy/unit, c*sy/unit, ox, oy))


@lru_cache(maxsize=1)
def atan_table():
    import numpy as np
    return np.array(json.loads((RESOURCE_ROOT / "spec/library/atan256.json").read_bytes()))


def atan2_1024(y, x):
    import numpy as np
    if max(magnitude(x), magnitude(y)) >= 1 << 54:
        x, y = x.astype(object), y.astype(object)
    ax, ay = np.abs(x), np.abs(y)
    hi, lo = np.maximum(ax, ay), np.minimum(ax, ay)
    k = lo * 256 // np.maximum(hi, 1)
    octant = np.where(k == 256, 128, atan_table()[np.asarray(np.minimum(k, 255), dtype=np.intp)])
    t = np.where(ay > ax, 256 - octant, octant)
    t = np.where(x < 0, 512 - t, t)
    return np.where(y < 0, -t, t) & 1023


def hatch(style, spacing, width, angle, fg, bg, x, y):
    import numpy as np
    period = max(1, spacing) * Q
    if max(period, width * Q, magnitude(x), magnitude(y)) >= 1 << 30:
        x, y = x.astype(object), y.astype(object)
    def dist(t):
        m = t % period
        return np.minimum(m, period - m)
    if style in (7, 8):
        x, y = rotate(x, y, angle)
        d = dist(y) if style == 7 else np.minimum(dist(x), dist(y))
        covered = d * 4 <= width * Q
    else:
        dx, dy = dist(x - period//2), dist(y - period//2)
        slash, back = dist(x + y), dist(y - x)
        if style == 6:
            covered = dx*dx + dy*dy <= (width * Q // 2)**2
        elif style in (2, 3, 5):
            d = slash if style == 2 else back if style == 3 else np.minimum(slash, back)
            covered = d * 4 <= width * 92682  # Q16 sqrt(2)
        else:
            d = dx if style == 1 else np.minimum(dx, dy) if style == 4 else dy
            covered = (style in (0, 1, 4)) & (d * 4 <= width * Q)
    return np.where(covered[..., None], fg, bg)


def conic(cx, cy, start, stops, x, y):
    import numpy as np
    if max(abs(cx), abs(cy)) * Q + max(magnitude(x), magnitude(y)) >= 1 << 62:
        x, y = x.astype(object), y.astype(object)
    x, y = x - cx * Q, y - cy * Q
    angle = (atan2_1024(y, x) - (start & 1023)) & 1023
    pos = np.where((x == 0) & (y == 0), 0, (angle*255 + 512) >> 10)
    rgba = np.zeros((*pos.shape, 4), dtype=np.int64)
    if stops:
        lo, a = stops[0]
        rgba[:] = a
        for hi, b in stops[1:]:
            hi = max(lo, hi)
            if hi > lo:
                t = (np.clip(pos, lo, hi) - lo)[..., None]
                blend = (np.array(a)*(hi-lo-t) + np.array(b)*t + (hi-lo)//2) // (hi-lo)
                rgba = np.where((pos >= lo)[..., None], blend, rgba)
            else:
                rgba = np.where((pos >= hi)[..., None], b, rgba)
            lo, a = hi, b
    return rgba
