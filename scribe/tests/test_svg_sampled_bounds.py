import re

from scribe import format as F
from scribe.svgio import to_svg
from test_textures import card


def test_svg_samples_only_the_shape_bounds():
    # 17 small conic rectangles on 640x408: canvas-sized sampling would exhaust the
    # 4,194,304-pixel offscreen allowance and drop the last rectangle to its first stop.
    ops = [("STROKE", 0)]
    for i in range(17):
        ops += [("FILL", 17), ("RECT", (4 + 36 * i, 4), 30, 30)]
    doc = card([("CONIC", 16, 20, 20, 0, [(0, 3), (255, 4)])], ops, 640, 408)
    svg = to_svg(F.decode(F.encode(doc)))
    rects = re.findall(r"<rect [^>]*>", svg)
    conic = [r for r in rects if 'width="30"' in r]
    assert len(conic) == 17
    assert all('fill="url(#paint' in r for r in conic)
    sizes = [(int(w), int(h)) for w, h in re.findall(r'<pattern id="paint\d+"[^>]*width="(\d+)" height="(\d+)"', svg)]
    assert len(sizes) == 17 and all(w <= 32 and h <= 32 for w, h in sizes)
