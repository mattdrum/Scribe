from types import SimpleNamespace

from scribe import dims


def test_utf8_and_radial_prefix_count_toward_final_label_cap():
    warnings = []
    setup = dims.Setup()
    short = "é" * 2047
    assert dims.value_text(0, setup, {"text": short, "ref": True}, warn=warnings) == "(" + short + ")"
    assert not warnings
    assert dims.value_text(0, setup, {"text": short, "ref": True}, prefix="R", warn=warnings) == ""
    assert warnings == [dims.DIM_LABEL_NOTICE]
    assert dims.value_text(0, setup, {"text": "A " + "<>"}, warn=warnings) == "A 0 mm"


def test_expansion_spends_for_final_size_before_materializing():
    charges = []
    def spend(amount):
        charges.append(amount)
        return len(charges) < 2
    assert dims.value_text(5, dims.Setup(), {"text": "<>"}, spend=spend) == ""
    assert charges == [4, len("5 mm")]


def test_width_uses_metadata_and_rejected_strokes_never_enter_layout(monkeypatch):
    def unexpected_layout(_):
        raise AssertionError("layout must not allocate on this path")
    monkeypatch.setattr(dims, "lay", unexpected_layout)
    costs = []
    ctx = object.__new__(dims._Ctx)
    ctx.setup = dims.Setup()
    ctx.it = SimpleNamespace(spend=lambda _: True, warnings=[],
                             draw_work=lambda _st, count, **kw: costs.append(count) or False)
    ctx.ts = {}
    ctx.halo = None
    assert ctx.text_width("dimension A") > 0
    ctx.text("dimension A", 0, 0)
    assert len(costs) == 1 and costs[0] > 0
