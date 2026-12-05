import pytest

from scribe import format as F
from scribe.render import CairoBackend, Interpreter, LIMIT_NOTE
from scribe.svgio import SvgBackend


def test_receive_denial_is_sticky_and_exact_spend_is_not():
    fuel = F.ReceiveFuel(1)
    fuel.charge(1)
    assert not fuel.exhausted
    with pytest.raises(F.ReceiveWorkLimit):
        fuel.charge(1)
    with pytest.raises(F.ReceiveWorkLimit):
        fuel.charge(0)


@pytest.mark.parametrize("backend", [CairoBackend, SvgBackend])
def test_exhaustion_aborts_current_object_and_stops_later_chunks(backend, monkeypatch):
    doc = F.Doc()
    doc.extend([F.Chunk("H", w=120, h=100),
                F.Chunk("D", ops=[("CIRCLE", (9, 10), 4), ("RECT", (60, 60), 5, 5)]),
                F.Chunk("D", ops=[("RECT", (80, 65), 5, 5)])])
    be = backend()
    it = Interpreter(be)
    draw = be.draw
    visited = []

    def visit(*args, **kwargs):
        kind = kwargs.get("kind")
        if kind and kind[0] == "circle":
            visited.append(kind[0])
            draw(*args, **kwargs)
            it.budget.fuel.charge(it.budget.fuel.remaining + 1)
        elif kind and kind[0] == "rect" and kind[1] in (60, 80):
            visited.append(kind[0])
        else:
            return draw(*args, **kwargs)

    monkeypatch.setattr(be, "draw", visit)
    it.run(doc)
    assert visited == ["circle"]
    assert LIMIT_NOTE in it.notices
    assert not any("could not be rendered" in note for note in it.incomplete)
    if isinstance(be, SvgBackend):
        assert "<circle" not in be.svg()
