import pytest

from scribe import format as F
from scribe import render
from scribe.svgio import SvgBackend


def test_3d_track_is_borrowed_charged_and_reused(monkeypatch):
    class Keys(tuple):
        def __getitem__(self, index):
            assert not isinstance(index, slice)
            return super().__getitem__(index)

    it = render.Interpreter(SvgBackend(), t=0.05)
    keys = Keys([(0, 0), (10, 10)])
    it.tracks[8] = {6: (0, keys)}
    budget = it.budget.fuel
    start = budget.remaining
    assert it._animation_3d(8) == (5, 0, 0)
    assert start - budget.remaining == 4  # lookup, two keys, cache slot
    after = budget.remaining
    assert it._animation_3d(8) == (5, 0, 0)
    assert after - budget.remaining == 1
    def no_scan(*a):
        pytest.fail("unfunded interpolation")
    monkeypatch.setattr(render, "_interp", no_scan)
    it.tracks[9] = {6: (0, keys)}
    budget.remaining = 1
    with pytest.raises(F.ReceiveWorkLimit):
        it._animation_3d(9)
