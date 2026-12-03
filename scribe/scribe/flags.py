"""Registered flag library and its compact starter-theme variants."""
import json
import struct
from functools import lru_cache
import brotli
from .libs import ROOT


@lru_cache(maxsize=1)
def symbols():
    return json.loads(brotli.decompress((ROOT / "lib/flags-v1.json.br").read_bytes()))


STATE_IDS = range(20710, 20761)


@lru_cache(maxsize=1)
def state_symbol(sid):
    if sid not in STATE_IDS:
        return None
    with (ROOT / "lib/us-state-flags-v1.pack").open("rb") as pack:
        pack.seek(4 * (sid - STATE_IDS.start))
        start, end = struct.unpack("<II", pack.read(8))
        pack.seek(start)
        return json.loads(brotli.decompress(pack.read(end - start)))


def theme_parts(theme):
    if theme is None or theme < 1000000:
        return theme, None
    if theme < 10000000:
        n = theme-1000000
        start = end = n//32%256
        offset, direction = n//8192, 0
    else:
        n = theme-10000000
        start, end = n//32%256, n//8192%256
        offset, direction = divmod(n//2097152, 3)
        direction += 1
    flag = 20000 + offset
    return (n%32, (flag,start,end,direction)) if flag in STATE_IDS or str(flag) in symbols() else (theme,None)


EFFECT_BASE = 268435456


def backdrop(w,h,background):
    flag,start,end,direction = background
    ops = [("COLORA",61,255,255,255,start)]
    slot = 61
    if direction and start != end:
        ops.append(("COLORA",62,255,255,255,end))
        stops = [(0,62),(255,63)]
        if direction == 3:
            ops.append(("RADGRAD",63,0,0,29,stops))
        else:
            ops.append(("LINGRAD",63,-24,0,24,0,stops) if direction==1 else ("LINGRAD",63,0,-16,0,16,stops))
        slot = 63
    ops.append(("USE",EFFECT_BASE+flag*131072+slot,(w//2,h//2),min(w//3,h//2)))
    return ops
