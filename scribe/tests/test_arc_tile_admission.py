import math

from scribe import render
from scribe.svgio import SvgBackend


def test_arc_count_is_bounded_and_charged_before_geometry(monkeypatch):
    assert render.arc_subdivisions(0.0, 20 * math.tau) == 64
    it = render.Interpreter(SvgBackend())
    it.budget.fuel.remaining = 2
    calls = []
    monkeypatch.setattr(render, "arc_segs", lambda *a, **kw: calls.append(a) or [])
    it.exec_ops([("ARC", (8, 8), 5, 0, 512)], it.fresh_state())
    assert calls == []
    assert it.budget.fuel.remaining == 0


def test_osm_fallback_exits_both_loops_after_first_refusal(monkeypatch):
    it = render.Interpreter(SvgBackend())
    it.be.begin(240, 100)
    tiles = []
    def exhausted(*_args, **_kwargs):
        tiles.append(1)
        it.budget.fuel.remaining = 0
    monkeypatch.setattr(it, "shape", exhausted)
    monkeypatch.setattr(it, "text", lambda *_args, **_kwargs: None)
    it.osm_placeholders(it.fresh_state(), (0, 0, 240, 100, 35, -20, 20, 20, 1))
    assert tiles == [1]


def test_empty_osm_rows_do_not_visit_columns(monkeypatch):
    it = render.Interpreter(SvgBackend())
    it.be.begin(240, 100)
    visits = []
    monkeypatch.setattr(it, "spend", lambda units: visits.append(units) or True)
    it.osm_placeholders(it.fresh_state(), (0, 0, 240, 100, 20, -20, 35, 20, 1))
    assert visits == []
