import pytest

from scribe import format as F
from scribe.render import CairoBackend, Interpreter
from scribe.svgio import SvgBackend


@pytest.mark.parametrize("backend", [CairoBackend, SvgBackend])
def test_failed_map_rolls_back_state_and_output_before_sibling(backend, monkeypatch):
    be = backend()
    it = Interpreter(be)
    it.begin(F.Chunk("H", w=90, h=75))
    st = it.fresh_state()
    original = dict(st)
    before_pixels = bytes(be.surface.get_data()) if isinstance(be, CairoBackend) else None
    before_svg = be.svg() if isinstance(be, SvgBackend) else None
    draw = be.draw
    seen = []

    def fail_map(*args, **kwargs):
        draw(*args, **kwargs)
        seen.append(True)
        raise ValueError("map drawing unavailable")

    monkeypatch.setattr(be, "draw", fail_map)
    it.exec_ops([("MAPVIEW", (0, 0), 40, 25, 3_000_000, 0, 2_000_000, 900_000, 0, 2)], st)
    assert seen and st == original
    assert it.incomplete
    if before_pixels is not None:
        assert bytes(be.surface.get_data()) == before_pixels
    else:
        assert be.svg() == before_svg

    monkeypatch.setattr(be, "draw", draw)
    it.exec_ops([("STROKE", 1), ("MOVE", (20, 45)), ("LINE", (35, 55))], st)
    if before_pixels is not None:
        assert bytes(be.surface.get_data()) != before_pixels
    else:
        assert 'x2="35" y2="55"' in be.svg()
