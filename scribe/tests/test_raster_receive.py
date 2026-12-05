from pathlib import Path

import pytest

from scribe import raster, render


FIXTURES = Path(__file__).resolve().parents[2] / "conformance" / "security" / "raster"


@pytest.mark.parametrize("codec,ext", [(1, "png"), (2, "jpg"), (3, "webp"), (4, "avif")])
def test_ordinary_codecs_work_at_exact_tiny_pixel_limit(codec, ext):
    data = (FIXTURES / f"tiny.{ext}").read_bytes()
    assert raster.dimensions(codec, data, max_pixels=6) == (3, 2)
    assert raster.dimensions(codec, data, max_pixels=5) is None


def test_small_pixel_budget_replaces_image_but_keeps_independent_caption(monkeypatch):
    class Recorder:
        def __init__(self):
            self.image_count, self.paths, self.caption = 0, 0, False

        def image(self, *args):
            self.image_count += 1

        def draw(self, *args, **kwargs):
            self.paths += 1

        def text(self, segs, sp, width, state, info=None, m=None):
            self.caption = True

    data = (FIXTURES / "tiny.png").read_bytes()
    backend = Recorder()
    receiver = render.Interpreter(backend)
    state = receiver.fresh_state()
    monkeypatch.setattr(raster, "MAX_PIXELS", 5)
    receiver.exec_ops([("IMAGE", (1, 1), 10, 10, 1, data), ("TEXT", (8, 8), "OK")], state)
    assert backend.image_count == 0
    assert backend.paths == 1
    assert backend.caption
    assert raster.NOTICE in receiver.incomplete
