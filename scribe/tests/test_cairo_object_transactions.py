from scribe.render import CairoBackend, DEFAULT_STATE, rrect_segs


RED = ("solid", (255, 0, 0, 255))
WHITE_PIXEL = bytes((255, 255, 255, 255))
RED_PIXEL = bytes((0, 0, 255, 255))


def _paint(be):
    be.draw(rrect_segs(2, 2, 4, 4, 0), RED, None, 1, DEFAULT_STATE, False)


def _pixel(be):
    be.surface.flush()
    p = 3 * (be.surface.get_stride() + 4)
    return bytes(be.surface.get_data()[p:p + 4])


def test_cairo_commits_only_after_success_and_discards_aborted_objects():
    be = CairoBackend()
    be.begin(20, 20)
    tx = be.begin_object()
    _paint(be)
    assert _pixel(be) == WHITE_PIXEL
    be.abort_object(tx)
    assert _pixel(be) == WHITE_PIXEL

    tx = be.begin_object()
    nested = be.begin_object()
    _paint(be)
    assert be.commit_object(nested)
    assert _pixel(be) == WHITE_PIXEL
    assert be.commit_object(tx)
    assert _pixel(be) == RED_PIXEL


def test_cairo_does_not_composite_when_group_cost_is_refused():
    be = CairoBackend()
    be.begin(20, 20)
    be._transaction_work_left = 1
    tx = be.begin_object()
    _paint(be)
    assert not be.commit_object(tx)
    assert _pixel(be) == WHITE_PIXEL
    assert not be._object_recordings


def test_cairo_raster_group_is_capped_before_composite(monkeypatch):
    import pytest
    from scribe import render

    be = CairoBackend()
    be.begin(20, 20)
    monkeypatch.setattr(render, "OFFSCREEN_PIXEL_LIMIT", 12)
    tx = be.begin_object()
    _paint(be)
    with pytest.raises(ValueError, match="offscreen limit"):
        be.commit_object(tx)
    assert _pixel(be) == WHITE_PIXEL
