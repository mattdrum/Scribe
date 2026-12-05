import pytest

from scribe.svgio import SvgBackend


def test_failed_object_discards_prior_elements_definitions_and_view_state(monkeypatch):
    backend = SvgBackend()
    backend.begin(40, 40)
    backend.draw([], None, None, 1, {}, False, kind=("rect", 0, 0, 10, 10, 0))
    token = backend.begin_object()
    brush = ("lin", (0, 0), (5, 5), [(0, (0, 0, 0, 255))])
    backend.draw([], brush, None, 1, {}, False, kind=("rect", 5, 5, 10, 10, 0))
    backend.clips = ("temporary clip",)
    backend.begin(20, 20)
    nested = backend.begin_object()
    backend.draw([], None, None, 1, {}, False, kind=("rect", 7, 7, 10, 10, 0))
    backend.commit_object(nested)

    def unavailable(*_args):
        raise ValueError("mock rendering failure")

    with monkeypatch.context() as patch:
        patch.setattr(backend, "d", unavailable)
        with pytest.raises(ValueError, match="mock rendering failure"):
            backend.draw([], None, None, 1, {}, False)
    backend.abort_object(token)
    assert backend.clips == ()
    assert (backend.w, backend.h) == (40, 40)
    assert backend.grads == {}
    assert backend.defs == []
    assert len(backend.out) == 1
    assert "omitted" not in backend.svg()

    sibling = backend.begin_object()
    backend.draw([], brush, None, 1, {}, False, kind=("rect", 3, 3, 9, 9, 0))
    backend.commit_object(sibling)
    assert len(backend.out) == 2
    assert 'id="g0"' in backend.svg()


def test_svg_element_propagates_receive_work_exhaustion(monkeypatch):
    from scribe.format import ReceiveWorkLimit

    backend = SvgBackend()
    backend.begin(40, 40)
    brush = ("lin", (0, 0), (5, 5), [(0, (0, 0, 0, 255))])

    def no_more_fuel(*_args):
        raise ReceiveWorkLimit("synthetic budget refusal")

    monkeypatch.setattr(backend, "d", no_more_fuel)
    with pytest.raises(ReceiveWorkLimit, match="synthetic budget refusal"):
        backend.draw([], brush, None, 1, {}, False)
    assert backend.out == []
    assert backend.defs == []
    assert backend.grads == {}
    assert "omitted" not in backend.svg()
