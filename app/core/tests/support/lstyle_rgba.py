"""Raster oracle for the core's SVG. Input is a JSON list of standalone SVGs."""
import hashlib
import io
import json
import math
import sys

import cairocffi as cairo
from cairosvg.surface import PNGSurface
from PIL import Image


class RecordingSurface(PNGSurface):
    """Implement CSS isolation, which CairoSVG otherwise ignores.

    Replay the isolated group's ink on its integer device bounds. Cairo's
    coverage rounding depends on the clip origin, even on an opaque page.
    This is the same recording and compositing sequence as render.CairoBackend.
    """

    def draw(self, node):
        if node.tag != "g" or node.get("style") != "isolation:isolate":
            return super().draw(node)
        target = self.context
        recording = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, (0, 0, self.width, self.height))
        self.context = cairo.Context(recording)
        self.context.set_matrix(target.get_matrix())
        try:
            super().draw(node)
        finally:
            self.context = target
        x, y, w, h = recording.ink_extents()
        target.save()
        target.identity_matrix()
        target.rectangle(math.floor(x), math.floor(y),
                         math.ceil(x + w) - math.floor(x), math.ceil(y + h) - math.floor(y))
        target.clip()
        target.push_group()
        target.set_source_surface(recording)
        target.paint()
        target.pop_group_to_source()
        target.paint()
        target.restore()


for svg in json.load(sys.stdin):
    png = RecordingSurface.convert(bytestring=svg.encode())
    pixels = Image.open(io.BytesIO(png)).convert("RGBA").tobytes()
    print(hashlib.sha256(pixels).hexdigest())
