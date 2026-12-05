from types import SimpleNamespace

from scribe import dims


def _draw_radial(axis):
    ctx = object.__new__(dims._Ctx)
    ctx.it = SimpleNamespace(warnings=[], spend=lambda _: True)
    ctx.setup = dims.Setup()
    ctx.P = lambda point: (point[1], point[2])
    calls = []
    for name in ("stroke", "arrow", "text"):
        setattr(ctx, name, lambda *args, name=name: calls.append((name, args)))
    ctx.radial(("RAD", False, axis, (0, 0, 0), 30, 21, None))
    return calls, ctx.it.warnings


def test_received_radial_axis_uses_the_same_plane_as_default_axis():
    expected, valid = _draw_radial(0)
    actual, fallback = _draw_radial(3)
    assert expected and actual == expected
    assert valid == []
    assert fallback == ["Unsupported radial dimension axis; using the YZ plane."]
