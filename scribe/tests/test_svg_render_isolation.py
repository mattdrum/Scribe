from types import SimpleNamespace

from lxml import etree

from scribe import mapdraw
from scribe.geom import PathState
from scribe.render import DEFAULT_STATE
from scribe.svgio import SvgBackend


def test_closed_spline_keeps_the_path_for_later_segments():
    path = PathState((2, 3))
    path.op("P_BSPLINE_CL", ((7, 8), (14, 16), (5, 13)))
    assert ("Z",) in path.segs
    path.op("P_LINE", (7, 8))
    assert path.segs[-1] == ("L", (7, 8))


def test_unrepresentable_map_date_has_local_fallback(monkeypatch):
    def unavailable(_days):
        raise OverflowError

    monkeypatch.setattr(mapdraw.M, "from_days", unavailable)
    renderer = SimpleNamespace(warnings=[])
    assert mapdraw._explicit_map_date(renderer, 10) is None
    assert mapdraw._explicit_map_date(renderer, 12) is None
    assert len(renderer.warnings) == 1


def test_svg_discards_only_one_failed_element_and_its_definitions(monkeypatch):
    be = SvgBackend()
    be.begin(32, 32)
    known_paint = ("solid", (0, 0, 0, 255))
    with monkeypatch.context() as m:
        def failed_attrs(*args):
            be.grads["pending"] = "g0"
            be.defs.append("<linearGradient id='g0'/>")
            raise ValueError("simulated serialization error")

        m.setattr(be, "_attrs", failed_attrs)
        be.draw([], known_paint, None, 1, DEFAULT_STATE, False,
                kind=("rect", 1, 1, 5, 5, 0))
    be.draw([], known_paint, None, 1, DEFAULT_STATE, False,
            kind=("rect", 10, 1, 5, 5, 0))
    root = etree.fromstring(be.svg().encode())
    assert len(be.defs) == len(be.grads) == 0
    assert len(root.findall("{*}desc")) == 1
    assert len(root.findall("{*}rect")) == 1


def test_svg_text_uses_default_font_and_start_on_unsupported_values():
    be = SvgBackend(scribe_attrs=True)
    be.begin(32, 32)
    be.text([], ("solid", (0, 0, 0, 255)), 1, DEFAULT_STATE,
            info=("Test text", 5, 6, 7, 3, 200, 42))
    text = etree.fromstring(be.svg().encode()).find("{*}text")
    assert text.text == "Test text"
    assert text.get("data-scribe-font") == "0"
    assert text.get("text-anchor") is None
