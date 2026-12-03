"""Shared references and drawing operations for station library 16."""
import json
from functools import lru_cache

import brotli

from .libs import ROOT


@lru_cache(maxsize=1)
def pack():
    return json.loads(brotli.decompress((ROOT / "lib/station-v1.json.br").read_bytes()))


def symbol(sid):
    if not (653 <= sid <= 732 or 32768 <= sid <= 46113):
        return None
    data = pack()
    key = str(sid)
    if key in data["draw"]:
        return data["draw"][key]
    if key in data["models"]:
        base, caption = data["models"][key]
        return data["draw"][str(base)] + caption
    return None
