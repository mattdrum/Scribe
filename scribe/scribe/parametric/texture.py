"""Procedural receiver paint slots. Pixel evaluation is lazy and bounded."""
from functools import lru_cache
from io import BytesIO
from .wire import Array, Mask, masked

masked(0x26, "TEXTURE", "uu", Mask(seed="u", scale="u", angle="s", amount="b",
       colors=Array("u",3,"b"), base="bu", motion="s", variant="b"))


@lru_cache(maxsize=1)
def registry():
    from .presets import ROWS
    from .resources import rows
    averages = rows("textures-v1", "presets")
    return {r["id"]:(r,tuple(a["avg_rgba"])) for r,a in zip(ROWS,averages,strict=True)}


def paint(renderer, slot, alpha):
    import cairo
    from PIL import Image
    from .texgen import render_texture
    _, preset, opts = slot
    entry = registry().get(preset)
    if entry is None:
        return ("solid",(128,128,128,alpha))
    row, avg = entry
    scale = opts.get("scale",row["scale"])
    if scale<3 or getattr(renderer,"texture_quality",0)==2:
        return ("solid",(*avg[:3], avg[3]*alpha//255))
    colors = list(row["colors"])
    for i,ref in enumerate(opts.get("colors",[])):
        colors[i] = renderer.color_of(ref)
    side = min(256, max(32, scale*8))
    cache = renderer.__dict__.setdefault("_texture_paints",{})
    angle = opts.get("angle",row["angle"])%1024
    seed = opts.get("seed",0)&0xffffffff
    speed = max(-32768,min(32767,opts.get("motion",0)))
    time = round(1000*renderer.t) if speed and row.get("flow") else 0
    key = (preset,tuple(colors),scale,angle,seed,speed,time,alpha)
    if key not in cache:
        pixels = render_texture(row,side,side,1,seed=seed,angle=angle,scale=min(65535,scale),
                                cols=colors,t_ms=time,speed=speed)
        if alpha != 255:
            pixels[:,:,3]=(pixels[:,:,3].astype("uint16")*alpha//255).astype("uint8")
        out = BytesIO()
        Image.fromarray(pixels).save(out,format="PNG")
        out.seek(0)
        if len(cache)>=16:
            del cache[next(iter(cache))]
        cache[key] = ("surf",cairo.ImageSurface.create_from_png(out),side,side,"texture")
    return cache[key]
