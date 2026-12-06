import pytest

from scribe import render


def test_cairo_pattern_and_hatch_share_pixel_budget(monkeypatch):
    cairo = pytest.importorskip("cairo")
    real_surface = cairo.ImageSurface
    sizes = []

    def counted_surface(fmt, width, height):
        sizes.append((width, height))
        return real_surface(fmt, width, height)

    monkeypatch.setattr(cairo, "ImageSurface", counted_surface)
    be = render.CairoBackend()
    it = render.Interpreter(be, stdlib=False)
    it.budget.offscreen_pixels_left = 12
    be.begin(10, 10)
    assert it.budget.offscreen_pixels_left == 12  # frame uses existing frame admission
    tile = ("pat", 2, 2, [])
    assert it.tile(tile) is not None
    assert it.tile(tile) is it.tile(tile)         # no re-allocation for cached tile
    hatch = ("hatch", 0, 2, 2, (255, 0, 0, 255), (255, 255, 255, 255))
    assert isinstance(be._src(hatch), cairo.SurfacePattern)
    assert isinstance(be._src(hatch), cairo.SurfacePattern)
    assert it.budget.offscreen_pixels_left == 0
    assert isinstance(be._src(hatch), cairo.SolidPattern)
    assert it.tile(("pat", 1, 1, [])) is None
    assert sizes == [(10, 10), (2, 2), (2, 2), (2, 2)]
    assert it.incomplete.count(render.OFFSCREEN_NOTE) == 1


def test_scaled_tile_is_denied_before_cairo_surface_at_low_receive_fuel(monkeypatch):
    cairo = pytest.importorskip("cairo")
    real_surface = cairo.ImageSurface
    be = render.CairoBackend(scale=2)
    it = render.Interpreter(be, stdlib=False)
    be.begin(6, 6)
    it.budget.fuel.remaining = 15

    def fail_if_allocated(fmt, width, height):
        pytest.fail(f"unexpected offscreen allocation: {width}x{height}")

    # A 2 × 2 authored tile at 2× requires 16 source pixels. The fixed
    # ordinary fixture is small; only the test-time receive fuel is lowered.
    with monkeypatch.context() as mp:
        mp.setattr(cairo, "ImageSurface", fail_if_allocated)
        assert it.tile(("pat", 2, 2, [])) is None
    assert cairo.ImageSurface is real_surface
    assert it.budget.fuel.remaining == 15
    assert render.OFFSCREEN_NOTE in it.incomplete
    # Ordinary sibling drawing still runs on the original frame.
    it.shape(dict(it.fresh_state(), fill=2), render.rrect_segs(0, 0, 2, 2, 0),
             stroke=False)
    assert it.budget.cmds == 1
    assert 0 < it.budget.fuel.remaining < 15
