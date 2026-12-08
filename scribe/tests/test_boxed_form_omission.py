import pytest

from scribe import format as F, forms
from scribe.render import Interpreter
from scribe.svgio import SvgBackend


@pytest.mark.parametrize(("line_count", "height", "notice_index"), [
    (64, 1500, None), (65, 1500, 63), (65, 120, 0),
])
def test_boxed_form_marks_omission_without_changing_the_received_answer(line_count, height, notice_index):
    rows = [f"Entry {i:02}" for i in range(1, line_count + 1)]
    answer = "\n".join(rows)
    doc = F.Doc([
        F.Chunk("H", w=380, h=height + 20),
        forms.chunk(forms.Record(1, {"message": answer}, box=(10, 10, 340, height))),
    ])

    class View(Interpreter):
        def text_raw(self, st, x, y, text, color, **kwargs):
            rendered.append((text, y, color))
            super().text_raw(st, x, y, text, color, **kwargs)

    rendered = []
    svg = SvgBackend(hershey_paths=True)
    view = View(svg)
    view.run(F.decode(F.encode(doc)))

    assert view.form_records[0].values["message"] == answer
    field = [entry for entry in rendered if entry[0].startswith("Entry ") or entry[0] == forms.FIELD_TEXT_OMITTED]
    assert len(field) == 64
    if notice_index is None:
        assert [entry[0] for entry in field] == rows
    else:
        text, baseline, color = field.pop(notice_index)
        assert text == forms.FIELD_TEXT_OMITTED and color == forms.LABEL
        assert 10 < baseline <= 10 + height
        assert [entry[0] for entry in field] == rows[:63]
    assert "<path " in svg.svg()


@pytest.mark.parametrize(("form", "values"), [
    (1, {"message": "W" * 300}),
    (2, {"resources": [["W" * 300]]}),
])
def test_sender_warns_about_unrenderable_width_and_preserves_text(form, values):
    with pytest.warns(UserWarning, match="too wide"):
        wire = forms.encode(forms.Record(form, values, box=(0, 0, 320, 200)))
    received = forms.decode(wire)
    assert ("W" * 300) in str(received.values)
    assert received.box == (0, 0, 320, 200)
