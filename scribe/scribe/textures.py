"""Grammar-2 TEXTURE paint definitions (ADR 0017 section C)."""
import json
from functools import lru_cache

from .resources import RESOURCE_ROOT

_FIELDS = ("seed", "scale", "angle", "amount", "colors", "base", "motion", "variant")


def encode(w, args):
    slot, preset, opts = args
    if opts.keys() - set(_FIELDS):
        raise ValueError("unknown TEXTURE option")
    w.u(slot)
    w.u(preset)
    w.u(sum(1 << i for i, name in enumerate(_FIELDS) if name in opts))
    for name in _FIELDS:
        if name not in opts:
            continue
        value = opts[name]
        if name == "colors":
            if not 1 <= len(value) <= 3:
                raise ValueError("TEXTURE requires one to three color references")
            w.u8(len(value))
            for ref in value:
                w.u(ref)
        elif name == "base":
            mode, ref = value
            if mode not in (1, 2):
                raise ValueError("invalid TEXTURE base mode")
            w.u8(mode)
            w.u(ref)
        elif name in ("angle", "motion"):
            w.s(value)
        elif name in ("amount", "variant"):
            w.u8(value)
        else:
            w.u(value)


def decode(r):
    slot, preset, mask = r.u(), r.u(), r.u()
    opts = {}
    for i, name in enumerate(_FIELDS):
        if not mask & (1 << i):
            continue
        if name == "colors":
            count = r.u8()
            if not 1 <= count <= 3:
                raise ValueError("invalid TEXTURE color count")
            value = [r.u() for _ in range(count)]
        elif name == "base":
            value = (r.u8(), r.u())
            if value[0] not in (1, 2):
                raise ValueError("invalid TEXTURE base mode")
        elif name in ("angle", "motion"):
            value = r.s()
        elif name in ("amount", "variant"):
            value = r.u8()
        else:
            value = r.u()
        opts[name] = value
    return slot, preset, opts


@lru_cache(maxsize=1)
def registry():
    rows = json.loads((RESOURCE_ROOT / "spec/v02/textures.json").read_bytes())
    return {row["id"]: row for row in rows}


@lru_cache(maxsize=1)
def slug_ids():
    return {slug: row["id"] for row in registry().values()
            for slug in (row["name"], *row.get("aliases", ()))}


def variant_row(row, variant):
    # The non-running bonds of tile-brick keep their ADR 0017 recipes.
    target = row.get("variants", {}).get(str(variant))
    return row if target is None else registry()[target]


def sample_grid(row):
    return 4 if row["layers"][0]["f"] == "T" else 1


def shade_ref():
    from .themes import ROLE_SLOT0, ROLES
    return ROLE_SLOT0 + ROLES.index("shade") + 1


SLOT_LIMIT = 32
CHUNK_LIMIT = 64
EVAL_LIMIT = 8_000_000
LIMIT_NOTE = "Texture budget exceeded. Using the flat average."


def limit_notice(renderer):
    if LIMIT_NOTE not in renderer.incomplete:
        renderer.incomplete.append(LIMIT_NOTE)


def flat_base(base, mode, value):
    def modulate(color):
        r, g, b, a = color
        if mode == 1:
            return (r * value // 65535, g * value // 65535, b * value // 65535, a)
        return (r, g, b, a * value // 65535)
    if base[0] == "affine":
        return ("affine", flat_base(base[1], mode, value), base[2])
    if base[0] == "solid":
        return ("solid", modulate(base[1]))
    return (*base[:-1], [(pos, modulate(color)) for pos, color in base[-1]])


def paint(renderer, slot, matrix, alpha, slot_id, pfx, paint_matrix, state):
    from . import paintfx
    from .render import IDENT, mul
    _, preset, opts, admitted = slot
    row = registry().get(preset)
    colors = [renderer.color_of(ref) if ref else (0, 0, 0, 0) for ref in opts.get("colors", ())]
    if row is None:
        if colors:
            avg = tuple(sum(channel) // len(colors) for channel in zip(*colors))
        else:
            shade = renderer.slots.get(shade_ref() - 1)
            avg = shade[1] if shade and shade[0] == "c" else (128, 128, 128, 255)
        return ("solid", (*avg[:3], round(avg[3] * alpha / 255)))

    row = variant_row(row, opts.get("variant"))
    mode, ref = opts.get("base", (0, 0))
    base = None
    if mode and renderer.slots.get(ref - 1, (None,))[0] in ("c", "lin", "rad"):
        base_slot = renderer.slots[ref - 1]
        if base_slot[0] != "c":
            renderer.budget.fuel.charge(len(base_slot[-1]))
        base = renderer.paint(ref, IDENT if pfx else matrix, alpha, state)
        if pfx and base[0] != "solid":
            forward = paintfx.forward(pfx, paint_matrix)
            if base[0] == "affine":
                forward, base = mul(forward, base[2]), base[1]
            base = ("affine", base, forward)
    avg = row["avg_rgba"]
    fallback = (flat_base(base, mode, row["avg_v"]) if base else
                ("solid", (*avg[:3], round(avg[3] * alpha / 255))))
    be = renderer.be
    scale = opts.get("scale", row["scale"])
    if (not admitted or not getattr(be, "supports_textures", False)
            or scale * min(be.sx, be.sy) < 3):
        return fallback
    colors += row["colors"][len(colors):]
    speed = opts.get("motion", 0)
    if speed and row["flow"] and renderer.t:
        moving = renderer.budget.moving_texture_slots
        if len(moving) < 4:
            moving.add(slot_id)
        if slot_id not in moving:
            speed = 0
    params = dict(transform=paintfx.coordinates(pfx, paint_matrix) if pfx else None, scale=scale, cols=colors, seed=opts.get("seed", 0), angle=opts.get("angle"),
                  speed=speed, t_ms=round(renderer.t * 1000) if speed else 0,
                  amount=opts.get("amount"), variant=opts.get("variant"))
    return ("texture", row, params, alpha, base, mode, fallback, renderer)


def cairo_source(be, paint, bounds):
    """Evaluate the visible path bounds and charge each layer at every sample."""
    import math
    import numpy as np
    from .texgen import render_texture

    cairo = be.cairo
    cx, cy, cr, cb = be.ctx.clip_extents()
    x, y, right, bottom = bounds
    left = max(0, math.floor(max(cx, x) * be.sx))
    top = max(0, math.floor(max(cy, y) * be.sy))
    right = min(be.surface.get_width(), math.ceil(min(cr, right) * be.sx))
    bottom = min(be.surface.get_height(), math.ceil(min(cb, bottom) * be.sy))
    w, h = right - left, bottom - top
    if w <= 0 or h <= 0:
        return cairo.SolidPattern(0, 0, 0, 0)
    if paint[0] == "sampled":
        _, sample, fallback, renderer = paint
        if not renderer.admit_offscreen(w * h):
            return be._src(fallback)
        samples_per_pixel, base, alpha = 1, None, 255
    else:
        _, row, params, alpha, base, mode, fallback, renderer = paint
        samples_per_pixel = sample_grid(row) ** 2
        cost = w * h * len(row["layers"]) * samples_per_pixel
        if cost > renderer.budget.texture_evals_left:
            renderer.budget.texture_evals_left = 0
            limit_notice(renderer)
            return be._src(fallback)
        renderer.budget.texture_evals_left -= cost

    # Cairo consumes native-endian premultiplied ARGB32. Generate in strips
    # to bound scratch memory even for one large, single-layer paint.
    pixels = np.empty((h, w), dtype=np.uint32)
    surface = cairo.ImageSurface.create_for_data(pixels, cairo.FORMAT_ARGB32, w, h)
    if base:
        ctx = cairo.Context(surface)
        ctx.set_operator(cairo.OPERATOR_SOURCE)
        ctx.translate(-left, -top)
        ctx.scale(be.sx, be.sy)
        ctx.set_source(be._src(base))
        ctx.paint()
        surface.flush()
    rows = max(1, 32768 // (w * samples_per_pixel))
    for dy in range(0, h, rows):
        strip = pixels[dy:dy + rows]
        if paint[0] == "sampled":
            x = np.rint((np.arange(w) + left + 0.5) * 65536 / be.sx).astype(np.int64)[None, :]
            y = np.rint((np.arange(len(strip)) + top + dy + 0.5) * 65536 / be.sy).astype(np.int64)[:, None]
            samples = sample(*np.broadcast_arrays(x, y))
        else:
            samples = render_texture(row, w, len(strip), (be.sx, be.sy),
                                     pixel_origin=(left, top + dy), field=bool(base), **params)
        if base:
            packed = np.zeros_like(strip)
            for shift in (0, 8, 16, 24):
                ch = (strip >> shift) & 255
                if mode == 2 or shift != 24:
                    ch = (ch * samples // 65535).astype(np.uint32)
                packed |= ch << shift
            strip[:] = packed
        else:
            r, g, b, a = samples.astype(np.uint32).transpose(2, 0, 1)
            a = (a * alpha + 127) // 255
            strip[:] = ((a << 24) | (((r * a + 127) // 255) << 16)
                        | (((g * a + 127) // 255) << 8) | ((b * a + 127) // 255))
    surface.mark_dirty()
    pattern = cairo.SurfacePattern(surface)
    pattern.set_filter(cairo.FILTER_NEAREST)
    pattern.set_matrix(cairo.Matrix(xx=be.sx, yy=be.sy, x0=-left, y0=-top))
    return pattern
